from applyjo_test_helpers import insert_verified_payment

from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import text

import stripe
import checkout
import stripe_webhook_worker as worker

from database.database import CheckoutSessions

from subscription_service import (
    ensure_sandbox_weekly_allowance
)

from test_invoice_pipeline import StripeResponse

from test_webhook_database import (
    database_session,
    verify_test_environment,
    insert_subscription,
    TEST_USER_ID,
    STARTER_PLAN_ID
)


# ============================================================
# TEST CONFIGURATION
# ============================================================

RUN_ID = uuid4().hex

PLAN_ID = UUID(STARTER_PLAN_ID)

NOW = worker.utc_now().replace(microsecond=0)

STARTED_AT = NOW - timedelta(days=40)

BILLING_END = STARTED_AT + timedelta(days=30)

SUBSCRIPTION_IDS = []

SESSION_IDS = []

stripe_sessions = {}

stripe_subscriptions = {}


# ============================================================
# MOCK EXTERNAL STRIPE API
# ============================================================

def mock_stripe_api(function, *args, **kwargs):

    if function == stripe.checkout.Session.retrieve:

        return StripeResponse(
            stripe_sessions[args[0]]
        )

    if function == stripe.Subscription.retrieve:

        return StripeResponse(
            stripe_subscriptions[args[0]]
        )

    raise AssertionError(
        "Unexpected Stripe API request"
    )


# ============================================================
# EXECUTE BOTH CHECKOUT PROTECTIONS
# ============================================================

def verify_checkout_allowed(db):

    checkout.check_existing_subscription(
        db=db,
        user_id=TEST_USER_ID
    )

    checkout.check_completed_checkout(
        db=db,
        user_id=TEST_USER_ID
    )


def assert_blocked(db, expected_status=409):

    try:

        verify_checkout_allowed(db)

    except HTTPException as error:

        assert error.status_code == expected_status, (
            f"Unexpected HTTP status: {error.status_code}"
        )

    else:

        raise AssertionError(
            "Checkout was incorrectly allowed"
        )


# ============================================================
# CREATE HISTORICAL CHECKOUT
# ============================================================

def create_completed_checkout(
    db,
    subscription_id
):

    session_id = (
        f"cs_test_resubscription_{uuid4().hex}"
    )

    stripe_subscription_id = (
        f"sub_applyjo_test_{subscription_id.hex}"
    )

    customer_id = (
        f"cus_applyjo_test_{subscription_id.hex}"
    )

    SESSION_IDS.append(session_id)

    metadata = {
        "user_id": TEST_USER_ID,
        "plan_id": str(PLAN_ID)
    }

    stripe_sessions[session_id] = {

        "id": session_id,

        "livemode": False,

        "mode": "subscription",

        "status": "complete",

        "payment_status": "paid",

        "client_reference_id": TEST_USER_ID,

        "metadata": metadata,

        "customer": customer_id,

        "subscription": stripe_subscription_id,

        "created": int(STARTED_AT.timestamp()),

        "expires_at": int(
            (STARTED_AT + timedelta(hours=1)).timestamp()
        )

    }


    stripe_subscriptions[stripe_subscription_id] = {

        "id": stripe_subscription_id,

        "livemode": False,

        "customer": customer_id,

        "metadata": deepcopy(metadata),

        "status": "canceled"

    }


    record = CheckoutSessions(

        stripe_session_id=session_id,

        user_id=TEST_USER_ID,

        plan_id=PLAN_ID,

        livemode=False,

        status="complete",

        payment_status="paid",

        authorization_id=None,

        created_at=STARTED_AT,

        expires_at=STARTED_AT + timedelta(hours=1),

        completed_at=STARTED_AT + timedelta(minutes=5),

        updated_at=NOW

    )

    db.add(record)

    db.flush()

    return session_id, stripe_subscription_id


# ============================================================
# CREATE LOCAL SUBSCRIPTION
# ============================================================

def create_local_subscription(
    db,
    subscription_id,
    status
):

    SUBSCRIPTION_IDS.append(subscription_id)

    insert_subscription(

        db=db,

        subscription_id=subscription_id,

        status=status,

        started_at=STARTED_AT,

        paid_through=BILLING_END,

        billing_period_start=STARTED_AT,

        billing_period_end=BILLING_END

    )

    db.flush()


# ============================================================
# UPDATE SUBSCRIPTION STATUS
# ============================================================

def set_subscription_status(
    db,
    subscription_id,
    status,
    cancel_at_period_end=False
):

    db.execute(
        text("""
            UPDATE sandbox.user_subscriptions

            SET status = :status,

                cancel_at_period_end =
                    :cancel_at_period_end

            WHERE subscription_id = :subscription_id

            AND user_id = :user_id
        """),
        {
            "subscription_id": subscription_id,

            "user_id": TEST_USER_ID,

            "status": status,

            "cancel_at_period_end":
                cancel_at_period_end
        }
    )


# ============================================================
# CREATE HISTORICAL BILLING RECORDS
# ============================================================

def create_billing_history(db, subscription_id):

    insert_verified_payment(db, subscription_id, STARTED_AT, BILLING_END)


    allowance = ensure_sandbox_weekly_allowance(

        db=db,

        subscription_id=subscription_id,

        now=STARTED_AT + timedelta(days=1)

    )

    assert allowance is not None


    db.execute(
        text("""
            UPDATE sandbox.user_application_allowances

            SET swipes_used = 32,

                swipes_refunded = 2

            WHERE allowance_id = :allowance_id
        """),
        {
            "allowance_id": allowance["allowance_id"]
        }
    )


# ============================================================
# CAPTURE HISTORICAL BILLING STATE
# ============================================================

def get_history(db, subscription_id):

    history = {}

    for table in (

        "user_subscriptions",

        "payments",

        "user_application_allowances"

    ):

        rows = db.execute(
            text(f"""
                SELECT *

                FROM sandbox.{table}

                WHERE subscription_id = :subscription_id
            """),
            {
                "subscription_id": subscription_id
            }
        ).mappings().all()

        history[table] = [
            dict(row) for row in rows
        ]

    return history


# ============================================================
# RESUBSCRIPTION TESTS
# ============================================================

def run_tests():

    verify_test_environment()

    subscription_id = uuid4()


    with database_session() as db:

        checkout.lock_checkout_user(
            db=db,
            user_id=TEST_USER_ID
        )


        # ── Verify Test Account Has No Unresolved Checkout ──

        existing = db.execute(
            text("""
                SELECT COUNT(*)

                FROM public.checkout_sessions

                WHERE user_id = :user_id

                AND livemode = false

                AND status IN ('open', 'complete')
            """),
            {"user_id": TEST_USER_ID}
        ).scalar_one()

        assert existing == 0, (
            "Test account has existing checkout records"
        )


        with patch(

            "checkout.stripe_api_call",

            side_effect=mock_stripe_api

        ):


            # ── TEST 1: First-Time Customer ────────

            verify_checkout_allowed(db)

            print(
                "PASS: First-time customer allowed"
            )


            # ── TEST 2: Unresolved Completed Checkout ──

            session_id, stripe_id = (
                create_completed_checkout(
                    db,
                    subscription_id
                )
            )

            assert_blocked(db)

            print(
                "PASS: Unreconciled completed checkout blocked"
            )


            # ── TEST 3: Existing Active Subscription ──

            create_local_subscription(

                db,

                subscription_id,

                "active"

            )

            stripe_subscriptions[stripe_id][
                "status"
            ] = "active"

            assert_blocked(db)

            print(
                "PASS: Existing active subscription blocked"
            )


            # ── Establish Historical Payment And Usage ──

            create_billing_history(
                db,
                subscription_id
            )


            # ── TEST 4: Scheduled Cancellation ──────

            set_subscription_status(

                db,

                subscription_id,

                "active",

                cancel_at_period_end=True

            )

            assert_blocked(db)

            print(
                "PASS: Scheduled cancellation blocks duplicate subscription"
            )


            # ── TEST 5: Verified Canceled Subscription ──

            set_subscription_status(

                db,

                subscription_id,

                "canceled"

            )

            stripe_subscriptions[stripe_id][
                "status"
            ] = "canceled"

            history_before = get_history(
                db,
                subscription_id
            )

            verify_checkout_allowed(db)

            print(
                "PASS: Verified canceled subscription allows resubscription"
            )


            # ── TEST 6: Expired Incomplete Subscription ──

            expired_id = uuid4()

            expired_session_id, expired_stripe_id = (
                create_completed_checkout(
                    db,
                    expired_id
                )
            )

            create_local_subscription(

                db,

                expired_id,

                "incomplete_expired"

            )


            # An expired incomplete subscription was
            # never successfully paid.

            db.execute(
                text("""
                    UPDATE sandbox.user_subscriptions

                    SET started_at = NULL,

                        paid_through = NULL

                    WHERE subscription_id = :subscription_id
                """),
                {"subscription_id": expired_id}
            )


            db.execute(
                text("""
                    UPDATE public.checkout_sessions

                    SET payment_status = 'unpaid'

                    WHERE stripe_session_id = :session_id
                """),
                {"session_id": expired_session_id}
            )


            stripe_sessions[expired_session_id][
                "payment_status"
            ] = "unpaid"

            stripe_subscriptions[expired_stripe_id][
                "status"
            ] = "incomplete_expired"

            verify_checkout_allowed(db)

            print(
                "PASS: Verified expired incomplete subscription allowed"
            )


            # ── TEST 7: Conflicting Stripe Status ────

            stripe_subscriptions[stripe_id][
                "status"
            ] = "active"

            assert_blocked(db)

            stripe_subscriptions[stripe_id][
                "status"
            ] = "canceled"

            print(
                "PASS: Local canceled but Stripe active is blocked"
            )


            # ── TEST 8: Incorrect Stripe Customer ────

            original_customer = stripe_subscriptions[
                stripe_id
            ]["customer"]

            stripe_subscriptions[stripe_id][
                "customer"
            ] = "cus_incorrect_customer"

            assert_blocked(db)

            stripe_subscriptions[stripe_id][
                "customer"
            ] = original_customer

            print(
                "PASS: Incorrect historical customer blocked"
            )


            # ── TEST 9: Incorrect Subscription Plan ──

            stripe_subscriptions[stripe_id][
                "metadata"
            ]["plan_id"] = str(uuid4())

            assert_blocked(db)

            stripe_subscriptions[stripe_id][
                "metadata"
            ]["plan_id"] = str(PLAN_ID)

            print(
                "PASS: Incorrect historical subscription plan blocked"
            )


            # ── TEST 10: Multiple Historical Checkouts ──

            verify_checkout_allowed(db)

            print(
                "PASS: Multiple resolved historical checkouts allowed"
            )


            # ── TEST 11: Historical Record Protection ──

            history_after = get_history(
                db,
                subscription_id
            )

            assert history_after == history_before

            assert len(
                history_after["payments"]
            ) == 1

            assert len(
                history_after["user_application_allowances"]
            ) == 1

            assert history_after[
                "user_application_allowances"
            ][0]["swipes_used"] == 32

            print(
                "PASS: Historical billing records preserved"
            )


            # ── TEST 12: Stripe API Unavailable ──────

            with patch(

                "checkout.stripe_api_call",

                side_effect=HTTPException(

                    status_code=502,

                    detail="Unable to communicate with Stripe"

                )

            ):

                assert_blocked(

                    db,

                    expected_status=502

                )

            print(
                "PASS: Stripe API unavailable blocks checkout safely"
            )


    # ========================================================
    # VERIFY COMPLETE TEST TRANSACTION ROLLBACK
    # ========================================================

    with database_session() as db:

        for subscription_id in SUBSCRIPTION_IDS:

            for table in (

                "user_subscriptions",

                "payments",

                "user_application_allowances"

            ):

                count = db.execute(
                    text(f"""
                        SELECT COUNT(*)

                        FROM sandbox.{table}

                        WHERE subscription_id = :subscription_id
                    """),
                    {"subscription_id": subscription_id}
                ).scalar_one()

                assert count == 0


        for session_id in SESSION_IDS:

            count = db.execute(
                text("""
                    SELECT COUNT(*)

                    FROM public.checkout_sessions

                    WHERE stripe_session_id = :session_id

                    AND livemode = false
                """),
                {"session_id": session_id}
            ).scalar_one()

            assert count == 0


    print(
        "PASS: All test records rolled back"
    )

    print(
        "\nALL 12 RESUBSCRIPTION TESTS PASSED"
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    run_tests()
