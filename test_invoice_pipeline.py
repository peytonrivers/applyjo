from applyjo_test_helpers import StripeResponse, mock_stripe_wrappers

from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch
from uuid import UUID, uuid4

import stripe

from sqlalchemy import text

import stripe_webhook_worker as worker

from database.database import (
    CheckoutSessions,
    StripeWebhookEvents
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

PLAN_ID = UUID(STARTER_PLAN_ID)

AMOUNT_CENTS = 1999

SESSION_ID = f"cs_test_pipeline_{RUN_ID}"

SUBSCRIPTION_ID = f"sub_pipeline_{RUN_ID}"

CUSTOMER_ID = f"cus_pipeline_{RUN_ID}"

ITEM_ID = f"si_pipeline_{RUN_ID}"

INVOICE_ID = f"in_pipeline_{RUN_ID}"

INVOICE_PAYMENT_ID = f"inpay_pipeline_{RUN_ID}"

PAYMENT_INTENT_ID = f"pi_pipeline_{RUN_ID}"

CHARGE_ID = f"ch_pipeline_{RUN_ID}"


EVENT_IDS = [

    f"evt_pipeline_{RUN_ID}_{index}"

    for index in range(1, 8)

]


NOW = worker.utc_now().replace(microsecond=0)

PERIOD_START = NOW - timedelta(minutes=5)

PERIOD_END = PERIOD_START + timedelta(days=30)


# ============================================================
# MOCK STRIPE RESPONSE OBJECT
# ============================================================

# ============================================================
# CREATE AUTHORITATIVE STRIPE FIXTURES
# ============================================================

def build_fixtures():

    with database_session() as db:

        plan = worker.get_subscription_plan(

            db=db,

            plan_id=PLAN_ID

        )

        price_id = worker.get_stripe_price_id(plan)

        assert plan["price_cents"] == AMOUNT_CENTS

        assert plan["weekly_swipe_limit"] == 50


    metadata = {

        "user_id": TEST_USER_ID,

        "plan_id": str(PLAN_ID)

    }


    checkout = {

        "id": SESSION_ID,

        "livemode": False,

        "mode": "subscription",

        "status": "complete",

        "payment_status": "paid",

        "client_reference_id": TEST_USER_ID,

        "metadata": metadata,

        "customer": CUSTOMER_ID,

        "subscription": SUBSCRIPTION_ID,

        "created": int(

            (NOW - timedelta(minutes=10)).timestamp()

        ),

        "expires_at": int(

            (NOW + timedelta(minutes=20)).timestamp()

        )

    }


    subscription = {

        "id": SUBSCRIPTION_ID,

        "livemode": False,

        "metadata": metadata,

        "customer": CUSTOMER_ID,

        "status": "active",

        "cancel_at_period_end": False,

        "canceled_at": None,

        "items": {

            "has_more": False,

            "data": [

                {

                    "id": ITEM_ID,

                    "quantity": 1,

                    "current_period_start":
                        int(PERIOD_START.timestamp()),

                    "current_period_end":
                        int(PERIOD_END.timestamp()),

                    "price": {

                        "id": price_id,

                        "currency": "usd",

                        "unit_amount": AMOUNT_CENTS,

                        "recurring": {

                            "interval": "month",

                            "interval_count": 1

                        }

                    }

                }

            ]

        }

    }


    invoice = {

        "id": INVOICE_ID,

        "livemode": False,

        "customer": CUSTOMER_ID,

        "currency": "usd",

        "billing_reason": "subscription_create",

        "status": "paid",

        "attempted": True,

        "amount_paid": AMOUNT_CENTS,

        "amount_due": AMOUNT_CENTS,

        "amount_remaining": 0,

        "paid_out_of_band": False,

        "status_transitions": {

            "paid_at": int(PERIOD_START.timestamp())

        },

        "parent": {

            "subscription_details": {

                "subscription": SUBSCRIPTION_ID

            }

        },

        "lines": {

            "has_more": False,

            "data": [

                {

                    "quantity": 1,

                    "amount": AMOUNT_CENTS,

                    "currency": "usd",

                    "pricing": {

                        "price_details": {

                            "price": price_id

                        }

                    },

                    "parent": {

                        "subscription_item_details": {

                            "subscription_item": ITEM_ID,

                            "proration": False

                        }

                    },

                    "period": {

                        "start":
                            int(PERIOD_START.timestamp()),

                        "end":
                            int(PERIOD_END.timestamp())

                    }

                }

            ]

        }

    }


    invoice_payments = {

        "has_more": False,

        "data": [

            {

                "id": INVOICE_PAYMENT_ID,

                "livemode": False,

                "invoice": INVOICE_ID,

                "status": "paid",

                "amount_paid": AMOUNT_CENTS,

                "currency": "usd",

                "payment": {

                    "type": "payment_intent",

                    "payment_intent": PAYMENT_INTENT_ID

                }

            }

        ]

    }


    payment_intent = {

        "id": PAYMENT_INTENT_ID,

        "livemode": False,

        "status": "succeeded",

        "customer": CUSTOMER_ID,

        "currency": "usd",

        "amount": AMOUNT_CENTS,

        "amount_received": AMOUNT_CENTS,

        "latest_charge": CHARGE_ID

    }


    charge = {

        "id": CHARGE_ID,

        "livemode": False,

        "payment_intent": PAYMENT_INTENT_ID,

        "customer": CUSTOMER_ID,

        "status": "succeeded",

        "paid": True,

        "captured": True,

        "currency": "usd",

        "amount": AMOUNT_CENTS,

        "amount_captured": AMOUNT_CENTS,

        "refunded": False,

        "amount_refunded": 0,

        "disputed": False

    }


    return {

        "checkout": checkout,

        "subscription": subscription,

        "invoice": invoice,

        "invoice_payments": invoice_payments,

        "payment_intent": payment_intent,

        "charge": charge

    }


# ============================================================
# MOCK EXTERNAL STRIPE API CALLS ONLY
# ============================================================

def mock_stripe_api(fixtures):

    def api_call(function, *args, **kwargs):

        if function == stripe.Subscription.retrieve:

            assert args == (SUBSCRIPTION_ID,)

            return StripeResponse(

                fixtures["subscription"]

            )


        if function == stripe.Invoice.retrieve:

            assert args == (INVOICE_ID,)

            return StripeResponse(

                fixtures["invoice"]

            )


        if function == stripe.checkout.Session.list:

            assert kwargs["subscription"] == SUBSCRIPTION_ID

            return StripeResponse({

                "has_more": False,

                "data": [

                    fixtures["checkout"]

                ]

            })


        if function == stripe.checkout.Session.retrieve:

            assert args == (SESSION_ID,)

            return StripeResponse(

                fixtures["checkout"]

            )


        if function == stripe.InvoicePayment.list:

            assert kwargs["invoice"] == INVOICE_ID

            return StripeResponse(

                fixtures["invoice_payments"]

            )


        if function == stripe.PaymentIntent.retrieve:

            assert args == (PAYMENT_INTENT_ID,)

            return StripeResponse(

                fixtures["payment_intent"]

            )


        if function == stripe.Charge.retrieve:

            assert args == (CHARGE_ID,)

            return StripeResponse(

                fixtures["charge"]

            )


        if function in (stripe.Refund.list, stripe.Dispute.list):
            assert kwargs["charge"] == CHARGE_ID
            key = "refunds" if function == stripe.Refund.list else "disputes"
            return StripeResponse({"data": fixtures.get(key, []), "has_more": False})

        if function == stripe.Invoice.list:

            assert kwargs["subscription"] == SUBSCRIPTION_ID

            return StripeResponse({

                "has_more": False,

                "data": [

                    fixtures["invoice"]

                ]

            })


        raise AssertionError(

            "Unexpected Stripe API request"

        )


    return api_call


# ============================================================
# CREATE LOCAL CHECKOUT FIXTURE
# ============================================================

def create_checkout():

    with database_session() as db:

        worker.lock_checkout_user(

            db=db,

            user_id=TEST_USER_ID

        )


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

            "Test account already has an open "
            "or completed sandbox checkout"

        )


        record = CheckoutSessions(

            stripe_session_id=SESSION_ID,

            user_id=TEST_USER_ID,

            plan_id=PLAN_ID,

            livemode=False,

            status="open",

            payment_status="unpaid",

            authorization_id=None,

            created_at=NOW - timedelta(minutes=10),

            expires_at=NOW + timedelta(minutes=20),

            updated_at=NOW

        )


        db.add(record)

        db.commit()


# ============================================================
# CREATE A TARGETED WEBHOOK EVENT
# ============================================================

def create_event(

    stripe_event_id,

    event_type="invoice.paid"

):

    with database_session() as db:

        db.add(

            StripeWebhookEvents(

                stripe_event_id=stripe_event_id,

                event_type=event_type,

                stripe_object_id=INVOICE_ID,

                livemode=False,

                event_created_at=worker.utc_now(),

                received_at=worker.utc_now(),

                status="pending",

                attempt_count=0,

                next_attempt_at=worker.utc_now()

            )

        )

        db.commit()


# ============================================================
# EXECUTE ACTUAL WEBHOOK PIPELINE
# ============================================================

def process_event(stripe_event_id, fixtures):

    original_selector = worker.get_next_webhook_event

    external_api = mock_stripe_api(fixtures)


    def select_only_test_event(db):

        return original_selector(

            db=db,

            stripe_event_id=stripe_event_id

        )


    with database_session() as db:

        with patch(

            "stripe_webhook_worker.get_next_webhook_event",

            side_effect=select_only_test_event

        ), mock_stripe_wrappers(external_api):

            return worker.process_next_webhook_event(db)


# ============================================================
# READ DATABASE STATE
# ============================================================

def get_event(stripe_event_id):

    with database_session() as db:

        event = db.query(

            StripeWebhookEvents

        ).filter(

            StripeWebhookEvents.stripe_event_id
                == stripe_event_id,

            StripeWebhookEvents.livemode.is_(False)

        ).one()


        return {

            "status": event.status,

            "attempt_count": event.attempt_count,

            "last_error": event.last_error,

            "processed_at": event.processed_at

        }


def get_billing_state():

    with database_session() as db:

        subscription = db.execute(

            text("""

                SELECT *

                FROM sandbox.user_subscriptions

                WHERE stripe_subscription_id = :stripe_id

                AND user_id = :user_id

            """),

            {

                "stripe_id": SUBSCRIPTION_ID,

                "user_id": TEST_USER_ID

            }

        ).mappings().one_or_none()


        if subscription is None:

            return None, [], []


        params = {

            "subscription_id":
                subscription["subscription_id"]

        }


        payments = db.execute(

            text("""

                SELECT *

                FROM sandbox.payments

                WHERE subscription_id = :subscription_id

            """),

            params

        ).mappings().all()


        allowances = db.execute(

            text("""

                SELECT *

                FROM sandbox.user_application_allowances

                WHERE subscription_id = :subscription_id

                ORDER BY period_start

            """),

            params

        ).mappings().all()


        return (

            dict(subscription),

            [dict(payment) for payment in payments],

            [dict(allowance) for allowance in allowances]

        )


def assert_processed(stripe_event_id):

    event = get_event(stripe_event_id)

    assert event["status"] == "processed", event

    assert event["processed_at"] is not None

    assert event["last_error"] is None


def assert_failed(stripe_event_id):

    event = get_event(stripe_event_id)

    assert event["status"] == "failed", event

    assert event["processed_at"] is None

    assert event["last_error"] is not None


# ============================================================
# FULL INVOICE PIPELINE TESTS
# ============================================================

def run_tests():

    fixtures = build_fixtures()

    create_checkout()


    # ── TEST 1: Invalid Charge Rejected ──────────

    invalid = deepcopy(fixtures)

    invalid["charge"]["captured"] = False

    create_event(EVENT_IDS[0])

    assert process_event(

        EVENT_IDS[0],

        invalid

    ) is True

    assert_failed(EVENT_IDS[0])

    print(

        "PASS: Full pipeline rejects uncaptured charge"

    )


    # ── TEST 2: Complete Billing Rollback ─────────

    subscription, payments, allowances = (

        get_billing_state()

    )

    assert subscription is None

    assert payments == []

    assert allowances == []


    with database_session() as db:

        checkout = db.query(

            CheckoutSessions

        ).filter(

            CheckoutSessions.stripe_session_id
                == SESSION_ID,

            CheckoutSessions.livemode.is_(False)

        ).one()

        assert checkout.status == "open"

        assert checkout.payment_status == "unpaid"


    print(

        "PASS: Failed payment rolls back subscription "
        "and checkout changes"

    )


    # ── TEST 3: Retry Same Event Successfully ─────

    with database_session() as db:

        event = db.query(

            StripeWebhookEvents

        ).filter(

            StripeWebhookEvents.stripe_event_id
                == EVENT_IDS[0]

        ).one()

        event.next_attempt_at = (

            worker.utc_now() - timedelta(seconds=1)

        )

        db.commit()


    assert process_event(

        EVENT_IDS[0],

        fixtures

    ) is True


    assert_processed(EVENT_IDS[0])

    assert get_event(EVENT_IDS[0])["attempt_count"] == 2

    print(

        "PASS: Failed event successfully reconciled on retry"

    )


    # ── TEST 4: Subscription Persistence ──────────

    subscription, payments, allowances = (

        get_billing_state()

    )

    assert subscription is not None

    assert subscription["status"] == "active"

    assert subscription["user_id"] == TEST_USER_ID

    assert subscription["plan_id"] == PLAN_ID

    assert subscription["started_at"] == PERIOD_START

    assert subscription["paid_through"] == PERIOD_END

    local_subscription_id = (

        subscription["subscription_id"]

    )

    print(

        "PASS: Full pipeline establishes verified paid subscription"

    )


    # ── TEST 5: Payment Persistence ───────────────

    assert len(payments) == 1

    assert payments[0]["status"] == "succeeded"

    assert payments[0]["amount_cents"] == AMOUNT_CENTS

    assert payments[0]["stripe_invoice_id"] == INVOICE_ID

    assert payments[0]["stripe_payment_intent_id"] == (

        PAYMENT_INTENT_ID

    )

    assert payments[0]["stripe_charge_id"] == CHARGE_ID

    original_payment_id = payments[0]["payment_id"]

    print(

        "PASS: Verified Stripe transaction persisted"

    )


    # ── TEST 6: Weekly Allowance Created ──────────

    assert len(allowances) == 1

    assert allowances[0]["weekly_swipe_limit"] == 50

    assert allowances[0]["swipes_used"] == 0

    original_allowance_id = allowances[0]["allowance_id"]

    print(

        "PASS: Full pipeline creates first weekly allowance"

    )


    # ── TEST 7: Checkout Synchronization ──────────

    with database_session() as db:

        checkout = db.query(

            CheckoutSessions

        ).filter(

            CheckoutSessions.stripe_session_id
                == SESSION_ID,

            CheckoutSessions.livemode.is_(False)

        ).one()

        assert checkout.status == "complete"

        assert checkout.payment_status == "paid"

        assert checkout.completed_at is not None


    print(

        "PASS: Original checkout synchronized correctly"

    )


    # ── Simulate Application Usage ────────────────

    with database_session() as db:

        db.execute(

            text("""

                UPDATE sandbox.user_application_allowances

                SET

                    swipes_used = 32,

                    swipes_refunded = 2

                WHERE allowance_id = :allowance_id

                AND subscription_id = :subscription_id

            """),

            {

                "allowance_id": original_allowance_id,

                "subscription_id": local_subscription_id

            }

        )

        db.commit()


    # ── TEST 8: Duplicate Invoice Event ───────────

    create_event(EVENT_IDS[1])

    assert process_event(

        EVENT_IDS[1],

        fixtures

    ) is True

    assert_processed(EVENT_IDS[1])


    subscription, payments, allowances = (

        get_billing_state()

    )

    assert subscription["subscription_id"] == (

        local_subscription_id

    )

    assert len(payments) == 1

    assert payments[0]["payment_id"] == original_payment_id

    assert subscription["paid_through"] == PERIOD_END

    print(

        "PASS: Duplicate invoice event cannot duplicate payment"

    )


    # ── TEST 9: Existing Allowance Preserved ──────

    assert len(allowances) == 1

    assert allowances[0]["allowance_id"] == (

        original_allowance_id

    )

    assert allowances[0]["swipes_used"] == 32

    assert allowances[0]["swipes_refunded"] == 2

    print(

        "PASS: Duplicate webhook preserves allowance usage"

    )


    # ── TEST 10: Outdated Failed Payment Event ────

    create_event(

        EVENT_IDS[2],

        event_type="invoice.payment_failed"

    )


    assert process_event(

        EVENT_IDS[2],

        fixtures

    ) is True

    assert_processed(EVENT_IDS[2])


    subscription, payments, allowances = (

        get_billing_state()

    )

    assert payments[0]["status"] == "succeeded"

    assert subscription["status"] == "active"

    assert allowances[0]["swipes_used"] == 32

    print(

        "PASS: Outdated failure event preserves successful payment"

    )


    # ── TEST 11: Customer Ownership Mismatch ──────

    invalid = deepcopy(fixtures)

    invalid["payment_intent"]["customer"] = (

        "cus_wrong_customer"

    )

    create_event(EVENT_IDS[3])

    assert process_event(

        EVENT_IDS[3],

        invalid

    ) is True

    assert_failed(EVENT_IDS[3])

    print(

        "PASS: Full pipeline rejects mismatched payment customer"

    )


    # ── TEST 12: Live Stripe Resource Rejection ───

    invalid = deepcopy(fixtures)

    invalid["invoice"]["livemode"] = True

    create_event(EVENT_IDS[4])

    assert process_event(

        EVENT_IDS[4],

        invalid

    ) is True

    assert_failed(EVENT_IDS[4])

    print(

        "PASS: Full pipeline rejects live Stripe invoice"

    )


    # ── TEST 13: Subscription Metadata Mismatch ───

    invalid = deepcopy(fixtures)

    invalid["subscription"]["metadata"]["plan_id"] = (

        str(uuid4())

    )

    create_event(EVENT_IDS[5])

    assert process_event(

        EVENT_IDS[5],

        invalid

    ) is True

    assert_failed(EVENT_IDS[5])

    print(

        "PASS: Full pipeline rejects invalid subscription plan"

    )


    # ── TEST 14: Refunded Charge Blocks Financial Access ────────

    invalid = deepcopy(fixtures)

    invalid["charge"]["amount_refunded"] = 500
    invalid["refunds"] = [{
        "id": f"re_pipeline_{RUN_ID}", "object": "refund",
        "livemode": False, "charge": CHARGE_ID,
        "payment_intent": PAYMENT_INTENT_ID, "amount": 500,
        "currency": "usd", "status": "succeeded",
        "created": int(NOW.timestamp())
    }]

    create_event(EVENT_IDS[6])

    assert process_event(

        EVENT_IDS[6],

        invalid

    ) is True

    assert_processed(EVENT_IDS[6])

    print(

        "PASS: Full pipeline records partially refunded charge"

    )


    # ── TEST 15: Billing State Remains Protected ──

    subscription, payments, allowances = (

        get_billing_state()

    )

    assert subscription["subscription_id"] == (

        local_subscription_id

    )

    assert subscription["started_at"] == PERIOD_START

    assert subscription["paid_through"] == PERIOD_END

    assert subscription["status"] == "active"

    assert len(payments) == 1

    assert payments[0]["payment_id"] == original_payment_id

    assert payments[0]["status"] == "partially_refunded"
    assert payments[0]["financial_access_blocked"] is True
    assert payments[0]["refunded_amount_cents"] == 500
    with database_session() as db:
        assert worker.ensure_sandbox_weekly_allowance(
            db, local_subscription_id, now=worker.utc_now()
        ) is None

    assert len(allowances) == 1

    assert allowances[0]["swipes_used"] == 32

    assert allowances[0]["swipes_refunded"] == 2

    print(

        "PASS: Refund blocks new access while preserving billing history"

    )


    # ── TEST 16: Processed Event Cannot Repeat ─────

    assert process_event(

        EVENT_IDS[1],

        fixtures

    ) is False

    print(

        "PASS: Processed event cannot be processed again"

    )


# ============================================================
# CLEAN UP ONLY THIS TEST RUN
# ============================================================

def cleanup():

    with database_session() as db:

        worker.lock_checkout_user(

            db=db,

            user_id=TEST_USER_ID

        )


        params = {

            "stripe_id": SUBSCRIPTION_ID,

            "user_id": TEST_USER_ID

        }


        for table in ("payment_refunds", "payment_disputes"):
            db.execute(text(f"""
                DELETE FROM sandbox.{table}
                WHERE payment_id IN (
                    SELECT p.payment_id FROM sandbox.payments p
                    JOIN sandbox.user_subscriptions s ON s.subscription_id=p.subscription_id
                    WHERE s.stripe_subscription_id=:stripe_id AND s.user_id=:user_id
                )
            """), params)

        for table in (

            "user_application_allowances",

            "payments"

        ):

            db.execute(

                text(f"""

                    DELETE FROM sandbox.{table}

                    WHERE subscription_id IN (

                        SELECT subscription_id

                        FROM sandbox.user_subscriptions

                        WHERE stripe_subscription_id = :stripe_id

                        AND user_id = :user_id

                    )

                """),

                params

            )


        db.execute(

            text("""

                DELETE FROM sandbox.user_subscriptions

                WHERE stripe_subscription_id = :stripe_id

                AND user_id = :user_id

            """),

            params

        )


        db.execute(

            text("""

                DELETE FROM public.checkout_sessions

                WHERE stripe_session_id = :session_id

                AND user_id = :user_id

                AND livemode = false

            """),

            {

                "session_id": SESSION_ID,

                "user_id": TEST_USER_ID

            }

        )


        for stripe_event_id in EVENT_IDS:

            db.execute(

                text("""

                    DELETE FROM public.stripe_webhook_events

                    WHERE stripe_event_id = :stripe_event_id

                    AND stripe_object_id = :invoice_id

                    AND livemode = false

                """),

                {

                    "stripe_event_id": stripe_event_id,

                    "invoice_id": INVOICE_ID

                }

            )


        db.commit()


    print(

        "PASS: All isolated invoice pipeline fixtures cleaned up"

    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    verify_test_environment()

    print(f"Test run ID: {RUN_ID}")

    try:

        run_tests()

    finally:

        cleanup()


    print(

        "\nALL 16 INVOICE PIPELINE TESTS PASSED"

    )
