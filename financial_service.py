
from datetime import datetime, timezone

import stripe
import re

from checkout import (
    STRIPE_MODE,
    stripe_api_call,
    validate_checkout_environment
)

from sqlalchemy import text
from sqlalchemy.orm import Session

from checkout import lock_checkout_user

# ============================================================
# FINANCIAL WEBHOOK EVENTS
# ============================================================

REFUND_EVENTS = {

    "refund.created",

    "refund.updated",

    "refund.failed"

}


DISPUTE_EVENTS = {

    "charge.dispute.created",

    "charge.dispute.updated",

    "charge.dispute.closed",

    "charge.dispute.funds_withdrawn",

    "charge.dispute.funds_reinstated"

}


CHARGE_EVENTS = {

    "charge.refunded"

}


FINANCIAL_EVENTS = (

    REFUND_EVENTS

    | DISPUTE_EVENTS

    | CHARGE_EVENTS

)


# ============================================================
# FINANCIAL RECONCILIATION ERRORS
# ============================================================

class FinancialReconciliationError(Exception):

    pass


class FinancialChargeAssociationError(
    FinancialReconciliationError
):

    pass


class FinancialPaymentNotFoundError(
    FinancialReconciliationError
):

    pass

# ============================================================
# VALIDATE ENVIRONMENT
# ============================================================

def validate_financial_environment():

    validate_checkout_environment()

    if STRIPE_MODE != "test":

        raise FinancialReconciliationError(
            "Financial reconciliation is sandbox-only."
        )

    if not isinstance(stripe.api_key, str):

        raise FinancialReconciliationError(
            "Missing Stripe API key."
        )

    if not stripe.api_key.startswith(
        ("sk_test_", "rk_test_")
    ):

        raise FinancialReconciliationError(
            "Invalid Stripe sandbox API key."
        )


# ============================================================
# EXTRACT STRIPE OBJECT ID
# ============================================================

def get_object_id(value):

    if isinstance(value, dict):

        value = value.get("id")

    if not isinstance(value, str) or not value:

        raise FinancialReconciliationError(

            "Missing Stripe object ID."

        )

    return value


# ============================================================
# VERIFY STRIPE RESOURCE
# ============================================================

def verify_resource(resource, expected_id):

    if resource.get("id") != expected_id:

        raise FinancialReconciliationError(
            "Stripe resource ID mismatch."
        )

    # Require explicit sandbox mode when provided.

    if "livemode" in resource:

        if resource["livemode"] is not False:

            raise FinancialReconciliationError(
                "Unexpected live Stripe resource."
            )

    # Refund objects may not contain livemode.

    elif resource.get("object") != "refund":

        raise FinancialReconciliationError(
            "Missing Stripe resource environment."
        )


# ============================================================
# RESOLVE ORIGINAL CHARGE
# ============================================================

def resolve_financial_charge_id(
    event_type,
    stripe_object_id
):

    validate_financial_environment()


    # ── Charge Event ──────────────────────────────

    if event_type in CHARGE_EVENTS:

        charge_id = stripe_object_id


    # ── Refund Event ──────────────────────────────

    elif event_type in REFUND_EVENTS:

        if not stripe_object_id.startswith("re_"):

            raise FinancialReconciliationError(

                "Invalid refund ID."

            )

        refund = stripe_api_call(

            stripe.Refund.retrieve,

            stripe_object_id

        ).to_dict()

        verify_resource(

            refund,

            stripe_object_id

        )

        charge_id = get_object_id(

            refund.get("charge")

        )


    # ── Dispute Event ─────────────────────────────

    elif event_type in DISPUTE_EVENTS:

        if not stripe_object_id.startswith("du_"):

            raise FinancialReconciliationError(

                "Invalid dispute ID."

            )

        dispute = stripe_api_call(

            stripe.Dispute.retrieve,

            stripe_object_id

        ).to_dict()

        verify_resource(

            dispute,

            stripe_object_id

        )

        charge_id = get_object_id(

            dispute.get("charge")

        )


    else:

        raise FinancialReconciliationError(

            "Unsupported financial event."

        )


    if not charge_id.startswith("ch_"):

        raise FinancialReconciliationError(

            "Invalid charge ID."

        )

    return charge_id


# ============================================================
# RETRIEVE ALL STRIPE RESOURCES WITH PAGINATION
# ============================================================

def retrieve_all_resources(function, **filters):

    resources = []

    seen_ids = set()

    cursor = None


    for _ in range(100):

        params = {

            **filters,

            "limit": 100

        }

        if cursor is not None:

            params["starting_after"] = cursor


        page = stripe_api_call(

            function,

            **params

        ).to_dict()


        data = page.get("data")

        has_more = page.get("has_more")


        if not isinstance(data, list):

            raise FinancialReconciliationError(

                "Invalid Stripe list response."

            )


        if type(has_more) is not bool:

            raise FinancialReconciliationError(

                "Invalid Stripe pagination state."

            )


        for resource in data:

            resource_id = get_object_id(

                resource.get("id")

            )

            if resource_id in seen_ids:

                raise FinancialReconciliationError(

                    "Duplicate Stripe resource."

                )


            verify_resource(

                resource,

                resource_id

            )

            seen_ids.add(resource_id)

            resources.append(resource)


        if not has_more:

            return resources


        if not data:

            raise FinancialReconciliationError(

                "Invalid Stripe pagination."

            )


        cursor = get_object_id(

            data[-1].get("id")

        )


    raise FinancialReconciliationError(

        "Stripe pagination limit exceeded."

    )


# ============================================================
# RETRIEVE AUTHORITATIVE FINANCIAL STATE
# ============================================================

def retrieve_charge_financial_state(charge_id):

    validate_financial_environment()


    charge = stripe_api_call(

        stripe.Charge.retrieve,

        charge_id

    ).to_dict()


    verify_resource(

        charge,

        charge_id

    )


    refunds = retrieve_all_resources(

        stripe.Refund.list,

        charge=charge_id

    )


    disputes = retrieve_all_resources(

        stripe.Dispute.list,

        charge=charge_id

    )


    # ── Verify Resource Associations ─────────────

    for resource in refunds + disputes:

        if get_object_id(

            resource.get("charge")

        ) != charge_id:

            raise FinancialReconciliationError(

                "Financial resource charge mismatch."

            )


        amount = resource.get("amount")

        if type(amount) is not int or amount <= 0:

            raise FinancialReconciliationError(

                "Invalid financial adjustment amount."

            )


    return {

        "charge": charge,

        "refunds": refunds,

        "disputes": disputes

    }


# ============================================================
# EVALUATE FINANCIAL ACCESS
# ============================================================

def evaluate_financial_access(financial_state):

    charge = financial_state["charge"]

    refunds = financial_state["refunds"]

    disputes = financial_state["disputes"]


    reasons = []

    successful_refund_amount = 0


    # ── Verify Original Charge ────────────────────

    if (

        charge.get("status") != "succeeded"

        or charge.get("paid") is not True

        or charge.get("captured") is not True

    ):

        reasons.append("charge_not_verified")


    charge_amount = charge.get("amount")

    captured_amount = charge.get("amount_captured")

    reported_refunds = charge.get("amount_refunded")


    if (

        type(charge_amount) is not int

        or charge_amount <= 0

        or type(captured_amount) is not int

        or captured_amount != charge_amount

        or type(reported_refunds) is not int

        or reported_refunds < 0

        or reported_refunds > charge_amount

    ):

        raise FinancialReconciliationError(

            "Invalid charge amounts."

        )


    # ── Evaluate Refunds ──────────────────────────

    for refund in refunds:

        status = refund.get("status")


        if refund.get("currency") != charge.get("currency"):

            reasons.append("refund_currency_mismatch")


        if status == "succeeded":

            successful_refund_amount += refund["amount"]


        elif status in (

            "pending",

            "requires_action"

        ):

            reasons.append("refund_pending")


        elif status in (

            "failed",

            "canceled"

        ):

            continue


        else:

            reasons.append("unknown_refund_status")


    if successful_refund_amount > charge_amount:

        raise FinancialReconciliationError(

            "Refund amount exceeds original charge."

        )


    if successful_refund_amount != reported_refunds:

        reasons.append("refund_amount_mismatch")


    if successful_refund_amount == charge_amount:

        reasons.append("fully_refunded")


    elif successful_refund_amount > 0:

        reasons.append("partially_refunded")


    if charge.get("refunded") is not False:

        reasons.append("charge_refunded")


    # ── Evaluate Disputes ─────────────────────────

    for dispute in disputes:

        status = dispute.get("status")


        if dispute.get("currency") != charge.get("currency"):

            reasons.append("dispute_currency_mismatch")


        if status == "won":

            continue


        elif status == "warning_closed":

            continue


        elif status == "lost":

            reasons.append("dispute_lost")


        elif status == "charge_refunded":

            reasons.append("disputed_charge_refunded")


        else:

            reasons.append("dispute_unresolved")


    # ── Protect Against Missing Dispute Records ────

    if charge.get("disputed") is True and not disputes:

        reasons.append("missing_dispute_record")


    elif type(charge.get("disputed")) is not bool:

        reasons.append("unknown_charge_dispute_state")


    reasons = sorted(set(reasons))


    # ── Return Financial Eligibility ──────────────

    return {

        "financial_access_blocked": bool(reasons),

        "financial_block_reason": (

            ",".join(reasons)

            if reasons else None

        ),

        "refunded_amount_cents": (

            successful_refund_amount

        ),

        "financial_verified_at": (

            datetime.now(timezone.utc)

        )

    }


# ============================================================
# RETRIEVE AND LOCK ORIGINAL PAYMENT
# ============================================================

def get_financial_payment(
    db: Session,
    charge_id: str
):

    validate_financial_environment()

    query = """
        SELECT
            p.payment_id,
            p.subscription_id,
            p.stripe_charge_id,
            p.stripe_payment_intent_id,
            p.amount_cents,
            p.currency,
            p.status,
            p.paid_at,
            s.user_id,
            s.stripe_customer_id

        FROM sandbox.payments AS p

        JOIN sandbox.user_subscriptions AS s
            ON s.subscription_id = p.subscription_id

        WHERE p.stripe_charge_id = :charge_id
    """

    payment = db.execute(
        text(query),
        {"charge_id": charge_id}
    ).mappings().one_or_none()

    if payment is None:

        raise FinancialPaymentNotFoundError(
            "Original payment requires reconciliation."
        )

    user_id = payment["user_id"]

    # Maintain consistent lock ordering.

    lock_checkout_user(
        db=db,
        user_id=user_id
    )

    # Refresh payment after acquiring the user lock.

    payment = db.execute(
        text(query + " FOR UPDATE OF s, p"),
        {"charge_id": charge_id}
    ).mappings().one_or_none()

    if (
        payment is None
        or payment["user_id"] != user_id
    ):

        raise FinancialReconciliationError(
            "Payment ownership changed."
        )

    if (
        payment["status"] not in (
            "succeeded",
            "refunded",
            "partially_refunded"
        )
        or payment["paid_at"] is None
    ):

        raise FinancialReconciliationError(
            "Original payment is not verified."
        )

    return dict(payment)


# ============================================================
# VERIFY FINANCIAL PAYMENT OWNERSHIP
# ============================================================

def verify_financial_payment(
    payment,
    financial_state
):

    charge = financial_state["charge"]

    if (
        charge.get("id")
            != payment["stripe_charge_id"]

        or charge.get("livemode") is not False

        or get_object_id(charge.get("customer"))
            != payment["stripe_customer_id"]

        or get_object_id(charge.get("payment_intent"))
            != payment["stripe_payment_intent_id"]

        or charge.get("amount")
            != payment["amount_cents"]

        or charge.get("currency")
            != payment["currency"]
    ):

        raise FinancialReconciliationError(
            "Financial payment ownership mismatch."
        )

    for resource in (
        financial_state["refunds"]
        + financial_state["disputes"]
    ):

        if (
            get_object_id(resource.get("charge"))
                != payment["stripe_charge_id"]

            or resource.get("currency")
                != payment["currency"]

            or type(resource.get("amount")) is not int

            or resource["amount"] <= 0

            or resource["amount"] > payment["amount_cents"]
        ):

            raise FinancialReconciliationError(
                "Invalid financial adjustment."
            )

        payment_intent = resource.get("payment_intent")

        if payment_intent is not None:

            if get_object_id(payment_intent) != (
                payment["stripe_payment_intent_id"]
            ):

                raise FinancialReconciliationError(
                    "Financial PaymentIntent mismatch."
                )


# ============================================================
# CONVERT STRIPE FINANCIAL TIMESTAMP
# ============================================================

def financial_timestamp(value):

    if type(value) is not int or value <= 0:

        raise FinancialReconciliationError(
            "Invalid financial timestamp."
        )

    return datetime.fromtimestamp(
        value,
        tz=timezone.utc
    )


# ============================================================
# PERSIST FINANCIAL ADJUSTMENT
# ============================================================

def persist_financial_adjustment(
    db: Session,
    payment,
    resource,
    resource_type: str
):

    if resource_type == "refund":

        table = "payment_refunds"
        stripe_id_column = "stripe_refund_id"
        primary_key = "refund_id"
        expected_prefix = "re_"

    elif resource_type == "dispute":

        table = "payment_disputes"
        stripe_id_column = "stripe_dispute_id"
        primary_key = "dispute_id"
        expected_prefix = "du_"

    else:

        raise FinancialReconciliationError(
            "Unsupported financial adjustment type."
        )

    resource_id = get_object_id(resource.get("id"))

    if not resource_id.startswith(expected_prefix):

        raise FinancialReconciliationError(
            "Invalid financial adjustment ID."
        )

    status = resource.get("status")

    if not isinstance(status, str) or not status:

        raise FinancialReconciliationError(
            "Invalid financial adjustment status."
        )

    adjustment_id = db.execute(
        text(f"""
            INSERT INTO sandbox.{table} AS existing (
                payment_id,
                {stripe_id_column},
                stripe_charge_id,
                amount_cents,
                currency,
                status,
                reason,
                stripe_created_at,
                updated_at
            )

            VALUES (
                :payment_id,
                :stripe_id,
                :charge_id,
                :amount_cents,
                :currency,
                :status,
                :reason,
                :stripe_created_at,
                now()
            )

            ON CONFLICT ({stripe_id_column})

            DO UPDATE SET

                status = EXCLUDED.status,

                amount_cents = EXCLUDED.amount_cents,

                reason = EXCLUDED.reason,

                updated_at = now()

            WHERE

                existing.payment_id
                    = EXCLUDED.payment_id

                AND existing.stripe_charge_id
                    = EXCLUDED.stripe_charge_id

                AND existing.currency
                    = EXCLUDED.currency

                AND existing.stripe_created_at
                    = EXCLUDED.stripe_created_at

            RETURNING {primary_key}
        """),
        {
            "payment_id": payment["payment_id"],
            "stripe_id": resource_id,
            "charge_id": payment["stripe_charge_id"],
            "amount_cents": resource["amount"],
            "currency": resource["currency"],
            "status": status,
            "reason": resource.get("reason"),
            "stripe_created_at": financial_timestamp(
                resource.get("created")
            )
        }
    ).scalar_one_or_none()

    if adjustment_id is None:

        raise FinancialReconciliationError(
            "Financial adjustment ownership conflict."
        )

    if resource_type == "refund":

        db.execute(
            text("""
                UPDATE sandbox.payment_refunds

                SET failure_reason = :failure_reason

                WHERE refund_id = :refund_id

                AND payment_id = :payment_id
            """),
            {
                "failure_reason": resource.get(
                    "failure_reason"
                ),
                "refund_id": adjustment_id,
                "payment_id": payment["payment_id"]
            }
        )

    return adjustment_id


# ============================================================
# VERIFY FINANCIAL HISTORY COMPLETENESS
# ============================================================

def verify_financial_history(
    db: Session,
    payment,
    financial_state
):

    stored_refunds = set(
        db.execute(
            text("""
                SELECT stripe_refund_id

                FROM sandbox.payment_refunds

                WHERE payment_id = :payment_id
            """),
            {"payment_id": payment["payment_id"]}
        ).scalars().all()
    )

    stored_disputes = set(
        db.execute(
            text("""
                SELECT stripe_dispute_id

                FROM sandbox.payment_disputes

                WHERE payment_id = :payment_id
            """),
            {"payment_id": payment["payment_id"]}
        ).scalars().all()
    )

    current_refunds = {
        resource["id"]
        for resource in financial_state["refunds"]
    }

    current_disputes = {
        resource["id"]
        for resource in financial_state["disputes"]
    }

    if (
        not stored_refunds.issubset(current_refunds)
        or not stored_disputes.issubset(current_disputes)
    ):

        raise FinancialReconciliationError(
            "Previously recorded financial adjustment missing."
        )


# ============================================================
# UPDATE PAYMENT FINANCIAL ELIGIBILITY
# ============================================================

def update_payment_financial_state(
    db: Session,
    payment,
    evaluation
):

    refunded_amount = evaluation[
        "refunded_amount_cents"
    ]

    original_amount = payment["amount_cents"]

    if refunded_amount == original_amount:

        payment_status = "refunded"

    elif refunded_amount > 0:

        payment_status = "partially_refunded"

    else:

        payment_status = "succeeded"

    updated = db.execute(
        text("""
            UPDATE sandbox.payments

            SET

                status = :status,

                refunded_amount_cents =
                    :refunded_amount_cents,

                financial_access_blocked =
                    :financial_access_blocked,

                financial_block_reason =
                    :financial_block_reason,

                financial_verified_at =
                    :financial_verified_at,

                refunded_at = CASE

                    WHEN :refunded_amount_cents > 0

                    THEN COALESCE(refunded_at, now())

                    ELSE NULL

                END,

                updated_at = now()

            WHERE payment_id = :payment_id

            AND subscription_id = :subscription_id

            AND stripe_charge_id = :charge_id

            RETURNING

                payment_id,

                subscription_id,

                status,

                refunded_amount_cents,

                financial_access_blocked,

                financial_block_reason,

                financial_verified_at
        """),
        {
            "payment_id": payment["payment_id"],

            "subscription_id": payment["subscription_id"],

            "charge_id": payment["stripe_charge_id"],

            "status": payment_status,

            **evaluation
        }
    ).mappings().one_or_none()

    if updated is None:

        raise FinancialReconciliationError(
            "Unable to update financial payment state."
        )

    return dict(updated)


# ============================================================
# RECONCILE ORIGINAL CHARGE
# ============================================================

def reconcile_charge_financial_state(
    db: Session,
    charge_id: str,
    expected_object_id: str | None = None
):

    validate_financial_environment()

    # ── Retrieve Payment And Lock User ────────────

    payment = get_financial_payment(
        db=db,
        charge_id=charge_id
    )

    # ── Retrieve Authoritative Financial State ────

    financial_state = retrieve_charge_financial_state(
        charge_id
    )

    # ── Verify Payment Ownership ──────────────────

    verify_financial_payment(
        payment=payment,
        financial_state=financial_state
    )

    # ── Verify Historical Completeness ────────────

    verify_financial_history(
        db=db,
        payment=payment,
        financial_state=financial_state
    )

    # ── Verify Triggering Adjustment Is Present ───

    if expected_object_id is not None:

        current_ids = {
            resource["id"]

            for resource in (
                financial_state["refunds"]
                + financial_state["disputes"]
            )
        }

        if expected_object_id not in current_ids:

            raise FinancialReconciliationError(
                "Triggering financial adjustment missing."
            )

    # ── Evaluate Financial Eligibility ────────────

    evaluation = evaluate_financial_access(
        financial_state
    )


    # ── Confirm State Before Allowing Financial Access ──

    if not evaluation["financial_access_blocked"]:

        confirmed_state = retrieve_charge_financial_state(
            charge_id
        )

        verify_financial_payment(
            payment=payment,
            financial_state=confirmed_state
        )

        verify_financial_history(
            db=db,
            payment=payment,
            financial_state=confirmed_state
        )

        # Normalize list ordering before comparison.

        for resource_type in ("refunds", "disputes"):

            financial_state[resource_type].sort(
                key=lambda resource: resource["id"]
            )

            confirmed_state[resource_type].sort(
                key=lambda resource: resource["id"]
            )

        if financial_state != confirmed_state:

            raise FinancialReconciliationError(
                "Financial state changed during verification."
            )

        financial_state = confirmed_state

        evaluation = evaluate_financial_access(
            financial_state
        )


    # ── Persist Individual Refunds ─────────────────

    for refund in financial_state["refunds"]:

        persist_financial_adjustment(
            db=db,
            payment=payment,
            resource=refund,
            resource_type="refund"
        )

    # ── Persist Individual Disputes ────────────────

    for dispute in financial_state["disputes"]:

        persist_financial_adjustment(
            db=db,
            payment=payment,
            resource=dispute,
            resource_type="dispute"
        )

    # ── Update Original Payment ───────────────────

    updated = update_payment_financial_state(
        db=db,
        payment=payment,
        evaluation=evaluation
    )

    db.flush()

    return {
        **updated,
        "refund_count": len(
            financial_state["refunds"]
        ),
        "dispute_count": len(
            financial_state["disputes"]
        )
    }



# ============================================================
# RECONCILE FINANCIAL WEBHOOK EVENT
# ============================================================

def reconcile_financial_event(

    db: Session,

    event_type: str,

    stripe_object_id: str,

    expected_charge_id: str | None = None

):

    validate_financial_environment()


    if event_type not in FINANCIAL_EVENTS:

        raise FinancialReconciliationError(
            "Unsupported financial event."
        )


    # ── Resolve Authoritative Stripe Charge ────────

    charge_id = resolve_financial_charge_id(

        event_type=event_type,

        stripe_object_id=stripe_object_id

    )


    # ── Verify Receiver Charge Association ─────────

    if (

        expected_charge_id is not None

        and charge_id != expected_charge_id

    ):

        raise FinancialChargeAssociationError(
            "Financial event charge association mismatch."
        )


    # ── Identify Expected Financial Adjustment ─────

    expected_object_id = None


    if event_type in REFUND_EVENTS | DISPUTE_EVENTS:

        expected_object_id = stripe_object_id

    # ── Reconcile Original Financial Payment ────────

    try:

        return reconcile_charge_financial_state(

            db=db,

            charge_id=charge_id,

            expected_object_id=expected_object_id

        )


    except FinancialPaymentNotFoundError:

        # ── Check Administratively Excluded Charges ──

        if is_excluded_financial_charge(

            db=db,

            charge_id=charge_id

        ):

            return {

                "ignored": True,

                "stripe_charge_id": charge_id,

                "reason": "excluded_financial_charge"

            }


        # ── Original Payment May Still Be Pending ────

        raise


# ============================================================
# EXTRACT FINANCIAL EVENT CHARGE ID
# ============================================================


def extract_financial_event_charge_id(
    event_type: str,
    stripe_object: dict
):

    if event_type not in FINANCIAL_EVENTS:

        return None

    if not isinstance(stripe_object, dict):

        return None

    if event_type in CHARGE_EVENTS:

        charge_id = stripe_object.get("id")

    elif event_type in (
        REFUND_EVENTS | DISPUTE_EVENTS
    ):

        charge_id = stripe_object.get("charge")

        if isinstance(charge_id, dict):

            charge_id = charge_id.get("id")

    else:

        return None

    if not isinstance(charge_id, str):

        return None

    if re.fullmatch(
        r"ch_[A-Za-z0-9_]+",
        charge_id
    ) is None:

        return None

    return charge_id


# ============================================================
# VERIFY EXCLUDED FINANCIAL CHARGE
# ============================================================

def is_excluded_financial_charge(

    db: Session,

    charge_id: str

):

    validate_financial_environment()


    excluded = db.execute(

        text("""

            SELECT EXISTS (

                SELECT 1

                FROM sandbox.excluded_financial_charges

                WHERE stripe_charge_id = :charge_id

            )

            AND NOT EXISTS (

                SELECT 1

                FROM sandbox.payments

                WHERE stripe_charge_id = :charge_id

            )

        """),

        {

            "charge_id": charge_id

        }

    ).scalar_one()


    return excluded is True
