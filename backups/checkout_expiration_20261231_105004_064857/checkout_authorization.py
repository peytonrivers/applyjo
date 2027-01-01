
from uuid import UUID

from datetime import (
    datetime,
    timezone,
    timedelta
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

CHECKOUT_AUTHORIZATION_DURATION = timedelta(
    minutes=30
)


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


    # ── Reuse Unexpired Authorization ─────────────

    if authorization is not None:

        if authorization.expires_at > now:

            return authorization


    # ── Prevent Unresolved Checkout Replacement ───

    if has_unresolved_checkout(

        db=db,

        user_id=user_id,

        livemode=livemode

    ):

        raise HTTPException(

            status_code=409,

            detail=(
                "Previous checkout requires resolution"
            )

        )


    # ── Close Expired Authorization ────────────────

    if authorization is not None:

        close_checkout_authorization(

            authorization=authorization,

            status="expired"

        )

        db.flush()


    # ── Create New 30-Minute Authorization ─────────

    authorization = CheckoutAuthorizations(

        user_id=user_id,

        livemode=livemode,

        status="active",

        created_at=now,

        expires_at=(
            now + CHECKOUT_AUTHORIZATION_DURATION
        ),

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


    # ── Verify Absolute Expiration ─────────────────

    if authorization.expires_at <= utc_now():

        raise HTTPException(

            status_code=410,

            detail="Checkout authorization has expired"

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

        "expires_at": int(

            authorization.expires_at.timestamp()

        ),

        "server_time": int(

            utc_now().timestamp()

        )

    }
