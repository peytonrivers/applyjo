
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import text
from sqlalchemy.orm import Session


# ============================================================
# PLAN CHANGE CONFIGURATION
# ============================================================

PLAN_CHANGE_AUTHORIZATION_MINUTES = 15


# ============================================================
# PLAN CHANGE REQUEST MODELS
# ============================================================

class PlanChangePreviewRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    selected_plan_id: UUID

    change_timing: Literal[
        "immediate",
        "at_renewal"
    ]


class PlanChangeAuthorizationRequest(
    PlanChangePreviewRequest
):

    expected_plan_revision: int

    expected_billing_period_end: datetime

    expected_amount_cents: int

    expected_currency: str

    expected_weekly_swipe_limit: int

    idempotency_key: UUID

# ============================================================
# VALIDATE PLAN CHANGE ENVIRONMENT
# ============================================================

def get_plan_change_schema() -> str:

    from checkout import STRIPE_MODE


    if STRIPE_MODE == "test":

        return "sandbox"


    raise HTTPException(

        status_code=503,

        detail="Live subscription changes are disabled."

    )

def expire_unused_plan_change_authorizations(db: Session, subscription_id):
    """Caller holds account/subscription locks. Expire only requests which never executed."""
    schema = get_plan_change_schema()
    db.execute(text(f"""
        UPDATE {schema}.subscription_plan_changes
        SET status='expired',updated_at=clock_timestamp(),failure_reason='authorization_expired_before_execution'
        WHERE subscription_id=:sid AND status='pending'
        AND authorization_expires_at<=clock_timestamp()
        AND stripe_operation_key IS NULL AND stripe_invoice_id IS NULL
        AND stripe_operation_started_at IS NULL AND stripe_request_params IS NULL
    """), {"sid": subscription_id})


# ============================================================
# PREVIEW SUBSCRIPTION PLAN CHANGE
# ============================================================

def preview_plan_change(

    db: Session,

    user_id: str,

    payload: PlanChangePreviewRequest

):

    from account_service import (
        get_account_routing_state
    )

    from checkout import (
        STRIPE_TEST_PRICE_IDS
    )


    schema = get_plan_change_schema()


    # ── Retrieve Verified Account Information ──────

    account = get_account_routing_state(

        db=db,

        user_id=user_id,

        selected_plan_id=payload.selected_plan_id

    )


    if not account["signup_complete"]:

        raise HTTPException(

            status_code=403,

            detail="Complete registration first."

        )


    subscription = account["subscription"]


    # ── Require Existing Active Subscription ───────

    if (

        subscription is None

        or subscription["status"] != "active"

    ):

        raise HTTPException(

            status_code=409,

            detail="An active subscription is required."

        )


    if not account["financially_eligible"]:

        raise HTTPException(

            status_code=409,

            detail="Resolve existing payment issues first."

        )


    if subscription["cancel_at_period_end"]:

        raise HTTPException(

            status_code=409,

            detail="Resume your subscription before changing plans."

        )


    # ── Retrieve Current Subscription Revision ──────

    revision = db.execute(
        text(f"""

            SELECT plan_revision

            FROM {schema}.user_subscriptions

            WHERE subscription_id = :subscription_id

            AND user_id = :user_id

            FOR UPDATE

        """),
        {

            "subscription_id":
                subscription["subscription_id"],

            "user_id":
                user_id

        }
    ).scalar_one()


    # ── Prevent Changing To Existing Plan ──────────

    if (

        UUID(str(subscription["plan_id"]))

        == payload.selected_plan_id

    ):

        raise HTTPException(

            status_code=409,

            detail="You are already subscribed to this plan."

        )


    # ── Retrieve Trusted Subscription Plans ─────────

    current_plan = db.execute(
        text("""

            SELECT

                plan_id,

                plan_name,

                price_cents,

                currency,

                weekly_swipe_limit

            FROM public.subscription_plans

            WHERE plan_id = :plan_id

        """),
        {
            "plan_id": subscription["plan_id"]
        }
    ).mappings().one()


    target_plan = db.execute(
        text("""

            SELECT

                plan_id,

                plan_name,

                price_cents,

                currency,

                billing_interval,

                weekly_swipe_limit

            FROM public.subscription_plans

            WHERE plan_id = :plan_id

            AND is_active = true

        """),
        {
            "plan_id": payload.selected_plan_id
        }
    ).mappings().one_or_none()


    if target_plan is None:

        raise HTTPException(

            status_code=404,

            detail="Selected subscription plan not found."

        )


    # ── Validate Pricing Configuration ─────────────

    if (

        target_plan["billing_interval"] != "month"

        or target_plan["price_cents"] <= 0

        or target_plan["currency"] != "usd"

        or current_plan["currency"]
            != target_plan["currency"]

    ):

        raise HTTPException(

            status_code=409,

            detail="Unsupported subscription pricing."

        )


    # ── Retrieve Sandbox Stripe Price ──────────────

    stripe_price_id = STRIPE_TEST_PRICE_IDS.get(

        target_plan["plan_name"]

    )


    if (

        not stripe_price_id

        or not stripe_price_id.startswith("price_")

    ):

        raise HTTPException(

            status_code=503,

            detail="Subscription price configuration unavailable."

        )


    # ── Determine Current Database Time ────────────

    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    billing_period_end = subscription[
        "billing_period_end"
    ]


    if (

        billing_period_end is None

        or billing_period_end <= current_time

    ):

        raise HTTPException(

            status_code=409,

            detail="Subscription renewal requires verification."

        )


    # ── Determine Plan Change Timing ───────────────

    immediate = (
        payload.change_timing == "immediate"
    )


    # ── Determine Upgrade Or Downgrade ──────────────

    if (

        target_plan["price_cents"]

        > current_plan["price_cents"]

    ):

        change_type = "upgrade"


    elif (

        target_plan["price_cents"]

        < current_plan["price_cents"]

    ):

        change_type = "downgrade"


    else:

        change_type = "change"


    # ── Retire unused expired authorizations before checking exclusivity ──
    expire_unused_plan_change_authorizations(db, subscription["subscription_id"])

    # ── Retrieve Existing Unresolved Plan Change ────

    pending_change = db.execute(
        text(f"""

            SELECT

                change_id,

                to_plan_id,

                change_timing,

                status,

                scheduled_effective_at,

                authorization_expires_at

            FROM {schema}.subscription_plan_changes

            WHERE subscription_id = :subscription_id

            AND status IN (

                'pending',

                'processing',

                'awaiting_payment',

                'scheduled'

            )

        """),
        {
            "subscription_id":
                subscription["subscription_id"]
        }
    ).mappings().one_or_none()


    # ── Return Authoritative Plan Change Preview ────

    return {

        "subscription_id":
            subscription["subscription_id"],

        "expected_plan_revision":
            revision,

        "expected_billing_period_end":
            billing_period_end,

        "current_plan":
            dict(current_plan),

        "target_plan":
            dict(target_plan),

        "change_type":
            change_type,

        "change_timing":
            payload.change_timing,

        "expected_amount_cents":
            target_plan["price_cents"],

        "amount_due_today_cents": (

            target_plan["price_cents"]

            if immediate

            else 0

        ),

        "currency":
            target_plan["currency"],

        "new_weekly_swipe_limit":
            target_plan["weekly_swipe_limit"],

        "scheduled_effective_at": (

            None

            if immediate

            else billing_period_end

        ),

        "effective_after_payment_verification":
            True,

        "reset_weekly_allowance":
            True,

        "reset_billing_cycle":
            immediate,

        "pending_change": (

            dict(pending_change)

            if pending_change is not None

            else None

        ),

        "target_stripe_price_id":
            stripe_price_id

    }

# ============================================================
# BUILD PLAN CHANGE AUTHORIZATION RESPONSE
# ============================================================

def build_plan_change_response(
    change
):

    return {

        "change_id":
            change["change_id"],

        "status":
            change["status"],

        "selected_plan_id":
            change["to_plan_id"],

        "change_timing":
            change["change_timing"],

        "expected_amount_cents":
            change["expected_amount_cents"],

        "currency":
            change["currency"],

        "new_weekly_swipe_limit":
            change["new_weekly_swipe_limit"],

        "authorization_expires_at":
            change["authorization_expires_at"],

        "scheduled_effective_at":
            change["scheduled_effective_at"]

    }


# ============================================================
# AUTHORIZE SUBSCRIPTION PLAN CHANGE
# ============================================================

def authorize_plan_change(

    db: Session,

    user_id: str,

    payload: PlanChangeAuthorizationRequest

):

    from account_service import (
        get_account_routing_state
    )


    schema = get_plan_change_schema()


    # ── Lock And Verify Authenticated Account ───────

    account = get_account_routing_state(

        db=db,

        user_id=user_id,

        selected_plan_id=payload.selected_plan_id

    )


    if not account["signup_complete"]:

        raise HTTPException(

            status_code=403,

            detail="Complete registration first."

        )


    subscription = account["subscription"]


    if subscription is None:

        raise HTTPException(

            status_code=409,

            detail="No current subscription found."

        )


    subscription_id = subscription[
        "subscription_id"
    ]


    expire_unused_plan_change_authorizations(db, subscription_id)

    # ── Check Repeated Authorization Request ────────

    existing_change = db.execute(
        text(f"""

            SELECT *

            FROM {schema}.subscription_plan_changes

            WHERE subscription_id = :subscription_id

            AND idempotency_key = :idempotency_key

            FOR UPDATE

        """),
        {

            "subscription_id":
                subscription_id,

            "idempotency_key":
                payload.idempotency_key

        }
    ).mappings().one_or_none()


    if existing_change is not None:

        if (

            UUID(str(existing_change["to_plan_id"]))

                != payload.selected_plan_id

            or existing_change["change_timing"]

                != payload.change_timing

            or existing_change["expected_plan_revision"]

                != payload.expected_plan_revision

            or existing_change["expected_billing_period_end"]

                != payload.expected_billing_period_end

            or existing_change["expected_amount_cents"]

                != payload.expected_amount_cents

            or existing_change["currency"]

                != payload.expected_currency

            or existing_change["new_weekly_swipe_limit"]

                != payload.expected_weekly_swipe_limit

        ):

            raise HTTPException(

                status_code=409,

                detail="Conflicting plan change request."

            )


        # Return the existing request.
        # Never create another authorization or payment.

        return {

            **build_plan_change_response(
                existing_change
            ),

            "reused": True

        }


    # ── Independently Recalculate Plan Change ───────

    preview = preview_plan_change(

        db=db,

        user_id=user_id,

        payload=payload

    )


    # ── Reject Stale Or Modified Preview ────────────

    if (

        payload.expected_plan_revision

            != preview["expected_plan_revision"]

        or payload.expected_billing_period_end

            != preview["expected_billing_period_end"]

        or payload.expected_amount_cents

            != preview["expected_amount_cents"]

        or payload.expected_currency

            != preview["currency"]

        or payload.expected_weekly_swipe_limit

            != preview["new_weekly_swipe_limit"]

    ):

        raise HTTPException(

            status_code=409,

            detail=(
                "Subscription information has changed. "
                "Please review the updated plan."
            )

        )


    # ── Prevent Concurrent Plan Changes ────────────

    if preview["pending_change"] is not None:

        raise HTTPException(

            status_code=409,

            detail="Another plan change is already pending."

        )


    # ── Determine Authorization Expiration ─────────

    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    expires_at = min(

        current_time + timedelta(

            minutes=PLAN_CHANGE_AUTHORIZATION_MINUTES

        ),

        preview["expected_billing_period_end"]

    )


    if expires_at <= current_time:

        raise HTTPException(

            status_code=409,

            detail="Subscription renewal requires verification."

        )


    # ── Create Durable Plan Change Request ──────────

    change = db.execute(
        text(f"""

            INSERT INTO
                {schema}.subscription_plan_changes (

                subscription_id,

                from_plan_id,

                to_plan_id,

                expected_plan_revision,

                change_timing,

                status,

                expected_amount_cents,

                currency,

                new_weekly_swipe_limit,

                target_stripe_price_id,

                expected_billing_period_end,

                idempotency_key,

                created_at,

                updated_at,

                authorization_expires_at,

                scheduled_effective_at

            )

            VALUES (

                :subscription_id,

                :from_plan_id,

                :to_plan_id,

                :expected_plan_revision,

                :change_timing,

                'pending',

                :expected_amount_cents,

                :currency,

                :new_weekly_swipe_limit,

                :target_stripe_price_id,

                :expected_billing_period_end,

                :idempotency_key,

                :current_time,

                :current_time,

                :authorization_expires_at,

                :scheduled_effective_at

            )

            RETURNING *

        """),
        {

            "subscription_id":
                preview["subscription_id"],

            "from_plan_id":
                preview["current_plan"]["plan_id"],

            "to_plan_id":
                preview["target_plan"]["plan_id"],

            "expected_plan_revision":
                preview["expected_plan_revision"],

            "change_timing":
                preview["change_timing"],

            "expected_amount_cents":
                preview["expected_amount_cents"],

            "currency":
                preview["currency"],

            "new_weekly_swipe_limit":
                preview["new_weekly_swipe_limit"],

            "target_stripe_price_id":
                preview["target_stripe_price_id"],

            "expected_billing_period_end":
                preview["expected_billing_period_end"],

            "idempotency_key":
                payload.idempotency_key,

            "current_time":
                current_time,

            "authorization_expires_at":
                expires_at,

            "scheduled_effective_at":
                preview["scheduled_effective_at"]

        }
    ).mappings().one()


    # ── Return Plan Change Authorization ────────────

    return {

        **build_plan_change_response(change),

        "reused": False

    }


# ============================================================
# VALIDATE AUTHORIZED IMMEDIATE PLAN CHANGE
# ============================================================

def validate_immediate_plan_change(

    db: Session,

    user_id: str,

    change_id: UUID

):

    from account_service import (
        get_account_routing_state
    )

    from checkout import (
        STRIPE_TEST_PRICE_IDS
    )


    schema = get_plan_change_schema()


    # ── Independently Retrieve Account State ──────

    account = get_account_routing_state(

        db=db,

        user_id=user_id

    )


    if not account["signup_complete"]:

        raise HTTPException(

            status_code=403,

            detail="Complete registration first."

        )


    subscription = account["subscription"]


    if subscription is None:

        raise HTTPException(

            status_code=409,

            detail="No current subscription found."

        )


    # ── Retrieve And Lock Authorized Change ───────

    change = db.execute(
        text(f"""

            SELECT *

            FROM {schema}.subscription_plan_changes

            WHERE change_id = :change_id

            AND subscription_id = :subscription_id

            FOR UPDATE

        """),
        {

            "change_id": change_id,

            "subscription_id":
                subscription["subscription_id"]

        }
    ).mappings().one_or_none()


    if change is None:

        raise HTTPException(

            status_code=404,

            detail="Plan change not found."

        )


    # ── Require Immediate Plan Change ─────────────

    if change["change_timing"] != "immediate":

        raise HTTPException(

            status_code=409,

            detail="Invalid plan change timing."

        )


    # ── Prevent Duplicate Stripe Operations ───────

    if change["status"] != "pending":

        raise HTTPException(

            status_code=409,

            detail="Plan change is no longer pending."

        )


    # ── Verify Financial Eligibility ──────────────

    if (

        subscription["status"] != "active"

        or not account["financially_eligible"]

        or subscription["cancel_at_period_end"]

    ):

        raise HTTPException(

            status_code=409,

            detail="Subscription is not eligible for changes."

        )


    # ── Retrieve Current Subscription Details ─────

    current_subscription = db.execute(
        text(f"""

            SELECT

                subscription_id,

                plan_id,

                plan_revision,

                stripe_customer_id,

                stripe_subscription_id,

                billing_period_start,

                billing_period_end

            FROM {schema}.user_subscriptions

            WHERE subscription_id = :subscription_id

            AND user_id = :user_id

            FOR UPDATE

        """),
        {

            "subscription_id":
                subscription["subscription_id"],

            "user_id": user_id

        }
    ).mappings().one()


    # ── Detect Changed Subscription State ─────────

    if (

        current_subscription["plan_id"]

            != change["from_plan_id"]

        or current_subscription["plan_revision"]

            != change["expected_plan_revision"]

        or current_subscription["billing_period_end"]

            != change["expected_billing_period_end"]

    ):

        raise HTTPException(

            status_code=409,

            detail="Subscription has changed. Review your plan again."

        )


    # ── Revalidate Target Plan ────────────────────

    target_plan = db.execute(
        text("""

            SELECT

                plan_id,

                plan_name,

                price_cents,

                currency,

                billing_interval,

                weekly_swipe_limit

            FROM public.subscription_plans

            WHERE plan_id = :plan_id

            AND is_active = true

        """),
        {

            "plan_id": change["to_plan_id"]

        }
    ).mappings().one_or_none()


    if target_plan is None:

        raise HTTPException(

            status_code=409,

            detail="Selected plan is no longer available."

        )


    # ── Independently Verify Price Configuration ──

    target_stripe_price_id = STRIPE_TEST_PRICE_IDS.get(

        target_plan["plan_name"]

    )


    if (

        target_plan["price_cents"]

            != change["expected_amount_cents"]

        or target_plan["currency"]

            != change["currency"]

        or target_plan["weekly_swipe_limit"]

            != change["new_weekly_swipe_limit"]

        or target_plan["billing_interval"] != "month"

        or target_stripe_price_id

            != change["target_stripe_price_id"]

    ):

        raise HTTPException(

            status_code=409,

            detail="Plan information has changed."

        )


    # ── Validate Stripe Subscription References ───

    stripe_customer_id = current_subscription[
        "stripe_customer_id"
    ]

    stripe_subscription_id = current_subscription[
        "stripe_subscription_id"
    ]


    if (

        not stripe_customer_id

        or not stripe_customer_id.startswith("cus_")

        or not stripe_subscription_id

        or not stripe_subscription_id.startswith("sub_")

    ):

        raise HTTPException(

            status_code=409,

            detail="Invalid Stripe subscription configuration."

        )


    # ── Validate Authorization Expiration ──────────

    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    if (

        change["authorization_expires_at"] is None

        or change["authorization_expires_at"] <= current_time

        or current_subscription["billing_period_end"]

            <= current_time

    ):

        raise HTTPException(

            status_code=410,

            detail="Plan change authorization has expired."

        )


    return {

        "change": dict(change),

        "subscription": dict(current_subscription),

        "target_plan": dict(target_plan)

    }


# ============================================================
# GET IMMEDIATE PLAN CHANGE CHECKOUT INFORMATION
# ============================================================

def get_plan_change_checkout_information(

    db: Session,

    user_id: str,

    change_id: UUID

):

    validated = validate_immediate_plan_change(

        db=db,

        user_id=user_id,

        change_id=change_id

    )


    change = validated["change"]

    target_plan = validated["target_plan"]


    current_plan = db.execute(
        text("""

            SELECT

                plan_id,

                plan_name,

                price_cents,

                currency,

                weekly_swipe_limit

            FROM public.subscription_plans

            WHERE plan_id = :plan_id

        """),
        {

            "plan_id": change["from_plan_id"]

        }
    ).mappings().one()


    return {

        "checkout_type": "subscription_change",

        "change_id": change["change_id"],

        "status": change["status"],

        "current_plan": dict(current_plan),

        "target_plan": dict(target_plan),

        "amount_due_cents":
            change["expected_amount_cents"],

        "currency":
            change["currency"],

        "new_weekly_swipe_limit":
            change["new_weekly_swipe_limit"],

        "authorization_expires_at":
            change["authorization_expires_at"],

        "reset_billing_cycle": True,

        "reset_weekly_allowance": True,

        "requires_payment_confirmation": True

    }

# ============================================================
# APPLY VERIFIED SUBSCRIPTION PLAN CHANGE
# ============================================================

def apply_verified_plan_change(

    db: Session,

    change_id: UUID,

    payment_id: UUID

):

    from checkout import lock_checkout_user

    from subscription_service import (
        ensure_sandbox_weekly_allowance,
        has_sandbox_financial_coverage
    )


    schema = get_plan_change_schema()


    # ── Retrieve Plan Change Ownership ──────────────

    user_id = db.execute(
        text(f"""

            SELECT s.user_id

            FROM {schema}.subscription_plan_changes AS c

            JOIN {schema}.user_subscriptions AS s

                ON s.subscription_id = c.subscription_id

            WHERE c.change_id = :change_id

        """),
        {
            "change_id": change_id
        }
    ).scalar_one_or_none()


    if user_id is None:

        raise RuntimeError(
            "Plan change ownership not found."
        )


    # ── Serialize User Operations ──────────────────

    lock_checkout_user(

        db=db,

        user_id=user_id

    )


    # ── Lock Existing Subscription ─────────────────

    subscription = db.execute(
        text(f"""

            SELECT s.*

            FROM {schema}.user_subscriptions AS s

            JOIN {schema}.subscription_plan_changes AS c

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


    subscription_id = subscription[
        "subscription_id"
    ]


    # ── Retrieve And Lock Plan Change ──────────────

    change = db.execute(
        text(f"""

            SELECT *

            FROM {schema}.subscription_plan_changes

            WHERE change_id = :change_id

            AND subscription_id = :subscription_id

            FOR UPDATE

        """),
        {
            "change_id": change_id,

            "subscription_id": subscription_id
        }
    ).mappings().one()


    # ── Prevent Duplicate Plan Activation ──────────

    if change["status"] == "applied":

        if change["payment_id"] != payment_id:

            raise RuntimeError(
                "Applied plan change payment mismatch."
            )


        return {

            "applied": True,

            "already_applied": True,

            "change_id": change_id,

            "subscription_id": subscription_id,

            "plan_revision":
                change["expected_plan_revision"] + 1

        }


    # ── Require Authorized Processing State ────────

    if change["status"] not in (

        "processing",

        "awaiting_payment",

        "scheduled"

    ):

        raise RuntimeError(
            "Plan change is not eligible for activation."
        )


    # ── Verify Existing Subscription Revision ──────

    if (

        subscription["plan_id"]
            != change["from_plan_id"]

        or subscription["plan_revision"]
            != change["expected_plan_revision"]

        or subscription["billing_period_end"]
            != change["expected_billing_period_end"]

    ):

        raise RuntimeError(
            "Subscription changed before plan activation."
        )


    if (

        subscription["status"] not in (
            "active",
            "past_due",
            "unpaid"
        )

        or subscription["started_at"] is None

        or subscription["cancel_at_period_end"]

    ):

        raise RuntimeError(
            "Subscription cannot activate this plan change."
        )


    new_revision = (

        subscription["plan_revision"] + 1

    )


    # ── Retrieve Verified Target Plan ───────────────

    target_plan = db.execute(
        text("""

            SELECT

                plan_id,

                price_cents,

                currency,

                billing_interval,

                weekly_swipe_limit

            FROM public.subscription_plans

            WHERE plan_id = :plan_id

            FOR SHARE

        """),
        {
            "plan_id": change["to_plan_id"]
        }
    ).mappings().one()


    if (

        target_plan["price_cents"]
            != change["expected_amount_cents"]

        or target_plan["currency"]
            != change["currency"]

        or target_plan["weekly_swipe_limit"]
            != change["new_weekly_swipe_limit"]

        or target_plan["billing_interval"] != "month"

    ):

        raise RuntimeError(
            "Authorized plan configuration mismatch."
        )


    # ── Retrieve And Lock Verified Payment ──────────

    payment = db.execute(
        text(f"""

            SELECT *

            FROM {schema}.payments

            WHERE payment_id = :payment_id

            AND subscription_id = :subscription_id

            FOR UPDATE

        """),
        {
            "payment_id": payment_id,

            "subscription_id": subscription_id
        }
    ).mappings().one_or_none()


    if payment is None:

        raise RuntimeError(
            "Plan change payment not found."
        )


    # ── Verify Invoice Association ─────────────────

    if (

        not change["stripe_invoice_id"]

        or payment["stripe_invoice_id"]
            != change["stripe_invoice_id"]

        or (

            change["payment_id"] is not None

            and change["payment_id"] != payment_id

        )

    ):

        raise RuntimeError(
            "Plan change invoice association mismatch."
        )


    # ── Verify New Payment Revision ────────────────

    if payment["plan_revision"] != new_revision:

        raise RuntimeError(
            "Plan change payment revision mismatch."
        )


    # ── Verify Payment Financial State ─────────────

    if (

        payment["status"] != "succeeded"

        or payment["financial_access_blocked"]
            is not False

        or payment["financial_verified_at"] is None

        or payment["refunded_amount_cents"] != 0

        or payment["stripe_payment_intent_id"] is None

        or payment["stripe_charge_id"] is None

        or payment["paid_at"] is None

    ):

        raise RuntimeError(
            "Plan change payment is not financially verified."
        )


    # ── Verify Authorized Payment Amount ───────────

    if (

        payment["amount_cents"]
            != change["expected_amount_cents"]

        or payment["currency"]
            != change["currency"]

    ):

        raise RuntimeError(
            "Plan change payment amount mismatch."
        )


    # ── Retrieve Actual Activation Time ────────────

    activation_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    billing_start = payment[
        "billing_period_start"
    ]

    billing_end = payment[
        "billing_period_end"
    ]


    if (

        billing_start is None

        or billing_end is None

        or billing_start >= billing_end

        or payment["paid_at"] > activation_time

        or not (

            billing_start

            <= activation_time

            < billing_end

        )

    ):

        raise RuntimeError(
            "Invalid plan change billing period."
        )


    # ── Verify Payment Belongs To Requested Change ──

    # Stripe payment timestamps have second-level
    # precision. Preserve the trusted invoice association
    # and compare authorization time at that precision.

    authorization_second = change["created_at"].replace(
        microsecond=0
    )

    if payment["paid_at"] < authorization_second:

        raise RuntimeError(
            "Payment predates plan change authorization."
        )


    if change["change_timing"] == "at_renewal":

        if (

            change["scheduled_effective_at"] is None

            or billing_start
                != change["scheduled_effective_at"]

        ):

            raise RuntimeError(
                "Scheduled plan activation period mismatch."
            )


    elif change["change_timing"] == "immediate":

        if (

            billing_start < subscription[
                "billing_period_start"
            ]

            or billing_start >= change[
                "expected_billing_period_end"
            ]

        ):

            raise RuntimeError(
                "Immediate plan activation period mismatch."
            )


    else:

        raise RuntimeError(
            "Unsupported plan change timing."
        )


    # ── Retire Previous Allowance ──────────────────

    retired = db.execute(
        text(f"""

            UPDATE {schema}.user_application_allowances

            SET

                retired_at = GREATEST(

                    period_start,

                    :activation_time

                ),

                updated_at = :activation_time

            WHERE subscription_id = :subscription_id

            AND plan_revision = :old_revision

            AND retired_at IS NULL

            AND period_end > :activation_time

        """),
        {

            "subscription_id": subscription_id,

            "old_revision":
                subscription["plan_revision"],

            "activation_time": activation_time

        }
    )


    # ── Update Existing Subscription ───────────────

    updated_subscription = db.execute(
        text(f"""

            UPDATE {schema}.user_subscriptions

            SET

                plan_id = :new_plan_id,

                plan_revision = :new_revision,

                status = 'active',

                billing_period_start = :billing_start,

                billing_period_end = :billing_end,

                paid_through = :billing_end,

                allowance_anchor_at = :activation_time,

                updated_at = :activation_time

            WHERE subscription_id = :subscription_id

            AND user_id = :user_id

            AND plan_revision = :old_revision

            AND plan_id = :old_plan_id

            RETURNING subscription_id

        """),
        {

            "new_plan_id": change["to_plan_id"],

            "new_revision": new_revision,

            "billing_start": billing_start,

            "billing_end": billing_end,

            "activation_time": activation_time,

            "subscription_id": subscription_id,

            "user_id": user_id,

            "old_revision":
                subscription["plan_revision"],

            "old_plan_id":
                change["from_plan_id"]

        }
    ).scalar_one_or_none()


    if updated_subscription is None:

        raise RuntimeError(
            "Unable to activate new subscription revision."
        )


    # ── Complete Authorized Plan Change ─────────────

    applied = db.execute(
        text(f"""

            UPDATE {schema}.subscription_plan_changes

            SET

                status = 'applied',

                payment_id = :payment_id,

                applied_at = :activation_time,

                updated_at = :activation_time,

                failure_reason = NULL

            WHERE change_id = :change_id

            AND status IN (

                'processing',

                'awaiting_payment',

                'scheduled'

            )

            RETURNING change_id

        """),
        {

            "change_id": change_id,

            "payment_id": payment_id,

            "activation_time": activation_time

        }
    ).scalar_one_or_none()


    if applied is None:

        raise RuntimeError(
            "Unable to complete plan change."
        )


    # ── Verify New Revision Financial Coverage ─────

    if not has_sandbox_financial_coverage(

        db=db,

        subscription_id=subscription_id,

        now=activation_time

    ):

        raise RuntimeError(
            "New plan revision lacks verified payment coverage."
        )


    # ── Create New Weekly Allowance ────────────────

    allowance = ensure_sandbox_weekly_allowance(

        db=db,

        subscription_id=subscription_id,

        now=activation_time

    )


    if allowance is not None:

        if (

            allowance["plan_revision"] != new_revision

            or allowance["weekly_swipe_limit"]
                != change["new_weekly_swipe_limit"]

        ):

            raise RuntimeError(
                "New allowance configuration mismatch."
            )


    # ── Return Verified Activation Result ───────────

    return {

        "applied": True,

        "already_applied": False,

        "change_id": change_id,

        "subscription_id": subscription_id,

        "payment_id": payment_id,

        "plan_id": change["to_plan_id"],

        "plan_revision": new_revision,

        "billing_period_start": billing_start,

        "billing_period_end": billing_end,

        "allowance_anchor_at": activation_time,

        "retired_allowances": retired.rowcount,

        "allowance_created": allowance is not None,

        "allowance": (

            dict(allowance)

            if allowance is not None

            else None

        )

    }

# ============================================================
# VERIFY STRIPE PLAN CHANGE CONFIGURATION
# ============================================================

def verify_stripe_plan_change_configuration(

    db: Session,

    user_id: str,

    change_id: UUID,
    *,
    _prepared_validation: dict | None = None

):

    import stripe

    from checkout import (
        stripe_api_call,
        validate_checkout_environment
    )

    from stripe_webhook_worker import (
        retrieve_stripe_subscription,
        retrieve_stripe_invoice,
        verify_subscription_ownership,
        get_stripe_object_id,
        get_subscription_billing_period,
        verify_sandbox_resource,
        get_invoice_subscription_id
    )


    validate_checkout_environment()


    # ── Verify Supported Stripe API Version ─────────

    if stripe.api_version != "2026-12-16.endive":

        raise HTTPException(
            status_code=503,
            detail="Unsupported Stripe API version."
        )


    # ── Validate Existing Authorization ─────────────

    validated = (_prepared_validation if _prepared_validation is not None else
        validate_immediate_plan_change(db=db, user_id=user_id, change_id=change_id))


    change = validated["change"]

    local_subscription = validated["subscription"]

    target_plan = validated["target_plan"]


    stripe_subscription_id = local_subscription[
        "stripe_subscription_id"
    ]

    stripe_customer_id = local_subscription[
        "stripe_customer_id"
    ]


    # ── Retrieve Authoritative Stripe Subscription ──

    subscription = retrieve_stripe_subscription(

        stripe_subscription_id

    )


    ownership = verify_subscription_ownership(

        db=db,

        subscription=subscription

    )


    subscription = ownership["subscription"]

    subscription_item = ownership["subscription_item"]


    # ── Verify Current Subscription Ownership ───────

    if (

        str(ownership["user_id"]) != str(user_id)

        or ownership["plan_id"]
            != local_subscription["plan_id"]

        or ownership["plan_revision"]
            != local_subscription["plan_revision"]

        or subscription["id"]
            != stripe_subscription_id

        or get_stripe_object_id(
            subscription.get("customer")
        ) != stripe_customer_id

    ):

        raise HTTPException(
            status_code=409,
            detail="Stripe subscription ownership mismatch."
        )


    # ── Verify Subscription Status ──────────────────

    if subscription.get("status") != "active":

        raise HTTPException(
            status_code=409,
            detail="Stripe subscription is not active."
        )


    if (

        subscription.get("cancel_at_period_end")
            is not False

        or subscription.get("cancel_at") is not None

        or subscription.get("pending_update") is not None

        or subscription.get("schedule") is not None

        or subscription.get("pause_collection") is not None

    ):

        raise HTTPException(
            status_code=409,
            detail="Subscription has an existing billing change."
        )


    # ── Verify Automatic Payment Collection ─────────

    if subscription.get("collection_method") != (

        "charge_automatically"

    ):

        raise HTTPException(
            status_code=409,
            detail="Automatic payment collection is required."
        )


    # ── Verify Supported Billing Mode ───────────────

    billing_mode = subscription.get("billing_mode") or {}

    if billing_mode.get("type") != "classic":

        raise HTTPException(
            status_code=409,
            detail="Subscription billing mode requires additional verification."
        )


    # ── Verify Existing Billing Period ──────────────

    period_start, period_end = (

        get_subscription_billing_period(

            subscription=subscription,

            subscription_item=subscription_item

        )

    )


    if (

        period_start
            != local_subscription["billing_period_start"]

        or period_end
            != local_subscription["billing_period_end"]

    ):

        raise HTTPException(
            status_code=409,
            detail="Subscription billing period has changed."
        )


    # ── Reject Unsupported Subscription Adjustments ─

    if (

        subscription.get("discounts")

        or subscription.get("discount")

        or subscription.get("default_tax_rates")

        or subscription.get("pending_invoice_item_interval")

        or subscription_item.get("discounts")

        or subscription_item.get("tax_rates")

    ):

        raise HTTPException(
            status_code=409,
            detail="Subscription contains unsupported billing adjustments."
        )


    automatic_tax = subscription.get("automatic_tax") or {}

    if automatic_tax.get("enabled") is not False:

        raise HTTPException(
            status_code=409,
            detail="Subscription tax configuration requires review."
        )


    # ── Retrieve Authoritative Customer ─────────────

    customer = stripe_api_call(

        stripe.Customer.retrieve,

        stripe_customer_id

    ).to_dict()


    verify_sandbox_resource(customer)


    if (

        customer.get("id") != stripe_customer_id

        or customer.get("deleted") is True

    ):

        raise HTTPException(
            status_code=409,
            detail="Invalid Stripe customer."
        )


    # ── Verify Customer Billing Adjustments ──────────

    if (

        customer.get("balance") != 0

        or customer.get("discount")

        or customer.get("discounts")

    ):

        raise HTTPException(
            status_code=409,
            detail="Customer has unsupported billing adjustments."
        )


    # ── Retrieve Default Payment Method ─────────────

    payment_method_id = get_stripe_object_id(

        subscription.get("default_payment_method")

    )


    if not payment_method_id:

        invoice_settings = customer.get(

            "invoice_settings"

        ) or {}


        payment_method_id = get_stripe_object_id(

            invoice_settings.get(
                "default_payment_method"
            )

        )


    if (

        not payment_method_id

        or not payment_method_id.startswith("pm_")

    ):

        raise HTTPException(
            status_code=409,
            detail="A saved payment method is required."
        )


    # ── Verify Saved Payment Method ─────────────────

    payment_method = stripe_api_call(

        stripe.PaymentMethod.retrieve,

        payment_method_id

    ).to_dict()


    verify_sandbox_resource(payment_method)


    if (

        payment_method.get("id") != payment_method_id

        or payment_method.get("type") not in ("card", "link")

        or get_stripe_object_id(
            payment_method.get("customer")
        ) != stripe_customer_id

    ):

        raise HTTPException(
            status_code=409,
            detail="Invalid saved payment method configuration."
        )


    # ── Verify Allowed Payment Method Types ─────────

    payment_settings = subscription.get(

        "payment_settings"

    ) or {}


    payment_method_types = payment_settings.get(

        "payment_method_types"

    )


    if (

        payment_method_types is not None

        and payment_method.get("type") not in payment_method_types

    ):

        raise HTTPException(
            status_code=409,
            detail="The saved payment method type is not enabled."
        )


    # ── Retrieve Authorized Target Stripe Price ──────

    target_price = stripe_api_call(

        stripe.Price.retrieve,

        change["target_stripe_price_id"]

    ).to_dict()


    verify_sandbox_resource(target_price)


    recurring = target_price.get("recurring") or {}


    if (

        target_price.get("id")
            != change["target_stripe_price_id"]

        or target_price.get("active") is not True

        or target_price.get("type") != "recurring"

        or target_price.get("billing_scheme")
            != "per_unit"

        or target_price.get("unit_amount")
            != change["expected_amount_cents"]

        or target_price.get("currency")
            != change["currency"]

        or recurring.get("interval") != "month"

        or recurring.get("interval_count") != 1

        or recurring.get("usage_type") != "licensed"

    ):

        raise HTTPException(
            status_code=409,
            detail="Target Stripe price configuration mismatch."
        )


    # ── Identify Previous Subscription Invoice ──────

    previous_invoice_id = get_stripe_object_id(

        subscription.get("latest_invoice")

    )


    if (

        not previous_invoice_id

        or not previous_invoice_id.startswith("in_")

    ):

        raise HTTPException(
            status_code=409,
            detail="Unable to identify previous subscription invoice."
        )


    previous_invoice = retrieve_stripe_invoice(

        previous_invoice_id

    )


    if (

        previous_invoice.get("status") != "paid"

        or previous_invoice.get("amount_remaining") != 0

        or get_invoice_subscription_id(previous_invoice)
            != stripe_subscription_id

        or get_stripe_object_id(
            previous_invoice.get("customer")
        ) != stripe_customer_id

    ):

        raise HTTPException(
            status_code=409,
            detail="Previous subscription invoice is not settled."
        )


    # ── Reject Outstanding Customer Invoices ─────────

    for invoice_status in ("open", "draft", "uncollectible"):

        invoices = stripe_api_call(

            stripe.Invoice.list,

            customer=stripe_customer_id,

            status=invoice_status,

            limit=1

        ).to_dict()


        if invoices.get("data") or invoices.get("has_more"):

            raise HTTPException(
                status_code=409,
                detail="Customer has outstanding invoices."
            )


    # ── Reject Pending Invoice Items ─────────────────

    pending_items = stripe_api_call(

        stripe.InvoiceItem.list,

        customer=stripe_customer_id,

        pending=True,

        limit=1

    ).to_dict()


    if pending_items.get("data") or pending_items.get("has_more"):

        raise HTTPException(
            status_code=409,
            detail="Customer has pending invoice items."
        )


    # ── Verify Subscription Item Identifier ─────────

    subscription_item_id = subscription_item.get("id")


    if (

        not isinstance(subscription_item_id, str)

        or not subscription_item_id.startswith("si_")

    ):

        raise HTTPException(
            status_code=409,
            detail="Invalid Stripe subscription item."
        )


    # ── Prepare Exact Stripe Operation Parameters ───

    request_params = {

        "items": [

            {

                "id": subscription_item_id,

                "price": change["target_stripe_price_id"],

                "quantity": 1

            }

        ],

        "payment_behavior": "pending_if_incomplete",

        "proration_behavior": "none",

        "billing_cycle_anchor": {"type": "now"}

    }


    # ── Return Internal Verified Configuration ─────

    return {

        "change": change,

        "subscription": local_subscription,

        "target_plan": target_plan,

        "stripe_subscription_id":
            stripe_subscription_id,

        "stripe_customer_id":
            stripe_customer_id,

        "stripe_subscription_item_id":
            subscription_item_id,

        "stripe_previous_invoice_id":
            previous_invoice_id,

        "stripe_payment_method_id":
            payment_method_id,

        "stripe_api_version":
            stripe.api_version,

        "stripe_request_params":
            request_params

    }
# ============================================================
# PREPARE IMMEDIATE PLAN CHANGE
# ============================================================

def prepare_immediate_plan_change(

    db: Session,

    user_id: str,

    change_id: UUID

):

    import json

    from checkout import (
        validate_checkout_environment
    )


    validate_checkout_environment()

    schema = get_plan_change_schema()


    # ── Verify Configuration And Invoice Preview ─────

    verified = verify_plan_change_invoice_preview(

        db=db,

        user_id=user_id,

        change_id=change_id

    )


    change = verified["change"]

    subscription = verified["subscription"]

    request_params = verified["stripe_request_params"]

    invoice_preview = verified["invoice_preview"]


    # ── Verify Authorized Payment Amount ──────────────

    if (

        invoice_preview["amount_due_cents"]
            != change["expected_amount_cents"]

        or invoice_preview["currency"]
            != change["currency"]

    ):

        raise HTTPException(
            status_code=409,
            detail="Authorized payment amount mismatch."
        )


    # ── Generate Stable Stripe Operation Key ─────────

    operation_key = (

        f"applyjo-plan-change-{change_id}"

    )


    # ── Serialize Exact Stripe Request ───────────────

    request_json = json.dumps(

        request_params,

        sort_keys=True,

        separators=(",", ":"),

        allow_nan=False

    )


    # ── Retrieve Authoritative Database Time ──────────

    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    # ── Recheck Authorization Expiration ─────────────

    if (

        current_time >= change["authorization_expires_at"]

        or current_time >= change["expected_billing_period_end"]

    ):

        raise HTTPException(
            status_code=410,
            detail="Plan change authorization has expired."
        )


    # ── Require Fresh Invoice Preview ────────────────

    preview_age = (

        current_time - invoice_preview["verified_at"]

    ).total_seconds()


    if not 0 <= preview_age <= 60:

        raise HTTPException(
            status_code=409,
            detail="Invoice preview is no longer current."
        )


    # ── Persist Durable Stripe Operation ─────────────

    prepared = db.execute(
        text(f"""

            UPDATE {schema}.subscription_plan_changes

            SET

                status = 'processing',

                stripe_operation_key = :operation_key,

                stripe_request_params =
                    CAST(:request_params AS jsonb),

                stripe_operation_started_at =
                    :current_time,

                stripe_api_version =
                    :stripe_api_version,

                stripe_previous_invoice_id =
                    :previous_invoice_id,

                updated_at = :current_time

            WHERE change_id = :change_id

            AND subscription_id = :subscription_id

            AND status = 'pending'

            AND change_timing = 'immediate'

            AND stripe_operation_key IS NULL

            AND stripe_request_params IS NULL

            AND stripe_invoice_id IS NULL

            AND authorization_expires_at > :current_time

            AND expected_billing_period_end > :current_time

            AND expected_plan_revision = :expected_revision

            RETURNING *

        """),
        {

            "change_id": change_id,

            "subscription_id":
                subscription["subscription_id"],

            "operation_key": operation_key,

            "request_params": request_json,

            "current_time": current_time,

            "stripe_api_version":
                verified["stripe_api_version"],

            "previous_invoice_id":
                verified["stripe_previous_invoice_id"],

            "expected_revision":
                change["expected_plan_revision"]

        }
    ).mappings().one_or_none()


    if prepared is None:

        raise HTTPException(
            status_code=409,
            detail="Unable to prepare authorized plan change."
        )


    db.flush()


    # ── Return Internal Execution Information ────────

    return {

        "change_id": prepared["change_id"],

        "subscription_id":
            prepared["subscription_id"],

        "status": prepared["status"],

        "stripe_subscription_id":
            verified["stripe_subscription_id"],

        "stripe_operation_key":
            prepared["stripe_operation_key"],

        "stripe_request_params":
            prepared["stripe_request_params"],

        "stripe_api_version":
            prepared["stripe_api_version"],

        "stripe_previous_invoice_id":
            prepared["stripe_previous_invoice_id"],

        "stripe_operation_started_at":
            prepared["stripe_operation_started_at"],

        "authorization_expires_at": prepared["authorization_expires_at"],
        "expected_billing_period_end": prepared["expected_billing_period_end"]

    }

# ============================================================
# VERIFY IMMEDIATE PLAN CHANGE INVOICE PREVIEW
# ============================================================

def verify_plan_change_invoice_preview(
    db: Session,
    user_id: str,
    change_id: UUID,
    *,
    _configuration: dict | None = None
):

    import stripe

    from checkout import (
        stripe_api_call,
        validate_checkout_environment
    )

    from stripe_webhook_worker import (
        verify_sandbox_resource,
        get_stripe_object_id,
        get_invoice_subscription_id
    )

    validate_checkout_environment()

    configuration = (_configuration if _configuration is not None else
        verify_stripe_plan_change_configuration(db=db,user_id=user_id,change_id=change_id))

    change = configuration["change"]
    request_params = configuration["stripe_request_params"]

    expected_amount = change["expected_amount_cents"]
    expected_currency = change["currency"]

    stripe_subscription_id = configuration[
        "stripe_subscription_id"
    ]

    stripe_customer_id = configuration[
        "stripe_customer_id"
    ]


    # ── Preview Authorized Subscription Modification ──

    preview = stripe_api_call(
        stripe.Invoice.create_preview,
        customer=stripe_customer_id,
        subscription=stripe_subscription_id,
        preview_mode="next",
        subscription_details={
            "items": request_params["items"],
            "proration_behavior":
                request_params["proration_behavior"],
            "billing_cycle_anchor":
                request_params["billing_cycle_anchor"]
        }
    ).to_dict()

    verify_sandbox_resource(preview)


    # ── Verify Preview Identity ─────────────────────

    preview_id = preview.get("id")

    if (
        preview.get("object") != "invoice"
        or not isinstance(preview_id, str)
        or not preview_id.startswith("upcoming_in_")
        or preview.get("status") != "draft"
        or preview.get("billing_reason") != "upcoming"
    ):
        raise HTTPException(
            status_code=409,
            detail="Invalid Stripe invoice preview."
        )


    # ── Verify Customer And Subscription ────────────

    if (
        get_stripe_object_id(preview.get("customer"))
            != stripe_customer_id
        or get_invoice_subscription_id(preview)
            != stripe_subscription_id
    ):
        raise HTTPException(
            status_code=409,
            detail="Invoice preview ownership mismatch."
        )

    if preview.get("currency") != expected_currency:
        raise HTTPException(
            status_code=409,
            detail="Invoice preview currency mismatch."
        )


    # ── Verify Full Authorized Price ────────────────

    required_amount_fields = (
        "amount_due",
        "amount_remaining",
        "subtotal",
        "total",
        "total_excluding_tax"
    )

    for field in required_amount_fields:

        value = preview.get(field)

        if type(value) is not int or value != expected_amount:

            raise HTTPException(
                status_code=409,
                detail=(
                    f"Invoice preview amount mismatch: {field}"
                )
            )


    # ── Reject Credits And Existing Payments ────────

    zero_amount_fields = (
        "amount_paid",
        "amount_shipping",
        "starting_balance",
        "pre_payment_credit_notes_amount",
        "post_payment_credit_notes_amount"
    )

    for field in zero_amount_fields:

        value = preview.get(field)

        if type(value) is not int or value != 0:

            raise HTTPException(
                status_code=409,
                detail=(
                    f"Unexpected invoice adjustment: {field}"
                )
            )

    if preview.get("ending_balance") not in (None, 0):

        raise HTTPException(
            status_code=409,
            detail="Unexpected invoice ending balance."
        )


    # ── Reject Discounts, Taxes And Adjustments ─────

    adjustment_fields = (
        "discounts",
        "total_discount_amounts",
        "total_taxes",
        "total_tax_amounts",
        "total_pretax_credit_amounts",
        "shipping_cost"
    )

    for field in adjustment_fields:

        if preview.get(field):

            raise HTTPException(
                status_code=409,
                detail=(
                    f"Unsupported invoice adjustment: {field}"
                )
            )

    automatic_tax = preview.get("automatic_tax") or {}

    if automatic_tax.get("enabled") is not False:

        raise HTTPException(
            status_code=409,
            detail="Invoice tax configuration mismatch."
        )

    if preview.get("collection_method") != "charge_automatically":

        raise HTTPException(
            status_code=409,
            detail="Invoice collection method mismatch."
        )


    # ── Require Exactly One Invoice Line ────────────

    lines = preview.get("lines") or {}
    data = lines.get("data") or []

    if lines.get("has_more") is not False or len(data) != 1:

        raise HTTPException(
            status_code=409,
            detail="Invoice contains unexpected line items."
        )

    line = data[0]

    verify_sandbox_resource(line)


    # ── Verify Authorized Stripe Price ──────────────

    pricing = line.get("pricing") or {}
    price_details = pricing.get("price_details") or {}

    line_price_id = get_stripe_object_id(
        price_details.get("price")
    )

    if line_price_id != change["target_stripe_price_id"]:

        raise HTTPException(
            status_code=409,
            detail="Invoice preview price mismatch."
        )


    # ── Verify Existing Subscription Item ───────────

    parent = line.get("parent") or {}

    details = parent.get(
        "subscription_item_details"
    ) or {}

    if parent.get("type") != "subscription_item_details":

        raise HTTPException(
            status_code=409,
            detail="Invalid invoice line source."
        )

    if get_stripe_object_id(
        details.get("subscription_item")
    ) != configuration["stripe_subscription_item_id"]:

        raise HTTPException(
            status_code=409,
            detail="Invoice subscription item mismatch."
        )


    # ── Reject Prorated Charges ─────────────────────

    if details.get("proration") is not False:

        raise HTTPException(
            status_code=409,
            detail="Prorated charges are not permitted."
        )


    # ── Verify Invoice Line Amount ──────────────────

    if (
        type(line.get("quantity")) is not int
        or line["quantity"] != 1
        or type(line.get("amount")) is not int
        or line["amount"] != expected_amount
        or line.get("currency") != expected_currency
    ):

        raise HTTPException(
            status_code=409,
            detail="Invoice line amount mismatch."
        )


    # ── Reject Line-Level Adjustments ───────────────

    for field in (
        "discounts",
        "discount_amounts",
        "pretax_credit_amounts",
        "taxes",
        "tax_amounts"
    ):

        if line.get(field):

            raise HTTPException(
                status_code=409,
                detail=(
                    f"Unexpected invoice line adjustment: {field}"
                )
            )


    # ── Verify New Monthly Billing Period ───────────

    period = line.get("period") or {}

    period_start = period.get("start")
    period_end = period.get("end")

    if (
        type(period_start) is not int
        or type(period_end) is not int
        or period_start <= 0
        or period_end <= period_start
    ):

        raise HTTPException(
            status_code=409,
            detail="Invalid invoice preview billing period."
        )

    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    # ── Recheck Authorization Expiration ────────────

    if (
        current_time >= change["authorization_expires_at"]
        or current_time >= change["expected_billing_period_end"]
    ):

        raise HTTPException(
            status_code=410,
            detail="Plan change authorization has expired."
        )


    # ── Require Immediate Billing Reset ─────────────

    if abs(
        period_start - int(current_time.timestamp())
    ) > 120:

        raise HTTPException(
            status_code=409,
            detail="Invoice preview does not reset billing immediately."
        )

    if not (
        28 * 86400
        <= period_end - period_start
        <= 31 * 86400
    ):

        raise HTTPException(
            status_code=409,
            detail="Unexpected monthly billing duration."
        )


    # ── Return Verified Operation Configuration ─────

    return {
        **configuration,

        "invoice_preview": {
            "preview_id": preview_id,
            "amount_due_cents": expected_amount,
            "currency": expected_currency,
            "period_start": period_start,
            "period_end": period_end,
            "verified_at": current_time,
            "proration": False,
            "line_count": 1
        }
    }

# ============================================================
# EXECUTE PREPARED IMMEDIATE PLAN CHANGE
# ============================================================

def execute_immediate_plan_change(
    operation: dict
):

    import stripe

    from datetime import datetime, timezone

    from checkout import (
        stripe_api_call,
        validate_checkout_environment
    )

    from stripe_webhook_worker import (
        verify_sandbox_resource,
        get_stripe_object_id
    )

    validate_checkout_environment()

    import os

    if os.getenv(
        "STRIPE_PLAN_CHANGE_EXECUTION_ENABLED",
        "false"
    ).lower() != "true":

        raise HTTPException(
            status_code=503,
            detail="Subscription change execution is disabled."
        )



    # ── Require Prepared Operation ──────────────────

    if operation["status"] != "processing":

        raise HTTPException(
            status_code=409,
            detail="Plan change is not prepared for execution."
        )


    # ── Verify API Version ──────────────────────────

    if (
        operation["stripe_api_version"]
            != stripe.api_version
        or stripe.api_version != "2026-12-16.endive"
    ):

        raise HTTPException(
            status_code=503,
            detail="Stripe API version mismatch."
        )


    # ── Verify Persistent Idempotency Key ────────────

    expected_key = (
        f"applyjo-plan-change-{operation['change_id']}"
    )

    if operation["stripe_operation_key"] != expected_key:

        raise HTTPException(
            status_code=409,
            detail="Invalid Stripe operation key."
        )


    # ── Require Fresh Initial Execution ──────────────

    current_time = datetime.now(timezone.utc)

    operation_age = (
        current_time
        - operation["stripe_operation_started_at"]
    ).total_seconds()

    # Allow bounded clock skew between application and database.
    if (not -2 <= operation_age <= 60
        or operation.get("authorization_expires_at") is None
        or operation.get("expected_billing_period_end") is None
        or current_time >= operation["authorization_expires_at"]
        or current_time >= operation["expected_billing_period_end"]):

        raise HTTPException(
            status_code=409,
            detail="Prepared operation requires recovery."
        )


    # ── Verify Exact Stored Request Parameters ───────

    params = operation["stripe_request_params"]

    if not isinstance(params, dict):

        raise HTTPException(
            status_code=409,
            detail="Invalid Stripe operation parameters."
        )

    if set(params) != {
        "items",
        "payment_behavior",
        "proration_behavior",
        "billing_cycle_anchor"
    }:

        raise HTTPException(
            status_code=409,
            detail="Unexpected Stripe operation parameters."
        )

    if (
        params["payment_behavior"]
            != "pending_if_incomplete"
        or params["proration_behavior"] != "none"
        or params["billing_cycle_anchor"] != {"type": "now"}
    ):

        raise HTTPException(
            status_code=409,
            detail="Invalid subscription update configuration."
        )


    # ── Verify Single Subscription Item ─────────────

    items = params["items"]

    if (
        not isinstance(items, list)
        or len(items) != 1
        or not isinstance(items[0], dict)
    ):

        raise HTTPException(
            status_code=409,
            detail="Invalid subscription items."
        )

    item = items[0]

    if (
        set(item) != {"id", "price", "quantity"}
        or not isinstance(item["id"], str)
        or not item["id"].startswith("si_")
        or not isinstance(item["price"], str)
        or not item["price"].startswith("price_")
        or type(item["quantity"]) is not int
        or item["quantity"] != 1
    ):

        raise HTTPException(
            status_code=409,
            detail="Invalid authorized subscription item."
        )


    # ── Verify Stripe Subscription Identifier ───────

    stripe_subscription_id = operation[
        "stripe_subscription_id"
    ]

    if (
        not isinstance(stripe_subscription_id, str)
        or not stripe_subscription_id.startswith("sub_")
    ):

        raise HTTPException(
            status_code=409,
            detail="Invalid Stripe subscription."
        )


    # ── Execute Authorized Stripe Modification ──────
    #
    # The preparation transaction MUST already be committed.
    #
    # Never generate another idempotency key for this change.
    #
    # An API error must leave the durable operation available
    # for investigation and recovery.

    result = stripe_api_call(
        stripe.Subscription.modify,
        stripe_subscription_id,
        **params,
        idempotency_key=operation["stripe_operation_key"]
    ).to_dict()


    # ── Verify Stripe Response Environment ──────────

    verify_sandbox_resource(result)

    if result.get("id") != stripe_subscription_id:

        raise HTTPException(
            status_code=502,
            detail="Stripe subscription response mismatch."
        )


    # ── Identify Newly Generated Invoice ─────────────

    stripe_invoice_id = get_stripe_object_id(
        result.get("latest_invoice")
    )

    if (
        not stripe_invoice_id
        or not stripe_invoice_id.startswith("in_")
        or stripe_invoice_id
            == operation["stripe_previous_invoice_id"]
    ):

        raise HTTPException(
            status_code=502,
            detail="Stripe operation invoice requires recovery."
        )


    # ── Return Internal Execution Result ─────────────

    return {
        "change_id": operation["change_id"],
        "stripe_subscription_id": stripe_subscription_id,
        "stripe_operation_key":
            operation["stripe_operation_key"],
        "stripe_invoice_id": stripe_invoice_id,
        "stripe_subscription": result
    }

# ============================================================
# RECORD PLAN CHANGE STRIPE RESULT
# ============================================================

def record_plan_change_stripe_result(
    db: Session,
    user_id: str,
    execution: dict
):

    from checkout import validate_checkout_environment

    from stripe_webhook_worker import (
        lock_checkout_user,
        retrieve_stripe_invoice,
        verify_sandbox_resource,
        verify_subscription_invoice,
        get_subscription_plan,
        get_stripe_object_id,
        get_invoice_subscription_id
    )

    validate_checkout_environment()

    schema = get_plan_change_schema()

    change_id = execution["change_id"]

    stripe_invoice_id = execution["stripe_invoice_id"]


    # ── Serialize Account Operations ────────────────

    lock_checkout_user(
        db=db,
        user_id=user_id
    )


    # ── Lock Existing Subscription ──────────────────

    subscription = db.execute(
        text(f"""

            SELECT s.*

            FROM {schema}.user_subscriptions AS s

            JOIN {schema}.subscription_plan_changes AS c

                ON c.subscription_id = s.subscription_id

            WHERE c.change_id = :change_id

            AND s.user_id = :user_id

            FOR UPDATE OF s

        """),
        {
            "change_id": change_id,
            "user_id": user_id
        }
    ).mappings().one_or_none()

    if subscription is None:

        raise HTTPException(
            status_code=404,
            detail="Authorized plan change not found."
        )


    # ── Lock Durable Operation ──────────────────────

    change = db.execute(
        text(f"""

            SELECT *

            FROM {schema}.subscription_plan_changes

            WHERE change_id = :change_id

            AND subscription_id = :subscription_id

            FOR UPDATE

        """),
        {
            "change_id": change_id,
            "subscription_id":
                subscription["subscription_id"]
        }
    ).mappings().one()


    # ── Verify Operation Identity ───────────────────

    if (
        change["change_timing"] != "immediate"
        or change["stripe_operation_key"] is None
        or change["stripe_operation_key"]
            != execution["stripe_operation_key"]
        or subscription["stripe_subscription_id"]
            != execution["stripe_subscription_id"]
        or stripe_invoice_id
            == change["stripe_previous_invoice_id"]
    ):

        raise HTTPException(
            status_code=409,
            detail="Stripe operation identity mismatch."
        )


    # ── Prevent Conflicting Invoice Associations ─────

    if change["stripe_invoice_id"] is not None:

        if change["stripe_invoice_id"] != stripe_invoice_id:

            raise HTTPException(
                status_code=409,
                detail="Conflicting plan change invoice."
            )

        if change["status"] in (
            "awaiting_payment",
            "applied"
        ):

            return {
                "change_id": change_id,
                "status": change["status"],
                "stripe_invoice_id": stripe_invoice_id,
                "reused": True
            }

        raise HTTPException(
            status_code=409,
            detail="Existing invoice requires recovery."
        )


    # ── Require Prepared Operation ──────────────────

    if change["status"] != "processing":

        raise HTTPException(
            status_code=409,
            detail="Plan change is not processing."
        )


    # ── Verify Subscription Snapshot ────────────────

    if (
        subscription["plan_id"]
            != change["from_plan_id"]
        or subscription["plan_revision"]
            != change["expected_plan_revision"]
        or subscription["billing_period_end"]
            != change["expected_billing_period_end"]
    ):

        raise HTTPException(
            status_code=409,
            detail="Subscription state requires recovery."
        )


    # ── Verify Original Stripe Operation Response ────

    response_subscription = execution[
        "stripe_subscription"
    ]

    verify_sandbox_resource(response_subscription)

    if (
        response_subscription.get("id")
            != subscription["stripe_subscription_id"]
        or get_stripe_object_id(
            response_subscription.get("customer")
        ) != subscription["stripe_customer_id"]
        or get_stripe_object_id(
            response_subscription.get("latest_invoice")
        ) != stripe_invoice_id
    ):

        raise HTTPException(
            status_code=502,
            detail="Stripe operation response mismatch."
        )


    # ── Retrieve Authoritative Stripe Invoice ────────

    invoice = retrieve_stripe_invoice(
        stripe_invoice_id
    )

    verify_sandbox_resource(invoice)


    # ── Verify Invoice Identity And Ownership ────────

    if (
        invoice.get("id") != stripe_invoice_id
        or invoice.get("billing_reason")
            != "subscription_update"
        or get_invoice_subscription_id(invoice)
            != subscription["stripe_subscription_id"]
        or get_stripe_object_id(
            invoice.get("customer")
        ) != subscription["stripe_customer_id"]
        or invoice.get("status") not in ("open", "paid", "void")
        or (invoice.get("status") == "void" and (
            type(invoice.get("amount_paid")) is not int or invoice["amount_paid"] != 0
        ))
    ):

        raise HTTPException(
            status_code=409,
            detail="Stripe invoice requires recovery."
        )


    # ── Verify Invoice Price ────────────────────────

    for field in (
        "amount_due",
        "subtotal",
        "total"
    ):

        value = invoice.get(field)

        if (
            type(value) is not int
            or value != change["expected_amount_cents"]
        ):

            raise HTTPException(
                status_code=409,
                detail="Stripe invoice amount requires recovery."
            )

    if invoice.get("currency") != change["currency"]:

        raise HTTPException(
            status_code=409,
            detail="Stripe invoice currency mismatch."
        )


    # ── Verify Target Plan Configuration ────────────

    target_plan = get_subscription_plan(
        db=db,
        plan_id=change["to_plan_id"]
    )

    if (
        target_plan["price_cents"]
            != change["expected_amount_cents"]
        or target_plan["currency"]
            != change["currency"]
        or target_plan["weekly_swipe_limit"]
            != change["new_weekly_swipe_limit"]
    ):

        raise HTTPException(
            status_code=409,
            detail="Target plan configuration mismatch."
        )


    # ── Verify Purchased Price And Billing Period ────

    stored_items = change["stripe_request_params"]["items"]

    if (
        len(stored_items) != 1
        or stored_items[0]["price"]
            != change["target_stripe_price_id"]
    ):

        raise HTTPException(
            status_code=409,
            detail="Stored Stripe operation mismatch."
        )

    invoice_ownership = {
        "subscription": response_subscription,
        "subscription_item": {
            "id": stored_items[0]["id"]
        },
        "plan": dict(target_plan),
        "allowed_billing_reasons": (
            "subscription_update",
        )
    }

    period_start, period_end = verify_subscription_invoice(
        invoice=invoice,
        ownership=invoice_ownership
    )


    # ── Verify Invoice Creation Time ────────────────

    created = invoice.get("created")

    operation_started = change[
        "stripe_operation_started_at"
    ]

    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()

    if (
        type(created) is not int
        or created < int(operation_started.timestamp())
        or created > int(current_time.timestamp())
    ):

        raise HTTPException(
            status_code=409,
            detail="Invoice creation time requires recovery."
        )

    if not (
        subscription["billing_period_start"]
        <= period_start
        < change["expected_billing_period_end"]
    ):

        raise HTTPException(
            status_code=409,
            detail="Unexpected invoice billing period."
        )


    # ── Persist Trusted Invoice Association ──────────

    recorded = db.execute(
        text(f"""

            UPDATE {schema}.subscription_plan_changes

            SET

                stripe_invoice_id = :stripe_invoice_id,

                stripe_operation_completed_at =
                    :current_time,

                status = 'awaiting_payment',

                updated_at = :current_time

            WHERE change_id = :change_id

            AND status = 'processing'

            AND stripe_invoice_id IS NULL

            AND stripe_operation_key = :operation_key

            RETURNING *

        """),
        {
            "stripe_invoice_id": stripe_invoice_id,
            "current_time": current_time,
            "change_id": change_id,
            "operation_key":
                change["stripe_operation_key"]
        }
    ).mappings().one_or_none()

    if recorded is None:

        raise HTTPException(
            status_code=409,
            detail="Unable to associate Stripe invoice."
        )

    db.flush()


    # ── Return Recorded Operation ───────────────────

    return {
        "change_id": change_id,
        "status": recorded["status"],
        "stripe_invoice_id": stripe_invoice_id,
        "invoice_status": invoice["status"],
        "reused": False
    }


# ============================================================
# CONFIRM IMMEDIATE PLAN CHANGE
# ============================================================

def confirm_immediate_plan_change(
    db: Session,
    user_id: str,
    change_id: UUID
):

    import os

    from checkout import validate_checkout_environment

    from stripe_webhook_worker import (
        lock_checkout_user
    )

    validate_checkout_environment()

    schema = get_plan_change_schema()


    # ── Serialize Account Operations ────────────────

    try:

        lock_checkout_user(
            db=db,
            user_id=user_id
        )

        existing = db.execute(
            text(f"""

                SELECT c.status

                FROM {schema}.subscription_plan_changes AS c

                JOIN {schema}.user_subscriptions AS s

                    ON s.subscription_id = c.subscription_id

                WHERE c.change_id = :change_id

                AND s.user_id = :user_id

                FOR UPDATE OF s

            """),
            {
                "change_id": change_id,
                "user_id": user_id
            }
        ).mappings().one_or_none()


        if existing is None:

            raise HTTPException(
                status_code=404,
                detail="Plan change not found."
            )


        # ── Recover Existing Operation ───────────────

        if existing["status"] != "pending":

            from immediate_plan_change_api import local_status

            recovered = local_status(db, user_id, change_id)

            db.commit()

            return recovered


        # ── Require Execution Safety Gate ────────────

        if os.getenv(
            "STRIPE_PLAN_CHANGE_EXECUTION_ENABLED",
            "false"
        ).lower() != "true":

            raise HTTPException(
                status_code=503,
                detail="Subscription change execution is disabled."
            )


        # ── Stage 1: Prepare Durable Operation ───────

        operation = prepare_immediate_plan_change(
            db=db,
            user_id=user_id,
            change_id=change_id
        )

        db.commit()

    except Exception:

        db.rollback()

        raise


    # ── Stage 2: Execute Original Stripe Operation ───

    from immediate_plan_change_api import recheck_prepared_operation

    try:
        # Durable preparation was committed above. Reacquire account/subscription/change
        # locks before the one initial external request; retain them through association.
        operation = recheck_prepared_operation(db, user_id, operation)
        execution = execute_immediate_plan_change(operation=operation)

        recorded = record_plan_change_stripe_result(
            db=db,
            user_id=user_id,
            execution=execution
        )

        db.commit()

    except Exception:

        db.rollback()

        raise


    return {
        "change_id": recorded["change_id"],
        "status": recorded["status"],
        "requires_reconciliation": True,
        "can_retry": False
    }

# ============================================================
# RECOVER DURABLE PLAN CHANGE OPERATION
# ============================================================

def recover_plan_change_operation(
    db: Session,
    user_id: str,
    change_id: UUID
):

    from checkout import validate_checkout_environment

    from stripe_webhook_worker import (
        lock_checkout_user,
        retrieve_stripe_subscription,
        retrieve_stripe_invoice,
        verify_sandbox_resource,
        get_stripe_object_id,
        get_invoice_subscription_id
    )

    validate_checkout_environment()

    schema = get_plan_change_schema()


    # ── Serialize Account Operations ────────────────

    lock_checkout_user(
        db=db,
        user_id=user_id
    )


    # ── Retrieve And Lock Subscription ──────────────

    subscription = db.execute(
        text(f"""

            SELECT s.*

            FROM {schema}.user_subscriptions AS s

            JOIN {schema}.subscription_plan_changes AS c

                ON c.subscription_id = s.subscription_id

            WHERE c.change_id = :change_id

            AND s.user_id = :user_id

            FOR UPDATE OF s

        """),
        {
            "change_id": change_id,
            "user_id": user_id
        }
    ).mappings().one_or_none()

    if subscription is None:

        raise HTTPException(
            status_code=404,
            detail="Plan change not found."
        )


    # ── Retrieve And Lock Durable Operation ─────────

    change = db.execute(
        text(f"""

            SELECT *

            FROM {schema}.subscription_plan_changes

            WHERE change_id = :change_id

            AND subscription_id = :subscription_id

            FOR UPDATE

        """),
        {
            "change_id": change_id,
            "subscription_id":
                subscription["subscription_id"]
        }
    ).mappings().one()


    # ── Return Already Applied Change ───────────────

    if change["status"] == "applied":

        return {
            "change_id": change_id,
            "status": "applied",
            "requires_recovery": False,
            "requires_reconciliation": False,
            "can_retry": False
        }


    # ── Require Supported Operation Timing ──────────

    if change["change_timing"] != "immediate":

        raise HTTPException(
            status_code=409,
            detail="Invalid immediate plan change."
        )


    # ── Return Terminal Operation State ──────────────

    if change["status"] in (
        "failed",
        "expired",
        "canceled"
    ):

        return {
            "change_id": change_id,
            "status": change["status"],
            "requires_recovery": False,
            "requires_reconciliation": False,
            "can_retry": False
        }


    # ── Verify Durable Operation Exists ──────────────

    if change["status"] == "pending":

        return {
            "change_id": change_id,
            "status": "pending",
            "requires_recovery": False,
            "requires_reconciliation": False,
            "can_retry": False
        }


    if change["status"] not in (
        "processing",
        "awaiting_payment"
    ):

        raise HTTPException(
            status_code=409,
            detail="Unsupported recovery state."
        )


    required_fields = (
        "stripe_operation_key",
        "stripe_request_params",
        "stripe_operation_started_at",
        "stripe_api_version",
        "stripe_previous_invoice_id"
    )

    for field in required_fields:

        if change[field] is None:

            raise HTTPException(
                status_code=409,
                detail="Incomplete durable Stripe operation."
            )


    expected_key = (
        f"applyjo-plan-change-{change_id}"
    )

    if change["stripe_operation_key"] != expected_key:

        raise HTTPException(
            status_code=409,
            detail="Stripe operation key mismatch."
        )


    # ── Verify Current Stripe Subscription ───────────

    stripe_subscription = retrieve_stripe_subscription(
        subscription["stripe_subscription_id"]
    )

    verify_sandbox_resource(stripe_subscription)

    if (
        stripe_subscription.get("id")
            != subscription["stripe_subscription_id"]
        or get_stripe_object_id(
            stripe_subscription.get("customer")
        ) != subscription["stripe_customer_id"]
    ):

        raise HTTPException(
            status_code=409,
            detail="Stripe subscription ownership mismatch."
        )


    # ── Recover Previously Associated Invoice ───────

    if change["stripe_invoice_id"] is not None:

        invoice = retrieve_stripe_invoice(
            change["stripe_invoice_id"]
        )

        verify_sandbox_resource(invoice)

        if (
            invoice.get("id")
                != change["stripe_invoice_id"]
            or get_invoice_subscription_id(invoice)
                != subscription["stripe_subscription_id"]
            or get_stripe_object_id(
                invoice.get("customer")
            ) != subscription["stripe_customer_id"]
            or invoice.get("billing_reason")
                != "subscription_update"
        ):

            raise HTTPException(
                status_code=409,
                detail="Associated invoice ownership mismatch."
            )


        return {
            "change_id": change_id,
            "status": change["status"],
            "invoice_status": invoice.get("status"),
            "requires_recovery":
                invoice.get("status") not in ("open", "paid"),
            "requires_reconciliation":
                invoice.get("status") == "paid",
            "can_retry": False,
            "pending_update":
                stripe_subscription.get("pending_update")
                is not None
        }


    # ── Inspect Unassociated Stripe Operation ────────

    latest_invoice_id = get_stripe_object_id(
        stripe_subscription.get("latest_invoice")
    )

    previous_invoice_id = change[
        "stripe_previous_invoice_id"
    ]

    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()

    operation_age = (
        current_time
        - change["stripe_operation_started_at"]
    ).total_seconds()


    # Never treat a matching invoice price or a changed
    # latest_invoice as sufficient proof of operation identity.

    if latest_invoice_id != previous_invoice_id:

        recovery_reason = (
            "stripe_invoice_changed_without_association"
        )

    elif stripe_subscription.get("pending_update"):

        recovery_reason = (
            "stripe_pending_update_without_association"
        )

    else:

        recovery_reason = (
            "stripe_operation_outcome_unconfirmed"
        )


    # ── Return Safe Recovery State ──────────────────

    return {
        "change_id": change_id,
        "status": "processing",
        "requires_recovery": True,
        "requires_reconciliation": False,
        "can_retry": False,
        "recovery_reason": recovery_reason,
        "operation_age_seconds": max(
            0,
            int(operation_age)
        )
    }
