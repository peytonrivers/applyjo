import stripe
from applyjo_test_helpers import StripeResponse, verified_charge, mock_stripe_wrappers

from copy import deepcopy
from datetime import datetime, timezone
from unittest.mock import patch
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from stripe_webhook_worker import (
    reconcile_subscription,
    reconcile_paid_invoice,
    reconcile_failed_invoice,
    ReconciliationError,
    lock_checkout_user
)

from subscription_service import (
    ensure_sandbox_weekly_allowance
)

from test_webhook_database import (
    database_session,
    verify_test_environment,
    TEST_USER_ID,
    STARTER_PLAN_ID
)


# ============================================================
# TEST CONFIGURATION
# ============================================================

RUN_ID = uuid4().hex

STRIPE_SUBSCRIPTION_ID = f"sub_test_{RUN_ID}"

STRIPE_CUSTOMER_ID = f"cus_test_{RUN_ID}"

STRIPE_ITEM_ID = f"si_test_{RUN_ID}"

PLAN_ID = UUID(STARTER_PLAN_ID)

AMOUNT_CENTS = 1999


# ── Simulated Historical Billing Dates ──────────────────

INITIAL_START = datetime(
    2026, 10, 1, 15, 30,
    tzinfo=timezone.utc
)

INITIAL_END = datetime(
    2026, 11, 1, 15, 30,
    tzinfo=timezone.utc
)

RENEWAL_END = datetime(
    2026, 12, 1, 15, 30,
    tzinfo=timezone.utc
)

BEFORE_RENEWAL = datetime(
    2026, 10, 31, 15, 30,
    tzinfo=timezone.utc
)

AFTER_RENEWAL = datetime(
    2026, 11, 2, 15, 30,
    tzinfo=timezone.utc
)


# ============================================================
# SUBSCRIPTION OWNERSHIP FIXTURE
# ============================================================

subscription_item = {

    "id": STRIPE_ITEM_ID,

    "current_period_start":
        int(INITIAL_START.timestamp()),

    "current_period_end":
        int(INITIAL_END.timestamp())

}


ownership = {

    "user_id": TEST_USER_ID,

    "plan_id": PLAN_ID,
    "original_plan_id": PLAN_ID,
    "plan_revision": 1,
    "local_subscription": None,

    "plan": {

        "plan_id": PLAN_ID,

        "plan_name": "Starter",

        "price_cents": AMOUNT_CENTS,

        "currency": "usd",

        "billing_interval": "month",

        "weekly_swipe_limit": 50

    },

    "subscription": {

        "id": STRIPE_SUBSCRIPTION_ID,

        "customer": STRIPE_CUSTOMER_ID,

        "livemode": False,

        "status": "active",

        "cancel_at_period_end": False,

        "canceled_at": None

    },

    "subscription_item": subscription_item

}


# ============================================================
# INVOICE FIXTURES
# ============================================================

def make_invoice(
    name,
    billing_reason,
    start,
    end,
    paid
):

    return {

        "id": f"in_test_{name}_{RUN_ID}",

        "livemode": False,

        "customer": STRIPE_CUSTOMER_ID,
        "subscription": STRIPE_SUBSCRIPTION_ID,

        "billing_reason": billing_reason,

        "currency": "usd",

        "status": "paid" if paid else "open",

        "attempted": True,

        "amount_due": AMOUNT_CENTS,

        "amount_paid": AMOUNT_CENTS if paid else 0,

        "amount_remaining": 0 if paid else AMOUNT_CENTS,

        "status_transitions": {

            "paid_at": (
                int(start.timestamp()) if paid else None
            )

        },

        "test_period_start": start,

        "test_period_end": end

    }


initial_invoice = make_invoice(

    "initial",

    "subscription_create",

    INITIAL_START,

    INITIAL_END,

    True

)


failed_invoice = make_invoice(

    "renewal",

    "subscription_cycle",

    INITIAL_END,

    RENEWAL_END,

    False

)


recovered_invoice = make_invoice(

    "renewal",

    "subscription_cycle",

    INITIAL_END,

    RENEWAL_END,

    True

)


# ============================================================
# MOCK VERIFIED STRIPE RESPONSES
# ============================================================

def mock_verify_subscription_invoice(invoice, ownership):

    return (

        invoice["test_period_start"],

        invoice["test_period_end"]

    )


def mock_verify_paid_invoice(invoice, ownership):

    if invoice["status"] != "paid":

        raise ReconciliationError(
            "Invoice is not paid"
        )

    return {

        "period_start": invoice["test_period_start"],

        "period_end": invoice["test_period_end"],

        "amount_cents": AMOUNT_CENTS,

        "currency": "usd",

        "paid_at": datetime.fromtimestamp(

            invoice["status_transitions"]["paid_at"],

            tz=timezone.utc

        )

    }


def mock_verify_underlying_payment(invoice, ownership):

    identifier = invoice["id"]

    return {

        "stripe_invoice_payment_id":
            f"inpay_{identifier}",

        "stripe_payment_intent_id":
            f"pi_{identifier}",

        "stripe_charge_id":
            f"ch_{identifier}",

        "amount_cents": AMOUNT_CENTS,

        "currency": "usd"

    }


# ============================================================
# RETRIEVE SANDBOX SUBSCRIPTION
# ============================================================

def get_subscription(db, subscription_id):

    return db.execute(

        text("""

            SELECT *

            FROM sandbox.user_subscriptions

            WHERE subscription_id = :subscription_id

        """),

        {"subscription_id": subscription_id}

    ).mappings().one()


# ============================================================
# RETRIEVE SANDBOX PAYMENT
# ============================================================

def get_payment(db, invoice_id):

    return db.execute(

        text("""

            SELECT *

            FROM sandbox.payments

            WHERE stripe_invoice_id = :invoice_id

        """),

        {"invoice_id": invoice_id}

    ).mappings().one()


def count_payments(db, subscription_id):

    return db.execute(

        text("""

            SELECT COUNT(*)

            FROM sandbox.payments

            WHERE subscription_id = :subscription_id

        """),

        {"subscription_id": subscription_id}

    ).scalar_one()


# ============================================================
# PAYMENT PERSISTENCE INTEGRATION TESTS
# ============================================================

def mock_financial_api(function, *args, **kwargs):
    charges = {
        f"ch_{inv['id']}": f"pi_{inv['id']}"
        for inv in (initial_invoice, recovered_invoice)
    }
    if function == stripe.Charge.retrieve:
        charge_id, = args
        assert charge_id in charges
        return StripeResponse(verified_charge(charge_id, charges[charge_id], STRIPE_CUSTOMER_ID, AMOUNT_CENTS))
    if function in (stripe.Refund.list, stripe.Dispute.list):
        assert kwargs["charge"] in charges
        return StripeResponse({"data": [], "has_more": False})
    raise AssertionError("Unexpected financial API request")


def run_tests():

    verify_test_environment()

    subscription_id = None

    with database_session() as db:

        lock_checkout_user(

            db=db,

            user_id=TEST_USER_ID

        )


        with patch(

            "stripe_webhook_worker.verify_subscription_invoice",

            side_effect=mock_verify_subscription_invoice

        ), patch(

            "stripe_webhook_worker.verify_paid_invoice",

            side_effect=mock_verify_paid_invoice

        ), patch(

            "stripe_webhook_worker.verify_underlying_payment",

            side_effect=mock_verify_underlying_payment

        ), mock_stripe_wrappers(mock_financial_api):


            # ── TEST 1: Initial Subscription ─────────

            subscription_id = reconcile_subscription(

                db=db,

                ownership=ownership

            )

            subscription = get_subscription(
                db,
                subscription_id
            )

            assert subscription["user_id"] == TEST_USER_ID

            assert subscription["plan_id"] == PLAN_ID

            assert subscription["status"] == "active"

            assert subscription["started_at"] is None

            assert subscription["paid_through"] is None

            print(
                "PASS: Initial subscription created correctly"
            )


            ownership["local_subscription"] = {"subscription_id": subscription_id}

            # ── TEST 2: Duplicate Subscription ───────

            duplicate_id = reconcile_subscription(

                db=db,

                ownership=ownership

            )

            assert duplicate_id == subscription_id

            print(
                "PASS: Duplicate subscription preserves ID"
            )


            # ── TEST 3: Successful Payment ───────────

            first_payment_id = reconcile_paid_invoice(

                db=db,

                subscription_id=subscription_id,

                invoice=initial_invoice,

                ownership=ownership

            )

            payment = get_payment(

                db,

                initial_invoice["id"]

            )

            assert payment["payment_id"] == first_payment_id

            assert payment["status"] == "succeeded"

            assert payment["amount_cents"] == AMOUNT_CENTS

            assert payment["currency"] == "usd"

            assert payment["stripe_payment_intent_id"] == (

                f"pi_{initial_invoice['id']}"

            )

            assert payment["stripe_charge_id"] == (

                f"ch_{initial_invoice['id']}"

            )

            print(
                "PASS: Successful payment persisted correctly"
            )


            # ── TEST 4: Paid Coverage ────────────────

            subscription = get_subscription(

                db,

                subscription_id

            )

            assert subscription["started_at"] == INITIAL_START

            assert subscription["paid_through"] == INITIAL_END

            print(
                "PASS: Initial paid coverage established"
            )


            # ── TEST 5: Duplicate Payment ────────────

            duplicate_payment_id = reconcile_paid_invoice(

                db=db,

                subscription_id=subscription_id,

                invoice=initial_invoice,

                ownership=ownership

            )

            assert duplicate_payment_id == first_payment_id

            assert count_payments(db, subscription_id) == 1

            subscription = get_subscription(

                db,

                subscription_id

            )

            assert subscription["paid_through"] == INITIAL_END

            assert subscription["started_at"] == INITIAL_START

            print(
                "PASS: Duplicate payment does not extend coverage"
            )


            # ── Create Weekly Allowance ──────────────

            allowance = ensure_sandbox_weekly_allowance(

                db=db,

                subscription_id=subscription_id,

                now=BEFORE_RENEWAL

            )

            assert allowance is not None

            original_allowance_id = allowance["allowance_id"]


            # Simulate 32 applications used and
            # 2 applications refunded.

            db.execute(

                text("""

                    UPDATE sandbox.user_application_allowances

                    SET

                        swipes_used = 32,

                        swipes_refunded = 2

                    WHERE allowance_id = :allowance_id

                """),

                {"allowance_id": original_allowance_id}

            )


            # ── Simulate Failed Monthly Renewal ──────

            renewal_ownership = deepcopy(ownership)

            renewal_ownership["subscription"]["status"] = (

                "past_due"

            )

            renewal_ownership["subscription_item"].update({

                "current_period_start":
                    int(INITIAL_END.timestamp()),

                "current_period_end":
                    int(RENEWAL_END.timestamp())

            })


            reconcile_subscription(

                db=db,

                ownership=renewal_ownership

            )


            # ── TEST 6: Failed Renewal ───────────────

            failed_payment_id = reconcile_failed_invoice(

                db=db,

                subscription_id=subscription_id,

                invoice=failed_invoice,

                ownership=renewal_ownership

            )

            payment = get_payment(

                db,

                failed_invoice["id"]

            )

            assert payment["status"] == "failed"

            subscription = get_subscription(

                db,

                subscription_id

            )

            assert subscription["status"] == "past_due"

            assert subscription["paid_through"] == INITIAL_END

            assert ensure_sandbox_weekly_allowance(

                db=db,

                subscription_id=subscription_id,

                now=AFTER_RENEWAL

            ) is None

            print(
                "PASS: Failed renewal blocks access without extending coverage"
            )


            # ── Simulate Payment Recovery ────────────

            renewal_ownership["subscription"]["status"] = (

                "active"

            )

            reconcile_subscription(

                db=db,

                ownership=renewal_ownership

            )


            # ── TEST 7: Successful Recovery ──────────

            recovered_payment_id = reconcile_paid_invoice(

                db=db,

                subscription_id=subscription_id,

                invoice=recovered_invoice,

                ownership=renewal_ownership

            )

            assert recovered_payment_id == failed_payment_id

            payment = get_payment(

                db,

                recovered_invoice["id"]

            )

            assert payment["status"] == "succeeded"

            assert payment["failure_reason"] is None

            assert payment["stripe_payment_intent_id"] == (

                f"pi_{recovered_invoice['id']}"

            )

            assert count_payments(db, subscription_id) == 2

            print(
                "PASS: Successful recovery updates existing payment"
            )


            # ── TEST 8: Monthly Renewal ──────────────

            subscription = get_subscription(

                db,

                subscription_id

            )

            assert subscription["status"] == "active"

            assert subscription["started_at"] == INITIAL_START

            assert subscription["paid_through"] == RENEWAL_END

            print(
                "PASS: Renewal extends coverage and preserves original start"
            )


            # ── TEST 9: Outdated Failure Event ────────

            preserved_payment_id = reconcile_failed_invoice(

                db=db,

                subscription_id=subscription_id,

                invoice=failed_invoice,

                ownership=renewal_ownership

            )

            assert preserved_payment_id == recovered_payment_id

            payment = get_payment(

                db,

                recovered_invoice["id"]

            )

            assert payment["status"] == "succeeded"

            print(
                "PASS: Outdated failure cannot overwrite successful payment"
            )


            # ── TEST 10: Transaction ID Conflict ─────

            conflicting_transaction = (

                mock_verify_underlying_payment(

                    recovered_invoice,

                    renewal_ownership

                )

            )

            conflicting_transaction.update({

                "stripe_payment_intent_id":
                    f"pi_conflicting_{RUN_ID}",

                "stripe_charge_id":
                    f"ch_conflicting_{RUN_ID}"

            })


            try:

                with db.begin_nested():

                    with patch(

                        "stripe_webhook_worker.verify_underlying_payment",

                        return_value=conflicting_transaction

                    ):

                        reconcile_paid_invoice(

                            db=db,

                            subscription_id=subscription_id,

                            invoice=recovered_invoice,

                            ownership=renewal_ownership

                        )

            except ReconciliationError:

                pass

            else:

                raise AssertionError(

                    "Conflicting transaction IDs were accepted"

                )


            payment = get_payment(

                db,

                recovered_invoice["id"]

            )

            assert payment["stripe_payment_intent_id"] == (

                f"pi_{recovered_invoice['id']}"

            )

            assert payment["stripe_charge_id"] == (

                f"ch_{recovered_invoice['id']}"

            )

            print(
                "PASS: Existing transaction identifiers cannot be replaced"
            )


            # ── TEST 11: Reused Stripe Transaction ───

            reused_invoice = deepcopy(recovered_invoice)

            reused_invoice["id"] = f"in_reused_{RUN_ID}"


            existing_transaction = (

                mock_verify_underlying_payment(

                    recovered_invoice,

                    renewal_ownership

                )

            )


            try:

                with db.begin_nested():

                    with patch(

                        "stripe_webhook_worker.verify_underlying_payment",

                        return_value=existing_transaction

                    ):

                        reconcile_paid_invoice(

                            db=db,

                            subscription_id=subscription_id,

                            invoice=reused_invoice,

                            ownership=renewal_ownership

                        )

            except IntegrityError as error:

                assert getattr(

                    error.orig,

                    "pgcode",

                    None

                ) == "23505"

            else:

                raise AssertionError(

                    "Reused transaction identifiers were accepted"

                )


            assert count_payments(db, subscription_id) == 2

            print(
                "PASS: Database rejects reused Stripe transaction"
            )


            # ── TEST 12: Preserve Weekly Usage ───────

            allowance = ensure_sandbox_weekly_allowance(

                db=db,

                subscription_id=subscription_id,

                now=AFTER_RENEWAL

            )

            assert allowance is not None

            assert allowance["allowance_id"] == (

                original_allowance_id

            )

            assert allowance["swipes_used"] == 32

            assert allowance["swipes_refunded"] == 2

            assert allowance["remaining_swipes"] == 20

            print(
                "PASS: Monthly renewal preserves weekly usage"
            )


    # ========================================================
    # TEST 13: VERIFY COMPLETE TRANSACTION ROLLBACK
    # ========================================================

    with database_session() as db:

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

            assert count == 0, (

                f"Test records remain in {table}"

            )


    print(
        "PASS: All test subscription, payment and allowance records rolled back"
    )

    print(
        "\nALL 13 PAYMENT PERSISTENCE TESTS PASSED"
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    run_tests()
