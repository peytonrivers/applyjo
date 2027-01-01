
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import text

from main import app

from auth import get_checkout_user_id

from database.database import get_db

from checkout import (
    validate_checkout_environment,
    retrieve_stripe_session
)

from checkout_expiration_worker import (
    process_cleanup_candidate
)


# ==========================================
# TEST CONFIGURATION
# ==========================================

TEST_USER_ID = (
    "b9da5d57-e4a2-4fb7-be10-450d9bf74f9b"
)

STARTER_PLAN_ID = (
    "32f4f981-1a73-43ca-b58c-9ab5d36c63a5"
)

PRO_PLAN_ID = (
    "400ad860-9e92-4ae4-9253-0430f9ab6def"
)

HEADERS = {
    "Origin": "https://applyjo.com"
}

client = TestClient(app)

created_authorizations = []


# ==========================================
# AUTHENTICATION OVERRIDE
# ==========================================

def override_checkout_user():

    return TEST_USER_ID


# ==========================================
# EXECUTE DATABASE QUERY
# ==========================================

def execute_query(query, parameters=None):

    generator = get_db()

    db = next(generator)

    try:

        result = db.execute(

            text(query),

            parameters or {}

        )

        rows = (

            result.mappings().all()

            if result.returns_rows

            else []

        )

        db.commit()

        return rows

    except Exception:

        db.rollback()

        raise

    finally:

        generator.close()


# ==========================================
# VERIFY SAFE TEST ENVIRONMENT
# ==========================================

def verify_test_environment():

    validate_checkout_environment()


    users = execute_query(

        """
        SELECT user_id
        FROM public.users
        WHERE user_id = :user_id
        """,

        {"user_id": TEST_USER_ID}

    )

    assert len(users) == 1, (
        "Test user does not exist"
    )


    existing = execute_query(

        """
        SELECT

            EXISTS (

                SELECT 1
                FROM public.checkout_authorizations
                WHERE user_id = :user_id
                AND livemode = false
                AND status = 'active'

            ) AS active_authorization,

            EXISTS (

                SELECT 1
                FROM public.checkout_sessions
                WHERE user_id = :user_id
                AND livemode = false
                AND status IN ('open', 'complete')

            ) AS unresolved_checkout,

            EXISTS (

                SELECT 1
                FROM public.checkout_creation_attempts
                WHERE user_id = :user_id
                AND livemode = false

            ) AS pending_attempt,

            EXISTS (

                SELECT 1
                FROM sandbox.user_subscriptions
                WHERE user_id = :user_id

            ) AS existing_subscription
        """,

        {"user_id": TEST_USER_ID}

    )[0]


    assert not any(existing.values()), (

        "Test user has existing billing activity. "
        "Use a clean dedicated test account."

    )

    print("PASS: Safe sandbox test environment")


# ==========================================
# FORCE AUTHORIZATION EXPIRATION
# ==========================================

def force_authorization_expiration(
    authorization_id
):

    rows = execute_query(

        """
        UPDATE public.checkout_authorizations

        SET

            created_at = statement_timestamp()
                - INTERVAL '16 minutes',

            expires_at = statement_timestamp()
                - INTERVAL '1 minute',

            updated_at = statement_timestamp()

        WHERE authorization_id = :authorization_id

        AND user_id = :user_id

        AND livemode = false

        AND status = 'active'

        RETURNING authorization_id
        """,

        {

            "authorization_id": UUID(
                authorization_id
            ),

            "user_id": TEST_USER_ID

        }

    )

    assert len(rows) == 1


# ==========================================
# CREATE CHECKOUT AUTHORIZATION
# ==========================================

def authorize_checkout():

    response = client.post(

        "/checkout/authorize",

        headers=HEADERS

    )

    assert response.status_code == 200, (

        f"Authorization failed: "
        f"{response.status_code}"

    )

    data = response.json()

    authorization_id = data[
        "authorization_id"
    ]

    if authorization_id not in (
        created_authorizations
    ):

        created_authorizations.append(
            authorization_id
        )

    return data


# ==========================================
# CREATE STRIPE SESSION
# ==========================================

def create_session(
    plan_id,
    authorization_id
):

    return client.post(

        "/checkout/create-session",

        headers=HEADERS,

        json={

            "plan_id": plan_id,

            "authorization_id": authorization_id

        }

    )


# ==========================================
# RUN INTEGRATION TESTS
# ==========================================

def run_tests():

    verify_test_environment()


    # ── TEST 1: Authentication ───────────────

    response = client.post(

        "/checkout/authorize",

        headers=HEADERS

    )

    assert response.status_code == 401

    print("PASS: Unauthenticated request rejected")


    app.dependency_overrides[
        get_checkout_user_id
    ] = override_checkout_user


    # ── TEST 2: Origin Protection ───────────

    response = client.post(

        "/checkout/authorize",

        headers={

            "Origin": "https://malicious.com"

        }

    )

    assert response.status_code == 403

    print("PASS: Invalid request origin rejected")


    # ── TEST 3: Authorization Creation ──────

    authorization = authorize_checkout()

    authorization_id = authorization[
        "authorization_id"
    ]

    original_expiration = authorization[
        "expires_at"
    ]

    assert (

        original_expiration

        - authorization["created_at"]

        == 900

    )

    assert authorization["status"] == "active"

    print("PASS: 15-minute authorization created")


    # ── TEST 4: Authorization Reuse ──────────

    reused_authorization = authorize_checkout()

    assert (

        reused_authorization["authorization_id"]

        == authorization_id

    )

    assert (

        reused_authorization["expires_at"]

        == original_expiration

    )

    print("PASS: Authorization reused without extension")


    # ── TEST 5: Authorization Validation ────

    response = client.get(

        f"/checkout/authorization/{authorization_id}"

    )

    assert response.status_code == 200

    assert (

        response.json()["expires_at"]

        == original_expiration

    )

    print("PASS: Active authorization validated")


    # ── TEST 6: Create Stripe Checkout ───────

    response = create_session(

        STARTER_PLAN_ID,

        authorization_id

    )

    assert response.status_code == 200, (

        f"Session creation failed: "
        f"{response.status_code}"

    )

    starter_session = response.json()

    starter_session_id = starter_session[
        "session_id"
    ]

    assert starter_session_id.startswith(
        "cs_test_"
    )

    assert (

        starter_session["authorization_id"]

        == authorization_id

    )

    assert (

        starter_session["authorization_expires_at"]

        == original_expiration

    )

    assert starter_session["client_secret"]

    print("PASS: Sandbox Stripe Session created")


    # ── TEST 7: Database Relationship ───────

    rows = execute_query(

        """
        SELECT

            authorization_id,

            livemode,

            status

        FROM public.checkout_sessions

        WHERE stripe_session_id = :session_id

        AND user_id = :user_id
        """,

        {

            "session_id": starter_session_id,

            "user_id": TEST_USER_ID

        }

    )

    assert len(rows) == 1

    assert str(

        rows[0]["authorization_id"]

    ) == authorization_id

    assert rows[0]["livemode"] is False

    assert rows[0]["status"] == "open"

    print("PASS: Stripe Session linked to authorization")


    # ── TEST 8: Session Reuse ────────────────

    response = create_session(

        STARTER_PLAN_ID,

        authorization_id

    )

    assert response.status_code == 200

    reused_session = response.json()

    assert (

        reused_session["session_id"]

        == starter_session_id

    )

    assert reused_session["reused"] is True

    assert (

        reused_session["authorization_expires_at"]

        == original_expiration

    )

    print("PASS: Existing Stripe Session reused")


    # ── TEST 9: Switch Subscription Plan ─────

    response = create_session(

        PRO_PLAN_ID,

        authorization_id

    )

    assert response.status_code == 200

    pro_session = response.json()

    pro_session_id = pro_session["session_id"]

    assert pro_session_id != starter_session_id

    assert (

        pro_session["authorization_expires_at"]

        == original_expiration

    )

    assert (

        retrieve_stripe_session(
            starter_session_id
        ).status

        == "expired"

    )

    print("PASS: Plan switching preserves deadline")


    # ── TEST 10: Simulate Expiration ─────────

    force_authorization_expiration(

        authorization_id

    )

    response = client.get(

        f"/checkout/authorization/{authorization_id}"

    )

    assert response.status_code == 410

    print("PASS: Expired authorization rejected")


    # ── TEST 11: Block Payment Initiation ────

    response = create_session(

        PRO_PLAN_ID,

        authorization_id

    )

    assert response.status_code == 410

    print("PASS: Expired checkout cannot issue credentials")


    # ── TEST 12: Prevent Premature Replacement

    response = client.post(

        "/checkout/authorize",

        headers=HEADERS

    )

    assert response.status_code == 409

    print("PASS: Unresolved checkout blocks replacement")


    # ── TEST 13: Run Expiration Worker ───────

    processed = process_cleanup_candidate({

        "authorization_id": UUID(
            authorization_id
        ),

        "user_id": TEST_USER_ID

    })

    assert processed is True

    print("PASS: Expiration worker processed authorization")


    # ── TEST 14: Verify Actual Stripe State ──

    stripe_session = retrieve_stripe_session(

        pro_session_id

    )

    assert stripe_session.status == "expired"

    assert stripe_session.payment_status == "unpaid"

    print("PASS: Stripe confirms Session expiration")


    # ── TEST 15: Verify Local Database State ─

    rows = execute_query(

        """
        SELECT

            a.status AS authorization_status,

            s.status AS session_status,

            a.closed_at

        FROM public.checkout_authorizations AS a

        JOIN public.checkout_sessions AS s

            ON s.authorization_id =
                a.authorization_id

        WHERE a.authorization_id = :authorization_id

        AND s.stripe_session_id = :session_id

        AND a.user_id = :user_id

        AND a.livemode = false

        AND s.livemode = false
        """,

        {

            "authorization_id": UUID(
                authorization_id
            ),

            "session_id": pro_session_id,

            "user_id": TEST_USER_ID

        }

    )

    assert len(rows) == 1

    assert rows[0]["authorization_status"] == "expired"

    assert rows[0]["session_status"] == "expired"

    assert rows[0]["closed_at"] is not None

    print("PASS: Database expiration synchronized")


    # ── TEST 16: Begin New Checkout ─────────

    new_authorization = authorize_checkout()

    assert (

        new_authorization["authorization_id"]

        != authorization_id

    )

    assert (

        new_authorization["expires_at"]

        - new_authorization["created_at"]

        == 900

    )

    print("PASS: New checkout authorization permitted")


    print("\nALL 16 INTEGRATION TESTS PASSED")


# ==========================================
# CLEANUP TEST AUTHORIZATIONS
# ==========================================

def cleanup():

    for authorization_id in created_authorizations:

        try:

            rows = execute_query(

                """
                SELECT status

                FROM public.checkout_authorizations

                WHERE authorization_id =
                    :authorization_id

                AND user_id = :user_id

                AND livemode = false
                """,

                {

                    "authorization_id": UUID(
                        authorization_id
                    ),

                    "user_id": TEST_USER_ID

                }

            )

            if not rows:

                continue

            if rows[0]["status"] == "active":

                force_authorization_expiration(

                    authorization_id

                )

            processed = process_cleanup_candidate({

                "authorization_id": UUID(
                    authorization_id
                ),

                "user_id": TEST_USER_ID

            })

            if not processed:

                raise RuntimeError(
                    "Worker did not confirm cleanup"
                )

            print(

                f"Cleanup complete: "
                f"{authorization_id}"

            )

        except Exception as error:

            print(

                f"WARNING: Cleanup failed for "
                f"{authorization_id}: "
                f"{type(error).__name__}"

            )


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:

        run_tests()

    finally:

        try:

            cleanup()

        finally:

            app.dependency_overrides.pop(

                get_checkout_user_id,

                None

            )

            client.close()
