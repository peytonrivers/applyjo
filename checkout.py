import os
import logging
import stripe

from uuid import UUID
from datetime import datetime, timezone, timedelta

from dotenv import load_dotenv
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request
)
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import (
    get_checkout_user_id, FRONTEND_URL, ALLOWED_FRONTEND_ORIGINS
)
from payment_environment import (
    STRIPE_MODE, STRIPE_LIVEMODE, mode_webhook_secret, require_live_billing_schema
)

from database.database import (
    get_db,
    Users,
    CheckoutSessions,
    CheckoutCreationAttempts
)

from checkout_authorization import (
    begin_checkout_authorization,
    require_checkout_authorization,
    verify_checkout_session_authorization,
    verify_checkout_attempt_authorization,
    build_authorization_response,
    close_expired_session_authorization
)

load_dotenv()

logger = logging.getLogger(__name__)

# ==========================================
# CHECKOUT REQUEST ORIGIN PROTECTION
# ==========================================

ALLOWED_CHECKOUT_ORIGINS = ALLOWED_FRONTEND_ORIGINS


def validate_checkout_origin(request: Request):

    if request.method not in (
        "POST",
        "PUT",
        "PATCH",
        "DELETE"
    ):

        return


    origin = request.headers.get("origin")


    if origin not in ALLOWED_CHECKOUT_ORIGINS:

        raise HTTPException(

            status_code=403,

            detail="Invalid checkout request origin"

        )

router = APIRouter(

    prefix="/checkout",

    tags=["Checkout"],

    dependencies=[

        Depends(validate_checkout_origin)

    ]

)


# ==========================================
# STRIPE ENVIRONMENT CONFIGURATION
# ==========================================

if STRIPE_MODE == "test":

    stripe.api_key = os.getenv(
        "APPLYJO_PAYMENTS_TEST"
    )

    STRIPE_PUBLISHABLE_KEY = os.getenv(
        "STRIPE_PUBLISHABLE_TEST_KEY"
    )

elif STRIPE_MODE == "live":

    stripe.api_key = os.getenv(
        "APPLYJO_PAYMENTS"
    )

    STRIPE_PUBLISHABLE_KEY = os.getenv(
        "STRIPE_PUBLISHABLE_KEY"
    )

else:

    raise RuntimeError(
        "STRIPE_MODE must be either 'test' or 'live'"
    )


stripe.max_network_retries = 2


# ==========================================
# STRIPE TEST PRICE IDS
# ==========================================

STRIPE_TEST_PRICE_IDS = {
    "Starter": os.getenv("STRIPE_STARTER_TEST_ID"),
    "Pro": os.getenv("STRIPE_PRO_TEST_ID"),
    "Elite": os.getenv("STRIPE_ELITE_TEST_ID")
}


# ==========================================
# REQUEST MODELS
# ==========================================

class CheckoutRequest(BaseModel):

    plan_id: UUID

    authorization_id: UUID


# ==========================================
# BEGIN CHECKOUT AUTHORIZATION
# ==========================================

@router.post("/authorize")
def authorize_checkout(

    user_id: str = Depends(get_checkout_user_id),

    db: Session = Depends(get_db)

):

    validate_checkout_environment()

    try:

        # ── Serialize Checkout Operations ─────

        lock_checkout_user(

            db=db,

            user_id=user_id

        )


        # ── Check Existing Subscription ───────

        check_existing_subscription(

            db=db,

            user_id=user_id

        )

        check_completed_checkout(

            db=db,

            user_id=user_id

        )


        refresh_open_checkout(db, user_id)

        # ── Create Or Reuse Authorization ─────

        authorization = begin_checkout_authorization(

            db=db,

            user_id=user_id,

            livemode=STRIPE_LIVEMODE

        )


        # ── Prepare Response ──────────────────

        response = build_authorization_response(

            authorization

        )


        db.commit()

        return response


    except Exception:

        db.rollback()

        raise


# ==========================================
# RETRIEVE CHECKOUT AUTHORIZATION
# ==========================================

@router.get("/authorization/{authorization_id}")
def get_checkout_authorization(

    authorization_id: UUID,

    user_id: str = Depends(get_checkout_user_id),

    db: Session = Depends(get_db)

):

    validate_checkout_environment()

    try:

        lock_checkout_user(

            db=db,

            user_id=user_id

        )


        authorization = require_checkout_authorization(

            db=db,

            authorization_id=authorization_id,

            user_id=user_id,

            livemode=STRIPE_LIVEMODE

        )


        refresh_open_checkout(db, user_id)
        if authorization.status != "active":
            db.commit()
            raise HTTPException(status_code=410, detail="Stripe checkout expired; start checkout again")

        response = build_authorization_response(

            authorization

        )


        db.commit()

        return response


    except Exception:

        db.rollback()

        raise



# ==========================================
# VALIDATE STRIPE CONFIGURATION
# ==========================================

def validate_stripe_configuration():

    if not stripe.api_key or not STRIPE_PUBLISHABLE_KEY:

        raise HTTPException(
            status_code=503,
            detail="Stripe configuration unavailable"
        )

    if STRIPE_MODE == "test":

        if not stripe.api_key.startswith(
            ("sk_test_", "rk_test_")
        ):

            raise HTTPException(
                status_code=503,
                detail="Invalid Stripe test secret key"
            )

        if not STRIPE_PUBLISHABLE_KEY.startswith("pk_test_"):

            raise HTTPException(
                status_code=503,
                detail="Invalid Stripe test publishable key"
            )

    elif STRIPE_MODE == "live":

        if not stripe.api_key.startswith(
            ("sk_live_", "rk_live_")
        ):

            raise HTTPException(
                status_code=503,
                detail="Invalid Stripe live secret key"
            )

        if not STRIPE_PUBLISHABLE_KEY.startswith("pk_live_"):

            raise HTTPException(
                status_code=503,
                detail="Invalid Stripe live publishable key"
            )


# ==========================================
# PAYMENT ENVIRONMENT VALIDATION
# ==========================================

def validate_checkout_environment():
    validate_stripe_configuration()
    require_live_billing_schema()


# ==========================================
# STRIPE CONFIGURATION ENDPOINT
# ==========================================

@router.get("/config")
def checkout_config():

    validate_stripe_configuration()

    return {
        "publishable_key": STRIPE_PUBLISHABLE_KEY,
        "mode": STRIPE_MODE
    }


# ==========================================
# SUBSCRIPTION PLANS
# ==========================================

@router.get("/plans")
def get_checkout_plans(
    db: Session = Depends(get_db)
):

    plans = db.execute(text("""
        SELECT
            plan_id,
            plan_name,
            price_cents,
            currency,
            billing_interval,
            weekly_swipe_limit
        FROM public.subscription_plans
        WHERE is_active = true
        AND stripe_price_id IS NOT NULL
        ORDER BY price_cents
    """)).mappings().all()

    return {
        "plans": [dict(plan) for plan in plans]
    }


# ==========================================
# SELECT STRIPE PRICE ID
# ==========================================

def get_stripe_price_id(plan):

    if STRIPE_MODE == "test":

        stripe_price_id = STRIPE_TEST_PRICE_IDS.get(
            plan["plan_name"]
        )

    else:

        stripe_price_id = plan["stripe_price_id"]

    if not stripe_price_id or not stripe_price_id.startswith(
        "price_"
    ):

        raise HTTPException(
            status_code=503,
            detail="Stripe Price ID unavailable"
        )

    return stripe_price_id


# ==========================================
# TIMESTAMP CONVERSION
# ==========================================

def stripe_timestamp(timestamp):

    return datetime.fromtimestamp(
        timestamp,
        tz=timezone.utc
    )


# ==========================================
# STRIPE API ERROR HANDLING
# ==========================================

def stripe_api_call(function, *args, **kwargs):

    try:

        return function(*args, **kwargs)

    except stripe.StripeError as error:

        logger.error(
            "Stripe API failure: type=%s, code=%s, request_id=%s",
            type(error).__name__,
            getattr(error, "code", None),
            getattr(error, "request_id", None)
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to communicate with Stripe"
        ) from error


# ==========================================
# LOCK AUTHENTICATED USER
# ==========================================

def lock_checkout_user(
    db: Session,
    user_id: str
):

    user = db.query(Users).filter(
        Users.user_id == user_id
    ).with_for_update().first()

    if not user:

        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return user


# ==========================================
# CHECK EXISTING SUBSCRIPTIONS
# ==========================================


def check_existing_subscription(

    db: Session,

    user_id: str

):

    if STRIPE_MODE == "test":

        query = text("""

            SELECT subscription_id

            FROM sandbox.user_subscriptions

            WHERE user_id = :user_id

            AND status IN (

                'active',

                'trialing',

                'incomplete',

                'past_due',

                'unpaid',

                'paused'

            )

        """)

    elif STRIPE_MODE == "live":

        query = text("""

            SELECT subscription_id

            FROM public.user_subscriptions

            WHERE user_id = :user_id

            AND status IN (

                'active',

                'trialing',

                'incomplete',

                'past_due',

                'unpaid',

                'paused'

            )

        """)

    else:

        raise HTTPException(

            status_code=503,

            detail="Invalid payment environment"

        )


    existing = db.execute(

        query,

        {

            "user_id": user_id

        }

    ).first()


    if existing:

        raise HTTPException(

            status_code=409,

            detail="User already has a subscription"

        )



# ==========================================
# RETRIEVE SELECTED SUBSCRIPTION PLAN
# ==========================================

def get_selected_plan(
    db: Session,
    plan_id: UUID
):

    plan = db.execute(
        text("""
            SELECT
                plan_id,
                plan_name,
                stripe_price_id, price_cents, currency, billing_interval
            FROM public.subscription_plans
            WHERE plan_id = :plan_id
            AND is_active = true
            AND stripe_price_id IS NOT NULL
        """),
        {
            "plan_id": plan_id
        }
    ).mappings().first()

    if not plan:

        raise HTTPException(
            status_code=404,
            detail="Subscription plan not found"
        )

    return plan


# ==========================================
# BUILD STRIPE CHECKOUT PARAMETERS
# ==========================================

def build_stripe_session_params(
    user_id: str,
    email: str,
    stripe_price_id: str,
    plan_id: str
):

    return {

        "ui_mode": "elements",

        "payment_method_types": ["card"],

        "mode": "subscription",

        "customer_email": email,

        "line_items": [
            {
                "price": stripe_price_id,
                "quantity": 1
            }
        ],

        "client_reference_id": user_id,

        "metadata": {
            "user_id": user_id,
            "plan_id": plan_id
        },

        "subscription_data": {
            # Immediate-change preflight deliberately supports classic billing only.
            # Endive defaults to flexible for newly created API subscriptions.
            "billing_mode": {"type": "classic"},
            "metadata": {
                "user_id": user_id,
                "plan_id": plan_id
            }
        },

        "return_url": (
            f"{FRONTEND_URL.rstrip('/')}/checkout.html"
            "?session_id={CHECKOUT_SESSION_ID}"
        )
    }


# ==========================================
# CREATE STRIPE CHECKOUT SESSION
# ==========================================

def create_stripe_session(
    request_params: dict,
    idempotency_key: str
):

    validate_checkout_environment()
    if STRIPE_LIVEMODE:
        try:
            mode_webhook_secret()
        except ValueError as exc:
            raise HTTPException(503, str(exc)) from None

    return stripe_api_call(
        stripe.checkout.Session.create,
        **request_params,
        idempotency_key=idempotency_key
    )


# ==========================================
# RETRIEVE STRIPE CHECKOUT SESSION
# ==========================================

def retrieve_stripe_session(
    stripe_session_id: str
):

    return stripe_api_call(
        stripe.checkout.Session.retrieve,
        stripe_session_id
    )


# ==========================================
# VERIFY STRIPE SESSION OWNERSHIP
# ==========================================

def verify_stripe_session(
    stripe_session,
    user_id: str,
    plan_id: UUID
):

    metadata = (
        stripe_session.metadata.to_dict()
        if stripe_session.metadata is not None
        else {}
    )

    if (
        stripe_session.client_reference_id != user_id
        or metadata.get("user_id") != user_id
        or metadata.get("plan_id") != str(plan_id)
        or stripe_session.livemode != STRIPE_LIVEMODE
        or stripe_session.mode != "subscription"
    ):

        raise HTTPException(
            status_code=409,
            detail="Stripe session verification failed"
        )


# ==========================================
# SYNCHRONIZE SESSION WITH SUPABASE
# ==========================================

def synchronize_checkout_session(
    checkout_record,
    stripe_session
):

    verify_stripe_session(
        stripe_session=stripe_session,
        user_id=checkout_record.user_id,
        plan_id=checkout_record.plan_id
    )

    if stripe_session.id != checkout_record.stripe_session_id:
        raise HTTPException(status_code=409, detail="Stripe session ID mismatch")
    if checkout_record.status in ("complete", "expired") and stripe_session.status != checkout_record.status:
        raise HTTPException(status_code=409, detail="Terminal checkout state mismatch")

    if stripe_session.status == "expired" and (
        stripe_session.payment_status != "unpaid" or stripe_session.to_dict().get("subscription")
    ):
        raise HTTPException(status_code=409, detail="Expired checkout requires payment reconciliation")

    checkout_record.status = stripe_session.status

    checkout_record.payment_status = (
        stripe_session.payment_status
    )

    checkout_record.expires_at = stripe_timestamp(
        stripe_session.expires_at
    )

    checkout_record.updated_at = datetime.now(
        timezone.utc
    )

    if (
        stripe_session.status == "complete"
        and checkout_record.completed_at is None
    ):

        checkout_record.completed_at = datetime.now(
            timezone.utc
        )


# ==========================================
# STORE NEW CHECKOUT SESSION
# ==========================================

def store_checkout_session(

    db: Session,

    stripe_session,

    user_id: str,

    plan_id: UUID,

    authorization_id: UUID

):

    verify_stripe_session(
        stripe_session=stripe_session,
        user_id=user_id,
        plan_id=plan_id
    )

    if stripe_session.status == "expired" and (
        stripe_session.payment_status != "unpaid" or stripe_session.to_dict().get("subscription")
    ):
        raise HTTPException(status_code=409, detail="Expired checkout requires payment reconciliation")

    checkout_record = CheckoutSessions(

        stripe_session_id=stripe_session.id,

        user_id=user_id,

        plan_id=plan_id,

        status=stripe_session.status,

        authorization_id=authorization_id,

        payment_status=stripe_session.payment_status,

        livemode=stripe_session.livemode,

        created_at=stripe_timestamp(
            stripe_session.created
        ),

        expires_at=stripe_timestamp(
            stripe_session.expires_at
        ),

        completed_at=(
            datetime.now(timezone.utc)
            if stripe_session.status == "complete"
            else None
        ),

        updated_at=datetime.now(timezone.utc)
    )

    db.add(checkout_record)

    db.flush()

    return checkout_record


# ==========================================
# FIND EXISTING OPEN CHECKOUT SESSION
# ==========================================

def get_open_checkout_session(
    db: Session,
    user_id: str
):

    return db.query(CheckoutSessions).filter(

        CheckoutSessions.user_id == user_id,

        CheckoutSessions.livemode == STRIPE_LIVEMODE,

        CheckoutSessions.status == "open"

    ).first()



# ==========================================
# CHECK UNRESOLVED COMPLETED CHECKOUTS
# ==========================================

def refresh_open_checkout(db, user_id):
    """Refresh the existing open checkout before authorization/revalidation."""
    record = get_open_checkout_session(db=db, user_id=user_id)
    if record is None:
        return
    session = retrieve_stripe_session(record.stripe_session_id)
    synchronize_checkout_session(record, session)
    if session.status == "expired":
        close_expired_session_authorization(db, record)
    elif session.status == "complete":
        db.commit()
        raise HTTPException(status_code=409, detail="Checkout already completed; reconciliation required")
    elif (session.status != "open" or session.payment_status != "unpaid"
          or session.expires_at <= int(datetime.now(timezone.utc).timestamp())):
        raise HTTPException(status_code=409, detail="Checkout state requires reconciliation")


def check_completed_checkout(

    db: Session,

    user_id: str

):

    validate_checkout_environment()


    # ── Select Correct Billing Schema ─────────────

    if STRIPE_MODE == "test":

        schema = "sandbox"

    elif STRIPE_MODE == "live":

        schema = "public"

    else:

        raise HTTPException(

            status_code=503,

            detail="Invalid payment environment"

        )


    # ── Retrieve Completed Checkouts ──────────────

    completed_checkouts = db.query(

        CheckoutSessions

    ).filter(

        CheckoutSessions.user_id == user_id,

        CheckoutSessions.livemode == STRIPE_LIVEMODE,

        CheckoutSessions.status == "complete"

    ).all()


    # ── Verify Each Historical Checkout ───────────

    for checkout_record in completed_checkouts:

        stripe_session = retrieve_stripe_session(

            checkout_record.stripe_session_id

        )


        verify_stripe_session(

            stripe_session=stripe_session,

            user_id=user_id,

            plan_id=checkout_record.plan_id

        )


        session_data = stripe_session.to_dict()


        if (

            session_data.get("id")
                != checkout_record.stripe_session_id

            or session_data.get("status")
                != "complete"

        ):

            raise HTTPException(

                status_code=409,

                detail="Checkout state requires reconciliation"

            )


        stripe_subscription_id = session_data.get(

            "subscription"

        )


        if isinstance(stripe_subscription_id, dict):

            stripe_subscription_id = (

                stripe_subscription_id.get("id")

            )


        if (

            not isinstance(stripe_subscription_id, str)

            or not stripe_subscription_id.startswith("sub_")

        ):

            raise HTTPException(

                status_code=409,

                detail="Completed checkout requires payment reconciliation"

            )


        # ── Find Matching Local Subscription ──────

        subscription = db.execute(

            text(f"""

                SELECT

                    subscription_id,

                    user_id,

                    plan_id,

                    status,

                    stripe_customer_id,

                    stripe_subscription_id

                FROM {schema}.user_subscriptions

                WHERE stripe_subscription_id =
                    :stripe_subscription_id

                AND user_id = :user_id

                AND plan_id = :plan_id

            """),

            {

                "stripe_subscription_id":
                    stripe_subscription_id,

                "user_id": user_id,

                "plan_id": checkout_record.plan_id

            }

        ).mappings().one_or_none()


        # ── Block Unreconciled Checkouts ──────────

        if subscription is None:

            raise HTTPException(

                status_code=409,

                detail="Completed checkout requires payment reconciliation"

            )


        # ── Require Terminal Local Status ─────────

        if subscription["status"] not in (

            "canceled",

            "incomplete_expired"

        ):

            raise HTTPException(

                status_code=409,

                detail="Existing subscription requires resolution"

            )


        # ── Verify Authoritative Stripe Status ────

        stripe_subscription = stripe_api_call(

            stripe.Subscription.retrieve,

            stripe_subscription_id

        ).to_dict()


        metadata = stripe_subscription.get(

            "metadata"

        ) or {}


        stripe_customer_id = stripe_subscription.get(

            "customer"

        )

        if isinstance(stripe_customer_id, dict):

            stripe_customer_id = stripe_customer_id.get("id")


        checkout_customer_id = session_data.get(

            "customer"

        )

        if isinstance(checkout_customer_id, dict):

            checkout_customer_id = checkout_customer_id.get("id")


        # ── Verify Subscription Ownership ─────────

        if (

            stripe_subscription.get("id")
                != stripe_subscription_id

            or stripe_subscription.get("livemode")
                is not STRIPE_LIVEMODE

            or metadata.get("user_id")
                != user_id

            or metadata.get("plan_id")
                != str(checkout_record.plan_id)

            or not stripe_customer_id

            or stripe_customer_id
                != subscription["stripe_customer_id"]

            or stripe_customer_id
                != checkout_customer_id

        ):

            raise HTTPException(

                status_code=409,

                detail="Historical subscription verification failed"

            )


        # ── Require Verified Terminal Status ──────

        if stripe_subscription.get("status") != (

            subscription["status"]

        ):

            raise HTTPException(

                status_code=409,

                detail="Subscription status requires reconciliation"

            )


    # All historical completed checkouts are resolved.
    # The customer may proceed with a new checkout.



# ==========================================
# EXPIRE STRIPE CHECKOUT SESSION
# ==========================================

def expire_stripe_session(
    stripe_session_id: str
):

    try:

        return stripe.checkout.Session.expire(
            stripe_session_id
        )

    except stripe.InvalidRequestError:

        # The customer may have completed checkout
        # or Stripe may already have expired it.

        session = retrieve_stripe_session(
            stripe_session_id
        )

        if session.status != "open":

            return session

        raise HTTPException(
            status_code=502,
            detail="Unable to expire checkout session"
        )

    except stripe.StripeError as error:

        logger.error(
            "Stripe expiration failed: type=%s, request_id=%s",
            type(error).__name__,
            getattr(error, "request_id", None)
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to expire checkout session"
        ) from error


# ==========================================
# CREATE PENDING CHECKOUT ATTEMPT
# ==========================================

def create_checkout_attempt(

    db: Session,

    user_id: str,

    plan_id: UUID,

    request_params: dict,

    authorization_id: UUID

):

    attempt = CheckoutCreationAttempts(

        user_id=user_id,

        plan_id=plan_id,

        authorization_id=authorization_id,

        livemode=STRIPE_LIVEMODE,

        request_params=request_params
    )

    db.add(attempt)

    # Persist the idempotency information BEFORE
    # communicating with Stripe.

    db.commit()


# ==========================================
# RETRIEVE PENDING CHECKOUT ATTEMPT
# ==========================================

def get_checkout_attempt(
    db: Session,
    user_id: str
):

    return db.query(CheckoutCreationAttempts).filter(

        CheckoutCreationAttempts.user_id == user_id,

        CheckoutCreationAttempts.livemode == STRIPE_LIVEMODE

    ).first()


# ==========================================
# COMPLETE PENDING CHECKOUT ATTEMPT
# ==========================================

def complete_checkout_attempt(
    db: Session,
    attempt
):

    attempt_age = (
        datetime.now(timezone.utc)
        - attempt.created_at
    )

    # Do not retry an unresolved request indefinitely.
    # Stripe idempotency keys have a retention limit.

    if attempt_age >= timedelta(hours=23):

        raise HTTPException(
            status_code=409,
            detail="Previous checkout attempt requires reconciliation"
        )

    stripe_session = create_stripe_session(

        request_params=attempt.request_params,

        idempotency_key=f"applyjo-checkout-{attempt.attempt_id}"
    )

    # Retrieve the latest state rather than relying
    # exclusively on a cached idempotent response.

    stripe_session = retrieve_stripe_session(
        stripe_session.id
    )

    checkout_record = store_checkout_session(

        db=db,

        stripe_session=stripe_session,

        user_id=attempt.user_id,

        plan_id=attempt.plan_id,

        authorization_id=attempt.authorization_id
    )

    # The Stripe session has now been saved.
    # Remove the temporary creation attempt.

    db.delete(attempt)

    db.flush()

    return checkout_record, stripe_session


# ==========================================
# BUILD CLIENT CHECKOUT RESPONSE
# ==========================================


def build_checkout_response(

    stripe_session,

    reused: bool,

    authorization

):

    now = datetime.now(timezone.utc)


    if authorization.status != "active":
        raise HTTPException(status_code=410, detail="Checkout authorization is closed")

    # ── Verify Stripe Session ─────────────────

    if (

        stripe_session.status != "open"
        or stripe_session.payment_status != "unpaid"
        or stripe_session.expires_at <= int(now.timestamp())
        or not stripe_session.client_secret

    ):

        raise HTTPException(

            status_code=409,

            detail="Checkout session is not available"

        )


    return {

        "session_id": stripe_session.id,

        "client_secret": stripe_session.client_secret,

        "status": stripe_session.status,

        "payment_status": stripe_session.payment_status,

        "authorization_id": str(

            authorization.authorization_id

        ),

        "expires_at": stripe_session.expires_at,
        "authorization_expires_at": None,

        "stripe_expires_at": stripe_session.expires_at,

        "server_time": int(now.timestamp()),

        "reused": reused

    }

# ==========================================
# CREATE OR REUSE CHECKOUT SESSION ENDPOINT
# ==========================================

@router.post("/create-session")
def create_checkout_session(

    data: CheckoutRequest,

    user_id: str = Depends(get_checkout_user_id),

    db: Session = Depends(get_db)
):

    validate_checkout_environment()

    try:

        while True:

            # ── Serialize Checkout Operations ──

            user = lock_checkout_user(
                db=db,
                user_id=user_id
            )

            authorization = require_checkout_authorization(

                db=db,

                authorization_id=data.authorization_id,

                user_id=user_id,

                livemode=STRIPE_LIVEMODE

            )

            # ── Check Existing Subscription ────

            check_existing_subscription(
                db=db,
                user_id=user_id
            )

            check_completed_checkout(
                db=db,
                user_id=user_id
            )

            # ── Recover Pending Attempt ────────

            pending_attempt = get_checkout_attempt(
                db=db,
                user_id=user_id
            )

            if pending_attempt:

                verify_checkout_attempt_authorization(

                    attempt=pending_attempt,

                    authorization=authorization

                )

                checkout_record, stripe_session = (
                    complete_checkout_attempt(
                        db=db,
                        attempt=pending_attempt
                    )
                )

                if stripe_session.status == "complete":

                    db.commit()

                    raise HTTPException(
                        status_code=409,
                        detail="Checkout already completed"
                    )

                if stripe_session.status == "expired":
                    close_expired_session_authorization(db, checkout_record)
                    db.commit()
                    raise HTTPException(status_code=410, detail="Stripe checkout expired; start checkout again")

                if stripe_session.status != "open" or stripe_session.payment_status != "unpaid":
                    raise HTTPException(status_code=409, detail="Previous checkout requires reconciliation")

                if (
                    stripe_session.status == "open"
                    and checkout_record.plan_id == data.plan_id
                ):
                

                    response = build_checkout_response(
                        stripe_session=stripe_session,
                        reused=False,
                        authorization=authorization
                    )

                    db.commit()

                    return response

                db.commit()

                # Recover the old attempt first, then
                # evaluate the newly requested plan.

                continue

            # ── Retrieve Requested Plan ────────

            plan = get_selected_plan(
                db=db,
                plan_id=data.plan_id
            )

            stripe_price_id = get_stripe_price_id(
                plan
            )

            # ── Find Existing Open Session ─────

            existing_checkout = (
                get_open_checkout_session(
                    db=db,
                    user_id=user_id
                )
            )

            if existing_checkout:

                verify_checkout_session_authorization(

                    checkout_record=existing_checkout,

                    authorization=authorization

                )

                stripe_session = retrieve_stripe_session(
                    existing_checkout.stripe_session_id
                )

                synchronize_checkout_session(
                    checkout_record=existing_checkout,
                    stripe_session=stripe_session
                )

                # ── Session Already Completed ──

                if stripe_session.status == "complete":

                    db.commit()

                    raise HTTPException(
                        status_code=409,
                        detail="Checkout already completed"
                    )

                if stripe_session.status == "expired":
                    close_expired_session_authorization(db, existing_checkout)
                    db.commit()
                    raise HTTPException(status_code=410, detail="Stripe checkout expired; start checkout again")

                if stripe_session.status != "open" or stripe_session.payment_status != "unpaid":
                    raise HTTPException(status_code=409, detail="Previous checkout requires reconciliation")

                # ── Reuse Same Subscription Plan

                if (
                    stripe_session.status == "open"
                    and existing_checkout.plan_id == data.plan_id
                ):

                    response = build_checkout_response(
                        stripe_session=stripe_session,
                        reused=True,
                        authorization=authorization
                    )

                    db.commit()

                    return response

                # ── Expire Different Plan ──────

                if stripe_session.status == "open":

                    stripe_session = expire_stripe_session(
                        existing_checkout.stripe_session_id
                    )

                    synchronize_checkout_session(
                        checkout_record=existing_checkout,
                        stripe_session=stripe_session
                    )

                # ── Check Completion Race ──────

                if stripe_session.status == "complete":

                    db.commit()

                    raise HTTPException(
                        status_code=409,
                        detail="Previous checkout already completed"
                    )

                if stripe_session.status != "expired":

                    raise HTTPException(
                        status_code=409,
                        detail="Previous checkout could not be closed"
                    )

                db.flush()


            # Validate the live Stripe price before exposing a new payment form.
            if STRIPE_LIVEMODE:
                try:
                    mode_webhook_secret()
                except ValueError as exc:
                    raise HTTPException(503, str(exc)) from None
                price = stripe_api_call(stripe.Price.retrieve, stripe_price_id).to_dict()
                recurring = price.get("recurring") or {}
                if (price.get("id") != stripe_price_id
                    or price.get("livemode") is not STRIPE_LIVEMODE
                    or price.get("active") is not True
                    or price.get("unit_amount") != plan["price_cents"]
                    or price.get("currency") != plan["currency"]
                    or price.get("type") != "recurring"
                    or recurring.get("interval") != plan["billing_interval"]
                    or recurring.get("interval_count") != 1):
                    raise HTTPException(503, "Stripe price configuration mismatch")

            # ── Prepare New Stripe Request ─────

            request_params = build_stripe_session_params(

                user_id=str(user.user_id),

                email=user.email,

                stripe_price_id=stripe_price_id,

                plan_id=str(plan["plan_id"])
            )

            # ── Persist Pending Creation ────────

            create_checkout_attempt(

                db=db,

                user_id=user_id,

                authorization_id=authorization.authorization_id,

                plan_id=plan["plan_id"],

                request_params=request_params
            )

            # The next iteration reacquires the user
            # lock and completes the persisted attempt.

    except Exception:

        db.rollback()

        raise


# ==========================================
# RETRIEVE USER-OWNED CHECKOUT RECORD
# ==========================================

def get_owned_checkout(
    db: Session,
    user_id: str,
    stripe_session_id: str
):

    checkout_record = db.query(CheckoutSessions).filter(

        CheckoutSessions.user_id == user_id,

        CheckoutSessions.stripe_session_id == stripe_session_id,

        CheckoutSessions.livemode == STRIPE_LIVEMODE

    ).first()

    if not checkout_record:

        raise HTTPException(
            status_code=404,
            detail="Checkout session not found"
        )

    return checkout_record


# ==========================================
# RETRIEVE CHECKOUT SESSION STATUS ENDPOINT
# ==========================================

@router.get("/session/{session_id}")
def get_checkout_session(

    session_id: str,

    user_id: str = Depends(get_checkout_user_id),

    db: Session = Depends(get_db)
):

    validate_checkout_environment()

    try:

        user = lock_checkout_user(
            db=db,
            user_id=user_id
        )

        checkout_record = get_owned_checkout(
            db=db,
            user_id=user_id,
            stripe_session_id=session_id
        )

        stripe_session = retrieve_stripe_session(
            checkout_record.stripe_session_id
        )

        synchronize_checkout_session(
            checkout_record=checkout_record,
            stripe_session=stripe_session
        )

        if stripe_session.status == "expired":
            close_expired_session_authorization(db, checkout_record)

        response = {

            "session_id": stripe_session.id,

            "plan_id": str(checkout_record.plan_id),

            "status": stripe_session.status,

            "payment_status": stripe_session.payment_status,

            "expires_at": stripe_session.expires_at,

            "signup_complete": bool(user.signup_complete)

        }

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ==========================================
# EXPIRE CHECKOUT SESSION ENDPOINT
# ==========================================

@router.post("/session/{session_id}/expire")
def expire_checkout_session(

    session_id: str,

    user_id: str = Depends(get_checkout_user_id),

    db: Session = Depends(get_db)
):

    validate_checkout_environment()

    try:

        lock_checkout_user(
            db=db,
            user_id=user_id
        )

        checkout_record = get_owned_checkout(
            db=db,
            user_id=user_id,
            stripe_session_id=session_id
        )

        stripe_session = retrieve_stripe_session(
            checkout_record.stripe_session_id
        )

        synchronize_checkout_session(
            checkout_record=checkout_record,
            stripe_session=stripe_session
        )

        if stripe_session.status == "open":

            stripe_session = expire_stripe_session(
                checkout_record.stripe_session_id
            )

            synchronize_checkout_session(
                checkout_record=checkout_record,
                stripe_session=stripe_session
            )

        if stripe_session.status == "expired":
            close_expired_session_authorization(db, checkout_record)

        response = {

            "session_id": stripe_session.id,

            "status": stripe_session.status,

            "payment_status": stripe_session.payment_status
        }

        db.commit()

        if stripe_session.status == "complete":

            raise HTTPException(
                status_code=409,
                detail="Completed checkout cannot be expired"
            )

        return response

    except Exception:

        db.rollback()

        raise