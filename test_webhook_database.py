from applyjo_test_helpers import insert_verified_payment

import threading

from uuid import uuid4

from datetime import timedelta

from contextlib import contextmanager

from concurrent.futures import ThreadPoolExecutor

from unittest.mock import patch

from sqlalchemy import text

from database.database import (
    get_db,
    StripeWebhookEvents
)

from stripe_webhook_worker import (
    validate_worker_environment,
    get_next_webhook_event,
    process_next_webhook_event,
    utc_now,
    ReconciliationError
)

from subscription_service import (
    ensure_mode_weekly_allowance
)


# ============================================================
# TEST CONFIGURATION
# ============================================================

TEST_USER_ID = (
    "b9da5d57-e4a2-4fb7-be10-450d9bf74f9b"
)

STARTER_PLAN_ID = (
    "32f4f981-1a73-43ca-b58c-9ab5d36c63a5"
)

TEST_RUN_ID = uuid4().hex

EVENT_ID = f"evt_applyjo_test_{TEST_RUN_ID}"

PROBE_SUBSCRIPTION_ID = uuid4()

ALLOWANCE_SUBSCRIPTION_ID = uuid4()


# ============================================================
# DATABASE SESSION
# ============================================================

@contextmanager
def database_session():

    from payment_environment import STRIPE_MODE
    if STRIPE_MODE != "test":
        raise RuntimeError("Payment integration tests require STRIPE_MODE=test")

    generator = get_db()

    db = next(generator)

    try:

        yield db

    finally:

        db.rollback()

        generator.close()


# ============================================================
# CREATE ISOLATED WEBHOOK EVENT
# ============================================================

def create_test_event():

    with database_session() as db:

        event = StripeWebhookEvents(

            stripe_event_id=EVENT_ID,

            event_type="invoice.paid",

            stripe_object_id=f"in_applyjo_test_{TEST_RUN_ID}",

            livemode=False,

            event_created_at=utc_now(),

            received_at=utc_now(),

            status="pending",

            attempt_count=0,

            next_attempt_at=utc_now()

        )

        db.add(event)

        db.commit()


# ============================================================
# RETRIEVE TEST EVENT
# ============================================================

def retrieve_test_event(db):

    return db.query(

        StripeWebhookEvents

    ).filter(

        StripeWebhookEvents.stripe_event_id == EVENT_ID,

        StripeWebhookEvents.livemode.is_(False)

    ).one()


# ============================================================
# PROCESS ONLY OUR TEST EVENT
# ============================================================

def process_test_event(db, handler):

    def select_test_event(session):

        return get_next_webhook_event(

            db=session,

            stripe_event_id=EVENT_ID

        )


    with patch(

        "stripe_webhook_worker.get_next_webhook_event",

        side_effect=select_test_event

    ), patch(

        "stripe_webhook_worker.dispatch_webhook_event",

        side_effect=handler

    ):

        return process_next_webhook_event(db)


# ============================================================
# CREATE SANDBOX SUBSCRIPTION FIXTURE
# ============================================================

def insert_subscription(

    db,

    subscription_id,

    status,

    started_at,

    paid_through,

    billing_period_start,

    billing_period_end

):

    db.execute(

        text("""

            INSERT INTO sandbox.user_subscriptions (

                subscription_id,

                user_id,

                plan_id,

                status,

                cancel_at_period_end,

                stripe_customer_id,

                stripe_subscription_id,

                started_at,

                paid_through,

                billing_period_start,

                billing_period_end

            )

            VALUES (

                :subscription_id,

                :user_id,

                :plan_id,

                :status,

                false,

                :stripe_customer_id,

                :stripe_subscription_id,

                :started_at,

                :paid_through,

                :billing_period_start,

                :billing_period_end

            )

        """),

        {

            "subscription_id": subscription_id,

            "user_id": TEST_USER_ID,

            "plan_id": STARTER_PLAN_ID,

            "status": status,

            "stripe_customer_id":
                f"cus_applyjo_test_{subscription_id.hex}",

            "stripe_subscription_id":
                f"sub_applyjo_test_{subscription_id.hex}",

            "started_at": started_at,

            "paid_through": paid_through,

            "billing_period_start": billing_period_start,

            "billing_period_end": billing_period_end

        }

    )


# ============================================================
# VERIFY TEST ACCOUNT
# ============================================================

def verify_test_environment():

    from payment_environment import STRIPE_MODE
    if STRIPE_MODE != "test":
        raise RuntimeError("Payment integration tests require STRIPE_MODE=test")
    validate_worker_environment()

    with database_session() as db:

        user_exists = db.execute(

            text("""

                SELECT EXISTS (

                    SELECT 1

                    FROM public.users

                    WHERE user_id = :user_id

                )

            """),

            {"user_id": TEST_USER_ID}

        ).scalar_one()

        assert user_exists, "Test user does not exist"


        existing_subscription = db.execute(

            text("""

                SELECT EXISTS (

                    SELECT 1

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

                )

            """),

            {"user_id": TEST_USER_ID}

        ).scalar_one()


        assert not existing_subscription, (

            "Test user already has a sandbox subscription"

        )


        weekly_limit = db.execute(

            text("""

                SELECT weekly_swipe_limit

                FROM public.subscription_plans

                WHERE plan_id = :plan_id

            """),

            {"plan_id": STARTER_PLAN_ID}

        ).scalar_one()

        assert weekly_limit == 50


    print("PASS: Safe sandbox test environment")


# ============================================================
# TEST WEBHOOK TRANSACTION BEHAVIOR
# ============================================================

def test_webhook_transactions():

    create_test_event()


    # ── TEST 1: Pending Event Selection ──────────

    with database_session() as db:

        event = get_next_webhook_event(

            db=db,

            stripe_event_id=EVENT_ID

        )

        assert event is not None

        assert event.stripe_event_id == EVENT_ID

        assert event.status == "pending"

    print("PASS: Pending webhook selected correctly")


    # ── TEST 2: Concurrent Event Claiming ────────

    first_worker_locked = threading.Event()

    second_worker_finished = threading.Event()


    def first_worker():

        with database_session() as db:

            event = get_next_webhook_event(

                db=db,

                stripe_event_id=EVENT_ID

            )

            assert event is not None

            first_worker_locked.set()

            assert second_worker_finished.wait(

                timeout=15

            )

            return event.stripe_event_id


    def second_worker():

        try:

            assert first_worker_locked.wait(

                timeout=15

            )

            with database_session() as db:

                event = get_next_webhook_event(

                    db=db,

                    stripe_event_id=EVENT_ID

                )

                return event is None

        finally:

            second_worker_finished.set()


    with ThreadPoolExecutor(max_workers=2) as executor:

        first = executor.submit(first_worker)

        second = executor.submit(second_worker)

        assert second.result(timeout=30) is True

        assert first.result(timeout=30) == EVENT_ID


    print("PASS: Concurrent worker skips locked event")


    # ── Simulate Reconciliation Failure ──────────

    def failing_handler(db, event):

        now = utc_now()


        # Write a real sandbox subscription before
        # simulating a reconciliation failure.

        insert_subscription(

            db=db,

            subscription_id=PROBE_SUBSCRIPTION_ID,

            status="canceled",

            started_at=now - timedelta(days=1),

            paid_through=now,

            billing_period_start=now - timedelta(days=30),

            billing_period_end=now

        )

        db.flush()


        raise ReconciliationError(

            "Simulated reconciliation failure"

        )


    # ── TEST 3: Failed Event Processing ──────────

    before_failure = utc_now()

    with database_session() as db:

        assert process_test_event(

            db,

            failing_handler

        ) is True


    with database_session() as db:

        event = retrieve_test_event(db)

        assert event.status == "failed"

        assert event.attempt_count == 1

        assert event.processed_at is None

        assert event.last_error == "ReconciliationError"


    print("PASS: Failed event recorded correctly")


    # ── TEST 4: Savepoint Rollback ───────────────

    with database_session() as db:

        count = db.execute(

            text("""

                SELECT COUNT(*)

                FROM sandbox.user_subscriptions

                WHERE subscription_id = :subscription_id

            """),

            {

                "subscription_id":
                    PROBE_SUBSCRIPTION_ID

            }

        ).scalar_one()

        assert count == 0


    print("PASS: Failed reconciliation writes rolled back")


    # ── TEST 5: First Retry Scheduled ────────────

    with database_session() as db:

        event = retrieve_test_event(db)

        assert event.next_attempt_at >= (

            before_failure + timedelta(seconds=30)

        )

        assert event.next_attempt_at <= (

            utc_now() + timedelta(seconds=30)

        )

        assert get_next_webhook_event(

            db=db,

            stripe_event_id=EVENT_ID

        ) is None


    print("PASS: First retry scheduled after 30 seconds")


    # ── Make Event Eligible For Retry ────────────

    def force_retry():

        with database_session() as db:

            event = retrieve_test_event(db)

            event.next_attempt_at = (

                utc_now() - timedelta(seconds=1)

            )

            db.commit()


    force_retry()


    # ── TEST 6: Exponential Retry Backoff ────────

    before_failure = utc_now()

    with database_session() as db:

        assert process_test_event(

            db,

            failing_handler

        ) is True


    with database_session() as db:

        event = retrieve_test_event(db)

        assert event.attempt_count == 2

        assert event.status == "failed"

        assert event.next_attempt_at >= (

            before_failure + timedelta(seconds=60)

        )

        assert event.next_attempt_at <= (

            utc_now() + timedelta(seconds=60)

        )


    print("PASS: Second retry scheduled after 60 seconds")


    # ── Simulate Successful Reconciliation ───────

    def successful_handler(db, event):

        now = utc_now()

        insert_subscription(

            db=db,

            subscription_id=PROBE_SUBSCRIPTION_ID,

            status="canceled",

            started_at=now - timedelta(days=1),

            paid_through=now,

            billing_period_start=now - timedelta(days=30),

            billing_period_end=now

        )

        db.flush()


    force_retry()


    # ── TEST 7: Successful Retry ─────────────────

    with database_session() as db:

        assert process_test_event(

            db,

            successful_handler

        ) is True


    with database_session() as db:

        event = retrieve_test_event(db)

        assert event.status == "processed"

        assert event.attempt_count == 3

        assert event.processed_at is not None

        assert event.last_error is None


        count = db.execute(

            text("""

                SELECT COUNT(*)

                FROM sandbox.user_subscriptions

                WHERE subscription_id = :subscription_id

            """),

            {

                "subscription_id":
                    PROBE_SUBSCRIPTION_ID

            }

        ).scalar_one()

        assert count == 1


    print("PASS: Successful retry commits event and billing changes")


    # ── TEST 8: Processed Event Cannot Be Reclaimed

    with database_session() as db:

        assert get_next_webhook_event(

            db=db,

            stripe_event_id=EVENT_ID

        ) is None


    print("PASS: Processed webhook cannot be claimed again")


# ============================================================
# TEST WEEKLY APPLICATION ALLOWANCES
# ============================================================

def test_weekly_allowances():

    now = utc_now()

    started_at = now - timedelta(days=1)


    # All allowance tests occur in one transaction.
    # The transaction is rolled back on exit.

    with database_session() as db:

        insert_subscription(

            db=db,

            subscription_id=ALLOWANCE_SUBSCRIPTION_ID,

            status="active",

            started_at=started_at,

            paid_through=started_at + timedelta(days=30),

            billing_period_start=started_at,

            billing_period_end=started_at + timedelta(days=30)

        )



        # ── Verify Unfunded Subscription Is Blocked ──

        unfunded_allowance = ensure_mode_weekly_allowance(
            db=db,
            subscription_id=ALLOWANCE_SUBSCRIPTION_ID,
            now=now
        )

        assert unfunded_allowance is None, (
            "Subscription without verified payment "
            "incorrectly received application credits"
        )

        print(
            "PASS: Unfunded subscription cannot obtain allowance"
        )


        # ── Create Isolated Verified Payment Fixture ──

        payment_id = insert_verified_payment(
            db, ALLOWANCE_SUBSCRIPTION_ID, started_at,
            started_at + timedelta(days=30)
        )

        print("PASS: Verified payment fixture created")


        # ── TEST 9: First Weekly Allowance ────────

        allowance = ensure_mode_weekly_allowance(

            db=db,

            subscription_id=ALLOWANCE_SUBSCRIPTION_ID,

            now=now

        )

        assert allowance is not None

        assert allowance["weekly_swipe_limit"] == 50

        assert allowance["swipes_used"] == 0

        assert allowance["remaining_swipes"] == 50

        # Financial holds and revision mismatch must block even existing credits.
        for assignment in ("financial_access_blocked = true", "plan_revision = 2"):
            with db.begin_nested() as savepoint:
                db.execute(text(f"UPDATE sandbox.payments SET {assignment} WHERE payment_id = :id"), {"id": payment_id})
                assert ensure_mode_weekly_allowance(db, ALLOWANCE_SUBSCRIPTION_ID, now=now) is None
                savepoint.rollback()
        print("PASS: Financial hold and mismatched payment revision block allowances")

        original_allowance_id = allowance["allowance_id"]

        original_period_end = allowance["period_end"]


        print("PASS: First weekly allowance allocated correctly")


        # ── Simulate Application Usage ───────────

        db.execute(

            text("""

                UPDATE sandbox.user_application_allowances

                SET

                    swipes_used = 32,

                    swipes_refunded = 2

                WHERE allowance_id = :allowance_id

            """),

            {

                "allowance_id":
                    original_allowance_id

            }

        )


        # ── TEST 10: Duplicate Allowance Protection

        allowance = ensure_mode_weekly_allowance(

            db=db,

            subscription_id=ALLOWANCE_SUBSCRIPTION_ID,

            now=now

        )

        assert allowance["allowance_id"] == original_allowance_id

        assert allowance["swipes_used"] == 32

        assert allowance["swipes_refunded"] == 2

        assert allowance["remaining_swipes"] == 20


        print("PASS: Duplicate allowance creation preserves usage")


        # ── TEST 11: Ineligible Subscription ──────

        db.execute(

            text("""

                UPDATE sandbox.user_subscriptions

                SET status = 'past_due'

                WHERE subscription_id = :subscription_id

            """),

            {

                "subscription_id":
                    ALLOWANCE_SUBSCRIPTION_ID

            }

        )


        allowance = ensure_mode_weekly_allowance(

            db=db,

            subscription_id=ALLOWANCE_SUBSCRIPTION_ID,

            now=now

        )

        assert allowance is None


        print("PASS: Ineligible subscription cannot obtain allowance")


        # ── Restore Subscription Eligibility ─────

        db.execute(

            text("""

                UPDATE sandbox.user_subscriptions

                SET status = 'active'

                WHERE subscription_id = :subscription_id

            """),

            {

                "subscription_id":
                    ALLOWANCE_SUBSCRIPTION_ID

            }

        )


        # ── TEST 12: Payment Recovery ─────────────

        allowance = ensure_mode_weekly_allowance(

            db=db,

            subscription_id=ALLOWANCE_SUBSCRIPTION_ID,

            now=now

        )

        assert allowance["allowance_id"] == original_allowance_id

        assert allowance["remaining_swipes"] == 20


        print("PASS: Payment recovery preserves weekly usage")


        # ── TEST 13: Weekly Reset ─────────────────

        allowance = ensure_mode_weekly_allowance(

            db=db,

            subscription_id=ALLOWANCE_SUBSCRIPTION_ID,

            now=original_period_end

        )

        assert allowance["allowance_id"] != original_allowance_id

        assert allowance["period_start"] == original_period_end

        assert allowance["weekly_swipe_limit"] == 50

        assert allowance["remaining_swipes"] == 50

        assert allowance["swipes_used"] == 0

        assert allowance["swipes_refunded"] == 0


        print("PASS: Weekly reset creates new allowance without rollover")


        # ── TEST 14: Expired Paid Coverage ────────

        db.execute(

            text("""

                UPDATE sandbox.user_subscriptions

                SET paid_through = :paid_through

                WHERE subscription_id = :subscription_id

            """),

            {

                "paid_through": now,

                "subscription_id":
                    ALLOWANCE_SUBSCRIPTION_ID

            }

        )


        allowance = ensure_mode_weekly_allowance(

            db=db,

            subscription_id=ALLOWANCE_SUBSCRIPTION_ID,

            now=now

        )

        assert allowance is None


        print("PASS: Expired paid coverage blocks allowance")


    # ── TEST 15: Test Transaction Rollback ────────

    with database_session() as db:

        count = db.execute(

            text("""

                SELECT COUNT(*)

                FROM sandbox.user_subscriptions

                WHERE subscription_id = :subscription_id

            """),

            {

                "subscription_id":
                    ALLOWANCE_SUBSCRIPTION_ID

            }

        ).scalar_one()

        assert count == 0


        count = db.execute(

            text("""

                SELECT COUNT(*)

                FROM sandbox.user_application_allowances

                WHERE subscription_id = :subscription_id

            """),

            {

                "subscription_id":
                    ALLOWANCE_SUBSCRIPTION_ID

            }

        ).scalar_one()

        assert count == 0



        payment_count = db.execute(
            text("""

                SELECT COUNT(*)

                FROM sandbox.payments

                WHERE subscription_id = :subscription_id

            """),
            {
                "subscription_id":
                    ALLOWANCE_SUBSCRIPTION_ID
            }
        ).scalar_one()

        assert payment_count == 0, (
            "Test payment was not rolled back"
        )


    print("PASS: Allowance test transaction fully rolled back")


# ============================================================
# CLEANUP ONLY THIS TEST RUN
# ============================================================

def cleanup():

    with database_session() as db:

        db.execute(

            text("""

                DELETE FROM sandbox.user_subscriptions

                WHERE subscription_id = :subscription_id

                AND user_id = :user_id

                AND stripe_subscription_id = :stripe_id

            """),

            {

                "subscription_id":
                    PROBE_SUBSCRIPTION_ID,

                "user_id":
                    TEST_USER_ID,

                "stripe_id":

                    f"sub_applyjo_test_{PROBE_SUBSCRIPTION_ID.hex}"

            }

        )


        db.execute(

            text("""

                DELETE FROM public.stripe_webhook_events

                WHERE stripe_event_id = :stripe_event_id

                AND livemode = false

            """),

            {"stripe_event_id": EVENT_ID}

        )

        db.commit()


    print("PASS: Isolated test records cleaned up")


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    verify_test_environment()

    try:

        test_webhook_transactions()

        test_weekly_allowances()

    finally:

        cleanup()


    print("\nALL 15 DATABASE INTEGRATION TESTS PASSED")
