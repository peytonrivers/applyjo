from concurrent.futures import ThreadPoolExecutor
from getpass import getpass

from fastapi.testclient import TestClient
from sqlalchemy import text

from main import app
from auth import get_checkout_user_id

from checkout import (
    stripe,
    STRIPE_MODE,
    validate_stripe_configuration
)

from database.database import engine


# ==========================================
# TEST CONFIGURATION
# ==========================================

STARTER_PLAN_ID = "32f4f981-1a73-43ca-b58c-9ab5d36c63a5"

PRO_PLAN_ID = "400ad860-9e92-4ae4-9253-0430f9ab6def"

CREATED_SESSIONS = set()


# ==========================================
# SAFETY CHECK
# ==========================================

def validate_test_environment():

    validate_stripe_configuration()

    if STRIPE_MODE != "test":

        raise RuntimeError(
            "Tests must only run in Stripe test mode."
        )

    if not stripe.api_key.startswith(
        ("sk_test_", "rk_test_")
    ):

        raise RuntimeError(
            "Stripe test API key required."
        )


# ==========================================
# VERIFY TEST USER
# ==========================================

def validate_test_user(user_id):

    with engine.connect() as connection:

        user = connection.execute(
            text("""
                SELECT user_id
                FROM public.users
                WHERE user_id = :user_id
            """),
            {"user_id": user_id}
        ).first()

        if not user:

            raise RuntimeError(
                "Test user does not exist."
            )

        subscription = connection.execute(
            text("""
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
            """),
            {"user_id": user_id}
        ).first()

        if subscription:

            raise RuntimeError(
                "Test user already has a subscription."
            )

        existing = connection.execute(
            text("""
                SELECT checkout_id
                FROM public.checkout_sessions
                WHERE user_id = :user_id
                AND livemode = false
                AND status IN ('open', 'complete')
            """),
            {"user_id": user_id}
        ).first()

        if existing:

            raise RuntimeError(
                "Test user has an existing checkout."
            )

        pending = connection.execute(
            text("""
                SELECT attempt_id
                FROM public.checkout_creation_attempts
                WHERE user_id = :user_id
                AND livemode = false
            """),
            {"user_id": user_id}
        ).first()

        if pending:

            raise RuntimeError(
                "Test user has an unresolved creation attempt."
            )

    print("PASS: Test user verified")


# ==========================================
# VERIFY API RESPONSE
# ==========================================

def verify_response(response, expected=200):

    assert response.status_code == expected, (
        f"Expected HTTP {expected}, "
        f"received HTTP {response.status_code}"
    )

    return response.json()


# ==========================================
# VERIFY DATABASE RECORD
# ==========================================

def verify_database_session(
    session_id,
    user_id,
    plan_id,
    expected_status
):

    with engine.connect() as connection:

        record = connection.execute(
            text("""
                SELECT
                    stripe_session_id,
                    user_id,
                    plan_id,
                    status,
                    payment_status,
                    livemode
                FROM public.checkout_sessions
                WHERE stripe_session_id = :session_id
            """),
            {"session_id": session_id}
        ).mappings().first()

        assert record is not None
        assert record["user_id"] == user_id
        assert str(record["plan_id"]) == plan_id
        assert record["status"] == expected_status
        assert record["payment_status"] == "unpaid"
        assert record["livemode"] is False

    print(
        f"PASS: Database status = {expected_status}"
    )


# ==========================================
# VERIFY STRIPE RECORD
# ==========================================

def verify_stripe_session(
    session_id,
    expected_status,
    expected_amount
):

    session = stripe.checkout.Session.retrieve(
        session_id
    )

    assert session.status == expected_status
    assert session.amount_total == expected_amount
    assert session.livemode is False
    assert session.payment_status == "unpaid"

    print(
        f"PASS: Stripe status = {expected_status}"
    )


# ==========================================
# CREATE CHECKOUT
# ==========================================

def create_checkout(client, plan_id):

    response = client.post(
        "/checkout/create-session",
        json={
            "plan_id": plan_id
        }
    )

    result = verify_response(response)

    CREATED_SESSIONS.add(
        result["session_id"]
    )

    assert result["client_secret"]
    assert result["status"] == "open"

    return result


# ==========================================
# RUN CHECKOUT INTEGRATION TEST
# ==========================================

def run_tests():

    validate_test_environment()

    user_id = input(
        "Enter dedicated test user ID: "
    ).strip()

    validate_test_user(user_id)

    previous_overrides = (
        app.dependency_overrides.copy()
    )

    try:

        with TestClient(app) as client:

            # ==================================
            # TEST 1: MISSING AUTHENTICATION
            # ==================================

            print("\nTEST 1: Missing authentication")

            response = client.post(
                "/checkout/create-session",
                json={
                    "plan_id": STARTER_PLAN_ID
                }
            )

            verify_response(response, 401)

            print("PASS: Unauthenticated request rejected")

            # ==================================
            # CONTROLLED AUTHENTICATION
            # ==================================

            def test_authentication():

                return user_id

            app.dependency_overrides[
                get_checkout_user_id
            ] = test_authentication

            # ==================================
            # TEST 2: CREATE STARTER SESSION
            # ==================================

            print("\nTEST 2: Create Starter session")

            starter = create_checkout(
                client,
                STARTER_PLAN_ID
            )

            starter_session_id = starter["session_id"]

            assert starter["reused"] is False

            verify_database_session(
                starter_session_id,
                user_id,
                STARTER_PLAN_ID,
                "open"
            )

            verify_stripe_session(
                starter_session_id,
                "open",
                1999
            )

            print("PASS: Starter session created")

            # ==================================
            # TEST 3: REUSE STARTER SESSION
            # ==================================

            print("\nTEST 3: Reuse Starter session")

            reused = create_checkout(
                client,
                STARTER_PLAN_ID
            )

            assert reused["reused"] is True

            assert (
                reused["session_id"]
                == starter_session_id
            )

            print("PASS: Existing session reused")

            # ==================================
            # TEST 4: RETRIEVE SESSION
            # ==================================

            print("\nTEST 4: Retrieve session")

            response = client.get(
                f"/checkout/session/{starter_session_id}"
            )

            result = verify_response(response)

            assert result["status"] == "open"
            assert result["payment_status"] == "unpaid"

            print("PASS: Session retrieved")

            # ==================================
            # TEST 5: SWITCH TO PRO
            # ==================================

            print("\nTEST 5: Switch to Pro")

            pro = create_checkout(
                client,
                PRO_PLAN_ID
            )

            pro_session_id = pro["session_id"]

            assert pro_session_id != starter_session_id

            verify_database_session(
                starter_session_id,
                user_id,
                STARTER_PLAN_ID,
                "expired"
            )

            verify_stripe_session(
                starter_session_id,
                "expired",
                1999
            )

            verify_database_session(
                pro_session_id,
                user_id,
                PRO_PLAN_ID,
                "open"
            )

            verify_stripe_session(
                pro_session_id,
                "open",
                2999
            )

            print("PASS: Starter expired and Pro created")

            # ==================================
            # TEST 6: EXPIRE PRO SESSION
            # ==================================

            print("\nTEST 6: Expire Pro session")

            response = client.post(
                f"/checkout/session/{pro_session_id}/expire"
            )

            result = verify_response(response)

            assert result["status"] == "expired"

            verify_database_session(
                pro_session_id,
                user_id,
                PRO_PLAN_ID,
                "expired"
            )

            verify_stripe_session(
                pro_session_id,
                "expired",
                2999
            )

            print("PASS: Pro session expired")

            # ==================================
            # TEST 7: CONCURRENT REQUESTS
            # ==================================

            print("\nTEST 7: Concurrent checkout requests")

            def concurrent_checkout(_):

                return create_checkout(
                    client,
                    STARTER_PLAN_ID
                )

            with ThreadPoolExecutor(
                max_workers=5
            ) as executor:

                results = list(
                    executor.map(
                        concurrent_checkout,
                        range(5)
                    )
                )

            session_ids = {
                result["session_id"]
                for result in results
            }

            assert len(session_ids) == 1

            new_session_id = next(iter(session_ids))

            assert new_session_id != starter_session_id

            assert sum(
                not result["reused"]
                for result in results
            ) == 1

            print(
                "PASS: Five concurrent requests "
                "returned one Checkout Session"
            )

            # ==================================
            # TEST 8: DATABASE CONSISTENCY
            # ==================================

            print("\nTEST 8: Database consistency")

            with engine.connect() as connection:

                open_count = connection.execute(
                    text("""
                        SELECT COUNT(*)
                        FROM public.checkout_sessions
                        WHERE user_id = :user_id
                        AND livemode = false
                        AND status = 'open'
                    """),
                    {"user_id": user_id}
                ).scalar_one()

                pending_count = connection.execute(
                    text("""
                        SELECT COUNT(*)
                        FROM public.checkout_creation_attempts
                        WHERE user_id = :user_id
                        AND livemode = false
                    """),
                    {"user_id": user_id}
                ).scalar_one()

                assert open_count == 1
                assert pending_count == 0

            print("PASS: Exactly one open session")
            print("PASS: No pending creation attempts")

            # ==================================
            # FINAL CLEANUP
            # ==================================

            print("\nExpiring final test session")

            response = client.post(
                f"/checkout/session/{new_session_id}/expire"
            )

            result = verify_response(response)

            assert result["status"] == "expired"

            verify_database_session(
                new_session_id,
                user_id,
                STARTER_PLAN_ID,
                "expired"
            )

            verify_stripe_session(
                new_session_id,
                "expired",
                1999
            )

            print("\n" + "=" * 50)
            print("ALL 8 CHECKOUT TESTS PASSED")
            print("=" * 50)

    finally:

        # Restore the original authentication system
        # even if a test fails.

        app.dependency_overrides.clear()

        app.dependency_overrides.update(
            previous_overrides
        )


if __name__ == "__main__":

    run_tests()