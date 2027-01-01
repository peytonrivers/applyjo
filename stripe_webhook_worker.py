
import os
import logging
import stripe

from uuid import UUID
from payment_environment import billing_text as text
from sqlalchemy.orm import Session

from checkout import (
    STRIPE_MODE,
    STRIPE_LIVEMODE,
    validate_checkout_environment,
    get_stripe_price_id,
    stripe_api_call,
    lock_checkout_user,
    retrieve_stripe_session,
    verify_stripe_session,
    synchronize_checkout_session
)

from subscription_service import (
    utc_now,
    stripe_timestamp,
    ensure_mode_weekly_allowance
)

from database.database import (
    get_db,
    CheckoutSessions,
    CheckoutAuthorizations,
    StripeWebhookEvents
)

from checkout_authorization import (
    close_checkout_authorization,
    close_expired_session_authorization
)

from financial_service import (
    FINANCIAL_EVENTS,
    reconcile_financial_event,
    reconcile_charge_financial_state,
    FinancialChargeAssociationError
)

import time

from datetime import timedelta


logger = logging.getLogger(__name__)


# ============================================================
# WORKER CONFIGURATION
# ============================================================

SUPPORTED_SUBSCRIPTION_STATUSES = frozenset({

    "incomplete",
    "incomplete_expired",
    "trialing",
    "active",
    "past_due",
    "canceled",
    "unpaid",
    "paused"

})


# ============================================================
# RECONCILIATION ERROR
# ============================================================

class ReconciliationError(Exception):

    pass


# ============================================================
# VALIDATE WORKER ENVIRONMENT
# ============================================================

def validate_worker_environment():
    validate_checkout_environment()


# ============================================================
# RETRIEVE STRIPE OBJECT ID
# ============================================================

def get_stripe_object_id(value):

    if isinstance(value, str):

        return value

    if isinstance(value, dict):

        return value.get("id")

    return None


# ============================================================
# VERIFY CONFIGURED STRIPE RESOURCE
# ============================================================

def verify_sandbox_resource(resource):
    # Historical function name retained for existing callers and tests.
    if resource.get("livemode") is not STRIPE_LIVEMODE:
        raise ReconciliationError("Stripe resource environment mismatch")


# ============================================================
# RETRIEVE STRIPE SUBSCRIPTION
# ============================================================

def retrieve_stripe_subscription(
    stripe_subscription_id: str
):

    validate_worker_environment()

    if not stripe_subscription_id.startswith("sub_"):

        raise ReconciliationError(
            "Invalid Stripe subscription ID"
        )

    subscription = stripe_api_call(

        stripe.Subscription.retrieve,

        stripe_subscription_id

    ).to_dict()

    verify_sandbox_resource(subscription)

    if subscription.get("id") != stripe_subscription_id:

        raise ReconciliationError(
            "Subscription ID mismatch"
        )

    return subscription


# ============================================================
# RETRIEVE STRIPE INVOICE
# ============================================================

def retrieve_stripe_invoice(
    stripe_invoice_id: str
):

    validate_worker_environment()

    if not stripe_invoice_id.startswith("in_"):

        raise ReconciliationError(
            "Invalid Stripe invoice ID"
        )

    invoice = stripe_api_call(

        stripe.Invoice.retrieve,

        stripe_invoice_id

    ).to_dict()

    verify_sandbox_resource(invoice)

    if invoice.get("id") != stripe_invoice_id:

        raise ReconciliationError(
            "Invoice ID mismatch"
        )

    return invoice


# ============================================================
# RETRIEVE INVOICE SUBSCRIPTION ID
# ============================================================

def get_invoice_subscription_id(invoice: dict):

    # ── Current Stripe API Structure ───────────────

    parent = invoice.get("parent") or {}

    subscription_details = (
        parent.get("subscription_details") or {}
    )

    subscription_id = get_stripe_object_id(

        subscription_details.get("subscription")

    )


    # ── Older Stripe API Compatibility ─────────────

    if not subscription_id:

        subscription_id = get_stripe_object_id(

            invoice.get("subscription")

        )

    return subscription_id


# ============================================================
# RETRIEVE SUBSCRIPTION METADATA
# ============================================================

def get_subscription_metadata(subscription: dict):

    metadata = subscription.get("metadata") or {}

    user_id = metadata.get("user_id")

    plan_id = metadata.get("plan_id")

    if not user_id or not plan_id:

        raise ReconciliationError(
            "Subscription metadata is incomplete"
        )

    try:

        user_id = str(UUID(user_id))

        plan_id = UUID(plan_id)

    except (ValueError, TypeError):

        raise ReconciliationError(
            "Invalid subscription metadata"
        )

    return user_id, plan_id


# ============================================================
# RETRIEVE SUBSCRIPTION PLAN
# ============================================================

def get_subscription_plan(

    db: Session,

    plan_id: UUID

):

    plan = db.execute(

        text("""

            SELECT

                plan_id,

                plan_name,

                stripe_price_id,

                price_cents,

                currency,

                billing_interval,

                weekly_swipe_limit

            FROM public.subscription_plans

            WHERE plan_id = :plan_id

        """),

        {

            "plan_id": plan_id

        }

    ).mappings().one_or_none()

    if plan is None:

        raise ReconciliationError(
            "Subscription plan does not exist"
        )

    return plan


# ============================================================
# VERIFY SUBSCRIPTION PRICE
# ============================================================

def verify_subscription_price(

    subscription: dict,

    plan

):

    items = subscription.get("items") or {}

    subscription_items = items.get("data") or []

    if items.get("has_more"):

        raise ReconciliationError(
            "Unexpected additional subscription items"
        )

    if len(subscription_items) != 1:

        raise ReconciliationError(
            "Exactly one subscription item is required"
        )

    item = subscription_items[0]

    price = item.get("price") or {}

    expected_price_id = get_stripe_price_id(plan)


    # ── Verify Price ID ────────────────────────────

    if price.get("id") != expected_price_id:

        raise ReconciliationError(
            "Subscription price ID mismatch"
        )


    # ── Verify Quantity ────────────────────────────

    if item.get("quantity") != 1:

        raise ReconciliationError(
            "Invalid subscription quantity"
        )


    # ── Verify Currency ────────────────────────────

    if price.get("currency") != plan["currency"]:

        raise ReconciliationError(
            "Subscription currency mismatch"
        )


    # ── Verify Price Amount ────────────────────────

    if price.get("unit_amount") != plan["price_cents"]:

        raise ReconciliationError(
            "Subscription price amount mismatch"
        )


    # ── Verify Monthly Billing ─────────────────────

    recurring = price.get("recurring") or {}

    if (

        recurring.get("interval")
        != plan["billing_interval"]

        or recurring.get("interval_count") != 1

    ):

        raise ReconciliationError(
            "Invalid subscription billing interval"
        )

    return item


# ============================================================
# RETRIEVE SUBSCRIPTION BILLING PERIOD
# ============================================================

def get_subscription_billing_period(

    subscription: dict,

    subscription_item: dict

):

    # ── Current Stripe API Structure ───────────────

    period_start = subscription_item.get(
        "current_period_start"
    )

    period_end = subscription_item.get(
        "current_period_end"
    )


    # ── Older Stripe API Compatibility ─────────────

    if period_start is None:

        period_start = subscription.get(
            "current_period_start"
        )

    if period_end is None:

        period_end = subscription.get(
            "current_period_end"
        )


    # ── Validate Billing Period ────────────────────

    if (

        not isinstance(period_start, int)

        or not isinstance(period_end, int)

        or period_end <= period_start

    ):

        raise ReconciliationError(
            "Invalid subscription billing period"
        )

    return (

        stripe_timestamp(period_start),

        stripe_timestamp(period_end)

    )


# ============================================================
# VERIFY ORIGINAL CHECKOUT
# ============================================================

def verify_subscription_checkout(

    db: Session,

    subscription: dict,

    user_id: str,

    plan_id: UUID

):

    validate_worker_environment()

    stripe_subscription_id = subscription["id"]


    # ── Find Stripe Checkout Session ────────────────

    sessions = stripe_api_call(

        stripe.checkout.Session.list,

        subscription=stripe_subscription_id,

        limit=10

    ).to_dict()

    session_list = sessions.get("data") or []

    if (

        sessions.get("has_more")

        or len(session_list) != 1

    ):

        raise ReconciliationError(
            "Unable to identify original checkout"
        )

    stripe_session_id = session_list[0]["id"]


    # ── Retrieve Local Checkout Record ─────────────

    checkout_record = db.query(
        CheckoutSessions
    ).filter(

        CheckoutSessions.stripe_session_id
        == stripe_session_id,

        CheckoutSessions.user_id == user_id,

        CheckoutSessions.plan_id == plan_id,

        CheckoutSessions.livemode.is_(STRIPE_LIVEMODE)

    ).with_for_update().one_or_none()

    if checkout_record is None:

        raise ReconciliationError(
            "Matching ApplyJo checkout does not exist"
        )


    # ── Retrieve Authoritative Stripe Checkout ─────

    stripe_session = retrieve_stripe_session(

        stripe_session_id

    )


    # ── Reuse Existing Ownership Verification ──────

    verify_stripe_session(

        stripe_session=stripe_session,

        user_id=user_id,

        plan_id=plan_id

    )

    session_data = stripe_session.to_dict()

    # ── Require Completed Checkout ─────────────────

    if session_data.get("status") != "complete":

        raise ReconciliationError(

            "Original checkout is not complete"

        )


    # ── Require Valid Stripe Customer ───────────────

    customer_id = get_stripe_object_id(

        session_data.get("customer")

    )

    if (

        not customer_id

        or not customer_id.startswith("cus_")

    ):

        raise ReconciliationError(

            "Original checkout customer is invalid"

        )


    # ── Verify Linked Stripe Subscription ──────────

    if get_stripe_object_id(

        session_data.get("subscription")

    ) != stripe_subscription_id:

        raise ReconciliationError(
            "Checkout subscription mismatch"
        )


    # ── Verify Linked Stripe Customer ──────────────

    if get_stripe_object_id(

        session_data.get("customer")

    ) != get_stripe_object_id(

        subscription.get("customer")

    ):

        raise ReconciliationError(
            "Checkout customer mismatch"
        )


    # ── Synchronize Local Checkout Record ──────────

    synchronize_checkout_session(

        checkout_record=checkout_record,

        stripe_session=stripe_session

    )

    return checkout_record


# ============================================================
# VERIFY SUBSCRIPTION OWNERSHIP
# ============================================================

def verify_subscription_ownership(

    db: Session,

    subscription: dict

):

    validate_worker_environment()

    verify_sandbox_resource(subscription)


    # ── Retrieve Original Subscription Metadata ────

    user_id, original_plan_id = (

        get_subscription_metadata(subscription)

    )

    stripe_subscription_id = subscription["id"]


    # ── Serialize User Operations ──────────────────

    lock_checkout_user(

        db=db,

        user_id=user_id

    )


    # ── Refresh Authoritative Stripe State ──────────

    subscription = retrieve_stripe_subscription(

        stripe_subscription_id

    )


    if get_subscription_metadata(subscription) != (

        user_id,

        original_plan_id

    ):

        raise ReconciliationError(
            "Subscription ownership changed."
        )


    # ── Retrieve Stripe Customer ───────────────────

    stripe_customer_id = get_stripe_object_id(

        subscription.get("customer")

    )


    if (

        not stripe_customer_id

        or not stripe_customer_id.startswith("cus_")

    ):

        raise ReconciliationError(
            "Invalid Stripe customer."
        )


    # ── Verify Original Checkout Ownership ──────────

    checkout_record = verify_subscription_checkout(

        db=db,

        subscription=subscription,

        user_id=user_id,

        plan_id=original_plan_id

    )


    # ── Retrieve Existing Local Subscription ────────

    local_subscription = db.execute(
        text("""

            SELECT

                subscription_id,

                user_id,

                plan_id,

                plan_revision,

                stripe_customer_id,

                stripe_subscription_id,

                billing_period_start,

                billing_period_end

            FROM __BILLING_SCHEMA__.user_subscriptions

            WHERE stripe_subscription_id =
                :stripe_subscription_id

            FOR UPDATE

        """),
        {
            "stripe_subscription_id":
                stripe_subscription_id
        }
    ).mappings().one_or_none()


    # ── Handle Initial Subscription Creation ────────

    if local_subscription is None:

        current_plan_id = original_plan_id

        current_revision = 1


    else:

        # ── Verify Local Subscription Ownership ────

        if (

            str(local_subscription["user_id"])
                != str(user_id)

            or local_subscription["stripe_customer_id"]
                != stripe_customer_id

        ):

            raise ReconciliationError(
                "Local subscription ownership mismatch."
            )


        current_plan_id = local_subscription["plan_id"]

        current_revision = local_subscription[
            "plan_revision"
        ]


        # ── Verify Activated Plan History ──────────

        verify_subscription_plan_history(

            db=db,

            subscription_id=local_subscription[
                "subscription_id"
            ],

            original_plan_id=original_plan_id,

            current_plan_id=current_plan_id,

            current_revision=current_revision

        )


    # ── Retrieve Current Activated Plan ─────────────

    plan = get_subscription_plan(

        db=db,

        plan_id=current_plan_id

    )


    # ── Verify Actual Stripe Subscription Price ─────

    subscription_item = verify_subscription_price(

        subscription=subscription,

        plan=plan

    )


    # ── Return Verified Ownership Information ───────

    return {

        "user_id": user_id,

        "original_plan_id": original_plan_id,

        "plan_id": current_plan_id,

        "plan_revision": current_revision,

        "plan": plan,

        "subscription": subscription,

        "subscription_item": subscription_item,

        "checkout_record": checkout_record,

        "local_subscription": (

            dict(local_subscription)

            if local_subscription is not None

            else None

        )

    }


# ============================================================
# VERIFY SUBSCRIPTION INVOICE
# ============================================================

def verify_subscription_invoice(

    invoice: dict,

    ownership: dict

):

    verify_sandbox_resource(invoice)

    subscription = ownership["subscription"]

    subscription_item = ownership["subscription_item"]

    plan = ownership["plan"]


    # ── Determine Authorized Billing Reasons ───────

    allowed_billing_reasons = ownership.get(

        "allowed_billing_reasons",

        (

            "subscription_create",

            "subscription_cycle"

        )

    )


    # ── Verify Invoice Subscription ──────────────

    if get_invoice_subscription_id(invoice) != subscription["id"]:

        raise ReconciliationError(
            "Invoice subscription mismatch"
        )


    # ── Verify Invoice Customer ──────────────────

    invoice_customer = get_stripe_object_id(
        invoice.get("customer")
    )

    subscription_customer = get_stripe_object_id(
        subscription.get("customer")
    )

    if (

        not invoice_customer

        or invoice_customer != subscription_customer

    ):

        raise ReconciliationError(
            "Invoice customer mismatch"
        )


    # ── Verify Currency ──────────────────────────

    if invoice.get("currency") != plan["currency"]:

        raise ReconciliationError(
            "Invoice currency mismatch"
        )


    # ── Verify Authorized Billing Reason ─────────

    if invoice.get("billing_reason") not in allowed_billing_reasons:

        raise ReconciliationError(
            "Unsupported invoice billing reason"
        )


    # ── Retrieve Invoice Line Items ──────────────

    lines = invoice.get("lines") or {}

    line_items = lines.get("data") or []

    if lines.get("has_more") or len(line_items) != 1:

        raise ReconciliationError(
            "Unexpected invoice line items"
        )

    line = line_items[0]


    # ── Retrieve Current Stripe Price Structure ───

    pricing = line.get("pricing") or {}

    price_details = pricing.get("price_details") or {}

    price_id = get_stripe_object_id(
        price_details.get("price")
    )


    # ── Legacy Stripe Compatibility ──────────────

    if not price_id:

        price_id = get_stripe_object_id(
            line.get("price")
        )


    # ── Verify Purchased Price ───────────────────

    if price_id != get_stripe_price_id(plan):

        raise ReconciliationError(
            "Invoice price mismatch"
        )


    # ── Verify Subscription Item ─────────────────

    parent = line.get("parent") or {}

    details = parent.get(
        "subscription_item_details"
    ) or {}

    item_id = get_stripe_object_id(

        details.get("subscription_item")

        or line.get("subscription_item")

    )

    if (

        not item_id

        or item_id != subscription_item["id"]

    ):

        raise ReconciliationError(
            "Invoice subscription item mismatch"
        )


    # ── Reject Prorated Payments ──────────────────

    if (

        details.get("proration") is True

        or line.get("proration") is True

    ):

        raise ReconciliationError(
            "Prorated invoices are not supported"
        )


    # ── Verify Quantity And Amount ────────────────

    if line.get("quantity") != 1:

        raise ReconciliationError(
            "Invoice quantity mismatch"
        )


    if line.get("amount") != plan["price_cents"]:

        raise ReconciliationError(
            "Invoice amount mismatch"
        )


    if line.get("currency") != plan["currency"]:

        raise ReconciliationError(
            "Invoice line currency mismatch"
        )


    # ── Retrieve Paid Service Period ──────────────

    period = line.get("period") or {}

    start = period.get("start")

    end = period.get("end")

    if (

        type(start) is not int

        or type(end) is not int

        or start <= 0

        or end <= start

    ):

        raise ReconciliationError(
            "Invalid invoice billing period"
        )


    return (

        stripe_timestamp(start),

        stripe_timestamp(end)

    )


# ============================================================
# VERIFY PAID INVOICE
# ============================================================

def verify_paid_invoice(

    invoice: dict,

    ownership: dict

):

    period_start, period_end = (

        verify_subscription_invoice(

            invoice=invoice,

            ownership=ownership

        )

    )


    # ── Require Authoritative Paid Status ─────────

    if invoice.get("status") != "paid":

        raise ReconciliationError(
            "Invoice is not paid"
        )

    if invoice.get("amount_remaining") != 0:

        raise ReconciliationError(
            "Invoice has an outstanding balance"
        )


    # ── Verify Payment Amount ─────────────────────

    amount_paid = invoice.get("amount_paid")

    amount_due = invoice.get("amount_due")

    expected_amount = ownership["plan"]["price_cents"]

    if (

        type(amount_paid) is not int

        or type(amount_due) is not int

        or amount_paid < expected_amount

        or amount_paid < amount_due

    ):

        raise ReconciliationError(
            "Insufficient invoice payment"
        )


    # ── Reject Out-Of-Band Payments ────────────────

    if invoice.get("paid_out_of_band") is True:

        raise ReconciliationError(
            "Out-of-band payments are not supported"
        )


    # ── Retrieve Verified Payment Timestamp ───────

    transitions = invoice.get(
        "status_transitions"
    ) or {}

    paid_at = transitions.get("paid_at")

    if type(paid_at) is not int or paid_at <= 0:

        raise ReconciliationError(
            "Missing invoice payment timestamp"
        )

    return {

        "period_start": period_start,

        "period_end": period_end,

        "amount_cents": amount_paid,

        "paid_at": stripe_timestamp(paid_at),

        "currency": invoice["currency"]

    }


# ============================================================
# RECONCILE SUCCESSFUL INVOICE PAYMENT
# ============================================================

def persist_verified_paid_invoice(

    db: Session,

    subscription_id,

    invoice: dict,

    payment: dict,

    transaction: dict,

    plan_revision: int

):

    # Internal helper only.
    # Caller must hold the appropriate account and
    # subscription locks and verify all Stripe resources.

    validate_worker_environment()

    verify_sandbox_resource(invoice)

    if type(plan_revision) is not int or plan_revision < 1:

        raise ReconciliationError(
            "Invalid payment plan revision."
        )

    if invoice.get("status") != "paid":

        raise ReconciliationError(
            "Cannot persist an unpaid invoice as successful."
        )


    # ── Insert Or Update Payment Record ───────────


    result = db.execute(

        text("""

            INSERT INTO __BILLING_SCHEMA__.payments (

                subscription_id,

                plan_revision,

                amount_cents,

                currency,

                status,

                stripe_invoice_id,

                stripe_payment_intent_id,

                stripe_charge_id,

                billing_period_start,

                billing_period_end,

                paid_at,

                updated_at

            )

            VALUES (

                :subscription_id,

                :plan_revision,

                :amount_cents,

                :currency,

                'succeeded',

                :stripe_invoice_id,

                :stripe_payment_intent_id,

                :stripe_charge_id,

                :period_start,

                :period_end,

                :paid_at,

                NOW()

            )

            ON CONFLICT (stripe_invoice_id)

            DO UPDATE SET

                amount_cents = EXCLUDED.amount_cents,

                currency = EXCLUDED.currency,

                status = CASE

                    WHEN payments.status IN (
                        'refunded',
                        'partially_refunded'
                    )

                    THEN payments.status

                    ELSE 'succeeded'

                END,

                failure_reason = NULL,

                stripe_payment_intent_id =
                    EXCLUDED.stripe_payment_intent_id,

                stripe_charge_id =
                    EXCLUDED.stripe_charge_id,

                billing_period_start =
                    EXCLUDED.billing_period_start,

                billing_period_end =
                    EXCLUDED.billing_period_end,

                paid_at = EXCLUDED.paid_at,

                updated_at = NOW()

            WHERE

                payments.subscription_id
                    = EXCLUDED.subscription_id

                AND payments.plan_revision
                    = EXCLUDED.plan_revision

                    AND (

                        (
                            payments.paid_at IS NULL

                            AND payments.refunded_amount_cents = 0

                            AND payments.status IN (
                                'pending',
                                'failed',
                                'canceled'
                            )
                        )

                        OR

                        (
                            payments.paid_at = EXCLUDED.paid_at

                            AND payments.amount_cents =
                                EXCLUDED.amount_cents

                            AND payments.currency =
                                EXCLUDED.currency

                            AND payments.billing_period_start =
                                EXCLUDED.billing_period_start

                            AND payments.billing_period_end =
                                EXCLUDED.billing_period_end

                            AND payments.status IN (
                                'succeeded',
                                'refunded',
                                'partially_refunded'
                            )
                        )

                    )

                AND (

                    payments.stripe_payment_intent_id
                        IS NULL

                    OR payments.stripe_payment_intent_id
                        = EXCLUDED.stripe_payment_intent_id

                )

                AND (

                    payments.stripe_charge_id IS NULL

                    OR payments.stripe_charge_id
                        = EXCLUDED.stripe_charge_id

                )

            RETURNING payment_id

        """),

        {

            "subscription_id": subscription_id,

            "plan_revision": plan_revision,

            "amount_cents": payment["amount_cents"],

            "currency": payment["currency"],

            "stripe_invoice_id": invoice["id"],

            "stripe_payment_intent_id":
                transaction["stripe_payment_intent_id"],

            "stripe_charge_id":
                transaction["stripe_charge_id"],

            "period_start": payment["period_start"],

            "period_end": payment["period_end"],

            "paid_at": payment["paid_at"]

        }

    )


    payment_id = result.scalar_one_or_none()

    if payment_id is None:

        raise ReconciliationError(
            "Payment record conflict"
        )


    # ── Retrieve Original Verified Charge ──────────

    stripe_charge_id = db.execute(

        text("""

            SELECT stripe_charge_id

            FROM __BILLING_SCHEMA__.payments

            WHERE payment_id = :payment_id

            AND subscription_id = :subscription_id

        """),

        {

            "payment_id": payment_id,

            "subscription_id": subscription_id

        }

    ).scalar_one_or_none()


    if not stripe_charge_id:

        raise ReconciliationError(
            "Verified payment is missing its Stripe charge."
        )


    # ── Reconcile Initial Financial State ───────────

    financial_result = reconcile_charge_financial_state(

        db=db,

        charge_id=stripe_charge_id

    )


    if financial_result["payment_id"] != payment_id:

        raise ReconciliationError(
            "Financial payment reconciliation mismatch."
        )


    return payment_id


# ============================================================
# RECONCILE SUCCESSFUL INVOICE PAYMENT
# ============================================================

def reconcile_paid_invoice(

    db: Session,

    subscription_id,

    invoice: dict,

    ownership: dict

):

    validate_worker_environment()

    if "current_plan_revision" not in ownership:

        ownership = resolve_ordinary_invoice_ownership(

            db=db,

            invoice=invoice,

            ownership=ownership

        )



    # ── Verify Payment And Service Period ─────────

    payment = verify_paid_invoice(

        invoice=invoice,

        ownership=ownership

    )

    transaction = verify_underlying_payment(

        invoice=invoice,

        ownership=ownership

    )

    started_at = resolve_subscription_started_at(

        db=db,

        subscription_id=subscription_id,

        invoice=invoice,

        ownership=ownership

    )



    plan_revision = resolve_payment_plan_revision(

        db=db,

        subscription_id=subscription_id,

        stripe_invoice_id=invoice["id"],

        ownership=ownership

    )


    # ── Persist Verified Invoice Payment ────────────

    payment_id = persist_verified_paid_invoice(

        db=db,

        subscription_id=subscription_id,

        invoice=invoice,

        payment=payment,

        transaction=transaction,

        plan_revision=plan_revision

    )


    # Historical payments retain their original revision
    # and cannot extend the current subscription coverage.

    if ownership.get("historical_invoice", False):

        return payment_id


    # ── Extend Verified Paid Coverage ────────────

    db.execute(

        text("""

            UPDATE __BILLING_SCHEMA__.user_subscriptions

            SET

                started_at = COALESCE(
                    started_at,
                    :started_at
                ),

                paid_through = GREATEST(

                    paid_through,

                    :period_end

                ),

                updated_at = NOW()

            WHERE subscription_id = :subscription_id

            AND plan_revision = :plan_revision

            AND stripe_subscription_id =
                :stripe_subscription_id

        """),

        {

            "subscription_id": subscription_id,

            "stripe_subscription_id":

                ownership["subscription"]["id"],

            "started_at": started_at,

            "plan_revision": plan_revision,

            "period_end": payment["period_end"]

        }

    )

    return payment_id


# ============================================================
# RECONCILE FAILED INVOICE PAYMENT
# ============================================================

def reconcile_failed_invoice(

    db: Session,

    subscription_id,

    invoice: dict,

    ownership: dict

):

    validate_worker_environment()

    if "current_plan_revision" not in ownership:

        ownership = resolve_ordinary_invoice_ownership(

            db=db,

            invoice=invoice,

            ownership=ownership

        )


    verify_sandbox_resource(invoice)


    # ── Handle Out-Of-Order Webhook Delivery ──────

    if invoice.get("status") == "paid":

        return reconcile_paid_invoice(

            db=db,

            subscription_id=subscription_id,

            invoice=invoice,

            ownership=ownership

        )


    # ── Verify Invoice Ownership And Price ───────

    period_start, period_end = (

        verify_subscription_invoice(

            invoice=invoice,

            ownership=ownership

        )

    )


    # ── Verify Invoice Status ────────────────────

    if invoice.get("status") not in (

        "open",

        "uncollectible",

        "void"

    ):

        raise ReconciliationError(

            "Invalid failed invoice status"

        )


    # ── Verify Payment Attempt ───────────────────

    if invoice.get("attempted") is not True:

        raise ReconciliationError(

            "Invoice payment has not been attempted"

        )


    # ── Verify Invoice Amount ─────────────────────

    amount_due = invoice.get("amount_due")

    amount_paid = invoice.get("amount_paid")

    amount_remaining = invoice.get(
        "amount_remaining"
    )

    if (

        type(amount_due) is not int

        or type(amount_paid) is not int

        or type(amount_remaining) is not int

        or amount_due <= 0

        or amount_paid < 0

        or amount_remaining <= 0

        or amount_paid + amount_remaining
            != amount_due

    ):

        raise ReconciliationError(

            "Invalid failed invoice balance"

        )


    # ── Determine Payment Status ─────────────────

    payment_status = (

        "canceled"

        if invoice["status"] == "void"

        else "failed"

    )


    # ── Determine Failure Reason ─────────────────

    failure_reason = {

        "open": "Invoice payment unsuccessful",

        "uncollectible": "Invoice marked uncollectible",

        "void": "Invoice voided"

    }[invoice["status"]]



    plan_revision = resolve_payment_plan_revision(

        db=db,

        subscription_id=subscription_id,

        stripe_invoice_id=invoice["id"],

        ownership=ownership

    )


    # ── Insert Or Update Failed Payment ──────────

    result = db.execute(

        text("""

            INSERT INTO __BILLING_SCHEMA__.payments (

                subscription_id,

                plan_revision,

                amount_cents,

                currency,

                status,

                failure_reason,

                stripe_invoice_id,

                billing_period_start,

                billing_period_end,

                updated_at

            )

            VALUES (

                :subscription_id,

                :plan_revision,

                :amount_cents,

                :currency,

                :status,

                :failure_reason,

                :stripe_invoice_id,

                :period_start,

                :period_end,

                NOW()

            )

            ON CONFLICT (stripe_invoice_id)

            DO UPDATE SET

                amount_cents = EXCLUDED.amount_cents,

                status = EXCLUDED.status,

                failure_reason = EXCLUDED.failure_reason,

                updated_at = NOW()

            WHERE

                payments.subscription_id
                    = EXCLUDED.subscription_id

                AND payments.plan_revision
                    = EXCLUDED.plan_revision

                AND payments.status IN (

                    'pending',

                    'failed',

                    'canceled'

                )

                AND payments.refunded_amount_cents = 0

            RETURNING payment_id

        """),

        {

            "subscription_id": subscription_id,

            "plan_revision": plan_revision,

            "amount_cents": amount_due,

            "currency": invoice["currency"],

            "status": payment_status,

            "failure_reason": failure_reason,

            "stripe_invoice_id": invoice["id"],

            "period_start": period_start,

            "period_end": period_end

        }

    )

    payment_id = result.scalar_one_or_none()


    # ── Preserve Previously Successful Payments ───

    if payment_id is None:

        existing = db.execute(

            text("""

                SELECT

                    payment_id,

                    subscription_id,

                    plan_revision,

                    status

                FROM __BILLING_SCHEMA__.payments

                WHERE stripe_invoice_id =
                    :stripe_invoice_id

            """),

            {

                "stripe_invoice_id": invoice["id"]

            }

        ).mappings().one_or_none()


        if (

            existing is None

            or existing["subscription_id"]
                != subscription_id

            or existing["plan_revision"]
                != plan_revision

        ):

            raise ReconciliationError(

                "Failed payment ownership conflict"

            )


        if existing["status"] not in (

            "succeeded",

            "refunded",

            "partially_refunded"

        ):

            raise ReconciliationError(

                "Unexpected existing payment status"

            )


        return existing["payment_id"]


    # ── Never Extend Paid Coverage Here ───────────

    return payment_id


# ============================================================
# RECONCILE STRIPE INVOICE EVENT
# ============================================================

def reconcile_invoice_event(

    db: Session,

    stripe_invoice_id: str,

    event_type: str

):

    validate_worker_environment()


    if event_type not in (
        "invoice.paid",
        "invoice.payment_failed",
        "invoice.voided"
    ):

        raise ReconciliationError(

            "Unsupported invoice event"

        )


    # ── Retrieve Invoice ─────────────────────────

    invoice = retrieve_stripe_invoice(

        stripe_invoice_id

    )


    stripe_subscription_id = (

        get_invoice_subscription_id(invoice)

    )


    if not stripe_subscription_id:

        raise ReconciliationError(

            "Invoice has no associated subscription"

        )


    # ── Resolve Authorized Plan Change Invoice ──────

    plan_change = resolve_plan_change_invoice(

        db=db,

        invoice=invoice

    )


    if plan_change is not None:

        return reconcile_plan_change_invoice(

            db=db,

            change_id=plan_change["change_id"],

            stripe_invoice_id=stripe_invoice_id

        )


    # A voided ordinary invoice must not enter the
    # successful or failed payment persistence path.
    # Associated plan-change invoices were routed above.

    if event_type == "invoice.voided":

        if invoice.get("status") != "void":

            raise ReconciliationError(
                "Invoice void event state mismatch."
            )

        return {
            "stripe_invoice_id": stripe_invoice_id,
            "status": "void",
            "plan_change": False,
            "requires_review": True
        }


    # ── Retrieve And Verify Subscription ─────────

    subscription = retrieve_stripe_subscription(

        stripe_subscription_id

    )


    ownership = verify_subscription_ownership(

        db=db,

        subscription=subscription

    )


    # Ordinary invoice reconciliation must not overwrite
    # the subscription snapshot of an unresolved change.
    # Ownership verification already holds the account
    # and existing subscription locks.

    local_record = ownership["local_subscription"]

    if local_record is not None:

        unresolved_change = db.execute(
            text("""

                SELECT EXISTS (

                    SELECT 1

                    FROM __BILLING_SCHEMA__.subscription_plan_changes

                    WHERE subscription_id = :subscription_id

                    AND status IN (

                        'processing',

                        'awaiting_payment',

                        'scheduled'

                    )

                )

            """),
            {
                "subscription_id":
                    local_record["subscription_id"]
            }
        ).scalar_one()

        if unresolved_change:

            raise ReconciliationError(
                "Ordinary invoice awaits plan change resolution."
            )




    # ── Refresh Invoice After User Lock ──────────

    invoice = retrieve_stripe_invoice(

        stripe_invoice_id

    )


    invoice_ownership = resolve_ordinary_invoice_ownership(

        db=db,

        invoice=invoice,

        ownership=ownership

    )


    # ── Reconcile Subscription ───────────────────

    subscription_id = reconcile_subscription(

        db=db,

        ownership=ownership

    )


    # ── Reconcile Authoritative Invoice State ─────

    if invoice.get("status") == "paid":

        payment_id = reconcile_paid_invoice(

            db=db,

            subscription_id=subscription_id,

            invoice=invoice,

            ownership=invoice_ownership

        )


    elif event_type == "invoice.payment_failed":

        payment_id = reconcile_failed_invoice(

            db=db,

            subscription_id=subscription_id,

            invoice=invoice,

            ownership=invoice_ownership

        )


    else:

        raise ReconciliationError(

            "Paid event has no verified paid invoice"

        )



    # ── Flush Subscription And Payment Changes ─────

    db.flush()


    # ── Ensure Current Weekly Application Allowance ─

    allowance = ensure_mode_weekly_allowance(

        db=db,

        subscription_id=subscription_id,

        now=utc_now()

    )


    # ── Flush Allowance Changes ────────────────────

    db.flush()


    # ── Return Reconciliation Result ───────────────

    return {

        "subscription_id": subscription_id,

        "payment_id": payment_id,

        "invoice_status": invoice["status"],

        "subscription_eligible": allowance is not None,

        "allowance_id": (

            allowance["allowance_id"]

            if allowance is not None

            else None

        ),

        "remaining_swipes": (

            allowance["remaining_swipes"]

            if allowance is not None

            else 0

        )

    }



# ============================================================
# RECONCILE CONFIGURED SUBSCRIPTION
# ============================================================

def reconcile_subscription(

    db: Session,

    ownership: dict

):

    validate_worker_environment()

    subscription = ownership["subscription"]

    verify_sandbox_resource(subscription)

    subscription_item = ownership["subscription_item"]

    user_id = ownership["user_id"]

    plan_id = ownership["plan_id"]

    status = subscription.get("status")


    # ── Verify Subscription Status ───────────────

    if status not in SUPPORTED_SUBSCRIPTION_STATUSES:

        raise ReconciliationError(
            "Unsupported subscription status"
        )


    # ── Verify Stripe Customer ───────────────────

    stripe_customer_id = get_stripe_object_id(
        subscription.get("customer")
    )

    if (

        not stripe_customer_id

        or not stripe_customer_id.startswith("cus_")

    ):

        raise ReconciliationError(
            "Invalid Stripe customer"
        )


    # ── Retrieve Billing Period ──────────────────

    period_start, period_end = (

        get_subscription_billing_period(

            subscription=subscription,

            subscription_item=subscription_item

        )

    )


    # ── Verify Cancellation Status ────────────────

    cancel_at_period_end = subscription.get(
        "cancel_at_period_end"
    )

    if type(cancel_at_period_end) is not bool:

        raise ReconciliationError(
            "Invalid cancellation status"
        )


    canceled_at = stripe_timestamp(
        subscription.get("canceled_at")
    )


    # ── Insert Or Update Configured Subscription ────

    result = db.execute(

        text("""

            INSERT INTO __BILLING_SCHEMA__.user_subscriptions (

                user_id,

                plan_id,

                status,

                cancel_at_period_end,

                stripe_customer_id,

                stripe_subscription_id,

                billing_period_start,

                billing_period_end,

                canceled_at,

                updated_at

            )

            VALUES (

                :user_id,

                :plan_id,

                :status,

                :cancel_at_period_end,

                :stripe_customer_id,

                :stripe_subscription_id,

                :billing_period_start,

                :billing_period_end,

                :canceled_at,

                NOW()

            )

            ON CONFLICT (stripe_subscription_id)

            DO UPDATE SET

                status = EXCLUDED.status,

                cancel_at_period_end =
                    EXCLUDED.cancel_at_period_end,

                billing_period_start =
                    EXCLUDED.billing_period_start,

                billing_period_end =
                    EXCLUDED.billing_period_end,

                canceled_at = EXCLUDED.canceled_at,

                updated_at = NOW()

            WHERE

                user_subscriptions.user_id
                    = EXCLUDED.user_id

                AND user_subscriptions.plan_id
                    = EXCLUDED.plan_id

                AND user_subscriptions.stripe_customer_id
                    = EXCLUDED.stripe_customer_id

            RETURNING subscription_id

        """),

        {

            "user_id": user_id,

            "plan_id": plan_id,

            "status": status,

            "cancel_at_period_end": cancel_at_period_end,

            "stripe_customer_id": stripe_customer_id,

            "stripe_subscription_id": subscription["id"],

            "billing_period_start": period_start,

            "billing_period_end": period_end,

            "canceled_at": canceled_at

        }

    )


    subscription_id = result.scalar_one_or_none()

    if subscription_id is None:

        raise ReconciliationError(
            "Existing subscription ownership mismatch"
        )

    return subscription_id


# ============================================================
# RETRIEVE ORIGINAL PAID SUBSCRIPTION INVOICE
# ============================================================

def retrieve_initial_paid_invoice(

    ownership: dict

):

    validate_worker_environment()

    subscription = ownership["subscription"]

    stripe_subscription_id = subscription["id"]

    starting_after = None

    initial_invoices = []

    seen_invoice_ids = set()


    # Limit each reconciliation attempt to
    # 20 pages (2,000 paid invoices).

    for _ in range(20):

        params = {

            "subscription": stripe_subscription_id,

            "status": "paid",

            "limit": 100

        }

        if starting_after:

            params["starting_after"] = starting_after


        result = stripe_api_call(

            stripe.Invoice.list,

            **params

        ).to_dict()


        invoices = result.get("data") or []


        for invoice in invoices:

            verify_sandbox_resource(invoice)

            invoice_id = invoice.get("id")

            if (

                not isinstance(invoice_id, str)

                or not invoice_id.startswith("in_")

                or invoice_id in seen_invoice_ids

            ):

                raise ReconciliationError(

                    "Invalid invoice history"

                )

            seen_invoice_ids.add(invoice_id)


            if get_invoice_subscription_id(

                invoice

            ) != stripe_subscription_id:

                raise ReconciliationError(

                    "Invoice history ownership mismatch"

                )


            if invoice.get("billing_reason") == (

                "subscription_create"

            ):

                initial_invoices.append(invoice_id)


        if not result.get("has_more"):

            break


        if not invoices:

            raise ReconciliationError(

                "Invalid invoice pagination"

            )


        starting_after = invoices[-1]["id"]


    else:

        raise ReconciliationError(

            "Invoice history exceeds reconciliation limit"

        )


    # ── Require Exactly One Original Paid Invoice ──

    if len(initial_invoices) != 1:

        raise ReconciliationError(

            "Unable to establish original paid invoice"

        )


    # ── Retrieve Authoritative Invoice ─────────────

    initial_invoice = retrieve_stripe_invoice(

        initial_invoices[0]

    )


    if initial_invoice.get("billing_reason") != (

        "subscription_create"

    ):

        raise ReconciliationError(

            "Original invoice billing reason mismatch"

        )


    verify_paid_invoice(

        invoice=initial_invoice,

        ownership=ownership

    )

    verify_underlying_payment(

        invoice=initial_invoice,

        ownership=ownership

    )

    return initial_invoice


# ============================================================
# ESTABLISH ORIGINAL PAID SUBSCRIPTION START
# ============================================================

def resolve_subscription_started_at(

    db: Session,

    subscription_id,

    invoice: dict,

    ownership: dict

):

    validate_worker_environment()


    # ── Verify Current Invoice ───────────────────

    payment = verify_paid_invoice(

        invoice=invoice,

        ownership=ownership

    )


    # ── Retrieve Existing Subscription ───────────

    subscription_record = db.execute(

        text("""

            SELECT

                started_at,

                stripe_subscription_id,

                user_id,

                plan_id

            FROM __BILLING_SCHEMA__.user_subscriptions

            WHERE subscription_id = :subscription_id

            FOR UPDATE

        """),

        {

            "subscription_id": subscription_id

        }

    ).mappings().one_or_none()


    if subscription_record is None:

        raise ReconciliationError(

            "Local subscription does not exist"

        )


    if (

        subscription_record["stripe_subscription_id"]

            != ownership["subscription"]["id"]

        or subscription_record["user_id"]

            != ownership["user_id"]

        or subscription_record["plan_id"]

            != ownership.get(
                "current_plan_id",
                ownership["plan_id"]
            )

    ):

        raise ReconciliationError(

            "Local subscription ownership mismatch"

        )


    # ── Preserve Established Weekly Anchor ─────────

    existing_start = subscription_record["started_at"]


    if (

        ownership.get("historical_invoice", False)

        and existing_start is None

    ):

        raise ReconciliationError(
            "Historical invoice has no established subscription start."
        )


    if existing_start is not None:

        if payment["paid_at"] < existing_start:

            raise ReconciliationError(

                "Payment predates established subscription start"

            )

        if (

            invoice.get("billing_reason")

                == "subscription_create"

            and payment["paid_at"] != existing_start

        ):

            raise ReconciliationError(

                "Original subscription start mismatch"

            )

        return existing_start


    # ── Processing Initial Subscription Payment ───

    if invoice.get("billing_reason") == (

        "subscription_create"

    ):

        return payment["paid_at"]


    # ── Renewal Arrived Before Initial Payment ─────

    initial_invoice = retrieve_initial_paid_invoice(

        ownership

    )


    initial_payment = verify_paid_invoice(

        invoice=initial_invoice,

        ownership=ownership

    )


    if (

        initial_payment["paid_at"] > payment["paid_at"]

        or initial_payment["period_start"]

            >= payment["period_start"]

    ):

        raise ReconciliationError(

            "Invalid chronological invoice history"

        )


    return initial_payment["paid_at"]



# ============================================================
# VERIFY UNDERLYING STRIPE PAYMENT
# ============================================================

def verify_underlying_payment(

    invoice: dict,

    ownership: dict

):

    validate_worker_environment()


    # ── Verify Paid Invoice ───────────────────────

    verified_payment = verify_paid_invoice(

        invoice=invoice,

        ownership=ownership

    )

    invoice_id = invoice["id"]

    expected_amount = verified_payment["amount_cents"]

    expected_currency = verified_payment["currency"]

    expected_customer = get_stripe_object_id(

        ownership["subscription"].get("customer")

    )


    if not expected_customer:

        raise ReconciliationError(
            "Missing Stripe customer"
        )


    # ── Retrieve Invoice Payments ────────────────

    result = stripe_api_call(

        stripe.InvoicePayment.list,

        invoice=invoice_id,

        limit=100

    ).to_dict()


    if result.get("has_more") is not False:

        raise ReconciliationError(
            "Unexpected invoice payment pagination"
        )


    paid_payments = []


    for invoice_payment in result.get("data") or []:

        verify_sandbox_resource(invoice_payment)

        if get_stripe_object_id(

            invoice_payment.get("invoice")

        ) != invoice_id:

            raise ReconciliationError(
                "Invoice payment ownership mismatch"
            )


        if invoice_payment.get("status") == "paid":

            paid_payments.append(invoice_payment)


    # ── Require One Successful Invoice Payment ───

    if len(paid_payments) != 1:

        raise ReconciliationError(
            "Exactly one paid invoice payment is required"
        )


    invoice_payment = paid_payments[0]

    invoice_payment_id = invoice_payment.get("id")

    if (

        not isinstance(invoice_payment_id, str)

        or not invoice_payment_id.startswith("inpay_")

    ):

        raise ReconciliationError(
            "Invalid invoice payment ID"
        )


    # ── Verify Invoice Payment Amount ────────────

    if invoice_payment.get("amount_paid") != expected_amount:

        raise ReconciliationError(
            "Invoice payment amount mismatch"
        )


    if invoice_payment.get("currency") != expected_currency:

        raise ReconciliationError(
            "Invoice payment currency mismatch"
        )


    # ── Retrieve Linked PaymentIntent ID ─────────

    payment_reference = invoice_payment.get("payment") or {}

    if payment_reference.get("type") != "payment_intent":

        raise ReconciliationError(
            "Unsupported invoice payment type"
        )


    payment_intent_id = get_stripe_object_id(

        payment_reference.get("payment_intent")

    )


    if (

        not isinstance(payment_intent_id, str)

        or not payment_intent_id.startswith("pi_")

    ):

        raise ReconciliationError(
            "Invalid PaymentIntent ID"
        )


    # ── Retrieve Authoritative PaymentIntent ─────

    payment_intent = stripe_api_call(

        stripe.PaymentIntent.retrieve,

        payment_intent_id

    ).to_dict()


    verify_sandbox_resource(payment_intent)


    if payment_intent.get("id") != payment_intent_id:

        raise ReconciliationError(
            "PaymentIntent ID mismatch"
        )


    if payment_intent.get("status") != "succeeded":

        raise ReconciliationError(
            "PaymentIntent has not succeeded"
        )


    if get_stripe_object_id(

        payment_intent.get("customer")

    ) != expected_customer:

        raise ReconciliationError(
            "PaymentIntent customer mismatch"
        )


    if payment_intent.get("currency") != expected_currency:

        raise ReconciliationError(
            "PaymentIntent currency mismatch"
        )


    if payment_intent.get("amount") != expected_amount:

        raise ReconciliationError(
            "PaymentIntent amount mismatch"
        )


    if payment_intent.get("amount_received") != expected_amount:

        raise ReconciliationError(
            "PaymentIntent received amount mismatch"
        )


    # ── Retrieve Linked Charge ID ─────────────────

    charge_id = get_stripe_object_id(

        payment_intent.get("latest_charge")

    )


    if (

        not isinstance(charge_id, str)

        or not charge_id.startswith("ch_")

    ):

        raise ReconciliationError(
            "Missing successful Stripe charge"
        )


    # ── Retrieve Authoritative Charge ─────────────

    charge = stripe_api_call(

        stripe.Charge.retrieve,

        charge_id

    ).to_dict()


    verify_sandbox_resource(charge)


    if charge.get("id") != charge_id:

        raise ReconciliationError(
            "Charge ID mismatch"
        )


    if get_stripe_object_id(

        charge.get("payment_intent")

    ) != payment_intent_id:

        raise ReconciliationError(
            "Charge PaymentIntent mismatch"
        )


    if get_stripe_object_id(

        charge.get("customer")

    ) != expected_customer:

        raise ReconciliationError(
            "Charge customer mismatch"
        )


    # ── Verify Successful Charge ─────────────────

    if charge.get("status") != "succeeded":

        raise ReconciliationError(
            "Stripe charge has not succeeded"
        )


    if charge.get("paid") is not True:

        raise ReconciliationError(
            "Stripe charge is unpaid"
        )


    if charge.get("captured") is not True:

        raise ReconciliationError(
            "Stripe charge has not been captured"
        )


    if charge.get("currency") != expected_currency:

        raise ReconciliationError(
            "Charge currency mismatch"
        )


    if charge.get("amount") != expected_amount:

        raise ReconciliationError(
            "Charge amount mismatch"
        )


    if charge.get("amount_captured") != expected_amount:

        raise ReconciliationError(
            "Captured charge amount mismatch"
        )


    # ── Validate Charge Financial Fields ──────────

    refunded = charge.get("refunded")

    amount_refunded = charge.get("amount_refunded")

    disputed = charge.get("disputed")


    if type(refunded) is not bool:

        raise ReconciliationError(
            "Invalid charge refund status"
        )


    if (

        type(amount_refunded) is not int

        or amount_refunded < 0

        or amount_refunded > expected_amount

    ):

        raise ReconciliationError(
            "Invalid charge refunded amount"
        )


    if type(disputed) is not bool:

        raise ReconciliationError(
            "Invalid charge dispute status"
        )


    # Financial refunds and disputes are evaluated
    # separately by financial_service.py.
    #
    # A previously successful payment can still be
    # recorded without authorizing subscription access.


    # ── Reject Disputed Payments ──────────────────

    if charge.get("disputed") is not False:

        raise ReconciliationError(
            "Stripe charge is disputed"
        )


    # ── Return Verified Payment Identifiers ───────

    return {

        "stripe_invoice_payment_id":
            invoice_payment_id,

        "stripe_payment_intent_id":
            payment_intent_id,

        "stripe_charge_id":
            charge_id,

        "amount_cents":
            expected_amount,

        "currency":
            expected_currency

    }


# ============================================================
# RECONCILE SUBSCRIPTION LIFECYCLE EVENT
# ============================================================

def reconcile_subscription_event(

    db: Session,

    stripe_subscription_id: str

):

    validate_worker_environment()


    subscription = retrieve_stripe_subscription(

        stripe_subscription_id

    )


    # ── Coordinate Unresolved Plan Change ────────────

    plan_change_result = coordinate_subscription_plan_change(
        db=db,
        subscription=subscription
    )

    if plan_change_result is not None:

        return plan_change_result


    ownership = verify_subscription_ownership(

        db=db,

        subscription=subscription

    )


    subscription_id = reconcile_subscription(

        db=db,

        ownership=ownership

    )


    db.flush()


    allowance = ensure_mode_weekly_allowance(

        db=db,

        subscription_id=subscription_id,

        now=utc_now()

    )


    db.flush()


    return {

        "subscription_id": subscription_id,

        "subscription_status":
            ownership["subscription"]["status"],

        "subscription_eligible":
            allowance is not None,

        "remaining_swipes": (

            allowance["remaining_swipes"]

            if allowance is not None

            else 0

        )

    }


# ============================================================
# RECONCILE CHECKOUT SESSION EVENT
# ============================================================

def reconcile_checkout_event(

    db: Session,

    stripe_session_id: str

):

    validate_worker_environment()


    if not stripe_session_id.startswith(f"cs_{STRIPE_MODE}_"):

        raise ReconciliationError(
            "Invalid Checkout Session environment"
        )


    # ── Find Checkout Owner ──────────────────────

    record = db.query(

        CheckoutSessions

    ).filter(

        CheckoutSessions.stripe_session_id
            == stripe_session_id,

        CheckoutSessions.livemode.is_(STRIPE_LIVEMODE)

    ).one_or_none()


    if record is None:

        raise ReconciliationError(
            "Local Checkout Session does not exist"
        )


    user_id = record.user_id


    # ── Lock User Before Updating Checkout ───────

    lock_checkout_user(

        db=db,

        user_id=user_id

    )


    record = db.query(

        CheckoutSessions

    ).filter(

        CheckoutSessions.stripe_session_id
            == stripe_session_id,

        CheckoutSessions.user_id == user_id,

        CheckoutSessions.livemode.is_(STRIPE_LIVEMODE)

    ).populate_existing().with_for_update().one_or_none()


    if record is None:

        raise ReconciliationError(
            "Checkout ownership changed"
        )


    # ── Retrieve Authoritative Stripe State ───────

    stripe_session = retrieve_stripe_session(

        stripe_session_id

    )


    verify_stripe_session(

        stripe_session=stripe_session,

        user_id=user_id,

        plan_id=record.plan_id

    )


    synchronize_checkout_session(

        checkout_record=record,

        stripe_session=stripe_session

    )


    session_data = stripe_session.to_dict()


    if session_data.get("status") == "expired":
        if session_data.get("payment_status") != "unpaid" or session_data.get("subscription"):
            raise ReconciliationError("Expired checkout has unresolved payment")
        closed = close_expired_session_authorization(db, record)
        return {"stripe_session_id": stripe_session_id, "checkout_status": "expired", "payment_status": "unpaid", "authorization_closed": closed}

    if session_data.get("status") != "complete":

        raise ReconciliationError(
            "Checkout completion is not verified"
        )


    # ── Close Associated Checkout Authorization ───

    if record.authorization_id is not None:

        authorization = db.query(

            CheckoutAuthorizations

        ).filter(

            CheckoutAuthorizations.authorization_id
                == record.authorization_id,

            CheckoutAuthorizations.user_id
                == user_id,

            CheckoutAuthorizations.livemode.is_(STRIPE_LIVEMODE)

        ).with_for_update().one_or_none()


        if authorization is None:

            raise ReconciliationError(
                "Checkout authorization does not exist"
            )


        close_checkout_authorization(

            authorization=authorization,

            status="completed"

        )


    # ── Retrieve Associated Subscription ─────────

    stripe_subscription_id = get_stripe_object_id(

        session_data.get("subscription")

    )


    if not stripe_subscription_id:

        raise ReconciliationError(
            "Checkout subscription is missing"
        )


    # ── Reconcile Subscription ───────────────────

    result = reconcile_subscription_event(

        db=db,

        stripe_subscription_id=stripe_subscription_id

    )


    db.flush()


    return {

        **result,

        "stripe_session_id": stripe_session_id,

        "checkout_status": session_data["status"],

        "payment_status": session_data["payment_status"]

    }


# ============================================================
# WEBHOOK EVENT ROUTING
# ============================================================

INVOICE_EVENTS = frozenset({

    "invoice.voided",
    "invoice.paid",

    "invoice.payment_failed"

})


SUBSCRIPTION_EVENTS = frozenset({

    "customer.subscription.pending_update_applied",
    "customer.subscription.pending_update_expired",
    "customer.subscription.created",

    "customer.subscription.updated",

    "customer.subscription.deleted"

})


CHECKOUT_EVENTS = frozenset({
    "checkout.session.expired",

    "checkout.session.completed",

    "checkout.session.async_payment_succeeded",

    "checkout.session.async_payment_failed"

})


SUPPORTED_WEBHOOK_EVENTS = (
    INVOICE_EVENTS
    | SUBSCRIPTION_EVENTS
    | CHECKOUT_EVENTS
    | FINANCIAL_EVENTS
)


def dispatch_webhook_event(

    db: Session,

    event

):

    validate_worker_environment()


    if event.livemode is not STRIPE_LIVEMODE:

        raise ReconciliationError(
            "Live webhook event rejected"
        )


    event_type = event.event_type

    stripe_object_id = event.stripe_object_id


    if event_type in INVOICE_EVENTS:

        return reconcile_invoice_event(

            db=db,

            stripe_invoice_id=stripe_object_id,

            event_type=event_type

        )


    if event_type in SUBSCRIPTION_EVENTS:

        return reconcile_subscription_event(

            db=db,

            stripe_subscription_id=stripe_object_id

        )


    if event_type in CHECKOUT_EVENTS:

        return reconcile_checkout_event(

            db=db,

            stripe_session_id=stripe_object_id

        )

    if event_type in FINANCIAL_EVENTS:

        return reconcile_financial_event(

            db=db,

            event_type=event.event_type,

            stripe_object_id=event.stripe_object_id,

            expected_charge_id=event.financial_charge_id

        )


    raise ReconciliationError(
        "Unsupported webhook event type"
    )


# ============================================================
# WEBHOOK QUEUE CONFIGURATION
# ============================================================

WEBHOOK_POLL_INTERVAL_SECONDS = 5

WEBHOOK_ERROR_DELAY_SECONDS = 10

INITIAL_RETRY_SECONDS = 30

MAX_RETRY_SECONDS = 3600


# ============================================================
# CALCULATE RETRY DELAY
# ============================================================

def calculate_retry_delay(attempt_count: int):

    if type(attempt_count) is not int or attempt_count < 1:

        raise ValueError(
            "Invalid webhook attempt count"
        )


    return min(

        INITIAL_RETRY_SECONDS
        * (2 ** min(attempt_count - 1, 7)),

        MAX_RETRY_SECONDS

    )



# ============================================================
# LOCK NEXT AVAILABLE WEBHOOK EVENT
# ============================================================

def get_next_webhook_event(

    db: Session,

    stripe_event_id: str | None = None

):

    validate_worker_environment()


    query = db.query(

        StripeWebhookEvents

    ).filter(

        StripeWebhookEvents.livemode.is_(STRIPE_LIVEMODE),

        StripeWebhookEvents.status.in_(

            ("pending", "failed")

        ),

        StripeWebhookEvents.next_attempt_at
            <= utc_now()

    )


    # ── Optional Specific Event Selection ─────────

    if stripe_event_id is not None:

        query = query.filter(

            StripeWebhookEvents.stripe_event_id
                == stripe_event_id

        )


    return query.order_by(

        StripeWebhookEvents.next_attempt_at.asc(),

        StripeWebhookEvents.received_at.asc(),

        StripeWebhookEvents.stripe_event_id.asc()

    ).with_for_update(

        skip_locked=True

    ).first()



# ============================================================
# PROCESS ONE WEBHOOK EVENT
# ============================================================

def process_next_webhook_event(db: Session):

    validate_worker_environment()


    # ── Claim Event Using Database Row Lock ────────

    event = get_next_webhook_event(db)


    if event is None:

        db.rollback()

        return False


    stripe_event_id = event.stripe_event_id

    event_type = event.event_type

    attempt_count = event.attempt_count + 1


    # ── Execute Reconciliation Inside Savepoint ──

    try:

        with db.begin_nested():

            if event_type not in SUPPORTED_WEBHOOK_EVENTS:

                event.status = "ignored"

            else:

                reconciliation_result = dispatch_webhook_event(

                    db=db,

                    event=event

                )


                if (

                    event_type in FINANCIAL_EVENTS

                    and isinstance(reconciliation_result, dict)

                    and reconciliation_result.get("ignored") is True

                ):

                    event.status = "ignored"


                else:

                    event.status = "processed"


            event.attempt_count = attempt_count

            event.processed_at = utc_now()

            event.last_error = None

            db.flush()


    except Exception as error:

        # The savepoint has rolled back reconciliation.
        # The outer transaction still owns the event lock.

        # ── Invalidate Incorrect Financial Association ──

        if isinstance(error, FinancialChargeAssociationError):

            event.financial_charge_id = None

            logger.warning(

                "Financial charge association invalidated: event=%s",

                stripe_event_id

            )


        # ── Calculate Retry Delay ──────────────────────

        retry_delay = calculate_retry_delay(

            attempt_count

    )


        event.status = "failed"

        event.attempt_count = attempt_count

        event.processed_at = None

        event.next_attempt_at = (

            utc_now()

            + timedelta(seconds=retry_delay)

        )


        # Avoid storing secrets or personal information
        # from arbitrary exception messages.

        event.last_error = type(error).__name__


        db.commit()


        logger.error(

            "Webhook failed: event=%s type=%s "
            "attempt=%s retry_seconds=%s error_type=%s",

            stripe_event_id,

            event_type,

            attempt_count,

            retry_delay,

            type(error).__name__

        )


        return True


    # ── Commit Entire Successful Transaction ──────

    db.commit()


    logger.info(

        "Webhook reconciled: event=%s type=%s attempt=%s",

        stripe_event_id,

        event_type,

        attempt_count

    )


    return True


# ============================================================
# PROCESS ONE QUEUE ITERATION
# ============================================================

def run_webhook_iteration():

    validate_worker_environment()


    db_generator = get_db()

    db = next(db_generator)


    try:

        return process_next_webhook_event(db)


    except Exception:

        db.rollback()

        raise


    finally:

        db_generator.close()


# ============================================================
# CONTINUOUS WEBHOOK WORKER
# ============================================================

def run_webhook_worker():

    validate_worker_environment()


    logger.info(
        "Stripe webhook worker started"
    )

    logger.info(
        "Stripe mode: %s",
        STRIPE_MODE
    )

    logger.info(
        "Idle polling interval: %s seconds",
        WEBHOOK_POLL_INTERVAL_SECONDS
    )


    while True:

        try:

            processed = run_webhook_iteration()


            if not processed:

                time.sleep(
                    WEBHOOK_POLL_INTERVAL_SECONDS
                )


        except KeyboardInterrupt:

            raise


        except Exception as error:

            logger.error(

                "Webhook worker iteration failed: "
                "error_type=%s",

                type(error).__name__

            )


            time.sleep(
                WEBHOOK_ERROR_DELAY_SECONDS
            )


# ============================================================
# WORKER ENTRY POINT
# ============================================================



# ============================================================
# RESOLVE EXISTING PAYMENT PLAN REVISION
# ============================================================

def resolve_payment_plan_revision(

    db: Session,

    subscription_id,

    stripe_invoice_id: str,

    ownership: dict

) -> int:

    validate_worker_environment()


    if (

        not isinstance(stripe_invoice_id, str)

        or not stripe_invoice_id.startswith("in_")

    ):

        raise ReconciliationError(
            "Invalid Stripe invoice reference."
        )


    # Require the verified invoice-specific context.

    invoice_revision = ownership["plan_revision"]

    context_revision = ownership["current_plan_revision"]


    if (

        type(invoice_revision) is not int

        or type(context_revision) is not int

        or invoice_revision < 1

        or invoice_revision > context_revision

    ):

        raise ReconciliationError(
            "Invalid verified payment revision."
        )


    # Lock and verify the current subscription.

    subscription = db.execute(
        text("""

            SELECT

                subscription_id,

                user_id,

                plan_id,

                plan_revision,

                stripe_subscription_id

            FROM __BILLING_SCHEMA__.user_subscriptions

            WHERE subscription_id = :subscription_id

            FOR UPDATE

        """),
        {
            "subscription_id": subscription_id
        }
    ).mappings().one_or_none()


    if subscription is None:

        raise ReconciliationError(
            "Payment subscription does not exist."
        )


    if (

        subscription["user_id"]
            != ownership["user_id"]

        or subscription["stripe_subscription_id"]
            != ownership["subscription"]["id"]

        or subscription["plan_revision"]
            != context_revision

        or subscription["plan_id"]
            != ownership["current_plan_id"]

    ):

        raise ReconciliationError(
            "Payment subscription context mismatch."
        )


    # Preserve existing payment revision permanently.

    existing_payment = db.execute(
        text("""

            SELECT

                payment_id,

                subscription_id,

                plan_revision

            FROM __BILLING_SCHEMA__.payments

            WHERE stripe_invoice_id = :stripe_invoice_id

            FOR UPDATE

        """),
        {
            "stripe_invoice_id": stripe_invoice_id
        }
    ).mappings().one_or_none()


    if existing_payment is not None:

        if (

            existing_payment["subscription_id"]
                != subscription_id

            or existing_payment["plan_revision"]
                != invoice_revision

        ):

            raise ReconciliationError(
                "Existing invoice revision mismatch."
            )


        return existing_payment["plan_revision"]


    # Unrecorded historical payments require recovery.

    if invoice_revision != context_revision:

        raise ReconciliationError(
            "Unrecorded historical payment requires recovery."
        )


    return invoice_revision

# ============================================================
# VERIFY ACTIVATED SUBSCRIPTION PLAN HISTORY
# ============================================================

def verify_subscription_plan_history(

    db: Session,

    subscription_id,

    original_plan_id: UUID,

    current_plan_id: UUID,

    current_revision: int

):

    validate_worker_environment()


    # ── Validate Subscription Revision ─────────────

    if (

        type(current_revision) is not int

        or current_revision < 1

    ):

        raise ReconciliationError(
            "Invalid subscription plan revision."
        )


    # ── Retrieve Applied Plan Change History ─────────

    changes = db.execute(
        text("""

            SELECT

                c.change_id,

                c.from_plan_id,

                c.to_plan_id,

                c.expected_plan_revision,

                c.expected_amount_cents,

                c.currency,

                c.payment_id,

                c.stripe_invoice_id,

                c.applied_at,

                p.subscription_id AS payment_subscription_id,

                p.plan_revision AS payment_plan_revision,

                p.stripe_invoice_id AS payment_invoice_id,

                p.amount_cents AS payment_amount_cents,

                p.currency AS payment_currency

            FROM __BILLING_SCHEMA__.subscription_plan_changes AS c

            LEFT JOIN __BILLING_SCHEMA__.payments AS p

                ON p.payment_id = c.payment_id

            WHERE c.subscription_id = :subscription_id

            AND c.status = 'applied'

            ORDER BY c.expected_plan_revision ASC

        """),
        {
            "subscription_id": subscription_id
        }
    ).mappings().all()


    # ── Verify Complete Revision History ────────────

    if len(changes) != current_revision - 1:

        raise ReconciliationError(
            "Incomplete subscription plan history."
        )


    expected_plan_id = original_plan_id

    expected_revision = 1

    previous_applied_at = None


    # ── Verify Every Activated Plan Change ──────────

    for change in changes:

        if (

            change["expected_plan_revision"]
                != expected_revision

            or change["from_plan_id"]
                != expected_plan_id

            or change["to_plan_id"]
                == expected_plan_id

            or change["applied_at"] is None

            or change["payment_id"] is None

            or not change["stripe_invoice_id"]

        ):

            raise ReconciliationError(
                "Invalid subscription plan history."
            )


        # ── Verify Chronological Activation ─────────

        if (

            previous_applied_at is not None

            and change["applied_at"]
                < previous_applied_at

        ):

            raise ReconciliationError(
                "Invalid plan activation chronology."
            )


        # ── Verify Historical Payment Association ──

        if (

            change["payment_subscription_id"]
                != subscription_id

            or change["payment_plan_revision"]
                != expected_revision + 1

            or change["payment_invoice_id"]
                != change["stripe_invoice_id"]

            or change["payment_amount_cents"]
                != change["expected_amount_cents"]

            or change["payment_currency"]
                != change["currency"]

        ):

            raise ReconciliationError(
                "Plan change payment history mismatch."
            )


        expected_plan_id = change["to_plan_id"]

        expected_revision += 1

        previous_applied_at = change["applied_at"]


    # ── Verify Final Activated Plan ─────────────────

    if (

        expected_plan_id != current_plan_id

        or expected_revision != current_revision

    ):

        raise ReconciliationError(
            "Current subscription plan history mismatch."
        )


    return True

# ============================================================
# VERIFY AUTHORIZED IMMEDIATE PLAN CHANGE INVOICE
# ============================================================

def verify_plan_change_invoice(

    db: Session,

    change_id: UUID,

    stripe_invoice_id: str,
    *,
    allow_unbound_scheduled: bool = False

):

    validate_worker_environment()


    # ── Retrieve Original Subscription Owner ────────

    user_id = db.execute(
        text("""

            SELECT s.user_id

            FROM __BILLING_SCHEMA__.subscription_plan_changes AS c

            JOIN __BILLING_SCHEMA__.user_subscriptions AS s

                ON s.subscription_id = c.subscription_id

            WHERE c.change_id = :change_id

        """),
        {
            "change_id": change_id
        }
    ).scalar_one_or_none()


    if user_id is None:

        raise ReconciliationError(
            "Plan change ownership not found."
        )


    # ── Serialize Account Operations ───────────────

    lock_checkout_user(

        db=db,

        user_id=user_id

    )


    # ── Retrieve And Lock Current Subscription ─────

    subscription_record = db.execute(
        text("""

            SELECT s.*

            FROM __BILLING_SCHEMA__.user_subscriptions AS s

            JOIN __BILLING_SCHEMA__.subscription_plan_changes AS c

                ON c.subscription_id = s.subscription_id

            WHERE c.change_id = :change_id

            AND s.user_id = :user_id

            FOR UPDATE OF s

        """),
        {
            "change_id": change_id,

            "user_id": user_id
        }
    ).mappings().one()


    subscription_id = subscription_record[
        "subscription_id"
    ]


    # ── Retrieve Authorized Change Request ─────────

    change = db.execute(
        text("""

            SELECT *

            FROM __BILLING_SCHEMA__.subscription_plan_changes

            WHERE change_id = :change_id

            AND subscription_id = :subscription_id

            FOR UPDATE

        """),
        {
            "change_id": change_id,

            "subscription_id": subscription_id
        }
    ).mappings().one()


    # ── Verify Invoice Association ─────────────────

    if change["stripe_invoice_id"] != stripe_invoice_id and not (
        allow_unbound_scheduled and change["change_timing"] == "at_renewal"
        and change["stripe_invoice_id"] is None
    ):

        raise ReconciliationError(
            "Plan change invoice association mismatch."
        )


    # ── Require Authorized Immediate Change ────────

    scheduled = change["change_timing"] == "at_renewal"
    if change["change_timing"] not in ("immediate", "at_renewal"):
        raise ReconciliationError("Unsupported plan change timing.")

    allowed_states = ("scheduled", "awaiting_payment") if scheduled else ("processing", "awaiting_payment")
    if change["status"] not in allowed_states:

        raise ReconciliationError(
            "Plan change is not awaiting reconciliation."
        )


    # ── Verify Current Plan Revision ───────────────

    if (

        subscription_record["plan_id"]
            != change["from_plan_id"]

        or subscription_record["plan_revision"]
            != change["expected_plan_revision"]

        or subscription_record["billing_period_end"]
            != change["expected_billing_period_end"]

    ):

        raise ReconciliationError(
            "Subscription changed before invoice reconciliation."
        )


    # ── Retrieve Authoritative Stripe Resources ─────

    subscription = retrieve_stripe_subscription(

        subscription_record["stripe_subscription_id"]

    )


    invoice = retrieve_stripe_invoice(

        stripe_invoice_id

    )


    # ── Verify Original Subscription Ownership ──────

    metadata_user_id, original_plan_id = (

        get_subscription_metadata(subscription)

    )


    if str(metadata_user_id) != str(user_id):

        raise ReconciliationError(
            "Plan change subscription owner mismatch."
        )


    if get_stripe_object_id(

        subscription.get("customer")

    ) != subscription_record["stripe_customer_id"]:

        raise ReconciliationError(
            "Plan change customer mismatch."
        )


    checkout_record = verify_subscription_checkout(

        db=db,

        subscription=subscription,

        user_id=user_id,

        plan_id=original_plan_id

    )


    # ── Verify Previously Activated Plan History ────

    verify_subscription_plan_history(

        db=db,

        subscription_id=subscription_id,

        original_plan_id=original_plan_id,

        current_plan_id=subscription_record["plan_id"],

        current_revision=subscription_record[
            "plan_revision"
        ]

    )


    # ── Retrieve Current And Target Plans ───────────

    current_plan = get_subscription_plan(

        db=db,

        plan_id=change["from_plan_id"]

    )


    target_plan = get_subscription_plan(

        db=db,

        plan_id=change["to_plan_id"]

    )


    # ── Verify Authorized Target Configuration ─────

    if (

        target_plan["price_cents"]
            != change["expected_amount_cents"]

        or target_plan["currency"]
            != change["currency"]

        or target_plan["weekly_swipe_limit"]
            != change["new_weekly_swipe_limit"]

        or target_plan["billing_interval"] != "month"

        or get_stripe_price_id(target_plan)
            != change["target_stripe_price_id"]

    ):

        raise ReconciliationError(
            "Authorized plan configuration mismatch."
        )


    # ── Require Expected Subscription Structure ──────

    items = subscription.get("items") or {}

    subscription_items = items.get("data") or []


    if (

        items.get("has_more")

        or len(subscription_items) != 1

    ):

        raise ReconciliationError(
            "Unexpected plan change subscription items."
        )


    subscription_item = subscription_items[0]


    if not subscription_item.get("id"):

        raise ReconciliationError(
            "Missing subscription item ID."
        )


    # ── Build Trusted Invoice Verification Context ──

    ownership = {

        "user_id": user_id,

        "original_plan_id": original_plan_id,

        "plan_id": change["to_plan_id"],

        "plan_revision":
            change["expected_plan_revision"] + 1,

        "plan": dict(target_plan),

        "subscription": subscription,

        "subscription_item": subscription_item,

        "checkout_record": checkout_record,

        "allowed_billing_reasons": (
            ("subscription_cycle",) if scheduled else ("subscription_update",)
        )

    }


    # ── Verify Invoice Ownership And Target Price ───

    period_start, period_end = (

        verify_subscription_invoice(

            invoice=invoice,

            ownership=ownership

        )

    )


    # ── Verify Immediate Billing Period ─────────────

    if scheduled:
        verify_scheduled_renewal_evidence(
            db, change, subscription_record, subscription, invoice,
            current_plan, target_plan, period_start, period_end
        )
    elif (
        period_start < subscription_record["billing_period_start"]
        or period_start >= change["expected_billing_period_end"]
    ):

        raise ReconciliationError(
            "Invalid plan change invoice period."
        )


    # ── Verify Exact Authorized Invoice Amount ──────

    if invoice.get("amount_due") != change[
        "expected_amount_cents"
    ]:

        raise ReconciliationError(
            "Plan change invoice amount mismatch."
        )


    # ── Handle Unpaid Plan Change ───────────────────

    if invoice.get("status") != "paid":

        # Stripe must still retain the previously
        # activated plan while payment is outstanding.

        if scheduled:
            # Scheduled phases may change the remote price before payment.
            # Keep the local revision and paid-through unchanged.
            if invoice.get("status") not in ("draft", "open", "void", "uncollectible"):
                raise ReconciliationError("Unexpected scheduled invoice status.")
        else:
            verify_subscription_price(subscription=subscription, plan=current_plan)
            if invoice.get("status") != "open":
                raise ReconciliationError("Unpaid plan change invoice is not open.")
            from immediate_plan_change_api import verify_pending_update
            verify_pending_update(db, dict(change), subscription)


        return {

            "paid": False,

            "change": dict(change),

            "subscription_id": subscription_id,

            "invoice": invoice,

            "ownership": ownership,

            "period_start": period_start,

            "period_end": period_end

        }


    # ── Require Successfully Updated Stripe Plan ────

    if subscription.get("status") != "active":

        raise ReconciliationError(
            "Updated Stripe subscription is not active."
        )


    if subscription.get("pending_update") is not None:

        raise ReconciliationError(
            "Stripe plan change is still pending."
        )


    if subscription.get("cancel_at_period_end") is not False:

        raise ReconciliationError(
            "Updated subscription is pending cancellation."
        )


    subscription_item = verify_subscription_price(

        subscription=subscription,

        plan=target_plan

    )


    ownership["subscription_item"] = subscription_item


    # ── Verify Updated Stripe Billing Period ────────

    actual_start, actual_end = (

        get_subscription_billing_period(

            subscription=subscription,

            subscription_item=subscription_item

        )

    )


    if (

        actual_start != period_start

        or actual_end != period_end

    ):

        raise ReconciliationError(
            "Updated Stripe billing period mismatch."
        )


    # ── Reuse Existing Paid Invoice Verification ────

    payment = verify_paid_invoice(

        invoice=invoice,

        ownership=ownership

    )


    if scheduled and payment["paid_at"] < change["scheduled_effective_at"]:
        raise ReconciliationError("Scheduled payment predates renewal.")

    if payment["amount_cents"] != change[
        "expected_amount_cents"
    ]:

        raise ReconciliationError(
            "Verified plan change payment amount mismatch."
        )


    # ── Reuse Existing PaymentIntent And Charge Checks

    transaction = verify_underlying_payment(

        invoice=invoice,

        ownership=ownership

    )


    return {

        "paid": True,

        "change": dict(change),

        "subscription_id": subscription_id,

        "invoice": invoice,

        "ownership": ownership,

        "payment": payment,

        "transaction": transaction

    }

# ============================================================
# RECONCILE AUTHORIZED PLAN CHANGE INVOICE
# ============================================================

def reconcile_plan_change_invoice(

    db: Session,

    change_id: UUID,

    stripe_invoice_id: str

):

    from plan_change_service import (
        apply_verified_plan_change
    )


    validate_worker_environment()


    # ── Retrieve Plan Change Ownership ──────────────

    user_id = db.execute(
        text("""

            SELECT s.user_id

            FROM __BILLING_SCHEMA__.subscription_plan_changes AS c

            JOIN __BILLING_SCHEMA__.user_subscriptions AS s

                ON s.subscription_id = c.subscription_id

            WHERE c.change_id = :change_id

        """),
        {
            "change_id": change_id
        }
    ).scalar_one_or_none()


    if user_id is None:

        raise ReconciliationError(
            "Plan change ownership not found."
        )


    # ── Serialize Account Operations ───────────────

    lock_checkout_user(

        db=db,

        user_id=user_id

    )


    # ── Lock Existing Subscription ─────────────────

    subscription_id = db.execute(
        text("""

            SELECT s.subscription_id

            FROM __BILLING_SCHEMA__.user_subscriptions AS s

            JOIN __BILLING_SCHEMA__.subscription_plan_changes AS c

                ON s.subscription_id = c.subscription_id

            WHERE c.change_id = :change_id

            AND s.user_id = :user_id

            FOR UPDATE OF s

        """),
        {
            "change_id": change_id,

            "user_id": user_id
        }
    ).scalar_one()


    # ── Retrieve And Lock Authorized Change ─────────

    change = db.execute(
        text("""

            SELECT *

            FROM __BILLING_SCHEMA__.subscription_plan_changes

            WHERE change_id = :change_id

            AND subscription_id = :subscription_id

            FOR UPDATE

        """),
        {
            "change_id": change_id,

            "subscription_id": subscription_id
        }
    ).mappings().one()


    # ── Verify Trusted Invoice Association ──────────

    if (

        not stripe_invoice_id

        or not stripe_invoice_id.startswith("in_")

        or change["stripe_invoice_id"]
            != stripe_invoice_id

    ):

        raise ReconciliationError(
            "Plan change invoice association mismatch."
        )


    # ── Prevent Duplicate Plan Activation ───────────

    if change["status"] == "applied":

        existing_payment = db.execute(
            text("""

                SELECT payment_id

                FROM __BILLING_SCHEMA__.payments

                WHERE payment_id = :payment_id

                AND subscription_id = :subscription_id

                AND stripe_invoice_id = :stripe_invoice_id

                AND plan_revision = :plan_revision

            """),
            {
                "payment_id": change["payment_id"],

                "subscription_id": subscription_id,

                "stripe_invoice_id": stripe_invoice_id,

                "plan_revision":
                    change["expected_plan_revision"] + 1
            }
        ).scalar_one_or_none()


        if existing_payment is None:

            raise ReconciliationError(
                "Applied plan change payment mismatch."
            )


        return {

            "applied": True,

            "already_applied": True,

            "change_id": change_id,

            "subscription_id": subscription_id,

            "payment_id": existing_payment,

            "plan_revision":
                change["expected_plan_revision"] + 1

        }


    # ── Handle Previously Expired Plan Change ───────

    if change["status"] == "expired":

        expired_invoice = retrieve_stripe_invoice(
            stripe_invoice_id
        )

        verify_sandbox_resource(expired_invoice)

        if (
            expired_invoice.get("id") != stripe_invoice_id
            or expired_invoice.get("status") != "void"
            or type(expired_invoice.get("amount_paid")) is not int
            or expired_invoice["amount_paid"] != 0
        ):

            raise ReconciliationError(
                "Expired plan change invoice state mismatch."
            )

        return {
            "change_id": change_id,
            "subscription_id": subscription_id,
            "status": "expired",
            "already_resolved": True,
            "applied": False,
            "allowance_reset": False
        }


    # ── Require Authorized Reconciliation State ─────

    allowed_states = ("scheduled", "awaiting_payment") if change["change_timing"] == "at_renewal" else ("processing", "awaiting_payment")
    if change["status"] not in allowed_states:

        raise ReconciliationError(
            "Plan change is not awaiting reconciliation."
        )


    # ── Inspect Terminal Invoice State ─────────────

    current_invoice = retrieve_stripe_invoice(
        stripe_invoice_id
    )

    verify_sandbox_resource(current_invoice)

    if current_invoice.get("id") != stripe_invoice_id:

        raise ReconciliationError(
            "Plan change invoice identity mismatch."
        )

    if current_invoice.get("status") == "void" and change["change_timing"] == "immediate":

        return recover_expired_plan_change(
            db=db,
            change_id=change_id
        )


    # ── Verify Authoritative Stripe Payment ─────────

    verified = verify_plan_change_invoice(

        db=db,

        change_id=change_id,

        stripe_invoice_id=stripe_invoice_id

    )


    if verified["subscription_id"] != subscription_id:

        raise ReconciliationError(
            "Verified subscription identity mismatch."
        )


    # ── Preserve Existing Plan For Unpaid Invoices ──

    if not verified["paid"]:

        return {

            "applied": False,

            "already_applied": False,

            "change_id": change_id,

            "subscription_id": subscription_id,

            "payment_id": None,

            "invoice_status":
                verified["invoice"]["status"],

            "reason": "payment_not_completed"

        }


    # ── Determine Authorized Next Revision ──────────

    new_revision = (

        change["expected_plan_revision"] + 1

    )


    if (

        verified["ownership"]["plan_revision"]
            != new_revision

    ):

        raise ReconciliationError(
            "Verified payment revision mismatch."
        )


    # ── Persist Verified Plan Change Payment ────────

    payment_id = persist_verified_paid_invoice(

        db=db,

        subscription_id=subscription_id,

        invoice=verified["invoice"],

        payment=verified["payment"],

        transaction=verified["transaction"],

        plan_revision=new_revision

    )


    db.flush()


    # ── Verify Persisted Financial State ────────────

    payment_record = db.execute(
        text("""

            SELECT

                payment_id,

                status,

                financial_access_blocked,

                financial_verified_at,

                refunded_amount_cents,

                plan_revision

            FROM __BILLING_SCHEMA__.payments

            WHERE payment_id = :payment_id

            AND subscription_id = :subscription_id

            AND stripe_invoice_id = :stripe_invoice_id

            FOR UPDATE

        """),
        {
            "payment_id": payment_id,

            "subscription_id": subscription_id,

            "stripe_invoice_id": stripe_invoice_id
        }
    ).mappings().one_or_none()


    if payment_record is None:

        raise ReconciliationError(
            "Persisted plan change payment not found."
        )


    if payment_record["plan_revision"] != new_revision:

        raise ReconciliationError(
            "Persisted payment revision mismatch."
        )


    # ── Prevent Activation Of Blocked Payments ──────

    if (

        payment_record["status"] != "succeeded"

        or payment_record["financial_access_blocked"]
            is not False

        or payment_record["financial_verified_at"] is None

        or payment_record["refunded_amount_cents"] != 0

    ):

        return {

            "applied": False,

            "already_applied": False,

            "change_id": change_id,

            "subscription_id": subscription_id,

            "payment_id": payment_id,

            "plan_revision": new_revision,

            "reason": "financial_access_blocked",

            "requires_recovery": True

        }


    # ── Atomically Activate Verified Plan Change ────

    activation = apply_verified_plan_change(

        db=db,

        change_id=change_id,

        payment_id=payment_id

    )


    db.flush()


    # ── Return Reconciliation Result ────────────────

    return {

        **activation,

        "invoice_status":
            verified["invoice"]["status"],

        "stripe_invoice_id": stripe_invoice_id

    }

# ============================================================
# RESOLVE ORDINARY INVOICE PLAN OWNERSHIP
# ============================================================

def resolve_ordinary_invoice_ownership(

    db: Session,

    invoice: dict,

    ownership: dict

):

    validate_worker_environment()

    verify_sandbox_resource(invoice)


    # ── Require Ordinary Subscription Invoice ───────

    billing_reason = invoice.get("billing_reason")

    if billing_reason not in (

        "subscription_create",

        "subscription_cycle"

    ):

        raise ReconciliationError(
            "Invoice requires specialized reconciliation."
        )


    stripe_invoice_id = invoice.get("id")

    if (

        not isinstance(stripe_invoice_id, str)

        or not stripe_invoice_id.startswith("in_")

    ):

        raise ReconciliationError(
            "Invalid invoice identifier."
        )


    subscription = ownership["subscription"]

    current_revision = ownership["plan_revision"]

    current_plan_id = ownership["plan_id"]

    original_plan_id = ownership["original_plan_id"]

    local_subscription = ownership["local_subscription"]


    # ── Verify Subscription Association ─────────────

    if get_invoice_subscription_id(invoice) != subscription["id"]:

        raise ReconciliationError(
            "Invoice subscription mismatch."
        )


    # ── Retrieve Existing Payment Revision ──────────

    existing_payment = db.execute(
        text("""

            SELECT

                payment_id,

                subscription_id,

                plan_revision,

                billing_period_start,

                billing_period_end,

                amount_cents,

                currency

            FROM __BILLING_SCHEMA__.payments

            WHERE stripe_invoice_id = :stripe_invoice_id

            FOR UPDATE

        """),
        {
            "stripe_invoice_id": stripe_invoice_id
        }
    ).mappings().one_or_none()


    # ── Establish Correct Invoice Revision ──────────

    if existing_payment is not None:

        if (

            local_subscription is None

            or existing_payment["subscription_id"]
                != local_subscription["subscription_id"]

        ):

            raise ReconciliationError(
                "Historical invoice ownership mismatch."
            )


        invoice_revision = existing_payment["plan_revision"]


    else:

        invoice_revision = current_revision


    if (

        type(invoice_revision) is not int

        or invoice_revision < 1

        or invoice_revision > current_revision

    ):

        raise ReconciliationError(
            "Invalid ordinary invoice revision."
        )


    # ── Original Purchase Must Belong To Revision 1 ──

    if (

        billing_reason == "subscription_create"

        and invoice_revision != 1

    ):

        raise ReconciliationError(
            "Original invoice revision mismatch."
        )


    # ── Resolve Purchased Plan From Revision ─────────

    if invoice_revision == 1:

        invoice_plan_id = original_plan_id


    elif invoice_revision == current_revision:

        invoice_plan_id = current_plan_id


    else:

        invoice_plan_id = db.execute(
            text("""

                SELECT to_plan_id

                FROM __BILLING_SCHEMA__.subscription_plan_changes

                WHERE subscription_id = :subscription_id

                AND expected_plan_revision = :previous_revision

                AND status = 'applied'

            """),
            {

                "subscription_id":
                    local_subscription["subscription_id"],

                "previous_revision":
                    invoice_revision - 1

            }
        ).scalar_one_or_none()


        if invoice_plan_id is None:

            raise ReconciliationError(
                "Historical invoice plan not found."
            )


    # ── Retrieve Verified Invoice Plan ──────────────

    invoice_plan = get_subscription_plan(

        db=db,

        plan_id=invoice_plan_id

    )


    # ── Construct Invoice-Specific Ownership ─────────

    invoice_ownership = {

        **ownership,

        "plan_id": invoice_plan_id,

        "plan": dict(invoice_plan),

        "plan_revision": invoice_revision,

        "current_plan_id": current_plan_id,

        "current_plan_revision": current_revision,

        "historical_invoice":
            invoice_revision < current_revision

    }


    # ── Reuse Existing Invoice Verification ─────────

    period_start, period_end = (

        verify_subscription_invoice(

            invoice=invoice,

            ownership=invoice_ownership

        )

    )


    # ── Preserve Existing Payment History ────────────

    if existing_payment is not None:

        if (

            existing_payment["billing_period_start"]
                != period_start

            or existing_payment["billing_period_end"]
                != period_end

            or existing_payment["amount_cents"]
                != invoice_plan["price_cents"]

            or existing_payment["currency"]
                != invoice_plan["currency"]

        ):

            raise ReconciliationError(
                "Historical payment configuration mismatch."
            )


    # ── Verify Unrecorded Higher-Revision Renewals ───

    elif current_revision > 1:

        actual_start, actual_end = (

            get_subscription_billing_period(

                subscription=subscription,

                subscription_item=ownership[
                    "subscription_item"
                ]

            )

        )


        if (

            billing_reason != "subscription_cycle"

            or period_start != actual_start

            or period_end != actual_end

        ):

            raise ReconciliationError(
                "Unrecognized historical invoice requires recovery."
            )


        activation_period_start = db.execute(
            text("""

                SELECT p.billing_period_start

                FROM __BILLING_SCHEMA__.subscription_plan_changes AS c

                JOIN __BILLING_SCHEMA__.payments AS p

                    ON p.payment_id = c.payment_id

                    AND p.subscription_id = c.subscription_id

                WHERE c.subscription_id = :subscription_id

                AND c.expected_plan_revision = :previous_revision

                AND c.status = 'applied'

                AND p.plan_revision = :current_revision

            """),
            {

                "subscription_id":
                    local_subscription["subscription_id"],

                "previous_revision":
                    current_revision - 1,

                "current_revision":
                    current_revision

            }
        ).scalar_one_or_none()


        if (

            activation_period_start is None

            or period_start <= activation_period_start

        ):

            raise ReconciliationError(
                "Renewal does not follow current plan activation."
            )


    return invoice_ownership

# ============================================================
# RESOLVE AUTHORIZED PLAN CHANGE INVOICE
# ============================================================

def resolve_plan_change_invoice(

    db: Session,

    invoice: dict

):

    validate_worker_environment()

    verify_sandbox_resource(invoice)


    # ── Verify Stripe Invoice Identifier ────────────

    stripe_invoice_id = invoice.get("id")

    if (

        not isinstance(stripe_invoice_id, str)

        or not stripe_invoice_id.startswith("in_")

    ):

        raise ReconciliationError(
            "Invalid Stripe invoice identifier."
        )


    # ── Verify Stripe Subscription Identifier ────────

    stripe_subscription_id = (

        get_invoice_subscription_id(invoice)

    )


    if (

        not stripe_subscription_id

        or not stripe_subscription_id.startswith("sub_")

    ):

        raise ReconciliationError(
            "Invalid invoice subscription identifier."
        )


    # ── Retrieve Authorized Invoice Association ─────

    change = db.execute(
        text("""

            SELECT

                c.change_id,

                c.subscription_id,

                c.change_timing,

                c.status,

                c.stripe_invoice_id,

                s.stripe_subscription_id,

                s.stripe_customer_id

            FROM __BILLING_SCHEMA__.subscription_plan_changes AS c

            JOIN __BILLING_SCHEMA__.user_subscriptions AS s

                ON s.subscription_id = c.subscription_id

            WHERE c.stripe_invoice_id = :stripe_invoice_id

        """),
        {

            "stripe_invoice_id": stripe_invoice_id

        }
    ).mappings().one_or_none()


    # ── Handle Unassociated Invoices ────────────────

    if change is None:
        if invoice.get("billing_reason") == "subscription_cycle":
            if associate_scheduled_renewal_invoice(db, invoice):
                return resolve_plan_change_invoice(db=db, invoice=invoice)

        if invoice.get("billing_reason") == "subscription_update":

            from immediate_plan_change_api import recover_invoice_for_webhook

            if recover_invoice_for_webhook(db, invoice):
                return resolve_plan_change_invoice(db=db, invoice=invoice)

            raise ReconciliationError(
                "Subscription update invoice has no authorized association."
            )


        return None


    # ── Verify Subscription Association ─────────────

    if (

        change["stripe_subscription_id"]
            != stripe_subscription_id

    ):

        raise ReconciliationError(
            "Plan change invoice subscription mismatch."
        )


    # ── Verify Stripe Customer Association ──────────

    invoice_customer = get_stripe_object_id(

        invoice.get("customer")

    )


    if (

        not invoice_customer

        or invoice_customer
            != change["stripe_customer_id"]

    ):

        raise ReconciliationError(
            "Plan change invoice customer mismatch."
        )


    # ── Require Supported Plan Change Timing ────────

    if change["change_timing"] not in ("immediate", "at_renewal"):
        raise ReconciliationError("Unsupported plan change timing.")


    # ── Verify Authorized Invoice Billing Reason ────

    expected_reason = "subscription_cycle" if change["change_timing"] == "at_renewal" else "subscription_update"
    if invoice.get("billing_reason") != expected_reason:

        raise ReconciliationError(
            "Plan change invoice billing reason mismatch."
        )


    # ── Require Recognized Reconciliation State ──────

    allowed_states = ("scheduled", "awaiting_payment", "applied") if change["change_timing"] == "at_renewal" else ("processing", "awaiting_payment", "applied", "expired")
    if change["status"] not in allowed_states:

        raise ReconciliationError(
            "Plan change invoice is not eligible for reconciliation."
        )


    return dict(change)

# ============================================================
# COORDINATE SUBSCRIPTION PLAN CHANGE LIFECYCLE
# ============================================================

def coordinate_subscription_plan_change(
    db: Session,
    subscription: dict
):

    validate_worker_environment()

    verify_sandbox_resource(subscription)

    stripe_subscription_id = subscription.get("id")

    if (
        not isinstance(stripe_subscription_id, str)
        or not stripe_subscription_id.startswith("sub_")
    ):
        raise ReconciliationError(
            "Invalid Stripe subscription identifier."
        )


    # ── Identify Existing Local Subscription ────────

    user_id = db.execute(
        text("""

            SELECT user_id

            FROM __BILLING_SCHEMA__.user_subscriptions

            WHERE stripe_subscription_id =
                :stripe_subscription_id

        """),
        {
            "stripe_subscription_id":
                stripe_subscription_id
        }
    ).scalar_one_or_none()


    if user_id is None:

        return None


    # ── Serialize Account Operations ────────────────

    lock_checkout_user(
        db=db,
        user_id=user_id
    )


    # ── Lock Local Subscription ─────────────────────

    local_subscription = db.execute(
        text("""

            SELECT *

            FROM __BILLING_SCHEMA__.user_subscriptions

            WHERE stripe_subscription_id =
                :stripe_subscription_id

            AND user_id = :user_id

            FOR UPDATE

        """),
        {
            "stripe_subscription_id":
                stripe_subscription_id,

            "user_id": user_id
        }
    ).mappings().one()


    # ── Find Unresolved Plan Change ──────────────────

    change = db.execute(
        text("""

            SELECT *

            FROM __BILLING_SCHEMA__.subscription_plan_changes

            WHERE subscription_id = :subscription_id

            AND status IN (
                'processing',
                'awaiting_payment',
                'scheduled'
            )

            FOR UPDATE

        """),
        {
            "subscription_id":
                local_subscription["subscription_id"]
        }
    ).mappings().one_or_none()


    if change is None:

        return None


    # ── Refresh Authoritative Stripe Subscription ───

    subscription = retrieve_stripe_subscription(
        stripe_subscription_id
    )

    verify_sandbox_resource(subscription)


    if (
        subscription.get("id") != stripe_subscription_id
        or get_stripe_object_id(
            subscription.get("customer")
        ) != local_subscription["stripe_customer_id"]
    ):
        raise ReconciliationError(
            "Plan change subscription identity mismatch."
        )


    # ── Preserve Unresolved Scheduled Changes ────────

    if change["change_timing"] == "at_renewal":
        return coordinate_scheduled_renewal(db, dict(change), dict(local_subscription), subscription)
    if change["change_timing"] != "immediate":
        raise ReconciliationError("Unsupported plan change timing.")


    # ── Verify Local Authorization Snapshot ──────────

    if (
        local_subscription["plan_id"]
            != change["from_plan_id"]
        or local_subscription["plan_revision"]
            != change["expected_plan_revision"]
        or local_subscription["billing_period_end"]
            != change["expected_billing_period_end"]
    ):
        raise ReconciliationError(
            "Unresolved plan change snapshot mismatch."
        )


    # ── Require Trusted Invoice Association ─────────

    stripe_invoice_id = change["stripe_invoice_id"]


    if stripe_invoice_id is None:

        from immediate_plan_change_api import recover_association

        if not recover_association(db, user_id, dict(change), dict(local_subscription)):
            raise ReconciliationError(
                "Plan change operation awaits invoice association."
            )

        stripe_invoice_id = db.execute(text("""
            SELECT stripe_invoice_id FROM __BILLING_SCHEMA__.subscription_plan_changes
            WHERE change_id=:change_id
        """), {"change_id": change["change_id"]}).scalar_one()
        if not stripe_invoice_id:
            raise ReconciliationError("Recovered plan change invoice missing.")


    # ── Retrieve Authoritative Associated Invoice ───

    invoice = retrieve_stripe_invoice(
        stripe_invoice_id
    )

    verify_sandbox_resource(invoice)


    if (
        invoice.get("id") != stripe_invoice_id
        or get_invoice_subscription_id(invoice)
            != stripe_subscription_id
        or get_stripe_object_id(
            invoice.get("customer")
        ) != local_subscription["stripe_customer_id"]
        or invoice.get("billing_reason")
            != "subscription_update"
    ):
        raise ReconciliationError(
            "Associated plan change invoice mismatch."
        )


    invoice_status = invoice.get("status")


    # ── Reconcile Successful Plan Change ─────────────

    if invoice_status == "paid":

        return reconcile_plan_change_invoice(
            db=db,
            change_id=change["change_id"],
            stripe_invoice_id=stripe_invoice_id
        )


    # ── Preserve Plan During Pending Payment ─────────

    if invoice_status == "open":

        if subscription.get("pending_update") is None:

            raise ReconciliationError(
                "Open plan change invoice has no pending update."
            )


        verified = verify_plan_change_invoice(
            db=db,
            change_id=change["change_id"],
            stripe_invoice_id=stripe_invoice_id
        )


        if verified["paid"]:

            return reconcile_plan_change_invoice(
                db=db,
                change_id=change["change_id"],
                stripe_invoice_id=stripe_invoice_id
            )


        return {
            "subscription_id":
                local_subscription["subscription_id"],

            "change_id": change["change_id"],

            "status": change["status"],

            "plan_change_pending": True,

            "applied": False,

            "requires_recovery": False
        }


    # ── Recover Definitively Void Invoice ──────────

    if invoice_status == "void":

        return recover_expired_plan_change(
            db=db,
            change_id=change["change_id"]
        )


    # ── Defer Terminal Invoice Recovery ──────────────
    #
    # Do not automatically expire or cancel the change
    # until the authoritative old plan and financial
    # state have been independently verified.

    raise ReconciliationError(
        "Plan change invoice requires terminal-state recovery."
    )

# ============================================================
# RECOVER EXPIRED IMMEDIATE PLAN CHANGE
# ============================================================

def recover_expired_plan_change(
    db: Session,
    change_id: UUID
):

    validate_worker_environment()


    # ── Retrieve Account Ownership ──────────────────

    user_id = db.execute(
        text("""

            SELECT s.user_id

            FROM __BILLING_SCHEMA__.subscription_plan_changes AS c

            JOIN __BILLING_SCHEMA__.user_subscriptions AS s

                ON s.subscription_id = c.subscription_id

            WHERE c.change_id = :change_id

        """),
        {"change_id": change_id}
    ).scalar_one_or_none()

    if user_id is None:

        raise ReconciliationError(
            "Plan change ownership not found."
        )


    # ── Serialize Account Operations ────────────────

    lock_checkout_user(
        db=db,
        user_id=user_id
    )


    # ── Lock Existing Subscription ──────────────────

    subscription_record = db.execute(
        text("""

            SELECT s.*

            FROM __BILLING_SCHEMA__.user_subscriptions AS s

            JOIN __BILLING_SCHEMA__.subscription_plan_changes AS c

                ON c.subscription_id = s.subscription_id

            WHERE c.change_id = :change_id

            AND s.user_id = :user_id

            FOR UPDATE OF s

        """),
        {
            "change_id": change_id,
            "user_id": user_id
        }
    ).mappings().one()


    subscription_id = subscription_record[
        "subscription_id"
    ]


    # ── Lock Authorized Plan Change ─────────────────

    change = db.execute(
        text("""

            SELECT *

            FROM __BILLING_SCHEMA__.subscription_plan_changes

            WHERE change_id = :change_id

            AND subscription_id = :subscription_id

            FOR UPDATE

        """),
        {
            "change_id": change_id,
            "subscription_id": subscription_id
        }
    ).mappings().one()


    # ── Require Supported Plan Change Timing ────────

    if change["change_timing"] != "immediate":

        raise ReconciliationError(
            "Unsupported plan change recovery timing."
        )


    # ── Handle Duplicate Expiration Events ──────────

    if change["status"] == "expired":

        return {
            "change_id": change_id,
            "status": "expired",
            "already_resolved": True,
            "applied": False
        }


    if change["status"] not in (
        "processing",
        "awaiting_payment"
    ):

        raise ReconciliationError(
            "Plan change is not eligible for expiration recovery."
        )


    # ── Require Trusted Invoice Association ─────────

    stripe_invoice_id = change["stripe_invoice_id"]

    if not stripe_invoice_id:

        raise ReconciliationError(
            "Unassociated operation requires investigation."
        )


    # ── Verify Existing Subscription Snapshot ───────

    if (
        subscription_record["plan_id"]
            != change["from_plan_id"]

        or subscription_record["plan_revision"]
            != change["expected_plan_revision"]

        or subscription_record["billing_period_end"]
            != change["expected_billing_period_end"]
    ):

        raise ReconciliationError(
            "Subscription recovery snapshot mismatch."
        )


    # ── Retrieve Authoritative Stripe Resources ─────

    subscription = retrieve_stripe_subscription(
        subscription_record["stripe_subscription_id"]
    )

    invoice = retrieve_stripe_invoice(
        stripe_invoice_id
    )

    verify_sandbox_resource(subscription)
    verify_sandbox_resource(invoice)


    # ── Verify Stripe Subscription Ownership ─────────

    if (
        subscription.get("id")
            != subscription_record[
                "stripe_subscription_id"
            ]

        or get_stripe_object_id(
            subscription.get("customer")
        ) != subscription_record["stripe_customer_id"]
    ):

        raise ReconciliationError(
            "Stripe subscription identity mismatch."
        )


    # ── Verify Associated Invoice Ownership ──────────

    if (
        invoice.get("id") != stripe_invoice_id

        or get_invoice_subscription_id(invoice)
            != subscription["id"]

        or get_stripe_object_id(
            invoice.get("customer")
        ) != subscription_record["stripe_customer_id"]

        or invoice.get("billing_reason")
            != "subscription_update"
    ):

        raise ReconciliationError(
            "Expired invoice identity mismatch."
        )


    # ── Prevent Expiration Of Successful Payments ───

    if invoice.get("status") == "paid":

        return reconcile_plan_change_invoice(
            db=db,
            change_id=change_id,
            stripe_invoice_id=stripe_invoice_id
        )


    # ── Require Definitively Unpaid Void Invoice ─────

    if (
        invoice.get("status") != "void"

        or type(invoice.get("amount_paid")) is not int

        or invoice["amount_paid"] != 0
    ):

        raise ReconciliationError(
            "Invoice is not definitively void and unpaid."
        )


    # ── Require No Remaining Pending Update ─────────

    if subscription.get("pending_update") is not None:

        raise ReconciliationError(
            "Stripe pending update still exists."
        )


    # ── Verify Original Plan Remains Active ─────────

    ownership = verify_subscription_ownership(
        db=db,
        subscription=subscription
    )

    subscription = ownership["subscription"]

    if (
        ownership["plan_id"]
            != change["from_plan_id"]

        or ownership["plan_revision"]
            != change["expected_plan_revision"]

        or subscription.get("pending_update")
            is not None

        or subscription.get("status") != "active"

        or subscription.get("cancel_at_period_end")
            is not False

        or subscription.get("cancel_at") is not None
    ):

        raise ReconciliationError(
            "Original subscription requires reconciliation."
        )


    # ── Verify Original Billing Cycle ───────────────

    period_start, period_end = (
        get_subscription_billing_period(
            subscription=subscription,
            subscription_item=ownership[
                "subscription_item"
            ]
        )
    )

    if (
        period_start
            != subscription_record["billing_period_start"]

        or period_end
            != subscription_record["billing_period_end"]
    ):

        raise ReconciliationError(
            "Original subscription billing period changed."
        )


    # ── Check Existing Payment Record ───────────────

    payment = db.execute(
        text("""

            SELECT *

            FROM __BILLING_SCHEMA__.payments

            WHERE stripe_invoice_id = :stripe_invoice_id

            FOR UPDATE

        """),
        {
            "stripe_invoice_id": stripe_invoice_id
        }
    ).mappings().one_or_none()


    if payment is not None:

        if (
            payment["subscription_id"] != subscription_id

            or payment["plan_revision"]
                != change["expected_plan_revision"] + 1

            or payment["status"] not in (
                "failed",
                "canceled"
            )

            or payment["paid_at"] is not None

            or payment["stripe_charge_id"] is not None

            or payment["refunded_amount_cents"] != 0
        ):

            raise ReconciliationError(
                "Existing payment requires financial recovery."
            )


    # ── Complete Verified Expiration ────────────────

    expired = db.execute(
        text("""

            UPDATE __BILLING_SCHEMA__.subscription_plan_changes

            SET

                status = 'expired',

                failure_reason =
                    'stripe_pending_update_ended_unpaid',

                updated_at = clock_timestamp()

            WHERE change_id = :change_id

            AND subscription_id = :subscription_id

            AND stripe_invoice_id = :stripe_invoice_id

            AND status IN (
                'processing',
                'awaiting_payment'
            )

            RETURNING change_id

        """),
        {
            "change_id": change_id,
            "subscription_id": subscription_id,
            "stripe_invoice_id": stripe_invoice_id
        }
    ).scalar_one_or_none()


    if expired is None:

        raise ReconciliationError(
            "Unable to expire verified plan change."
        )


    db.flush()


    # ── Return Verified Recovery Result ──────────────

    return {
        "change_id": change_id,
        "subscription_id": subscription_id,
        "status": "expired",
        "already_resolved": False,
        "applied": False,
        "plan_revision":
            subscription_record["plan_revision"],
        "allowance_reset": False
    }


# Scheduled renewal reconciliation. Stripe reads only; all local writes are
# within the caller's existing webhook transaction and account lock.
def scheduled_assert(condition, message):
    if not condition:
        raise ReconciliationError(message)


def scheduled_phase_end(start):
    import calendar
    month = start.month % 12 + 1
    year = start.year + (start.month == 12)
    return start.replace(year=year, month=month,
                         day=min(start.day, calendar.monthrange(year, month)[1]))


def verify_scheduled_phase_evidence(change, local, subscription, invoice,
                                    current_plan, target_plan, period_start,
                                    period_end, operation, schedule, now):
    """Verify the first authorized target period, not a later ordinary renewal."""
    from scheduled_plan_change_service import verify_configured_schedule
    from fastapi import HTTPException
    effective = change['scheduled_effective_at']
    oid = get_stripe_object_id
    scheduled_assert(change['status'] in ('scheduled', 'awaiting_payment')
                     and effective is not None
                     and effective == change['expected_billing_period_end'] == local['billing_period_end']
                     and local['plan_id'] == change['from_plan_id']
                     and local['plan_revision'] == change['expected_plan_revision']
                     and effective <= now < period_end and period_start == effective
                     and period_end == scheduled_phase_end(effective),
                     'Scheduled renewal period or authorization mismatch.')
    scheduled_assert(not local['cancel_at_period_end'] and local['status'] in ('active','past_due','unpaid')
                     and subscription.get('id') == local['stripe_subscription_id']
                     and oid(subscription.get('customer')) == local['stripe_customer_id']
                     and subscription.get('status') in ('active','past_due','unpaid')
                     and subscription.get('cancel_at_period_end') is False
                     and subscription.get('cancel_at') is None
                     and subscription.get('pending_update') is None
                     and subscription.get('pause_collection') is None
                     and subscription.get('trial_end') is None
                     and subscription.get('collection_method') == 'charge_automatically'
                     and (subscription.get('automatic_tax') or {}).get('enabled') is False
                     and not subscription.get('discounts') and not subscription.get('default_tax_rates')
                     and (subscription.get('billing_mode') or {}).get('type') == 'classic'
                     and oid(subscription.get('schedule')) == change['stripe_schedule_id']
                     and oid(subscription.get('latest_invoice')) == invoice.get('id'),
                     'Scheduled renewal subscription snapshot mismatch.')
    verify_sandbox_resource(subscription)
    verify_sandbox_resource(invoice)
    item = verify_subscription_price(subscription, target_plan)
    scheduled_assert(not item.get('tax_rates') and not item.get('discounts')
                     and get_subscription_billing_period(subscription, item) == (period_start, period_end)
                     and get_invoice_subscription_id(invoice) == local['stripe_subscription_id']
                     and oid(invoice.get('customer')) == local['stripe_customer_id']
                     and invoice.get('billing_reason') == 'subscription_cycle'
                     and invoice.get('amount_due') == change['expected_amount_cents']
                     and invoice.get('currency') == change['currency'],
                     'Scheduled renewal invoice mismatch.')
    scheduled_assert(operation is not None and operation['status'] == 'succeeded'
                     and operation['completed_at'] is not None and operation['completed_at'] < effective
                     and operation['stripe_schedule_id'] == change['stripe_schedule_id']
                     and operation['stripe_idempotency_key'] == f"applyjo-schedule-configure-{change['change_id']}"
                     and operation['stripe_api_version'] == stripe.api_version,
                     'Verified configuration journal required.')
    params = operation['request_params']
    start = int(local['billing_period_start'].timestamp())
    renewal = int(effective.timestamp())
    end = int(period_end.timestamp())
    phases = params.get('phases') or []
    scheduled_assert(len(phases) == 2 and params.get('end_behavior') == 'release'
                     and params.get('proration_behavior') == 'none', 'Invalid configuration journal.')
    first, second = phases
    scheduled_assert(isinstance(first,dict) and isinstance(second,dict), 'Invalid configuration phases.')
    pm = first.get('default_payment_method')
    common = dict(collection_method='charge_automatically', default_payment_method=pm, proration_behavior='none')
    expected = dict(end_behavior='release', proration_behavior='none', phases=[
        dict(common, start_date=start, end_date=renewal, items=[dict(price=get_stripe_price_id(current_plan), quantity=1)], billing_cycle_anchor='automatic'),
        dict(common, start_date=renewal, duration=dict(interval='month', interval_count=1), items=[dict(price=get_stripe_price_id(target_plan), quantity=1)], billing_cycle_anchor='phase_start')])
    scheduled_assert(isinstance(pm,str) and pm.startswith('pm_') and params == expected
                     and get_stripe_price_id(target_plan) == change['target_stripe_price_id'],
                     'Configuration journal does not match authorized prices and dates.')
    scheduled_assert((schedule.get('current_phase') or {}) == {'start_date':renewal,'end_date':end},
                     'Schedule has not entered the authorized target phase.')
    # The existing verifier checks both stored phases, including their dates,
    # price IDs, quantities, collection method and proration settings. It expects
    # the original phase to be current; we have independently checked the real
    # current phase above and normalize only that field for the shared verifier.
    scheduled_assert(not any((phase.get('automatic_tax') or {}).get('enabled')
                             or phase.get('on_behalf_of')
                             for phase in [schedule.get('default_settings') or {}, *(schedule.get('phases') or [])]),
                     'Unsupported scheduled renewal billing settings.')
    normalized = {**schedule, 'current_phase': {'start_date':start,'end_date':renewal}}
    context = dict(change=dict(change), stripe_subscription_id=local['stripe_subscription_id'],
                   stripe_customer_id=local['stripe_customer_id'])
    try:
        verify_configured_schedule(context, normalized, params)
    except HTTPException as exc:
        raise ReconciliationError('Authoritative renewal phase verification failed.') from exc
    return True


def verify_scheduled_renewal_evidence(db, change, local, subscription, invoice,
                                      current_plan, target_plan, period_start, period_end):
    operations = db.execute(text("""SELECT * FROM __BILLING_SCHEMA__.subscription_schedule_operations
        WHERE change_id=:cid AND operation_type='configure_schedule' FOR UPDATE"""),
        {'cid':change['change_id']}).mappings().all()
    scheduled_assert(len(operations)==1, 'Exactly one configuration journal required.')
    creation = db.execute(text("""SELECT * FROM __BILLING_SCHEMA__.subscription_schedule_operations
        WHERE change_id=:cid AND operation_type='create_schedule' FOR UPDATE"""),
        {'cid':change['change_id']}).mappings().all()
    scheduled_assert(len(creation)==1 and creation[0]['status']=='succeeded'
                     and creation[0]['stripe_schedule_id']==change['stripe_schedule_id']
                     and creation[0]['stripe_api_version']==stripe.api_version
                     and creation[0]['completed_at'] is not None
                     and creation[0]['completed_at'] <= operations[0]['started_at']
                     and creation[0]['stripe_idempotency_key']==f"applyjo-schedule-create-{change['change_id']}"
                     and creation[0]['request_params']=={'from_subscription':local['stripe_subscription_id']},
                     'Verified creation journal required.')
    scheduled_assert(isinstance(change['stripe_schedule_id'],str) and change['stripe_schedule_id'].startswith('sub_sched_'),
                     'Scheduled renewal lacks schedule identifier.')
    schedule = stripe_api_call(stripe.SubscriptionSchedule.retrieve, change['stripe_schedule_id']).to_dict()
    now = db.execute(text('SELECT clock_timestamp()')).scalar_one()
    return verify_scheduled_phase_evidence(change,local,subscription,invoice,current_plan,target_plan,
                                           period_start,period_end,operations[0],schedule,now)


def associate_scheduled_renewal_invoice(db, invoice):
    """Bind only an independently verified invoice; never trust event payload alone."""
    sid = get_invoice_subscription_id(invoice)
    user = db.execute(text('SELECT user_id FROM __BILLING_SCHEMA__.user_subscriptions WHERE stripe_subscription_id=:sid'),
                      {'sid':sid}).scalar_one_or_none()
    if user is None:
        return False
    lock_checkout_user(db=db,user_id=user)
    local = db.execute(text('SELECT * FROM __BILLING_SCHEMA__.user_subscriptions WHERE stripe_subscription_id=:sid AND user_id=:uid FOR UPDATE'),
                       {'sid':sid,'uid':user}).mappings().one()
    change = db.execute(text("""SELECT * FROM __BILLING_SCHEMA__.subscription_plan_changes WHERE subscription_id=:sid
        AND change_timing='at_renewal' AND status IN ('processing','scheduled','awaiting_payment') FOR UPDATE"""),
        {'sid':local['subscription_id']}).mappings().one_or_none()
    if change is None:
        return False
    scheduled_assert(change['status'] in ('scheduled','awaiting_payment'), 'Schedule configuration not verified.')
    iid = invoice['id']
    if change['stripe_invoice_id'] is not None:
        scheduled_assert(change['stripe_invoice_id']==iid, 'Conflicting scheduled renewal invoice.')
        return True
    verified = verify_plan_change_invoice(db,change['change_id'],iid,allow_unbound_scheduled=True)
    scheduled_assert(verified['subscription_id']==local['subscription_id'] and verified['invoice']['id']==iid,
                     'Verified scheduled invoice association mismatch.')
    bound = db.execute(text("""UPDATE __BILLING_SCHEMA__.subscription_plan_changes SET stripe_invoice_id=:iid,
        status='awaiting_payment', updated_at=clock_timestamp() WHERE change_id=:cid
        AND stripe_invoice_id IS NULL AND status='scheduled' RETURNING change_id"""),
        {'iid':iid,'cid':change['change_id']}).scalar_one_or_none()
    scheduled_assert(bound is not None,'Unable to bind verified scheduled renewal invoice.')
    return True


def coordinate_scheduled_renewal(db, change, local, subscription):
    """Subscription events cannot advance local coverage without verified payment."""
    scheduled_assert(change['status'] in ('scheduled','awaiting_payment'), 'Scheduled change requires configuration recovery.')
    scheduled_assert(local['plan_revision']==change['expected_plan_revision']
                     and local['plan_id']==change['from_plan_id']
                     and local['billing_period_end']==change['scheduled_effective_at']==change['expected_billing_period_end']
                     and not local['cancel_at_period_end'] and subscription.get('cancel_at_period_end') is False
                     and subscription.get('cancel_at') is None and subscription.get('pending_update') is None
                     and get_stripe_object_id(subscription.get('schedule'))==change['stripe_schedule_id'],
                     'Scheduled subscription snapshot changed.')
    now=db.execute(text('SELECT clock_timestamp()')).scalar_one()
    if now < change['scheduled_effective_at']:
        plan=get_subscription_plan(db,change['from_plan_id'])
        item=verify_subscription_price(subscription,plan)
        scheduled_assert(subscription.get('status')=='active'
                         and get_subscription_billing_period(subscription,item)==(local['billing_period_start'],local['billing_period_end']),
                         'Current scheduled subscription period changed.')
        return dict(subscription_id=local['subscription_id'],change_id=change['change_id'],status=change['status'],applied=False,plan_change_pending=True)
    iid=get_stripe_object_id(subscription.get('latest_invoice'))
    scheduled_assert(isinstance(iid,str) and iid.startswith('in_'),'Scheduled renewal invoice unavailable.')
    invoice=retrieve_stripe_invoice(iid)
    scheduled_assert(invoice.get('billing_reason')=='subscription_cycle','Unexpected scheduled renewal billing reason.')
    associated=resolve_plan_change_invoice(db,invoice)
    scheduled_assert(associated is not None and associated['change_id']==change['change_id'],'Scheduled renewal association mismatch.')
    return reconcile_plan_change_invoice(db,change['change_id'],iid)


if __name__ == "__main__":

    logging.basicConfig(

        level=logging.INFO,

        format=(

            "%(asctime)s | "

            "%(levelname)s | "

            "%(message)s"

        )

    )


    try:

        run_webhook_worker()


    except KeyboardInterrupt:

        logger.info(
            "Stripe webhook worker stopped"
        )
