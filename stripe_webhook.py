
import os
import logging
import stripe

from datetime import datetime, timezone
from dotenv import load_dotenv

from fastapi import (
    APIRouter,
    Depends,
    Request,
    HTTPException
)

from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from starlette.concurrency import run_in_threadpool

from database.database import (
    get_db,
    StripeWebhookEvents
)

from financial_service import (
    FINANCIAL_EVENTS,
    extract_financial_event_charge_id
)

load_dotenv()

router = APIRouter()

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════
# WEBHOOK CONFIGURATION
# ══════════════════════════════════════════════════

SUPPORTED_EVENTS = frozenset({
    "checkout.session.expired",

    # Checkout Events

    "customer.subscription.pending_update_applied",
    "customer.subscription.pending_update_expired",
    "invoice.voided",
    "checkout.session.completed",

    "checkout.session.async_payment_succeeded",

    "checkout.session.async_payment_failed",


    # Subscription Events

    "customer.subscription.created",

    "customer.subscription.updated",

    "customer.subscription.deleted",


    # Invoice Events

    "invoice.paid",

    "invoice.payment_failed"

})


MAX_WEBHOOK_BODY_SIZE = 1024 * 1024

SIGNATURE_TOLERANCE_SECONDS = 300


# ══════════════════════════════════════════════════
# RETRIEVE WEBHOOK SIGNING SECRET
# ══════════════════════════════════════════════════

def get_webhook_signing_secret() -> str:

    # ── Check Whether Webhooks Are Enabled ─────────

    enabled = os.getenv(
        "STRIPE_WEBHOOK_ENABLED",
        "false"
    ).strip().lower() == "true"

    if not enabled:

        raise HTTPException(
            status_code=503,
            detail="Stripe webhooks are disabled"
        )


    # ── Retrieve Stripe Environment ───────────────

    mode = os.getenv(
        "STRIPE_MODE",
        ""
    ).strip().lower()


    # ── Restrict Processing to Sandbox ─────────────

    if mode != "test":

        raise HTTPException(
            status_code=503,
            detail="Live webhook processing is disabled"
        )


    # ── Retrieve Sandbox Signing Secret ────────────

    signing_secret = os.getenv(
        "STRIPE_WEBHOOK_TEST_SECRET",
        ""
    ).strip()


    # ── Validate Signing Secret ───────────────────

    if not signing_secret.startswith("whsec_"):

        logger.error(
            "Stripe webhook signing secret is invalid"
        )

        raise HTTPException(
            status_code=503,
            detail="Webhook configuration unavailable"
        )


    return signing_secret


# ══════════════════════════════════════════════════
# VERIFY STRIPE WEBHOOK EVENT
# ══════════════════════════════════════════════════

def verify_webhook_event(
    payload: bytes,
    signature: str,
    signing_secret: str
) -> dict:

    try:

        # ── Verify Stripe Signature ────────────────

        event = stripe.Webhook.construct_event(

            payload=payload,

            sig_header=signature,

            secret=signing_secret,

            tolerance=SIGNATURE_TOLERANCE_SECONDS

        )

    except stripe.SignatureVerificationError:

        logger.warning(
            "Invalid Stripe webhook signature"
        )

        raise HTTPException(
            status_code=400,
            detail="Invalid Stripe signature"
        )

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Invalid webhook payload"
        )


    # ── Convert Stripe Object to Dictionary ────────

    event_data = event.to_dict()


    # ── Reject Live Payment Events ─────────────────

    if event_data.get("livemode") is not False:

        raise HTTPException(
            status_code=400,
            detail="Live events are not accepted"
        )


    # ── Validate Event Identification ──────────────

    event_id = event_data.get("id")

    event_type = event_data.get("type")

    event_created = event_data.get("created")


    if (

        not isinstance(event_id, str)

        or not event_id.startswith("evt_")

        or not isinstance(event_type, str)

        or not isinstance(event_created, int)

        or event_created <= 0

    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid Stripe event information"
        )


    # ── Validate Snapshot Event Object ─────────────

    event_object = event_data.get(
        "data", {}
    ).get("object")


    if (

        not isinstance(event_object, dict)

        or not isinstance(
            event_object.get("id"),
            str
        )

        or not event_object["id"]

    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid Stripe event object"
        )


    return event_data



# ══════════════════════════════════════════════════
# REGISTER STRIPE WEBHOOK EVENT
# ══════════════════════════════════════════════════

def register_webhook_event(
    db: Session,
    event: dict
) -> bool:

    # ── Retrieve Event Information ─────────────────

    event_id = event["id"]

    event_type = event["type"]

    stripe_object = event["data"]["object"]

    stripe_object_id = stripe_object["id"]


    # ── Extract Associated Financial Charge ────────

    financial_charge_id = extract_financial_event_charge_id(

        event_type=event_type,

        stripe_object=stripe_object

    )


    # ── Determine Whether Event Is Supported ───────

    supported = event_type in (SUPPORTED_EVENTS | FINANCIAL_EVENTS)


    # ── Prepare Webhook Database Record ─────────────

    values = {

        "stripe_event_id": event_id,

        "event_type": event_type,

        "stripe_object_id": stripe_object_id,

        "financial_charge_id": financial_charge_id,

        "livemode": event["livemode"],

        "api_version": event.get("api_version"),

        "event_created_at": datetime.fromtimestamp(

            event["created"],

            tz=timezone.utc

        ),

        "status": (

            "pending"

            if supported

            else "ignored"

        ),

        "attempt_count": 0,

        "processed_at": (

            None

            if supported

            else datetime.now(timezone.utc)

        ),

        "last_error": None

    }


    # ── Insert Event Without Creating Duplicates ────

    statement = (

        insert(StripeWebhookEvents)

        .values(**values)

        .on_conflict_do_nothing(

            index_elements=[

                "stripe_event_id"

            ]

        )

        .returning(

            StripeWebhookEvents.stripe_event_id

        )

    )


    result = db.execute(statement)

    inserted_event_id = result.scalar_one_or_none()


    # ── Determine Whether Event Was Registered ─────

    return inserted_event_id is not None



# ══════════════════════════════════════════════════
# PERSIST WEBHOOK EVENT
# ══════════════════════════════════════════════════

def persist_webhook_event(
    db: Session,
    event: dict
) -> dict:

    try:

        # ── Register Verified Event ────────────────

        inserted = register_webhook_event(

            db=db,

            event=event

        )


        # ── Commit Before Acknowledging Stripe ─────

        db.commit()


    except Exception as error:

        db.rollback()

        logger.error(

            "Webhook registration failed: %s",

            type(error).__name__

        )

        raise HTTPException(

            status_code=500,

            detail="Unable to register webhook event"

        )


    # ── Handle Duplicate Webhook Delivery ──────────

    if not inserted:

        logger.info(

            "Duplicate Stripe event: %s",

            event["id"]

        )

        return {

            "received": True,

            "duplicate": True

        }


    # ── Log Successfully Registered Event ──────────

    logger.info(

        "Stripe event registered: %s | %s",

        event["id"],

        event["type"]

    )


    return {

        "received": True,

        "duplicate": False

    }


# ══════════════════════════════════════════════════
# STRIPE WEBHOOK ENDPOINT
# ══════════════════════════════════════════════════

@router.post("/stripe/webhook")
async def stripe_webhook(

    request: Request,

    db: Session = Depends(get_db)

):

    # ── Retrieve Webhook Signing Secret ────────────

    signing_secret = get_webhook_signing_secret()


    # ── Retrieve Stripe Signature Header ───────────

    signature = request.headers.get(

        "Stripe-Signature"

    )


    if not signature:

        raise HTTPException(

            status_code=400,

            detail="Stripe signature missing"

        )


    # ── Retrieve Original Request Body ─────────────

    body = bytearray()


    async for chunk in request.stream():

        if (

            len(body) + len(chunk)

            > MAX_WEBHOOK_BODY_SIZE

        ):

            raise HTTPException(

                status_code=413,

                detail="Webhook payload too large"

            )

        body.extend(chunk)


    payload = bytes(body)


    # ── Authenticate Stripe Webhook Request ─────────

    event = verify_webhook_event(

        payload=payload,

        signature=signature,

        signing_secret=signing_secret

    )


    # ── Persist Event Without Blocking Event Loop ───

    return await run_in_threadpool(

        persist_webhook_event,

        db,

        event

    )
