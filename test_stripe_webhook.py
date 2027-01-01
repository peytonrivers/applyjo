
import os
import json
import time
import hmac
import hashlib
import uuid

from unittest.mock import patch
from fastapi.testclient import TestClient

from main import app

from database.database import (
    get_db,
    StripeWebhookEvents
)


# ============================================================
# TEST CONFIGURATION
# ============================================================

TEST_SIGNING_SECRET = "whsec_applyjo_simulated_test_secret"

ENDPOINT = "/stripe/webhook"

TEST_ENVIRONMENT = {

    "STRIPE_MODE": "test",

    "STRIPE_WEBHOOK_ENABLED": "true",

    "STRIPE_WEBHOOK_TEST_SECRET": TEST_SIGNING_SECRET

}

TEST_EVENT_IDS = set()

client = TestClient(app)


# ============================================================
# CREATE SIMULATED STRIPE EVENT
# ============================================================

def create_event(
    event_type="invoice.paid",
    livemode=False
):

    event_id = (
        "evt_applyjo_test_"
        + uuid.uuid4().hex
    )

    TEST_EVENT_IDS.add(event_id)

    return {

        "id": event_id,

        "object": "event",

        "api_version": "2026-12-16.endive",

        "created": int(time.time()),

        "livemode": livemode,

        "type": event_type,

        "data": {

            "object": {

                "id": (
                    "in_applyjo_test_"
                    + uuid.uuid4().hex
                ),

                "object": "invoice",

                "livemode": livemode,

                "status": "paid",

                "amount_paid": 1999,

                "currency": "usd"

            }

        }

    }


# ============================================================
# GENERATE STRIPE SIGNATURE
# ============================================================

def generate_signature(
    payload,
    secret=TEST_SIGNING_SECRET,
    timestamp=None
):

    if timestamp is None:

        timestamp = int(time.time())

    signed_payload = (

        str(timestamp).encode("utf-8")

        + b"."

        + payload

    )

    signature = hmac.new(

        key=secret.encode("utf-8"),

        msg=signed_payload,

        digestmod=hashlib.sha256

    ).hexdigest()

    return f"t={timestamp},v1={signature}"


# ============================================================
# SEND SIMULATED WEBHOOK
# ============================================================

def send_event(
    event,
    secret=TEST_SIGNING_SECRET,
    timestamp=None
):

    payload = json.dumps(
        event,
        separators=(",", ":")
    ).encode("utf-8")

    signature = generate_signature(

        payload=payload,

        secret=secret,

        timestamp=timestamp

    )

    return client.post(

        ENDPOINT,

        content=payload,

        headers={

            "Content-Type": "application/json",

            "Stripe-Signature": signature

        }

    )


# ============================================================
# VERIFY DATABASE RECORD
# ============================================================

def verify_event_record(
    event_id,
    expected_status
):

    dependency = get_db()

    db = next(dependency)

    try:

        records = db.query(
            StripeWebhookEvents
        ).filter(

            StripeWebhookEvents.stripe_event_id
            == event_id

        ).all()

        assert len(records) == 1, (
            f"Expected one record, "
            f"received {len(records)}"
        )

        record = records[0]

        assert record.status == expected_status

        assert record.livemode is False

        assert record.attempt_count == 0

        if expected_status == "pending":

            assert record.processed_at is None

        elif expected_status == "ignored":

            assert record.processed_at is not None

    finally:

        dependency.close()


# ============================================================
# VERIFY EVENT WAS NOT REGISTERED
# ============================================================

def verify_event_absent(event_id):

    dependency = get_db()

    db = next(dependency)

    try:

        record = db.query(
            StripeWebhookEvents
        ).filter(

            StripeWebhookEvents.stripe_event_id
            == event_id

        ).first()

        assert record is None, (
            "Unauthorized event was registered"
        )

    finally:

        dependency.close()


# ============================================================
# TEST 1 — WEBHOOK DISABLED
# ============================================================

def test_disabled_webhook():

    with patch.dict(
        os.environ,
        {"STRIPE_WEBHOOK_ENABLED": "false"}
    ):

        response = client.post(ENDPOINT)

        assert response.status_code == 503

    print("PASS: Disabled webhook protection")


# ============================================================
# TEST 2 — MISSING SIGNATURE
# ============================================================

def test_missing_signature():

    response = client.post(

        ENDPOINT,

        json=create_event()

    )

    assert response.status_code == 400

    print("PASS: Missing signature rejected")


# ============================================================
# TEST 3 — INVALID SIGNATURE
# ============================================================

def test_invalid_signature():

    event = create_event()

    response = send_event(

        event=event,

        secret="whsec_incorrect_secret"

    )

    assert response.status_code == 400

    verify_event_absent(event["id"])

    print("PASS: Invalid signature rejected")


# ============================================================
# TEST 4 — EXPIRED SIGNATURE
# ============================================================

def test_expired_signature():

    event = create_event()

    response = send_event(

        event=event,

        timestamp=int(time.time()) - 600

    )

    assert response.status_code == 400

    verify_event_absent(event["id"])

    print("PASS: Expired signature rejected")


# ============================================================
# TEST 5 — LIVE EVENT REJECTION
# ============================================================

def test_live_event():

    event = create_event(
        livemode=True
    )

    response = send_event(event)

    assert response.status_code == 400

    verify_event_absent(event["id"])

    print("PASS: Live event rejected")


# ============================================================
# TEST 6 — VALID WEBHOOK
# ============================================================

def test_valid_webhook():

    event = create_event()

    response = send_event(event)

    assert response.status_code == 200, (
        response.text
    )

    assert response.json()["received"] is True

    assert response.json()["duplicate"] is False

    verify_event_record(

        event_id=event["id"],

        expected_status="pending"

    )

    print("PASS: Valid webhook registered")


# ============================================================
# TEST 7 — DUPLICATE WEBHOOK
# ============================================================

def test_duplicate_webhook():

    event = create_event()

    first_response = send_event(event)

    second_response = send_event(event)

    assert first_response.status_code == 200

    assert second_response.status_code == 200

    assert first_response.json()["duplicate"] is False

    assert second_response.json()["duplicate"] is True

    verify_event_record(

        event_id=event["id"],

        expected_status="pending"

    )

    print("PASS: Duplicate event prevented")


# ============================================================
# TEST 8 — UNSUPPORTED EVENT
# ============================================================

def test_unsupported_event():

    event = create_event(

        event_type="invoice.created"

    )

    response = send_event(event)

    assert response.status_code == 200

    verify_event_record(

        event_id=event["id"],

        expected_status="ignored"

    )

    print("PASS: Unsupported event ignored")


# ============================================================
# TEST 9 — MODIFIED PAYLOAD
# ============================================================

def test_modified_payload():

    event = create_event()

    payload = json.dumps(event).encode("utf-8")

    signature = generate_signature(payload)

    event["data"]["object"]["amount_paid"] = 1

    modified_payload = json.dumps(
        event
    ).encode("utf-8")

    response = client.post(

        ENDPOINT,

        content=modified_payload,

        headers={

            "Content-Type": "application/json",

            "Stripe-Signature": signature

        }

    )

    assert response.status_code == 400

    verify_event_absent(event["id"])

    print("PASS: Modified payload rejected")


# ============================================================
# TEST 10 — OVERSIZED PAYLOAD
# ============================================================

def test_oversized_payload():

    payload = b"x" * (
        1024 * 1024 + 1
    )

    signature = generate_signature(payload)

    response = client.post(

        ENDPOINT,

        content=payload,

        headers={

            "Content-Type": "application/json",

            "Stripe-Signature": signature

        }

    )

    assert response.status_code == 413

    print("PASS: Oversized payload rejected")


# ============================================================
# REMOVE SIMULATED TEST EVENTS
# ============================================================

def cleanup_test_events():

    if not TEST_EVENT_IDS:

        return

    dependency = get_db()

    db = next(dependency)

    try:

        deleted = db.query(
            StripeWebhookEvents
        ).filter(

            StripeWebhookEvents.stripe_event_id.in_(

                TEST_EVENT_IDS

            ),

            StripeWebhookEvents.livemode.is_(False)

        ).delete(

            synchronize_session=False

        )

        db.commit()

        print(
            f"Cleaned up {deleted} simulated webhook records."
        )

    except Exception:

        db.rollback()

        raise

    finally:

        dependency.close()


# ============================================================
# RUN ALL WEBHOOK TESTS
# ============================================================

def run_tests():

    from payment_environment import STRIPE_MODE
    if STRIPE_MODE != "test":
        raise RuntimeError("Webhook tests require STRIPE_MODE=test")
    print("\n" + "=" * 60)

    print("APPLYJO STRIPE WEBHOOK TESTS")

    print("=" * 60 + "\n")

    tests = [

        test_disabled_webhook,

        test_missing_signature,

        test_invalid_signature,

        test_expired_signature,

        test_live_event,

        test_valid_webhook,

        test_duplicate_webhook,

        test_unsupported_event,

        test_modified_payload,

        test_oversized_payload

    ]

    try:

        with patch.dict(
            os.environ,
            TEST_ENVIRONMENT
        ):

            for test in tests:

                test()

    finally:

        cleanup_test_events()

    print("\n" + "=" * 60)

    print(
        f"ALL {len(tests)} WEBHOOK TESTS PASSED"
    )

    print("=" * 60)


if __name__ == "__main__":

    run_tests()
