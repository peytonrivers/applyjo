
from copy import deepcopy

from datetime import datetime, timezone

from unittest.mock import Mock, patch

from uuid import UUID, uuid4

from stripe_webhook_worker import (
    resolve_subscription_started_at,
    ReconciliationError
)


# ============================================================
# TEST CONFIGURATION
# ============================================================

USER_ID = "b9da5d57-e4a2-4fb7-be10-450d9bf74f9b"

PLAN_ID = UUID(
    "32f4f981-1a73-43ca-b58c-9ab5d36c63a5"
)

SUBSCRIPTION_ID = uuid4()

INITIAL_PAID_AT = datetime(
    2026, 12, 24, 15, 30,
    tzinfo=timezone.utc
)

RENEWAL_PAID_AT = datetime(
    2027, 1, 24, 15, 30,
    tzinfo=timezone.utc
)

NEXT_RENEWAL_AT = datetime(
    2027, 2, 24, 15, 30,
    tzinfo=timezone.utc
)


ownership = {

    "user_id": USER_ID,

    "plan_id": PLAN_ID,

    "subscription": {

        "id": "sub_chronological_test"

    }

}


initial_invoice = {

    "id": "in_initial_test",

    "billing_reason": "subscription_create"

}


renewal_invoice = {

    "id": "in_renewal_test",

    "billing_reason": "subscription_cycle"

}


initial_payment = {

    "paid_at": INITIAL_PAID_AT,

    "period_start": INITIAL_PAID_AT,

    "period_end": RENEWAL_PAID_AT,

    "amount_cents": 1999,

    "currency": "usd"

}


renewal_payment = {

    "paid_at": RENEWAL_PAID_AT,

    "period_start": RENEWAL_PAID_AT,

    "period_end": NEXT_RENEWAL_AT,

    "amount_cents": 1999,

    "currency": "usd"

}


# ============================================================
# SIMULATED DATABASE SESSION
# ============================================================

def make_database(started_at=None):

    db = Mock()

    record = {

        "started_at": started_at,

        "stripe_subscription_id":
            "sub_chronological_test",

        "user_id": USER_ID,

        "plan_id": PLAN_ID

    }

    db.execute.return_value.mappings.return_value \
        .one_or_none.return_value = record

    return db, record


# ============================================================
# SIMULATED VERIFIED INVOICE
# ============================================================

def mock_verify_paid_invoice(invoice, ownership):

    if invoice["id"] == initial_invoice["id"]:

        return deepcopy(initial_payment)

    if invoice["id"] == renewal_invoice["id"]:

        return deepcopy(renewal_payment)

    raise ReconciliationError(
        "Unknown test invoice"
    )


# ============================================================
# EXECUTE START DATE RESOLUTION
# ============================================================

def resolve(db, invoice):

    return resolve_subscription_started_at(

        db=db,

        subscription_id=SUBSCRIPTION_ID,

        invoice=invoice,

        ownership=ownership

    )


# ============================================================
# ASSERT RECONCILIATION REJECTION
# ============================================================

def assert_rejected(db, invoice):

    try:

        resolve(db, invoice)

    except ReconciliationError:

        return

    raise AssertionError(
        "Invalid reconciliation was accepted"
    )


# ============================================================
# RUN CHRONOLOGICAL TESTS
# ============================================================

def run_tests():

    with patch(

        "stripe_webhook_worker.validate_worker_environment"

    ), patch(

        "stripe_webhook_worker.verify_paid_invoice",

        side_effect=mock_verify_paid_invoice

    ), patch(

        "stripe_webhook_worker.retrieve_initial_paid_invoice",

        return_value=initial_invoice

    ) as retrieve_initial:


        # ── TEST 1: Initial Payment ────────────

        db, record = make_database()

        started_at = resolve(
            db,
            initial_invoice
        )

        assert started_at == INITIAL_PAID_AT

        retrieve_initial.assert_not_called()

        print(
            "PASS: Initial subscription start established"
        )


        # ── TEST 2: Normal Renewal ─────────────

        db, record = make_database(
            INITIAL_PAID_AT
        )

        started_at = resolve(
            db,
            renewal_invoice
        )

        assert started_at == INITIAL_PAID_AT

        retrieve_initial.assert_not_called()

        print(
            "PASS: Renewal preserves subscription start"
        )


        # ── TEST 3: Out-Of-Order Renewal ────────

        db, record = make_database()

        started_at = resolve(
            db,
            renewal_invoice
        )

        assert started_at == INITIAL_PAID_AT

        retrieve_initial.assert_called_once_with(
            ownership
        )

        print(
            "PASS: Out-of-order renewal recovers original start"
        )

        retrieve_initial.reset_mock()


        # ── TEST 4: Duplicate Initial Invoice ───

        db, record = make_database(
            INITIAL_PAID_AT
        )

        started_at = resolve(
            db,
            initial_invoice
        )

        assert started_at == INITIAL_PAID_AT

        retrieve_initial.assert_not_called()

        print(
            "PASS: Duplicate initial invoice preserves start"
        )


        # ── TEST 5: Conflicting Initial Date ────

        db, record = make_database(

            datetime(
                2026, 12, 23, 15, 30,
                tzinfo=timezone.utc
            )

        )

        assert_rejected(
            db,
            initial_invoice
        )

        print(
            "PASS: Conflicting initial payment date rejected"
        )


        # ── TEST 6: Earlier Payment ─────────────

        db, record = make_database(
            NEXT_RENEWAL_AT
        )

        assert_rejected(
            db,
            renewal_invoice
        )

        print(
            "PASS: Payment before established start rejected"
        )


        # ── TEST 7: Missing Subscription ────────

        db, record = make_database()

        db.execute.return_value.mappings.return_value \
            .one_or_none.return_value = None

        assert_rejected(
            db,
            initial_invoice
        )

        print(
            "PASS: Missing local subscription rejected"
        )


        # ── TEST 8: Ownership Mismatch ──────────

        db, record = make_database()

        record["user_id"] = str(uuid4())

        assert_rejected(
            db,
            initial_invoice
        )

        print(
            "PASS: Subscription ownership mismatch rejected"
        )


    print(
        "\nALL 8 CHRONOLOGICAL RECONCILIATION TESTS PASSED"
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    run_tests()
