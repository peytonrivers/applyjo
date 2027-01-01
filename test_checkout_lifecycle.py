
from copy import deepcopy
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import text

import stripe_webhook_worker as worker
import test_invoice_pipeline as pipeline

from database.database import (
    StripeWebhookEvents,
    CheckoutSessions
)

from test_webhook_database import (
    database_session,
    verify_test_environment,
    TEST_USER_ID
)


# ============================================================
# TEST CONFIGURATION
# ============================================================

AUTHORIZATION_ID = uuid4()

LIFECYCLE_EVENT_IDS = []

NOW = worker.utc_now()


# ============================================================
# CREATE CHECKOUT AUTHORIZATION
# ============================================================

def create_authorization():

    with database_session() as db:

        worker.lock_checkout_user(
            db=db,
            user_id=TEST_USER_ID
        )

        existing = db.execute(
            text("""
                SELECT COUNT(*)
                FROM public.checkout_authorizations
                WHERE user_id = :user_id
                AND livemode = false
                AND status = 'active'
            """),
            {"user_id": TEST_USER_ID}
        ).scalar_one()

        assert existing == 0, (
            "Test user already has an active authorization"
        )

        db.execute(
            text("""
                INSERT INTO public.checkout_authorizations (
                    authorization_id,
                    user_id,
                    livemode,
                    status,
                    created_at,
                    expires_at,
                    updated_at
                )
                VALUES (
                    :authorization_id,
                    :user_id,
                    false,
                    'active',
                    :created_at,
                    :expires_at,
                    :created_at
                )
            """),
            {
                "authorization_id": AUTHORIZATION_ID,
                "user_id": TEST_USER_ID,
                "created_at": NOW - timedelta(hours=2),
                "expires_at": NOW - timedelta(hours=1, minutes=30)
            }
        )

        db.execute(
            text("""
                UPDATE public.checkout_sessions
                SET authorization_id = :authorization_id
                WHERE stripe_session_id = :session_id
                AND user_id = :user_id
                AND livemode = false
            """),
            {
                "authorization_id": AUTHORIZATION_ID,
                "session_id": pipeline.SESSION_ID,
                "user_id": TEST_USER_ID
            }
        )

        db.commit()


# ============================================================
# RETRIEVE AUTHORIZATION STATUS
# ============================================================

def get_authorization():

    with database_session() as db:

        result = db.execute(
            text("""
                SELECT *
                FROM public.checkout_authorizations
                WHERE authorization_id = :authorization_id
                AND user_id = :user_id
                AND livemode = false
            """),
            {
                "authorization_id": AUTHORIZATION_ID,
                "user_id": TEST_USER_ID
            }
        ).mappings().one()

        return dict(result)


# ============================================================
# CREATE AND PROCESS LIFECYCLE EVENT
# ============================================================

def process_lifecycle_event(
    event_type,
    object_id,
    fixtures
):

    event_id = (
        f"evt_lifecycle_{pipeline.RUN_ID}_{uuid4().hex}"
    )

    LIFECYCLE_EVENT_IDS.append(event_id)

    with database_session() as db:

        db.add(
            StripeWebhookEvents(
                stripe_event_id=event_id,
                event_type=event_type,
                stripe_object_id=object_id,
                livemode=False,
                event_created_at=worker.utc_now(),
                received_at=worker.utc_now(),
                status="pending",
                attempt_count=0,
                next_attempt_at=worker.utc_now()
            )
        )

        db.commit()

    assert pipeline.process_event(
        event_id,
        fixtures
    ) is True

    pipeline.assert_processed(event_id)

    return event_id


# ============================================================
# VERIFY CURRENT ELIGIBILITY
# ============================================================

def get_current_allowance(subscription_id):

    with database_session() as db:

        allowance = worker.ensure_sandbox_weekly_allowance(
            db=db,
            subscription_id=subscription_id,
            now=worker.utc_now()
        )

        return (
            dict(allowance)
            if allowance is not None
            else None
        )


# ============================================================
# RUN LIFECYCLE TESTS
# ============================================================

def run_tests():

    paid_fixtures = pipeline.build_fixtures()

    unpaid_fixtures = deepcopy(paid_fixtures)

    unpaid_fixtures["checkout"]["payment_status"] = (
        "unpaid"
    )

    unpaid_fixtures["subscription"]["status"] = (
        "incomplete"
    )

    pipeline.create_checkout()

    create_authorization()


    # ── TEST 1: Checkout Completion ──────────────

    process_lifecycle_event(
        "checkout.session.completed",
        pipeline.SESSION_ID,
        unpaid_fixtures
    )

    with database_session() as db:

        checkout = db.query(
            CheckoutSessions
        ).filter(
            CheckoutSessions.stripe_session_id
                == pipeline.SESSION_ID,
            CheckoutSessions.livemode.is_(False)
        ).one()

        assert checkout.status == "complete"

        assert checkout.payment_status == "unpaid"

        assert checkout.completed_at is not None

    print(
        "PASS: Completed checkout synchronized"
    )


    # ── TEST 2: Authorization Closure ────────────

    authorization = get_authorization()

    assert authorization["status"] == "completed"

    assert authorization["closed_at"] is not None

    print(
        "PASS: Checkout authorization closed correctly after legacy deadline"
    )


    # ── TEST 3: Unpaid Subscription ───────────────

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert subscription is not None

    assert subscription["status"] == "incomplete"

    assert subscription["started_at"] is None

    assert subscription["paid_through"] is None

    assert payments == []

    assert allowances == []

    local_subscription_id = (
        subscription["subscription_id"]
    )

    print(
        "PASS: Completed unpaid checkout grants no access"
    )


    # ── TEST 4: Subscription Created ─────────────

    process_lifecycle_event(
        "customer.subscription.created",
        pipeline.SUBSCRIPTION_ID,
        unpaid_fixtures
    )

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert subscription["subscription_id"] == (
        local_subscription_id
    )

    assert payments == []

    assert allowances == []

    print(
        "PASS: Subscription creation preserves existing record"
    )


    # ── TEST 5: Async Payment Failed ─────────────

    process_lifecycle_event(
        "checkout.session.async_payment_failed",
        pipeline.SESSION_ID,
        unpaid_fixtures
    )

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert subscription["paid_through"] is None

    assert payments == []

    assert allowances == []

    print(
        "PASS: Asynchronous payment failure grants no access"
    )


    # ── TEST 6: Async Payment Succeeded ──────────

    process_lifecycle_event(
        "checkout.session.async_payment_succeeded",
        pipeline.SESSION_ID,
        paid_fixtures
    )

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert subscription["status"] == "active"

    assert subscription["started_at"] is None

    assert subscription["paid_through"] is None

    assert payments == []

    assert allowances == []

    print(
        "PASS: Async success cannot bypass invoice verification"
    )


    # ── TEST 7: Active But Unverified ────────────

    process_lifecycle_event(
        "customer.subscription.updated",
        pipeline.SUBSCRIPTION_ID,
        paid_fixtures
    )

    assert get_current_allowance(
        local_subscription_id
    ) is None

    print(
        "PASS: Active subscription alone cannot grant access"
    )


    # ── TEST 8: Verified Invoice Payment ─────────

    process_lifecycle_event(
        "invoice.paid",
        pipeline.INVOICE_ID,
        paid_fixtures
    )

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert subscription["status"] == "active"

    assert subscription["started_at"] == (
        pipeline.PERIOD_START
    )

    assert subscription["paid_through"] == (
        pipeline.PERIOD_END
    )

    assert len(payments) == 1

    assert payments[0]["status"] == "succeeded"
    assert payments[0]["plan_revision"] == subscription["plan_revision"] == 1
    assert payments[0]["financial_verified_at"] is not None
    assert payments[0]["financial_access_blocked"] is False
    assert allowances[0]["plan_revision"] == 1

    assert len(allowances) == 1

    assert allowances[0]["weekly_swipe_limit"] == 50

    original_allowance_id = (
        allowances[0]["allowance_id"]
    )

    original_payment_id = (
        payments[0]["payment_id"]
    )

    print(
        "PASS: Verified invoice activates paid access"
    )


    # ── Simulate Application Usage ───────────────

    with database_session() as db:

        db.execute(
            text("""
                UPDATE sandbox.user_application_allowances
                SET swipes_used = 32,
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


    # ── TEST 9: Schedule Cancellation ───────────

    cancel_fixtures = deepcopy(paid_fixtures)

    cancel_fixtures["subscription"][
        "cancel_at_period_end"
    ] = True

    cancel_fixtures["subscription"]["canceled_at"] = (
        int(worker.utc_now().timestamp())
    )

    process_lifecycle_event(
        "customer.subscription.updated",
        pipeline.SUBSCRIPTION_ID,
        cancel_fixtures
    )

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert subscription["cancel_at_period_end"] is True

    assert subscription["status"] == "active"

    assert subscription["paid_through"] == (
        pipeline.PERIOD_END
    )

    allowance = get_current_allowance(
        local_subscription_id
    )

    assert allowance is not None

    assert allowance["remaining_swipes"] == 20

    print(
        "PASS: Scheduled cancellation preserves paid access"
    )


    # ── TEST 10: Duplicate Subscription Update ───

    process_lifecycle_event(
        "customer.subscription.updated",
        pipeline.SUBSCRIPTION_ID,
        cancel_fixtures
    )

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert len(payments) == 1

    assert payments[0]["payment_id"] == (
        original_payment_id
    )

    assert len(allowances) == 1

    assert allowances[0]["allowance_id"] == (
        original_allowance_id
    )

    assert allowances[0]["swipes_used"] == 32

    print(
        "PASS: Duplicate lifecycle update preserves usage"
    )


    # ── TEST 11: Reverse Scheduled Cancellation ──

    process_lifecycle_event(
        "customer.subscription.updated",
        pipeline.SUBSCRIPTION_ID,
        paid_fixtures
    )

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert subscription["cancel_at_period_end"] is False

    assert subscription["status"] == "active"

    assert get_current_allowance(
        local_subscription_id
    )["remaining_swipes"] == 20

    print(
        "PASS: Reversing cancellation preserves subscription"
    )


    # ── TEST 12: Immediate Cancellation ──────────

    canceled_fixtures = deepcopy(paid_fixtures)

    canceled_fixtures["subscription"]["status"] = (
        "canceled"
    )

    canceled_fixtures["subscription"]["canceled_at"] = (
        int(worker.utc_now().timestamp())
    )

    process_lifecycle_event(
        "customer.subscription.deleted",
        pipeline.SUBSCRIPTION_ID,
        canceled_fixtures
    )

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert subscription["status"] == "canceled"

    assert get_current_allowance(
        local_subscription_id
    ) is None

    assert len(payments) == 1

    print(
        "PASS: Immediate cancellation blocks access"
    )


    # ── TEST 13: Out-Of-Order Created Event ───────

    process_lifecycle_event(
        "customer.subscription.created",
        pipeline.SUBSCRIPTION_ID,
        canceled_fixtures
    )

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert subscription["status"] == "canceled"

    assert get_current_allowance(
        local_subscription_id
    ) is None

    print(
        "PASS: Outdated creation event cannot reactivate subscription"
    )


    # ── TEST 14: Duplicate Checkout Completion ───

    original_closed_at = (
        get_authorization()["closed_at"]
    )

    process_lifecycle_event(
        "checkout.session.completed",
        pipeline.SESSION_ID,
        canceled_fixtures
    )

    authorization = get_authorization()

    assert authorization["status"] == "completed"

    assert authorization["closed_at"] == (
        original_closed_at
    )

    subscription, payments, allowances = (
        pipeline.get_billing_state()
    )

    assert subscription["status"] == "canceled"

    assert len(payments) == 1

    assert len(allowances) == 1

    print(
        "PASS: Duplicate checkout preserves terminal states"
    )


    # ── TEST 15: Historical Records Preserved ────

    assert payments[0]["payment_id"] == (
        original_payment_id
    )

    assert payments[0]["status"] == "succeeded"

    assert allowances[0]["allowance_id"] == (
        original_allowance_id
    )

    assert allowances[0]["swipes_used"] == 32

    assert allowances[0]["swipes_refunded"] == 2

    assert subscription["started_at"] == (
        pipeline.PERIOD_START
    )

    print(
        "PASS: Cancellation preserves historical billing records"
    )


# ============================================================
# CLEANUP ONLY ISOLATED TEST FIXTURES
# ============================================================

def cleanup():

    pipeline.cleanup()

    with database_session() as db:

        for event_id in LIFECYCLE_EVENT_IDS:

            db.execute(
                text("""
                    DELETE FROM public.stripe_webhook_events
                    WHERE stripe_event_id = :event_id
                    AND livemode = false
                    AND stripe_object_id IN (
                        :session_id,
                        :subscription_id,
                        :invoice_id
                    )
                """),
                {
                    "event_id": event_id,
                    "session_id": pipeline.SESSION_ID,
                    "subscription_id": pipeline.SUBSCRIPTION_ID,
                    "invoice_id": pipeline.INVOICE_ID
                }
            )

        db.execute(
            text("""
                DELETE FROM public.checkout_authorizations
                WHERE authorization_id = :authorization_id
                AND user_id = :user_id
                AND livemode = false
            """),
            {
                "authorization_id": AUTHORIZATION_ID,
                "user_id": TEST_USER_ID
            }
        )

        db.commit()

    print(
        "PASS: Lifecycle test fixtures cleaned up"
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    verify_test_environment()

    print(f"Test run ID: {pipeline.RUN_ID}")

    try:

        run_tests()

    finally:

        cleanup()

    print(
        "\nALL 15 CHECKOUT LIFECYCLE TESTS PASSED"
    )
