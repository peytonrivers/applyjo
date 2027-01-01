
import os

from uuid import UUID, uuid4

from threading import Barrier

from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from main import app

from auth import get_checkout_user_id

from checkout import retrieve_stripe_session

from test_checkout_authorization import (
    TEST_USER_ID,
    STARTER_PLAN_ID,
    HEADERS,
    execute_query,
    verify_test_environment,
    authorize_checkout,
    created_authorizations,
    cleanup,
    client
)


# ==========================================
# TEST CONFIGURATION
# ==========================================

USER_A = TEST_USER_ID

USER_B = os.getenv("CHECKOUT_TEST_USER_B")

CONCURRENT_REQUESTS = 5


# ==========================================
# AUTHENTICATE AS TEST USER
# ==========================================

def authenticate_as(user_id):

    app.dependency_overrides[
        get_checkout_user_id
    ] = lambda: user_id


# ==========================================
# VERIFY SECOND TEST USER
# ==========================================

def verify_second_user():

    if not USER_B:

        raise RuntimeError(
            "CHECKOUT_TEST_USER_B is not configured"
        )

    UUID(USER_B)

    assert UUID(USER_A) != UUID(USER_B), (
        "Test users must be different"
    )

    rows = execute_query(
        """
        SELECT user_id

        FROM public.users

        WHERE user_id = :user_id
        """,
        {
            "user_id": USER_B
        }
    )

    assert len(rows) == 1, (
        "Second test user does not exist"
    )

    print("PASS: Two distinct test users verified")


# ==========================================
# CONCURRENT POST REQUESTS
# ==========================================

def concurrent_post(path, payload=None):

    barrier = Barrier(CONCURRENT_REQUESTS)

    def send_request():

        with TestClient(app) as local_client:

            barrier.wait(timeout=30)

            return local_client.post(

                path,

                headers=HEADERS,

                json=payload

            )

    with ThreadPoolExecutor(

        max_workers=CONCURRENT_REQUESTS

    ) as executor:

        futures = [

            executor.submit(send_request)

            for _ in range(CONCURRENT_REQUESTS)

        ]

        return [

            future.result()

            for future in futures

        ]


# ==========================================
# RUN SECURITY AND CONCURRENCY TESTS
# ==========================================

def run_tests():

    verify_test_environment()

    verify_second_user()

    authenticate_as(USER_A)


    # ======================================
    # TEST 1: CONCURRENT AUTHORIZATION
    # ======================================

    responses = concurrent_post(
        "/checkout/authorize"
    )

    # Track successful authorizations before
    # asserting results so cleanup can find them.

    for response in responses:

        if response.status_code == 200:

            authorization_id = response.json()[
                "authorization_id"
            ]

            if authorization_id not in (
                created_authorizations
            ):

                created_authorizations.append(
                    authorization_id
                )

    assert all(

        response.status_code == 200

        for response in responses

    ), [r.status_code for r in responses]

    authorizations = [

        response.json()

        for response in responses

    ]

    authorization_ids = {

        item["authorization_id"]

        for item in authorizations

    }

    assert len(authorization_ids) == 1

    authorization_id = authorization_ids.pop()

    print(
        "PASS: Five concurrent requests "
        "created one authorization"
    )


    # ======================================
    # TEST 2: IDENTICAL EXPIRATION
    # ======================================

    expiration_times = {

        item["expires_at"]

        for item in authorizations

    }

    assert len(expiration_times) == 1

    original_expiration = expiration_times.pop()

    print(
        "PASS: Concurrent authorizations "
        "preserve expiration"
    )


    # ======================================
    # TEST 3: CONCURRENT SESSION CREATION
    # ======================================

    payload = {

        "plan_id": STARTER_PLAN_ID,

        "authorization_id": authorization_id

    }

    responses = concurrent_post(

        "/checkout/create-session",

        payload

    )

    assert all(

        response.status_code == 200

        for response in responses

    ), [r.status_code for r in responses]

    sessions = [

        response.json()

        for response in responses

    ]

    session_ids = {

        item["session_id"]

        for item in sessions

    }

    assert len(session_ids) == 1

    stripe_session_id = session_ids.pop()

    assert stripe_session_id.startswith(
        "cs_test_"
    )

    assert sum(

        item["reused"] is False

        for item in sessions

    ) == 1

    print(
        "PASS: Five concurrent requests "
        "returned one Stripe Session"
    )


    # ======================================
    # TEST 4: EXPIRATION PRESERVED
    # ======================================

    assert all(

        item["authorization_id"]
        == authorization_id

        and

        item["authorization_expires_at"]
        == original_expiration

        for item in sessions

    )

    print(
        "PASS: Concurrent checkout requests "
        "cannot extend authorization"
    )


    # ======================================
    # TEST 5: DATABASE DUPLICATE PROTECTION
    # ======================================

    counts = execute_query(
        """
        SELECT

            (
                SELECT COUNT(*)

                FROM public.checkout_authorizations

                WHERE user_id = :user_id

                AND livemode = false

                AND status = 'active'

            ) AS active_authorizations,

            (
                SELECT COUNT(*)

                FROM public.checkout_sessions

                WHERE user_id = :user_id

                AND livemode = false

                AND status = 'open'

            ) AS open_sessions,

            (
                SELECT COUNT(*)

                FROM public.checkout_creation_attempts

                WHERE user_id = :user_id

                AND livemode = false

            ) AS pending_attempts
        """,
        {
            "user_id": USER_A
        }
    )[0]

    assert counts["active_authorizations"] == 1

    assert counts["open_sessions"] == 1

    assert counts["pending_attempts"] == 0

    print(
        "PASS: Database contains one active "
        "authorization, one open Session, "
        "and zero pending attempts"
    )


    # ======================================
    # SWITCH TO SECOND AUTHENTICATED USER
    # ======================================

    authenticate_as(USER_B)


    # ======================================
    # TEST 6: CROSS-USER AUTHORIZATION ACCESS
    # ======================================

    response = client.get(

        f"/checkout/authorization/{authorization_id}"

    )

    assert response.status_code == 404

    print(
        "PASS: User B cannot access "
        "User A's authorization"
    )


    # ======================================
    # TEST 7: CROSS-USER SESSION CREATION
    # ======================================

    response = client.post(

        "/checkout/create-session",

        headers=HEADERS,

        json=payload

    )

    assert response.status_code == 404

    print(
        "PASS: User B cannot create a Session "
        "using User A's authorization"
    )


    # ======================================
    # TEST 8: CROSS-USER SESSION RETRIEVAL
    # ======================================

    response = client.get(

        f"/checkout/session/{stripe_session_id}"

    )

    assert response.status_code == 404

    print(
        "PASS: User B cannot retrieve "
        "User A's Stripe Session"
    )


    # ======================================
    # TEST 9: CROSS-USER SESSION EXPIRATION
    # ======================================

    response = client.post(

        f"/checkout/session/{stripe_session_id}/expire",

        headers=HEADERS

    )

    assert response.status_code == 404

    print(
        "PASS: User B cannot expire "
        "User A's Stripe Session"
    )


    # ======================================
    # TEST 10: NONEXISTENT AUTHORIZATION
    # ======================================

    response = client.post(

        "/checkout/create-session",

        headers=HEADERS,

        json={

            "plan_id": STARTER_PLAN_ID,

            "authorization_id": str(uuid4())

        }

    )

    assert response.status_code == 404

    print(
        "PASS: Nonexistent authorization rejected"
    )


    # ======================================
    # TEST 11: MISSING AUTHORIZATION
    # ======================================

    response = client.post(

        "/checkout/create-session",

        headers=HEADERS,

        json={

            "plan_id": STARTER_PLAN_ID

        }

    )

    assert response.status_code == 422

    print(
        "PASS: Missing authorization ID rejected"
    )


    # ======================================
    # TEST 12: ORIGINAL OWNER UNAFFECTED
    # ======================================

    authenticate_as(USER_A)

    response = client.get(

        f"/checkout/authorization/{authorization_id}"

    )

    assert response.status_code == 200

    assert (

        response.json()["expires_at"]

        == original_expiration

    )

    response = client.get(

        f"/checkout/session/{stripe_session_id}"

    )

    assert response.status_code == 200

    assert response.json()["status"] == "open"

    stripe_session = retrieve_stripe_session(

        stripe_session_id

    )

    assert stripe_session.status == "open"

    assert stripe_session.livemode is False

    print(
        "PASS: Original checkout remains valid "
        "after unauthorized access attempts"
    )


    print(

        "\nALL 12 SECURITY AND "
        "CONCURRENCY TESTS PASSED"

    )


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:

        run_tests()

    finally:

        try:

            authenticate_as(USER_A)

            cleanup()

        finally:

            app.dependency_overrides.pop(

                get_checkout_user_id,

                None

            )

            client.close()
