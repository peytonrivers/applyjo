
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from checkout import (
    lock_checkout_user,
    validate_checkout_environment,
    STRIPE_MODE
)

from subscription_service import (
    utc_now,
    ensure_sandbox_user_allowance,
    consume_sandbox_application_credit
)


# ============================================================
# VALIDATE APPLICATION ENVIRONMENT
# ============================================================

def validate_application_environment():

    validate_checkout_environment()

    if STRIPE_MODE != "test":

        raise HTTPException(
            status_code=503,
            detail="Sandbox application service unavailable."
        )


# ============================================================
# RETRIEVE CURRENT APPLICATION ALLOWANCE
# ============================================================

def get_sandbox_application_allowance(
    db: Session,
    user_id: str
):

    validate_application_environment()

    allowance = ensure_sandbox_user_allowance(
        db=db,
        user_id=user_id
    )

    if allowance is None:

        return {
            "eligible": False,
            "allowance_id": None,
            "weekly_swipe_limit": 0,
            "swipes_used": 0,
            "swipes_refunded": 0,
            "remaining_swipes": 0,
            "period_start": None,
            "period_end": None
        }

    return {
        "eligible": True,
        **dict(allowance)
    }


# ============================================================
# PROCESS SANDBOX APPLICATION SWIPE
# ============================================================

def process_sandbox_application_swipe(
    db: Session,
    user_id: str,
    job_id: UUID,
    direction: Literal["left", "right"]
):

    validate_application_environment()

    if direction not in ("left", "right"):

        raise HTTPException(
            status_code=422,
            detail="Invalid swipe direction."
        )


    # ── Serialize User Operations ─────────────────

    lock_checkout_user(
        db=db,
        user_id=user_id
    )


    # ── Lock And Validate Job ─────────────────────

    job = db.execute(
        text("""
            SELECT job_id, is_active

            FROM public.jobs

            WHERE job_id = :job_id

            FOR SHARE
        """),
        {"job_id": job_id}
    ).mappings().one_or_none()

    if job is None:

        raise HTTPException(
            status_code=404,
            detail="Job not found."
        )


    # ── Prevent Duplicate Swipes ─────────────────

    existing = db.execute(
        text("""
            SELECT status, allowance_id

            FROM sandbox.user_jobs

            WHERE user_id = :user_id

            AND job_id = :job_id
        """),
        {
            "user_id": user_id,
            "job_id": job_id
        }
    ).mappings().one_or_none()

    if existing is not None:

        return {
            "success": True,
            "already_swiped": True,
            "job_id": str(job_id),
            "status": existing["status"]
        }


    # ── Validate Active Job ───────────────────────

    if direction == "right" and not job["is_active"]:

        raise HTTPException(
            status_code=409,
            detail="This job is no longer available."
        )


    current_time = utc_now()


    # ── Left Swipe ────────────────────────────────

    if direction == "left":

        db.execute(
            text("""
                INSERT INTO sandbox.user_jobs (
                    user_id,
                    job_id,
                    status,
                    swiped_at
                )

                VALUES (
                    :user_id,
                    :job_id,
                    'swipe_rejected',
                    :swiped_at
                )
            """),
            {
                "user_id": user_id,
                "job_id": job_id,
                "swiped_at": current_time
            }
        )

        return {
            "success": True,
            "already_swiped": False,
            "job_id": str(job_id),
            "direction": "left",
            "credit_consumed": False
        }


    # ── Right Swipe: Consume Application Credit ───

    deduction = consume_sandbox_application_credit(
        db=db,
        user_id=user_id,
        now=current_time
    )

    if not deduction["success"]:

        if deduction["reason"] == "subscription_ineligible":

            raise HTTPException(
                status_code=403,
                detail="An eligible paid subscription is required."
            )

        if deduction["reason"] == "allowance_exhausted":

            raise HTTPException(
                status_code=409,
                detail="Weekly application allowance exhausted."
            )

        raise HTTPException(
            status_code=500,
            detail="Unable to consume application credit."
        )


    # ── Create Application Record ────────────────

    db.execute(
        text("""
            INSERT INTO sandbox.user_jobs (
                user_id,
                job_id,
                status,
                swiped_at,
                allowance_id
            )

            VALUES (
                :user_id,
                :job_id,
                'queued',
                :swiped_at,
                :allowance_id
            )
        """),
        {
            "user_id": user_id,
            "job_id": job_id,
            "swiped_at": current_time,
            "allowance_id": deduction["allowance_id"]
        }
    )


    # ── Insert Application Queue Record ──────────

    db.execute(
        text("""
            INSERT INTO sandbox.application_queue (
                user_id,
                job_id,
                queued_at,
                attempt_count,
                next_attempt_at
            )

            VALUES (
                :user_id,
                :job_id,
                :queued_at,
                0,
                :next_attempt_at
            )
        """),
        {
            "user_id": user_id,
            "job_id": job_id,
            "queued_at": current_time,
            "next_attempt_at": current_time
        }
    )


    # ── Return Successful Swipe ──────────────────

    return {
        "success": True,
        "already_swiped": False,
        "job_id": str(job_id),
        "direction": "right",
        "credit_consumed": True,
        "allowance_id": deduction["allowance_id"],
        "remaining_swipes": deduction["remaining_swipes"]
    }



# ============================================================
# REFUND SANDBOX APPLICATION CREDIT
# ============================================================

def refund_sandbox_application_credit(
    db: Session,
    user_id: str,
    job_id: UUID
):

    validate_application_environment()


    # ── Serialize User Operations ─────────────────

    lock_checkout_user(
        db=db,
        user_id=user_id
    )


    # ── Retrieve And Lock Application ─────────────

    application = db.execute(
        text("""
            SELECT
                user_id,
                job_id,
                status,
                allowance_id,
                refund_allowance_id,
                swipe_refunded_at

            FROM sandbox.user_jobs

            WHERE user_id = :user_id

            AND job_id = :job_id

            FOR UPDATE
        """),
        {
            "user_id": user_id,
            "job_id": job_id
        }
    ).mappings().one_or_none()


    if application is None:

        return {
            "refunded": False,
            "reason": "application_not_found"
        }


    # ── Prevent Duplicate Refunds ─────────────────

    if (

        application["swipe_refunded_at"] is not None

        or application["refund_allowance_id"] is not None

    ):

        return {
            "refunded": False,
            "reason": "already_refunded"
        }


    # ── Require Permanently Rejected Application ──

    if application["status"] != "rejected":

        return {
            "refunded": False,
            "reason": "application_not_eligible"
        }


    # ── Verify Original Allowance Exists ──────────

    allowance_id = application["allowance_id"]

    if allowance_id is None:

        return {
            "refunded": False,
            "reason": "no_original_allowance"
        }


    # ── Retrieve And Lock Original Allowance ──────

    original_allowance = db.execute(
        text("""
            SELECT
                a.allowance_id,
                a.period_start,
                a.period_end,
                a.retired_at,
                a.plan_revision,
                s.plan_revision AS current_plan_revision

            FROM sandbox.user_application_allowances AS a

            JOIN sandbox.user_subscriptions AS s

                ON s.subscription_id = a.subscription_id

            WHERE a.allowance_id = :allowance_id

            AND s.user_id = :user_id

            FOR UPDATE OF a
        """),
        {
            "allowance_id": allowance_id,
            "user_id": user_id
        }
    ).mappings().one_or_none()


    if original_allowance is None:

        raise RuntimeError(
            "Original application allowance not found."
        )


    # ── Retrieve Actual Refund Time ───────────────

    refund_time = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()


    # ── Verify Original Allowance Period ──────────

    if refund_time < original_allowance["period_start"]:

        raise RuntimeError(
            "Original allowance has not started."
        )


    if (

        original_allowance["retired_at"] is not None

        or original_allowance["plan_revision"]
            != original_allowance["current_plan_revision"]

    ):

        return {
            "refunded": False,
            "reason": "allowance_expired"
        }


    if refund_time >= original_allowance["period_end"]:

        return {
            "refunded": False,
            "reason": "allowance_expired"
        }


    # ── Verify Ownership And Refund Credit ────────

    allowance = db.execute(
        text("""
            UPDATE sandbox.user_application_allowances AS a

            SET
                swipes_refunded = a.swipes_refunded + 1,

                updated_at = :refund_time

            FROM sandbox.user_subscriptions AS s

            WHERE a.allowance_id = :allowance_id

            AND a.subscription_id = s.subscription_id

            AND s.user_id = :user_id

            AND a.retired_at IS NULL

            AND a.plan_revision = s.plan_revision

            AND a.swipes_refunded < a.swipes_used

            AND a.period_start <= :refund_time

            AND a.period_end > :refund_time

            RETURNING

                a.allowance_id,

                a.period_start,

                a.period_end,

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
            "allowance_id": allowance_id,
            "user_id": user_id,
            "refund_time": refund_time
        }
    ).mappings().one_or_none()


    if allowance is None:

        raise RuntimeError(
            "Unable to refund original application allowance."
        )


    # ── Record Application Refund ─────────────────

    result = db.execute(
        text("""
            UPDATE sandbox.user_jobs

            SET
                refund_allowance_id = :allowance_id,

                swipe_refunded_at = :refunded_at

            WHERE user_id = :user_id

            AND job_id = :job_id

            AND status = 'rejected'

            AND swipe_refunded_at IS NULL

            AND refund_allowance_id IS NULL
        """),
        {
            "allowance_id": allowance_id,
            "refunded_at": refund_time,
            "user_id": user_id,
            "job_id": job_id
        }
    )


    if result.rowcount != 1:

        raise RuntimeError(
            "Unable to record application refund."
        )


    return {
        "refunded": True,
        "reason": None,
        "refunded_allowance": dict(allowance)
    }



# ============================================================
# FINALIZE PERMANENT SANDBOX APPLICATION FAILURE
# ============================================================

def finalize_sandbox_application_failure(
    db: Session,
    user_id: str,
    job_id: UUID
):

    validate_application_environment()


    # ── Serialize User Operations ─────────────────

    lock_checkout_user(
        db=db,
        user_id=user_id
    )


    # ── Lock Job Before Application ───────────────

    job = db.execute(
        text("""
            SELECT job_id, is_active

            FROM public.jobs

            WHERE job_id = :job_id

            FOR SHARE
        """),
        {
            "job_id": job_id
        }
    ).mappings().one_or_none()


    if job is None:

        raise HTTPException(
            status_code=404,
            detail="Job not found."
        )


    # ── Lock Application ──────────────────────────

    application = db.execute(
        text("""
            SELECT
                status,
                allowance_id,
                swipe_refunded_at

            FROM sandbox.user_jobs

            WHERE user_id = :user_id

            AND job_id = :job_id

            FOR UPDATE
        """),
        {
            "user_id": user_id,
            "job_id": job_id
        }
    ).mappings().one_or_none()


    if application is None:

        raise HTTPException(
            status_code=404,
            detail="Application not found."
        )


    # ── Prevent Duplicate Finalization ────────────

    if application["status"] == "rejected":

        queue_exists = db.execute(
            text("""
                SELECT EXISTS (

                    SELECT 1

                    FROM sandbox.application_queue

                    WHERE user_id = :user_id

                    AND job_id = :job_id

                )
            """),
            {
                "user_id": user_id,
                "job_id": job_id
            }
        ).scalar_one()


        if queue_exists:

            raise RuntimeError(
                "Rejected application still has a queue entry."
            )


        return {
            "success": True,
            "already_finalized": True,
            "status": "rejected",
            "refunded": False,
            "previously_refunded": (
                application["swipe_refunded_at"] is not None
            )
        }


    # ── Protect Successfully Submitted Applications ─

    if application["status"] != "queued":

        raise HTTPException(
            status_code=409,
            detail="Application cannot be finalized."
        )


    # ── Retrieve And Lock Queue Entry ──────────────

    queue_entry = db.execute(
        text("""
            SELECT attempt_count

            FROM sandbox.application_queue

            WHERE user_id = :user_id

            AND job_id = :job_id

            FOR UPDATE
        """),
        {
            "user_id": user_id,
            "job_id": job_id
        }
    ).mappings().one_or_none()


    if queue_entry is None:

        raise RuntimeError(
            "Queued application is missing its queue entry."
        )


    # ── Verify Permanent Failure Conditions ───────

    attempts_exhausted = (
        queue_entry["attempt_count"] >= 3
    )

    job_unavailable = not job["is_active"]


    if not attempts_exhausted and not job_unavailable:

        raise HTTPException(
            status_code=409,
            detail="Application still eligible for retry."
        )


    # ── Mark Application Rejected ─────────────────

    db.execute(
        text("""
            UPDATE sandbox.user_jobs

            SET status = 'rejected'

            WHERE user_id = :user_id

            AND job_id = :job_id
        """),
        {
            "user_id": user_id,
            "job_id": job_id
        }
    )


    # ── Refund Original Application Credit ────────

    refund = refund_sandbox_application_credit(
        db=db,
        user_id=user_id,
        job_id=job_id
    )


    # ── Allow Finalization Of Expired Allowances ───

    if (

        not refund["refunded"]

        and refund.get("reason") != "allowance_expired"

    ):

        raise RuntimeError(
            "Permanent failure refund unsuccessful."
        )


    # ── Remove Application From Queue ─────────────

    result = db.execute(
        text("""
            DELETE FROM sandbox.application_queue

            WHERE user_id = :user_id

            AND job_id = :job_id
        """),
        {
            "user_id": user_id,
            "job_id": job_id
        }
    )


    if result.rowcount != 1:

        raise RuntimeError(
            "Unable to remove finalized queue entry."
        )


    return {
        "success": True,
        "already_finalized": False,
        "status": "rejected",
        "refunded": refund["refunded"],
        "refund": refund
    }
