
import time
import logging

from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session

from database.database import (
    get_db,
    CheckoutAuthorizations,
    CheckoutSessions,
    CheckoutCreationAttempts
)

from checkout import (
    STRIPE_MODE,
    STRIPE_LIVEMODE,
    validate_checkout_environment,
    lock_checkout_user,
    retrieve_stripe_session,
    synchronize_checkout_session,
    expire_stripe_session,
    complete_checkout_attempt
)

from checkout_authorization import (
    close_checkout_authorization
)


# ==========================================
# WORKER CONFIGURATION
# ==========================================

POLL_INTERVAL_SECONDS = 5

ERROR_RETRY_SECONDS = 10

logger = logging.getLogger(__name__)


# ==========================================
# VALIDATE WORKER ENVIRONMENT
# ==========================================

def validate_worker_environment():

    validate_checkout_environment()

    if STRIPE_MODE != "test" or STRIPE_LIVEMODE:

        raise RuntimeError(
            "Live checkout expiration is disabled"
        )


# ==========================================
# CURRENT UTC TIME
# ==========================================

def utc_now():

    return datetime.now(timezone.utc)


# ==========================================
# FIND AUTHORIZATIONS REQUIRING CLEANUP
# ==========================================

def get_expired_authorizations(db: Session):

    result = db.execute(

        text("""

            SELECT

                a.authorization_id,

                a.user_id

            FROM public.checkout_authorizations AS a

            WHERE a.livemode = false

            AND (

                (

                    a.status = 'active'

                    AND a.expires_at <= clock_timestamp()

                )

                OR

                (

                    a.status <> 'active'

                    AND (

                        EXISTS (

                            SELECT 1

                            FROM public.checkout_sessions AS s

                            WHERE s.authorization_id =
                                a.authorization_id

                            AND s.livemode = false

                            AND s.status = 'open'

                        )

                        OR EXISTS (

                            SELECT 1

                            FROM public.checkout_creation_attempts AS c

                            WHERE c.authorization_id =
                                a.authorization_id

                            AND c.livemode = false

                        )

                    )

                )

            )

            ORDER BY a.expires_at ASC

        """)

    )

    return [

        dict(row)

        for row in result.mappings().all()

    ]


# ==========================================
# LOCK CHECKOUT AUTHORIZATION
# ==========================================

def lock_authorization(

    db: Session,

    authorization_id,

    user_id: str

):

    return db.query(

        CheckoutAuthorizations

    ).filter(

        CheckoutAuthorizations.authorization_id
        == authorization_id,

        CheckoutAuthorizations.user_id
        == user_id,

        CheckoutAuthorizations.livemode.is_(False)

    ).with_for_update().one_or_none()


# ==========================================
# RECOVER PENDING CREATION ATTEMPT
# ==========================================

def recover_pending_attempt(

    db: Session,

    authorization

):

    attempt = db.query(

        CheckoutCreationAttempts

    ).filter(

        CheckoutCreationAttempts.authorization_id
        == authorization.authorization_id,

        CheckoutCreationAttempts.user_id
        == authorization.user_id,

        CheckoutCreationAttempts.livemode.is_(False)

    ).with_for_update().one_or_none()


    if attempt is None:

        return None


    # Recover using the original Stripe idempotency
    # key. Never return payment credentials.

    checkout_record, stripe_session = (

        complete_checkout_attempt(

            db=db,

            attempt=attempt

        )

    )


    logger.info(

        "Recovered pending checkout: %s",

        checkout_record.stripe_session_id

    )

    return checkout_record


# ==========================================
# RETRIEVE ASSOCIATED OPEN SESSIONS
# ==========================================

def get_open_authorized_sessions(

    db: Session,

    authorization

):

    return db.query(

        CheckoutSessions

    ).filter(

        CheckoutSessions.authorization_id
        == authorization.authorization_id,

        CheckoutSessions.user_id
        == authorization.user_id,

        CheckoutSessions.livemode.is_(False),

        CheckoutSessions.status == "open"

    ).with_for_update().all()


# ==========================================
# EXPIRE SINGLE STRIPE CHECKOUT SESSION
# ==========================================

def expire_authorized_session(

    checkout_record

):

    # ── Retrieve Authoritative Stripe State ──

    stripe_session = retrieve_stripe_session(

        checkout_record.stripe_session_id

    )


    # Also verifies user, plan and environment.

    synchronize_checkout_session(

        checkout_record=checkout_record,

        stripe_session=stripe_session

    )


    # ── Preserve Completed Checkout ──────────

    if stripe_session.status == "complete":

        return "complete"


    # ── Expire Open Checkout ─────────────────

    if stripe_session.status == "open":

        stripe_session = expire_stripe_session(

            checkout_record.stripe_session_id

        )

        synchronize_checkout_session(

            checkout_record=checkout_record,

            stripe_session=stripe_session

        )


    # ── Verify Final Stripe State ─────────────

    if stripe_session.status not in (

        "expired",

        "complete"

    ):

        raise RuntimeError(

            "Stripe checkout remains unresolved"

        )


    logger.info(

        "Checkout session resolved: %s status=%s",

        checkout_record.stripe_session_id,

        stripe_session.status

    )

    return stripe_session.status


# ==========================================
# CHECK FOR COMPLETED CHECKOUT
# ==========================================

def has_completed_checkout(

    db: Session,

    authorization

):

    completed = db.query(

        CheckoutSessions

    ).filter(

        CheckoutSessions.authorization_id
        == authorization.authorization_id,

        CheckoutSessions.user_id
        == authorization.user_id,

        CheckoutSessions.livemode.is_(False),

        CheckoutSessions.status == "complete"

    ).first()

    return completed is not None


# ==========================================
# PROCESS EXPIRED AUTHORIZATION
# ==========================================

def process_expired_authorization(

    db: Session,

    authorization_id,

    user_id: str

):

    validate_worker_environment()


    # ── Serialize With Checkout Endpoints ─────

    lock_checkout_user(

        db=db,

        user_id=user_id

    )


    authorization = lock_authorization(

        db=db,

        authorization_id=authorization_id,

        user_id=user_id

    )

    if authorization is None:

        return False


    # ── Preserve Valid Authorization ──────────

    if (

        authorization.status == "active"

        and authorization.expires_at > utc_now()

    ):

        return False


    # ── Recover Unresolved Checkout Attempt ──

    recover_pending_attempt(

        db=db,

        authorization=authorization

    )


    # ── Retrieve Associated Open Sessions ────

    checkout_records = get_open_authorized_sessions(

        db=db,

        authorization=authorization

    )


    # ── Expire Stripe Sessions ───────────────

    for checkout_record in checkout_records:

        expire_authorized_session(

            checkout_record

        )


    db.flush()


    # ── Determine Authorization Final State ──

    completed = has_completed_checkout(

        db=db,

        authorization=authorization

    )


    if authorization.status == "active":

        close_checkout_authorization(

            authorization=authorization,

            status=(

                "completed"

                if completed

                else "expired"

            )

        )


    db.flush()

    return True


# ==========================================
# RETRIEVE CLEANUP CANDIDATES
# ==========================================

def load_cleanup_candidates():

    db_generator = get_db()

    db = next(db_generator)

    try:

        return get_expired_authorizations(db)

    finally:

        db.rollback()

        db_generator.close()


# ==========================================
# PROCESS SINGLE CLEANUP CANDIDATE
# ==========================================

def process_cleanup_candidate(candidate):

    db_generator = get_db()

    db = next(db_generator)

    try:

        processed = process_expired_authorization(

            db=db,

            authorization_id=candidate[
                "authorization_id"
            ],

            user_id=candidate[
                "user_id"
            ]

        )

        db.commit()

        if processed:

            logger.info(

                "Authorization cleanup completed: %s",

                candidate["authorization_id"]

            )

        return processed


    except Exception as error:

        db.rollback()

        logger.error(

            "Authorization cleanup failed: %s error_type=%s",

            candidate["authorization_id"],

            type(error).__name__

        )

        return False


    finally:

        db_generator.close()


# ==========================================
# PROCESS CLEANUP CYCLE
# ==========================================

def run_cleanup_cycle():

    candidates = load_cleanup_candidates()

    processed_count = 0

    for candidate in candidates:

        if process_cleanup_candidate(candidate):

            processed_count += 1

    return processed_count


# ==========================================
# CONTINUOUS EXPIRATION WORKER
# ==========================================

def run_expiration_worker():

    validate_worker_environment()

    logger.info(

        "Checkout expiration worker started"

    )

    logger.info(

        "Stripe mode: %s",

        STRIPE_MODE

    )

    logger.info(

        "Polling interval: %s seconds",

        POLL_INTERVAL_SECONDS

    )


    while True:

        try:

            processed_count = run_cleanup_cycle()

            if processed_count:

                logger.info(

                    "Processed %s checkout authorizations",

                    processed_count

                )

            time.sleep(POLL_INTERVAL_SECONDS)


        except KeyboardInterrupt:

            raise


        except Exception as error:

            logger.error(

                "Cleanup cycle failed: error_type=%s",

                type(error).__name__

            )

            time.sleep(ERROR_RETRY_SECONDS)


# ==========================================
# WORKER ENTRY POINT
# ==========================================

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

        run_expiration_worker()

    except KeyboardInterrupt:

        logger.info(

            "Checkout expiration worker stopped"

        )
