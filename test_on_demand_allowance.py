from applyjo_test_helpers import insert_verified_payment

from datetime import timedelta
from uuid import uuid4

from sqlalchemy import text

from subscription_service import (
    utc_now,
    ensure_sandbox_user_allowance
)

from test_webhook_database import (
    database_session,
    verify_test_environment,
    insert_subscription,
    TEST_USER_ID
)


# ============================================================
# TEST CONFIGURATION
# ============================================================

SUBSCRIPTION_ID = uuid4()

STARTED_AT = (

    utc_now().replace(

        hour=12,
        minute=0,
        second=0,
        microsecond=0

    )

    - timedelta(days=1)

)

BILLING_END = STARTED_AT + timedelta(days=30)


# ============================================================
# HELPER: GET USER ALLOWANCE
# ============================================================

def get_allowance(db, now):

    return ensure_sandbox_user_allowance(

        db=db,

        user_id=TEST_USER_ID,

        now=now

    )


# ============================================================
# HELPER: COUNT ALLOWANCES
# ============================================================

def count_allowances(db):

    return db.execute(

        text("""

            SELECT COUNT(*)

            FROM sandbox.user_application_allowances

            WHERE subscription_id = :subscription_id

        """),

        {"subscription_id": SUBSCRIPTION_ID}

    ).scalar_one()


# ============================================================
# RUN ON-DEMAND TESTS
# ============================================================

def run_tests():

    verify_test_environment()


    with database_session() as db:


        # ── TEST 1: No Subscription ───────────────

        assert get_allowance(

            db,

            STARTED_AT

        ) is None

        print(
            "PASS: User without subscription receives no allowance"
        )


        # ── Create Active Paid Subscription ──────

        insert_subscription(

            db=db,

            subscription_id=SUBSCRIPTION_ID,

            status="active",

            started_at=STARTED_AT,

            paid_through=BILLING_END,

            billing_period_start=STARTED_AT,

            billing_period_end=BILLING_END

        )


        assert get_allowance(db, STARTED_AT) is None
        insert_verified_payment(db, SUBSCRIPTION_ID, STARTED_AT, BILLING_END)

        # ── TEST 2: First On-Demand Allowance ─────

        first = get_allowance(

            db,

            STARTED_AT

        )

        assert first is not None

        assert first["remaining_swipes"] == 50

        assert first["swipes_used"] == 0

        assert count_allowances(db) == 1

        first_id = first["allowance_id"]

        first_end = first["period_end"]

        print(
            "PASS: First allowance created on demand"
        )


        # ── TEST 3: Preserve Existing Usage ───────

        db.execute(

            text("""

                UPDATE sandbox.user_application_allowances

                SET swipes_used = 32,

                    swipes_refunded = 2

                WHERE allowance_id = :allowance_id

            """),

            {"allowance_id": first_id}

        )


        repeated = get_allowance(

            db,

            STARTED_AT + timedelta(hours=1)

        )

        assert repeated["allowance_id"] == first_id

        assert repeated["swipes_used"] == 32

        assert repeated["swipes_refunded"] == 2

        assert repeated["remaining_swipes"] == 20

        assert count_allowances(db) == 1

        print(
            "PASS: Repeated requests preserve existing usage"
        )


        # ── TEST 4: Weekly Reset Without Webhook ──

        second = get_allowance(

            db,

            first_end

        )

        assert second["allowance_id"] != first_id

        assert second["period_start"] == first_end

        assert second["remaining_swipes"] == 50

        assert count_allowances(db) == 2

        print(
            "PASS: Weekly allowance resets without Stripe webhook"
        )


        # ── TEST 5: Skip Unused Weeks ─────────────

        returned = get_allowance(

            db,

            first_end + timedelta(days=14)

        )

        assert returned is not None

        assert returned["remaining_swipes"] == 50

        assert returned["swipes_used"] == 0

        assert count_allowances(db) == 3

        print(
            "PASS: Missed weeks are not backfilled or rolled over"
        )


        # ── TEST 6: Scheduled Cancellation ────────

        db.execute(

            text("""

                UPDATE sandbox.user_subscriptions

                SET cancel_at_period_end = true

                WHERE subscription_id = :subscription_id

            """),

            {"subscription_id": SUBSCRIPTION_ID}

        )


        allowance = get_allowance(

            db,

            first_end + timedelta(days=14)

        )

        assert allowance is not None

        assert allowance["remaining_swipes"] == 50

        print(
            "PASS: Scheduled cancellation preserves paid access"
        )


        # ── TEST 7: Expired Paid Coverage ─────────

        assert get_allowance(

            db,

            BILLING_END

        ) is None

        assert count_allowances(db) == 3

        print(
            "PASS: Expired coverage prevents new allowance"
        )


        # ── TEST 8: Failed Payment ────────────────

        db.execute(

            text("""

                UPDATE sandbox.user_subscriptions

                SET status = 'past_due'

                WHERE subscription_id = :subscription_id

            """),

            {"subscription_id": SUBSCRIPTION_ID}

        )


        assert get_allowance(

            db,

            STARTED_AT

        ) is None

        print(
            "PASS: Past-due subscription blocks access"
        )


        # ── TEST 9: Payment Recovery ──────────────

        db.execute(

            text("""

                UPDATE sandbox.user_subscriptions

                SET status = 'active'

                WHERE subscription_id = :subscription_id

            """),

            {"subscription_id": SUBSCRIPTION_ID}

        )


        recovered = get_allowance(

            db,

            STARTED_AT

        )

        assert recovered["allowance_id"] == first_id

        assert recovered["remaining_swipes"] == 20

        assert count_allowances(db) == 3

        print(
            "PASS: Payment recovery preserves previous usage"
        )


        # ── TEST 10: Canceled Subscription ────────

        db.execute(

            text("""

                UPDATE sandbox.user_subscriptions

                SET status = 'canceled'

                WHERE subscription_id = :subscription_id

            """),

            {"subscription_id": SUBSCRIPTION_ID}

        )


        assert get_allowance(

            db,

            STARTED_AT

        ) is None

        print(
            "PASS: Canceled subscription cannot obtain allowance"
        )


    # ── TEST 11: Complete Rollback ────────────────

    with database_session() as db:

        subscription_count = db.execute(

            text("""

                SELECT COUNT(*)

                FROM sandbox.user_subscriptions

                WHERE subscription_id = :subscription_id

            """),

            {"subscription_id": SUBSCRIPTION_ID}

        ).scalar_one()


        assert subscription_count == 0
        assert db.execute(text("SELECT COUNT(*) FROM sandbox.payments WHERE subscription_id=:id"), {"id": SUBSCRIPTION_ID}).scalar_one() == 0

        assert count_allowances(db) == 0

        print(
            "PASS: All on-demand test records rolled back"
        )


    print(
        "\nALL 11 ON-DEMAND ALLOWANCE TESTS PASSED"
    )


if __name__ == "__main__":

    run_tests()
