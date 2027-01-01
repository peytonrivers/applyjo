
from datetime import (
    datetime,
    timedelta,
    timezone
)

from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi import HTTPException


# ============================================================
# SUBSCRIPTION CONSTANTS
# ============================================================

ACTIVE_SUBSCRIPTION_STATUSES = frozenset({

    "active"

})


# ============================================================
# CURRENT UTC TIME
# ============================================================

def utc_now() -> datetime:

    return datetime.now(timezone.utc)


# ============================================================
# CONVERT STRIPE TIMESTAMP
# ============================================================

def stripe_timestamp(
    timestamp: int | None
) -> datetime | None:

    if timestamp is None:

        return None

    return datetime.fromtimestamp(

        timestamp,

        tz=timezone.utc

    )


# ============================================================
# CALCULATE WEEKLY ALLOWANCE PERIOD
# ============================================================

def get_weekly_allowance_period(

    started_at: datetime,

    now: datetime | None = None,

    allowance_anchor_at: datetime | None = None

) -> tuple[datetime, datetime]:

    if started_at.utcoffset() is None:

        raise ValueError(
            "Subscription start must be timezone-aware"
        )


    if now is None:

        now = utc_now()


    if now.utcoffset() is None:

        raise ValueError(
            "Current time must be timezone-aware"
        )


    # ── Normalize Times To UTC ────────────────────

    started_at = started_at.astimezone(
        timezone.utc
    )

    now = now.astimezone(
        timezone.utc
    )


    if now < started_at:

        raise ValueError(
            "Subscription has not started"
        )


    # ── Determine Current Allowance Anchor ─────────

    if allowance_anchor_at is None:

        # Preserve original weekly cycle behavior.

        anchor = started_at.replace(

            hour=0,

            minute=0,

            second=0,

            microsecond=0

        )


    else:

        if allowance_anchor_at.utcoffset() is None:

            raise ValueError(
                "Allowance anchor must be timezone-aware"
            )


        anchor = allowance_anchor_at.astimezone(
            timezone.utc
        )


    if now < anchor:

        raise ValueError(
            "Allowance cycle has not started"
        )


    # ── Calculate Completed Seven-Day Periods ─────

    weekly_duration = timedelta(days=7)

    weeks_elapsed = (
        now - anchor
    ) // weekly_duration


    period_start = (

        anchor

        + weekly_duration * weeks_elapsed

    )


    period_end = (

        period_start

        + weekly_duration

    )


    return period_start, period_end

# ============================================================
# CHECK SUBSCRIPTION ELIGIBILITY
# ============================================================

def is_subscription_eligible(

    subscription,

    now: datetime | None = None

) -> bool:

    if now is None:

        now = utc_now()


    # ── Validate Current Time ─────────────────────

    if now.tzinfo is None:

        raise ValueError(

            "Current time must be timezone-aware"

        )


    # ── Require Active Subscription ───────────────

    if subscription["status"] not in (

        ACTIVE_SUBSCRIPTION_STATUSES

    ):

        return False


    # ── Retrieve Subscription Boundaries ───────────

    started_at = subscription["started_at"]

    billing_start = subscription["billing_period_start"]

    billing_end = subscription["billing_period_end"]

    paid_through = subscription["paid_through"]


    # ── Require Complete Billing Information ───────

    if any(

        value is None

        for value in (

            started_at,

            billing_start,

            billing_end,

            paid_through

        )

    ):

        return False


    # ── Validate Paid Subscription Period ─────────

    return (

        started_at <= now

        and billing_start <= now < billing_end

        and now < paid_through

    )


# ============================================================
# RETRIEVE SANDBOX SUBSCRIPTION
# ============================================================

def get_sandbox_subscription(

    db: Session,

    subscription_id

):

    result = db.execute(
        text("""

            SELECT

                s.subscription_id,

                s.user_id,

                s.plan_id,

                s.status,

                s.cancel_at_period_end,

                s.started_at,

                s.billing_period_start,

                s.billing_period_end,

                s.paid_through,

                s.allowance_anchor_at,

                s.plan_revision,

                p.weekly_swipe_limit

            FROM sandbox.user_subscriptions AS s

            JOIN public.subscription_plans AS p

                ON p.plan_id = s.plan_id

            WHERE s.subscription_id = :subscription_id

            FOR UPDATE OF s

        """),
        {

            "subscription_id": subscription_id

        }
    )


    return result.mappings().one_or_none()


# ============================================================
# VERIFY CURRENT FINANCIAL PAYMENT COVERAGE
# ============================================================

def has_sandbox_financial_coverage(

    db: Session,

    subscription_id,

    now: datetime

):


    from sqlalchemy import text as plan_change_sql

    unresolved_immediate_change = db.execute(
        plan_change_sql("""
            SELECT EXISTS (
                SELECT 1
                FROM sandbox.subscription_plan_changes
                WHERE subscription_id = :subscription_id
                AND change_timing = 'immediate'
                AND status IN (
                    'processing',
                    'awaiting_payment'
                )
            )
        """),
        {"subscription_id": subscription_id}
    ).scalar_one()

    if unresolved_immediate_change:
        return False


    eligible = db.execute(

        text("""

            SELECT EXISTS (

                SELECT 1

                FROM sandbox.payments AS p

                JOIN sandbox.user_subscriptions AS s

                    ON s.subscription_id = p.subscription_id

                    AND s.plan_revision = p.plan_revision

                WHERE p.subscription_id =
                    :subscription_id

                AND p.status = 'succeeded'

                AND p.financial_access_blocked = false

                AND p.financial_verified_at IS NOT NULL

                AND p.refunded_amount_cents = 0

                AND p.paid_at IS NOT NULL

                AND p.paid_at <= :current_time

                AND p.stripe_payment_intent_id IS NOT NULL

                AND p.stripe_charge_id IS NOT NULL

                AND p.billing_period_start <= :current_time

                AND p.billing_period_end > :current_time

            )

        """),

        {

            "subscription_id": subscription_id,

            "current_time": now

        }

    ).scalar_one()

    return eligible is True

# ============================================================
# ENSURE SANDBOX WEEKLY ALLOWANCE
# ============================================================

def ensure_sandbox_weekly_allowance(

    db: Session,

    subscription_id,

    now: datetime | None = None

):

    # ── Retrieve And Lock Subscription ─────────────

    subscription = get_sandbox_subscription(

        db=db,

        subscription_id=subscription_id

    )


    if subscription is None:

        raise ValueError(
            "Sandbox subscription does not exist"
        )


    # ── Determine Current Time After Locking ───────

    if now is None:

        now = db.execute(
            text("SELECT clock_timestamp()")
        ).scalar_one()


    # ── Verify Subscription Eligibility ────────────

    if not is_subscription_eligible(

        subscription=subscription,

        now=now

    ):

        return None


    # ── Verify Financial Payment Coverage ──────────

    if not has_sandbox_financial_coverage(

        db=db,

        subscription_id=subscription_id,

        now=now

    ):

        return None


    # ── Block Unresolved Financial Events ───────────

    if has_unresolved_sandbox_financial_events(

        db=db,

        subscription_id=subscription_id

    ):

        return None


    # ── Ensure Current Revision Allowance ──────────

    return ensure_current_revision_allowance(

        db=db,

        schema="sandbox",

        subscription=subscription,

        now=now

    )

# ============================================================
# GET OR CREATE CURRENT USER ALLOWANCE
# ============================================================

def ensure_sandbox_user_allowance(

    db: Session,

    user_id: str,

    now: datetime | None = None

):

    if now is None:

        now = utc_now()


    # ── Lock User ─────────────────────────────────

    user = db.execute(

        text("""

            SELECT user_id

            FROM public.users

            WHERE user_id = :user_id

            FOR UPDATE

        """),

        {"user_id": user_id}

    ).scalar_one_or_none()


    if user is None:

        raise ValueError(
            "User does not exist"
        )


    # ── Retrieve Active Sandbox Subscription ──────

    subscription_id = db.execute(

        text("""

            SELECT subscription_id

            FROM sandbox.user_subscriptions

            WHERE user_id = :user_id

            AND status = 'active'

            FOR UPDATE

        """),

        {"user_id": user_id}

    ).scalar_one_or_none()


    if subscription_id is None:

        return None


    # ── Ensure Current Weekly Allowance ───────────

    return ensure_sandbox_weekly_allowance(

        db=db,

        subscription_id=subscription_id,

        now=now

    )



# ============================================================
# CHECK SUBSCRIPTION-SPECIFIC FINANCIAL HOLDS
# ============================================================

def has_unresolved_sandbox_financial_events(

    db: Session,

    subscription_id

):

    from financial_service import FINANCIAL_EVENTS


    unresolved = db.execute(

        text("""

            SELECT EXISTS (

                SELECT 1

                FROM public.stripe_webhook_events AS e

                WHERE e.livemode = false

                AND e.status IN (
                    'pending',
                    'failed'
                )

                AND e.event_type = ANY(:event_types)

                AND (

                    -- Unidentified financial event.
                    -- Retain conservative sandbox hold.

                    e.financial_charge_id IS NULL

                    OR EXISTS (

                        SELECT 1

                        FROM sandbox.payments AS p

                        WHERE p.subscription_id =
                            :subscription_id

                        AND p.stripe_charge_id =
                            e.financial_charge_id

                    )

                )

            )

        """),

        {

            "subscription_id": subscription_id,

            "event_types": sorted(FINANCIAL_EVENTS)

        }

    ).scalar_one()


    return unresolved is True

# ============================================================
# VERIFY PRODUCTION FINANCIAL PAYMENT COVERAGE
# ============================================================

def has_production_financial_coverage(

    db: Session,

    subscription_id,

    now: datetime

):


    from sqlalchemy import text as plan_change_sql

    unresolved_immediate_change = db.execute(
        plan_change_sql("""
            SELECT EXISTS (
                SELECT 1
                FROM public.subscription_plan_changes
                WHERE subscription_id = :subscription_id
                AND change_timing = 'immediate'
                AND status IN (
                    'processing',
                    'awaiting_payment'
                )
            )
        """),
        {"subscription_id": subscription_id}
    ).scalar_one()

    if unresolved_immediate_change:
        return False


    eligible = db.execute(
        text("""

            SELECT EXISTS (

                SELECT 1

                FROM public.payments AS p

                JOIN public.user_subscriptions AS s

                    ON s.subscription_id = p.subscription_id

                    AND s.plan_revision = p.plan_revision

                WHERE p.subscription_id =
                    :subscription_id

                AND p.status = 'succeeded'

                AND p.financial_access_blocked = false

                AND p.financial_verified_at IS NOT NULL

                AND p.refunded_amount_cents = 0

                AND p.paid_at IS NOT NULL

                AND p.paid_at <= :current_time

                AND p.stripe_payment_intent_id IS NOT NULL

                AND p.stripe_charge_id IS NOT NULL

                AND p.billing_period_start <= :current_time

                AND p.billing_period_end > :current_time

            )

        """),
        {

            "subscription_id": subscription_id,

            "current_time": now

        }
    ).scalar_one()


    return eligible is True


# ============================================================
# CHECK PRODUCTION FINANCIAL HOLDS
# ============================================================

def has_unresolved_production_financial_events(

    db: Session,

    subscription_id

):

    from financial_service import FINANCIAL_EVENTS


    unresolved = db.execute(
        text("""

            SELECT EXISTS (

                SELECT 1

                FROM public.stripe_webhook_events AS e

                WHERE e.livemode = true

                AND e.status IN (
                    'pending',
                    'failed'
                )

                AND e.event_type = ANY(:event_types)

                AND (

                    e.financial_charge_id IS NULL

                    OR EXISTS (

                        SELECT 1

                        FROM public.payments AS p

                        WHERE p.subscription_id =
                            :subscription_id

                        AND p.stripe_charge_id =
                            e.financial_charge_id

                    )

                )

            )

        """),
        {

            "subscription_id": subscription_id,

            "event_types": sorted(FINANCIAL_EVENTS)

        }
    ).scalar_one()


    return unresolved is True


# ============================================================
# RETRIEVE PRODUCTION SUBSCRIPTION
# ============================================================

def get_production_subscription(

    db: Session,

    subscription_id

):

    subscription = db.execute(
        text("""

            SELECT

                s.subscription_id,

                s.user_id,

                s.plan_id,

                s.status,

                s.started_at,

                s.billing_period_start,

                s.billing_period_end,

                s.paid_through,

                s.cancel_at_period_end,

                s.canceled_at,

                s.allowance_anchor_at,

                s.plan_revision,

                p.weekly_swipe_limit

            FROM public.user_subscriptions AS s

            JOIN public.subscription_plans AS p

                ON p.plan_id = s.plan_id

            WHERE s.subscription_id = :subscription_id

            FOR UPDATE OF s

        """),
        {

            "subscription_id": subscription_id

        }
    ).mappings().one_or_none()


    if subscription is None:

        return None


    return dict(subscription)

# ============================================================
# ENSURE PRODUCTION WEEKLY APPLICATION ALLOWANCE
# ============================================================

def ensure_production_weekly_allowance(

    db: Session,

    subscription_id,

    now: datetime | None = None

):

    # ── Retrieve And Lock Subscription ─────────────

    subscription = get_production_subscription(

        db=db,

        subscription_id=subscription_id

    )


    if subscription is None:

        raise ValueError(
            "Production subscription does not exist."
        )


    # ── Determine Current Time After Locking ───────

    if now is None:

        now = db.execute(
            text("SELECT clock_timestamp()")
        ).scalar_one()


    # ── Verify Subscription Eligibility ────────────

    if not is_subscription_eligible(

        subscription=subscription,

        now=now

    ):

        return None


    # ── Verify Financial Payment Coverage ──────────

    if not has_production_financial_coverage(

        db=db,

        subscription_id=subscription_id,

        now=now

    ):

        return None


    # ── Verify Financial Holds ────────────────────

    if has_unresolved_production_financial_events(

        db=db,

        subscription_id=subscription_id

    ):

        return None


    # ── Ensure Current Revision Allowance ──────────

    return ensure_current_revision_allowance(

        db=db,

        schema="public",

        subscription=subscription,

        now=now

    )

# ============================================================
# ENSURE PRODUCTION USER APPLICATION ALLOWANCE
# ============================================================

def ensure_production_user_allowance(

    db: Session,

    user_id: str,

    now: datetime | None = None

):

    # ── Retrieve And Lock User ─────────────────────

    user = db.execute(
        text("""

            SELECT user_id

            FROM public.users

            WHERE user_id = :user_id

            FOR UPDATE

        """),
        {

            "user_id": user_id

        }
    ).scalar_one_or_none()


    if user is None:

        raise ValueError(
            "User does not exist."
        )


    # ── Retrieve Active Production Subscription ─────

    subscription_id = db.execute(
        text("""

            SELECT subscription_id

            FROM public.user_subscriptions

            WHERE user_id = :user_id

            AND status = 'active'

            FOR UPDATE

        """),
        {

            "user_id": user_id

        }
    ).scalar_one_or_none()


    if subscription_id is None:

        return None


    # ── Determine Current Time After Locking ────────

    if now is None:

        now = db.execute(
            text("SELECT clock_timestamp()")
        ).scalar_one()


    # ── Retrieve Eligible Weekly Allowance ─────────

    return ensure_production_weekly_allowance(

        db=db,

        subscription_id=subscription_id,

        now=now

    )


# ============================================================
# CONSUME PRODUCTION APPLICATION CREDIT
# ============================================================

def consume_production_application_credit(

    db: Session,

    user_id: str

):

    # ── Retrieve Financially Eligible Allowance ────

    allowance = ensure_production_user_allowance(

        db=db,

        user_id=user_id

    )


    if allowance is None:

        return {

            "consumed": False,

            "reason": "subscription_ineligible",

            "allowance_id": None,

            "remaining_swipes": 0

        }


    # ── Atomically Consume One Credit ──────────────

    updated = db.execute(
        text("""

            UPDATE public.user_application_allowances AS a

            SET

                swipes_used = a.swipes_used + 1,

                updated_at = clock_timestamp()

            FROM public.user_subscriptions AS s

            WHERE a.allowance_id = :allowance_id

            AND s.subscription_id = a.subscription_id

            AND s.user_id = :user_id

            AND s.status = 'active'

            AND a.plan_revision = s.plan_revision

            AND a.retired_at IS NULL

            AND a.period_start <= clock_timestamp()

            AND a.period_end > clock_timestamp()

            AND s.billing_period_start
                <= clock_timestamp()

            AND s.billing_period_end
                > clock_timestamp()

            AND s.paid_through > clock_timestamp()

            AND NOT EXISTS (

                SELECT 1

                FROM public.subscription_plan_changes AS pc

                WHERE pc.subscription_id = s.subscription_id

                AND pc.change_timing = 'immediate'

                AND pc.status IN (

                    'processing',

                    'awaiting_payment'

                )

            )


            AND a.swipes_used < (

                a.weekly_swipe_limit

                + a.swipes_refunded

            )

            RETURNING

                a.allowance_id,

                a.weekly_swipe_limit,

                a.swipes_used,

                a.swipes_refunded,

                GREATEST(

                    a.weekly_swipe_limit

                    + a.swipes_refunded

                    - a.swipes_used,

                    0

                ) AS remaining_swipes

        """),
        {

            "allowance_id": allowance["allowance_id"],

            "user_id": user_id

        }
    ).mappings().one_or_none()


    if updated is None:

        return {

            "consumed": False,

            "reason": "allowance_exhausted_or_expired",

            "allowance_id": allowance["allowance_id"],

            "remaining_swipes": 0

        }


    return {

        "consumed": True,

        "reason": None,

        "allowance_id": updated["allowance_id"],

        "weekly_swipe_limit": updated["weekly_swipe_limit"],

        "swipes_used": updated["swipes_used"],

        "swipes_refunded": updated["swipes_refunded"],

        "remaining_swipes": updated["remaining_swipes"]

    }

# ============================================================
# VERIFY PRODUCTION APPLICATION WORKER ELIGIBILITY
# ============================================================

def is_production_worker_eligible(

    db: Session,

    user_id: str,

    allowance_id,

    now: datetime | None = None

):

    # ── Require Originally Funded Application ──────

    if allowance_id is None:

        return False


    # ── Retrieve Original Subscription ──────────────

    subscription_id = db.execute(
        text("""

            SELECT s.subscription_id

            FROM public.user_application_allowances AS a

            JOIN public.user_subscriptions AS s

                ON s.subscription_id = a.subscription_id

            WHERE a.allowance_id = :allowance_id

            AND s.user_id = :user_id

            AND s.status = 'active'

            AND a.swipes_used > 0

            FOR UPDATE OF s

        """),
        {

            "allowance_id": allowance_id,

            "user_id": user_id

        }
    ).scalar_one_or_none()


    if subscription_id is None:

        return False


    # ── Retrieve And Lock Subscription ──────────────

    subscription = get_production_subscription(

        db=db,

        subscription_id=subscription_id

    )


    if subscription is None:

        return False


    # ── Retrieve Current Database Time ──────────────

    if now is None:

        now = db.execute(
            text("SELECT clock_timestamp()")
        ).scalar_one()


    # ── Verify Subscription Eligibility ─────────────

    if not is_subscription_eligible(

        subscription=subscription,

        now=now

    ):

        return False


    # ── Verify Financial Payment Coverage ───────────

    if not has_production_financial_coverage(

        db=db,

        subscription_id=subscription_id,

        now=now

    ):

        return False


    # ── Verify Unresolved Financial Holds ───────────

    if has_unresolved_production_financial_events(

        db=db,

        subscription_id=subscription_id

    ):

        return False


    return True

# ============================================================
# RETRIEVE PRODUCTION APPLICATION ALLOWANCE STATUS
# ============================================================

def get_production_application_allowance(

    db: Session,

    user_id: str

):

    # ── Serialize User Operations ─────────────────

    locked_user = db.execute(
        text("""

            SELECT user_id

            FROM public.users

            WHERE user_id = :user_id

            FOR UPDATE

        """),
        {
            "user_id": user_id
        }
    ).scalar_one_or_none()


    if locked_user is None:

        raise ValueError(
            "User does not exist."
        )


    # ── Retrieve Current Or Most Recent Subscription ─

    subscription = db.execute(
        text("""

            SELECT

                s.subscription_id,

                s.status,

                s.started_at,

                s.plan_revision,

                s.billing_period_start,

                s.billing_period_end,

                s.paid_through,

                s.cancel_at_period_end,

                p.weekly_swipe_limit

            FROM public.user_subscriptions AS s

            JOIN public.subscription_plans AS p

                ON p.plan_id = s.plan_id

            WHERE s.user_id = :user_id

            ORDER BY

                CASE

                    WHEN s.status = 'active'
                        THEN 0

                    WHEN s.status IN (
                        'past_due',
                        'unpaid',
                        'incomplete',
                        'paused',
                        'trialing'
                    )
                        THEN 1

                    ELSE 2

                END,

                s.created_at DESC,

                s.subscription_id DESC

            LIMIT 1

            FOR UPDATE OF s

        """),
        {
            "user_id": user_id
        }
    ).mappings().one_or_none()


    # ── Handle Users Without Subscriptions ─────────

    if subscription is None:

        return {

            "eligible": False,

            "can_apply": False,

            "subscription_status": None,

            "weekly_swipe_limit": 0,

            "swipes_used": 0,

            "swipes_refunded": 0,

            "remaining_swipes": 0,

            "available_swipes": 0,

            "period_start": None,

            "period_end": None,

            "financial_access_blocked": True,

            "reason": "no_subscription"

        }


    # ── Retrieve Actual Database Time ─────────────

    current_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    subscription_id = subscription["subscription_id"]


    # ── Verify Eligibility And Ensure Allowance ────

    allowance = ensure_production_weekly_allowance(

        db=db,

        subscription_id=subscription_id,

        now=current_time

    )


    eligible = allowance is not None


    # ── Retrieve Frozen Allowance If Ineligible ─────

    if not eligible:

        allowance = db.execute(
            text("""

                SELECT

                    allowance_id,

                    subscription_id,

                    period_start,

                    period_end,

                    weekly_swipe_limit,

                    swipes_used,

                    swipes_refunded,

                    GREATEST(

                        weekly_swipe_limit

                        + swipes_refunded

                        - swipes_used,

                        0

                    ) AS remaining_swipes

                FROM public.user_application_allowances

                WHERE subscription_id = :subscription_id

                AND plan_revision = :plan_revision

                AND retired_at IS NULL

                AND period_start <= :current_time

                AND period_end > :current_time

                FOR UPDATE

            """),
            {

                "subscription_id": subscription_id,

                "current_time": current_time,

                "plan_revision": subscription["plan_revision"]

            }
        ).mappings().one_or_none()


    # ── Handle Missing Current Weekly Allowance ─────

    if allowance is None:

        return {

            "eligible": False,

            "can_apply": False,

            "subscription_status":
                subscription["status"],

            "weekly_swipe_limit":
                subscription["weekly_swipe_limit"],

            "swipes_used": 0,

            "swipes_refunded": 0,

            "remaining_swipes": 0,

            "available_swipes": 0,

            "period_start": None,

            "period_end": None,

            "financial_access_blocked": True,

            "reason": "subscription_ineligible"

        }


    # ── Calculate Recorded And Spendable Balance ───

    remaining_swipes = allowance["remaining_swipes"]


    available_swipes = (

        remaining_swipes

        if eligible

        else 0

    )


    can_apply = (

        eligible

        and available_swipes > 0

    )


    # ── Determine Allowance Status ─────────────────

    if not eligible:

        reason = "subscription_ineligible"

    elif available_swipes <= 0:

        reason = "allowance_exhausted"

    else:

        reason = None


    # ── Return Production Allowance Status ─────────

    return {

        "eligible": eligible,

        "can_apply": can_apply,

        "subscription_status":
            subscription["status"],

        "weekly_swipe_limit":
            allowance["weekly_swipe_limit"],

        "swipes_used":
            allowance["swipes_used"],

        "swipes_refunded":
            allowance["swipes_refunded"],

        "remaining_swipes":
            remaining_swipes,

        "available_swipes":
            available_swipes,

        "period_start":
            allowance["period_start"],

        "period_end":
            allowance["period_end"],

        "financial_access_blocked":
            not eligible,

        "reason": reason

    }

# ============================================================
# GET SETTINGS SUBSCRIPTION INFORMATION
# ============================================================

def get_settings_subscription_information(

    db: Session,

    user_id: str

):

    # Local import avoids circular dependencies.

    from account_service import (
        get_account_routing_state
    )


    # ── Retrieve Verified Account State ────────────

    account = get_account_routing_state(

        db=db,

        user_id=user_id

    )


    # ── Require Completed Registration ─────────────

    if not account["signup_complete"]:

        raise HTTPException(

            status_code=403,

            detail="Complete registration first."

        )


    # ── Retrieve Available Subscription Plans ──────

    plans = db.execute(
        text("""

            SELECT

                plan_id,

                plan_name,

                price_cents,

                currency,

                billing_interval,

                weekly_swipe_limit

            FROM public.subscription_plans

            WHERE is_active = true

            ORDER BY price_cents ASC

        """)
    ).mappings().all()


    subscription = account["subscription"]

    current_subscription = None

    allowance = None


    # ── Retrieve Current Subscription ──────────────

    if subscription is not None:

        current_subscription = {

            "subscription_id":
                subscription["subscription_id"],

            "plan_id":
                subscription["plan_id"],

            "plan_name":
                subscription["plan_name"],

            "status":
                subscription["status"],

            "billing_period_start":
                subscription["billing_period_start"],

            "billing_period_end":
                subscription["billing_period_end"],

            "cancel_at_period_end":
                subscription["cancel_at_period_end"],

            "weekly_swipe_limit":
                subscription["weekly_swipe_limit"]

        }


        # ── Select Approved Database Schema ─────────

        schema = (

            "public"

            if account["livemode"]

            else "sandbox"

        )


        # ── Retrieve Existing Weekly Allowance ──────

        allowance_record = db.execute(
            text(f"""

                SELECT

                    allowance_id,

                    period_start,

                    period_end,

                    weekly_swipe_limit,

                    swipes_used,

                    swipes_refunded,

                    GREATEST(

                        weekly_swipe_limit
                        + swipes_refunded
                        - swipes_used,

                        0

                    ) AS remaining_swipes

                FROM {schema}.user_application_allowances AS a

                WHERE a.subscription_id = :subscription_id

                AND a.retired_at IS NULL

                AND a.plan_revision = (

                    SELECT s.plan_revision

                    FROM {schema}.user_subscriptions AS s

                    WHERE s.subscription_id = a.subscription_id

                )

                AND period_start <= clock_timestamp()

                AND period_end > clock_timestamp()

            """),
            {

                "subscription_id":
                    subscription["subscription_id"]

            }
        ).mappings().one_or_none()


        if allowance_record is not None:

            allowance = dict(allowance_record)


            allowance["available_swipes"] = (

                allowance["remaining_swipes"]

                if account["financially_eligible"]

                else 0

            )


    # ── Return Verified Subscription Information ───

    return {

        "current_subscription":
            current_subscription,

        "available_plans":
            [dict(plan) for plan in plans],

        "allowance":
            allowance,

        "financially_eligible":
            account["financially_eligible"],

        "checkout_pending":
            account["checkout_pending"],

        "livemode":
            account["livemode"]

    }


# ============================================================
# CREATE OR RETRIEVE CURRENT PLAN REVISION ALLOWANCE
# ============================================================

def ensure_current_revision_allowance(

    db: Session,

    schema: str,

    subscription,

    now: datetime

):

    # ── Restrict Database Schema ──────────────────

    if schema not in ("sandbox", "public"):

        raise ValueError(
            "Invalid allowance database schema"
        )


    subscription_id = subscription[
        "subscription_id"
    ]

    plan_revision = subscription[
        "plan_revision"
    ]

    weekly_swipe_limit = subscription[
        "weekly_swipe_limit"
    ]


    # ── Calculate Current Weekly Period ───────────

    period_start, period_end = (

        get_weekly_allowance_period(

            started_at=subscription["started_at"],

            now=now,

            allowance_anchor_at=subscription[
                "allowance_anchor_at"
            ]

        )

    )


    # ── Create Current Revision Allowance ──────────

    db.execute(
        text(f"""

            INSERT INTO
                {schema}.user_application_allowances (

                    subscription_id,

                    plan_revision,

                    period_start,

                    period_end,

                    weekly_swipe_limit,

                    swipes_used,

                    swipes_refunded

                )

            VALUES (

                :subscription_id,

                :plan_revision,

                :period_start,

                :period_end,

                :weekly_swipe_limit,

                0,

                0

            )

            ON CONFLICT (

                subscription_id,

                plan_revision,

                period_start

            )

            DO NOTHING

        """),
        {

            "subscription_id": subscription_id,

            "plan_revision": plan_revision,

            "period_start": period_start,

            "period_end": period_end,

            "weekly_swipe_limit": weekly_swipe_limit

        }
    )


    # ── Retrieve Current Non-Retired Allowance ─────

    allowance = db.execute(
        text(f"""

            SELECT

                allowance_id,

                subscription_id,

                plan_revision,

                period_start,

                period_end,

                retired_at,

                weekly_swipe_limit,

                swipes_used,

                swipes_refunded,

                GREATEST(

                    weekly_swipe_limit

                    + swipes_refunded

                    - swipes_used,

                    0

                ) AS remaining_swipes

            FROM {schema}.user_application_allowances

            WHERE subscription_id = :subscription_id

            AND plan_revision = :plan_revision

            AND period_start = :period_start

            AND retired_at IS NULL

            FOR UPDATE

        """),
        {

            "subscription_id": subscription_id,

            "plan_revision": plan_revision,

            "period_start": period_start

        }
    ).mappings().one_or_none()


    if allowance is None:

        raise RuntimeError(
            "Current revision allowance conflict"
        )


    if (

        allowance["weekly_swipe_limit"]
            != weekly_swipe_limit

        or allowance["period_end"]
            != period_end

    ):

        raise RuntimeError(
            "Existing allowance does not match current plan"
        )


    return dict(allowance)

# ============================================================
# CONSUME SANDBOX APPLICATION CREDIT
# ============================================================

def consume_sandbox_application_credit(

    db: Session,

    user_id: str,

    now: datetime | None = None

):

    from checkout import validate_checkout_environment

    validate_checkout_environment()


    # ── Retrieve Financially Eligible Allowance ────

    allowance = ensure_sandbox_user_allowance(

        db=db,

        user_id=user_id,

        now=now

    )


    if allowance is None:

        return {

            "success": False,

            "reason": "subscription_ineligible",

            "allowance_id": None,

            "remaining_swipes": 0

        }


    # ── Atomically Consume One Application Credit ──

    updated = db.execute(
        text("""

            UPDATE sandbox.user_application_allowances AS a

            SET

                swipes_used = a.swipes_used + 1,

                updated_at = clock_timestamp()

            FROM sandbox.user_subscriptions AS s

            WHERE a.allowance_id = :allowance_id

            AND s.subscription_id = a.subscription_id

            AND s.user_id = :user_id

            AND s.status = 'active'

            AND a.plan_revision = s.plan_revision

            AND a.retired_at IS NULL

            AND a.period_start <= clock_timestamp()

            AND a.period_end > clock_timestamp()

            AND s.billing_period_start
                <= clock_timestamp()

            AND s.billing_period_end
                > clock_timestamp()

            AND s.paid_through > clock_timestamp()

            AND NOT EXISTS (

                SELECT 1

                FROM sandbox.subscription_plan_changes AS pc

                WHERE pc.subscription_id = s.subscription_id

                AND pc.change_timing = 'immediate'

                AND pc.status IN (

                    'processing',

                    'awaiting_payment'

                )

            )


            AND a.swipes_used < (

                a.weekly_swipe_limit

                + a.swipes_refunded

            )

            RETURNING

                a.allowance_id,

                a.weekly_swipe_limit,

                a.swipes_used,

                a.swipes_refunded,

                GREATEST(

                    a.weekly_swipe_limit

                    + a.swipes_refunded

                    - a.swipes_used,

                    0

                ) AS remaining_swipes

        """),
        {

            "allowance_id": allowance["allowance_id"],

            "user_id": user_id

        }
    ).mappings().one_or_none()


    # ── Handle Unavailable Application Credit ───────

    if updated is None:

        return {

            "success": False,

            "reason": "allowance_exhausted",

            "allowance_id": allowance["allowance_id"],

            "remaining_swipes": 0

        }


    # ── Return Updated Allowance ───────────────────

    return {

        "success": True,

        "reason": None,

        "allowance_id": updated["allowance_id"],

        "weekly_swipe_limit": updated["weekly_swipe_limit"],

        "swipes_used": updated["swipes_used"],

        "swipes_refunded": updated["swipes_refunded"],

        "remaining_swipes": updated["remaining_swipes"]

    }


# Shared billing workers select the existing mode-specific financial functions.
def ensure_mode_weekly_allowance(*args, **kwargs):
    from payment_environment import STRIPE_LIVEMODE
    fn = ensure_production_weekly_allowance if STRIPE_LIVEMODE else ensure_sandbox_weekly_allowance
    return fn(*args, **kwargs)


def has_mode_financial_coverage(*args, **kwargs):
    from payment_environment import STRIPE_LIVEMODE
    fn = has_production_financial_coverage if STRIPE_LIVEMODE else has_sandbox_financial_coverage
    return fn(*args, **kwargs)


def has_unresolved_mode_financial_events(*args, **kwargs):
    from payment_environment import STRIPE_LIVEMODE
    fn = has_unresolved_production_financial_events if STRIPE_LIVEMODE else has_unresolved_sandbox_financial_events
    return fn(*args, **kwargs)
