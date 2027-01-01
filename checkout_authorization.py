
from uuid import UUID

from datetime import (
    datetime,
    timezone
)

from fastapi import HTTPException

from sqlalchemy.orm import Session

from database.database import (
    CheckoutAuthorizations,
    CheckoutSessions,
    CheckoutCreationAttempts
)


# ============================================================
# CHECKOUT AUTHORIZATION CONFIGURATION
# ============================================================



# ============================================================
# CURRENT UTC TIME
# ============================================================

def utc_now():

    return datetime.now(timezone.utc)


# ============================================================
# GET CURRENT CHECKOUT AUTHORIZATION
# ============================================================

def get_active_authorization(

    db: Session,

    user_id: str,

    livemode: bool

):

    return db.query(
        CheckoutAuthorizations
    ).filter(

        CheckoutAuthorizations.user_id
        == user_id,

        CheckoutAuthorizations.livemode
        == livemode,

        CheckoutAuthorizations.status
        == "active"

    ).with_for_update().one_or_none()


# ============================================================
# CLOSE CHECKOUT AUTHORIZATION
# ============================================================

def close_checkout_authorization(

    authorization,

    status: str

):

    if status not in (

        "expired",

        "completed",

        "canceled"

    ):

        raise ValueError(
            "Invalid authorization closure status"
        )

    if authorization.status != "active":

        return authorization


    now = utc_now()

    authorization.status = status

    authorization.closed_at = now

    authorization.updated_at = now

    return authorization


# ============================================================
# CHECK FOR UNRESOLVED STRIPE SESSIONS
# ============================================================

def has_unresolved_checkout(

    db: Session,

    user_id: str,

    livemode: bool

):

    open_session = db.query(
        CheckoutSessions
    ).filter(

        CheckoutSessions.user_id == user_id,

        CheckoutSessions.livemode == livemode,

        CheckoutSessions.status == "open"

    ).first()

    if open_session:

        return True


    pending_attempt = db.query(
        CheckoutCreationAttempts
    ).filter(

        CheckoutCreationAttempts.user_id
        == user_id,

        CheckoutCreationAttempts.livemode
        == livemode

    ).first()

    if pending_attempt:

        return True

    return False


# ============================================================
# CREATE OR REUSE CHECKOUT AUTHORIZATION
# ============================================================

def begin_checkout_authorization(

    db: Session,

    user_id: str,

    livemode: bool

):

    # Caller must hold the ApplyJo user row lock.

    now = utc_now()


    # ── Retrieve Existing Authorization ────────────

    authorization = get_active_authorization(

        db=db,

        user_id=user_id,

        livemode=livemode

    )


    if authorization is not None:
        return authorization

    if has_unresolved_checkout(db=db, user_id=user_id, livemode=livemode):
        raise HTTPException(status_code=409, detail="Previous checkout requires resolution")

    # ── Create New Authorization ─────────

    authorization = CheckoutAuthorizations(

        user_id=user_id,

        livemode=livemode,

        status="active",

        created_at=now,

        expires_at=None,

        updated_at=now

    )

    db.add(authorization)

    db.flush()

    return authorization


# ============================================================
# REQUIRE VALID CHECKOUT AUTHORIZATION
# ============================================================

def require_checkout_authorization(

    db: Session,

    authorization_id: UUID,

    user_id: str,

    livemode: bool

):

    # Caller must hold the ApplyJo user row lock.

    authorization = db.query(
        CheckoutAuthorizations
    ).filter(

        CheckoutAuthorizations.authorization_id
        == authorization_id,

        CheckoutAuthorizations.user_id
        == user_id,

        CheckoutAuthorizations.livemode
        == livemode

    ).with_for_update().one_or_none()


    # ── Verify Authorization Ownership ─────────────

    if authorization is None:

        raise HTTPException(

            status_code=404,

            detail="Checkout authorization not found"

        )


    # ── Verify Authorization Status ────────────────

    if authorization.status != "active":

        raise HTTPException(

            status_code=410,

            detail="Checkout authorization is closed"

        )


    return authorization


# ============================================================
# VERIFY CHECKOUT SESSION AUTHORIZATION
# ============================================================

def verify_checkout_session_authorization(

    checkout_record,

    authorization

):

    if (

        checkout_record.authorization_id
        != authorization.authorization_id

        or checkout_record.user_id
        != authorization.user_id

        or checkout_record.livemode
        != authorization.livemode

    ):

        raise HTTPException(

            status_code=409,

            detail="Checkout authorization mismatch"

        )


# ============================================================
# VERIFY CHECKOUT CREATION ATTEMPT AUTHORIZATION
# ============================================================

def verify_checkout_attempt_authorization(

    attempt,

    authorization

):

    if (

        attempt.authorization_id
        != authorization.authorization_id

        or attempt.user_id
        != authorization.user_id

        or attempt.livemode
        != authorization.livemode

    ):

        raise HTTPException(

            status_code=409,

            detail="Checkout attempt authorization mismatch"

        )


# ============================================================
# BUILD CHECKOUT AUTHORIZATION RESPONSE
# ============================================================

def build_authorization_response(

    authorization

):

    return {

        "authorization_id": str(

            authorization.authorization_id

        ),

        "status": authorization.status,

        "created_at": int(

            authorization.created_at.timestamp()

        ),

        "expires_at": None,

        "server_time": int(

            utc_now().timestamp()

        )

    }


def close_expired_session_authorization(db, record):
    """Caller holds user lock; record has authoritative expired Stripe state.
    A delayed old-session event must not close a replacement authorization.
    """
    if record.status != "expired" or record.authorization_id is None:
        return False
    if record.payment_status != "unpaid":
        raise HTTPException(status_code=409, detail="Expired checkout requires payment reconciliation")
    db.flush()
    if has_unresolved_checkout(db=db, user_id=record.user_id, livemode=record.livemode):
        return False
    # A delayed expiry from a switched plan must not close an authorization
    # belonging to a completed replacement that still awaits reconciliation.
    completed = db.query(CheckoutSessions).filter(
        CheckoutSessions.authorization_id == record.authorization_id,
        CheckoutSessions.user_id == record.user_id,
        CheckoutSessions.livemode == record.livemode,
        CheckoutSessions.status == "complete",
    ).first()
    if completed is not None:
        return False
    authorization = db.query(CheckoutAuthorizations).filter(
        CheckoutAuthorizations.authorization_id == record.authorization_id,
        CheckoutAuthorizations.user_id == record.user_id,
        CheckoutAuthorizations.livemode == record.livemode,
    ).with_for_update().one_or_none()
    if authorization is None:
        raise HTTPException(status_code=409, detail="Checkout authorization missing")
    if authorization.status != "active":
        return False
    close_checkout_authorization(authorization, "expired")
    db.flush()
    return True
