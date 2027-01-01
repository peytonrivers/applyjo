"""Scheduled plan change preparation regression tests."""

import os
import stripe

from uuid import uuid4
from unittest.mock import patch

from sqlalchemy import text

from applyjo_plan_change_test_helpers import *

import scheduled_plan_change_service as scheduled

from subscription_service import (
    has_sandbox_financial_coverage,
    ensure_sandbox_weekly_allowance
)


def run_tests():

    scheduled.validate_environment()

    assert os.getenv(
        scheduled.EXECUTION_FLAG, "false"
    ).lower() == "false"

    print("PASS: Safe sandbox environment")

    # --------------------------------------------------------
    # TEST 1: Disabled execution and ownership
    # --------------------------------------------------------

    with fixture() as (db, sid, plans):

        cid = authorize(
            db, plans["pro"], "at_renewal"
        )

        expect_error(
            lambda: scheduled.prepare_schedule_creation(
                db, TEST_USER_ID, cid
            ),
            status=409
        )

        count = db.execute(text("""
            SELECT count(*)
            FROM sandbox.subscription_schedule_operations
            WHERE change_id = :cid
        """), {"cid": cid}).scalar_one()

        assert count == 0
        assert change(db, cid)["status"] == "pending"

        print("PASS: Disabled execution creates no operations")

        expect_error(
            lambda: scheduled.owned_change(
                db, str(uuid4()), cid
            ),
            status=404
        )

        expect_error(
            lambda: scheduled.owned_change(
                db, TEST_USER_ID, uuid4()
            ),
            status=404
        )

        print("PASS: Unknown changes and unauthorized users blocked")

    # --------------------------------------------------------
    # TEST 2: Durable preparation and access preservation
    # --------------------------------------------------------

    with fixture() as (db, sid, plans):

        cid = authorize(
            db, plans["pro"], "at_renewal"
        )

        original = dict(subscription(db, sid))

        now = db.execute(
            text("SELECT clock_timestamp()")
        ).scalar_one()

        assert has_sandbox_financial_coverage(
            db, sid, now
        )

        original_allowance = dict(
            ensure_sandbox_weekly_allowance(
                db=db,
                subscription_id=sid,
                now=now
            )
        )

        with patch.dict(
            os.environ,
            {scheduled.EXECUTION_FLAG: "true"}
        ):

            operation = scheduled.prepare_schedule_creation(
                db, TEST_USER_ID, cid
            )

            assert operation["operation_type"] == (
                "create_schedule"
            )

            assert operation["status"] == "prepared"

            assert operation["stripe_idempotency_key"] == (
                f"applyjo-schedule-create-{cid}"
            )

            assert operation["request_params"] == {
                "from_subscription":
                    original["stripe_subscription_id"]
            }

            assert operation["stripe_api_version"] == (
                stripe.api_version
            )

            assert operation["started_at"] is None
            assert operation["completed_at"] is None

            current_change = dict(change(db, cid))

            assert current_change["status"] == "processing"

            assert current_change["stripe_schedule_id"] is None

            print("PASS: Exact Stripe request durably prepared")

            expect_error(
                lambda: scheduled.prepare_schedule_creation(
                    db, TEST_USER_ID, cid
                ),
                status=409
            )

            history = scheduled.get_operation_history(
                db, TEST_USER_ID, cid
            )

            assert len(history) == 1

            assert history[0]["operation_id"] == (
                operation["operation_id"]
            )

            print("PASS: Duplicate preparation blocked")

            current = dict(subscription(db, sid))

            for field in (
                "plan_id",
                "plan_revision",
                "billing_period_start",
                "billing_period_end",
                "paid_through",
                "status"
            ):
                assert current[field] == original[field]

            print("PASS: Existing subscription unchanged")

            assert has_sandbox_financial_coverage(
                db, sid, now
            )

            current_allowance = dict(
                ensure_sandbox_weekly_allowance(
                    db=db,
                    subscription_id=sid,
                    now=now
                )
            )

            for field in (
                "allowance_id",
                "weekly_swipe_limit",
                "swipes_used",
                "swipes_refunded",
                "plan_revision"
            ):
                assert current_allowance[field] == (
                    original_allowance[field]
                )

            print("PASS: Delayed processing preserves paid access")
            print("PASS: Existing allowance and usage preserved")

    # --------------------------------------------------------
    # TEST 3: Reject immediate plan changes
    # --------------------------------------------------------

    with fixture() as (db, sid, plans):

        cid = authorize(
            db, plans["pro"], "immediate"
        )

        with patch.dict(
            os.environ,
            {scheduled.EXECUTION_FLAG: "true"}
        ):

            expect_error(
                lambda: scheduled.prepare_schedule_creation(
                    db, TEST_USER_ID, cid
                ),
                status=409
            )

        print("PASS: Immediate changes cannot use scheduled execution")

    # --------------------------------------------------------
    # TEST 4: Expired authorization
    # --------------------------------------------------------

    with fixture() as (db, sid, plans):

        cid = authorize(
            db, plans["pro"], "at_renewal"
        )

        db.execute(text("""
            UPDATE sandbox.subscription_plan_changes
            SET created_at =
                clock_timestamp() - interval '20 minutes',
                authorization_expires_at =
                clock_timestamp() - interval '1 minute'
            WHERE change_id = :cid
        """), {"cid": cid})

        with patch.dict(
            os.environ,
            {scheduled.EXECUTION_FLAG: "true"}
        ):

            expect_error(
                lambda: scheduled.prepare_schedule_creation(
                    db, TEST_USER_ID, cid
                ),
                status=410
            )

        print("PASS: Expired scheduled authorizations rejected")

    # --------------------------------------------------------
    # TEST 5: Subscription cancellation conflict
    # --------------------------------------------------------

    with fixture() as (db, sid, plans):

        cid = authorize(
            db, plans["pro"], "at_renewal"
        )

        db.execute(text("""
            UPDATE sandbox.user_subscriptions
            SET cancel_at_period_end = true
            WHERE subscription_id = :sid
        """), {"sid": sid})

        with patch.dict(
            os.environ,
            {scheduled.EXECUTION_FLAG: "true"}
        ):

            expect_error(
                lambda: scheduled.prepare_schedule_creation(
                    db, TEST_USER_ID, cid
                ),
                status=409
            )

        print("PASS: Scheduled subscription cancellation conflict blocked")

    assert os.getenv(
        scheduled.EXECUTION_FLAG, "false"
    ).lower() == "false"

    print("PASS: Scheduled execution disabled again")


    # --------------------------------------------------------
    # Durable schedule creation lifecycle
    # --------------------------------------------------------

    with fixture() as (db, sid, plans):

        cid = authorize(
            db, plans["pro"], "at_renewal"
        )

        sub = dict(subscription(db, sid))

        with patch.dict(
            os.environ,
            {scheduled.EXECUTION_FLAG: "true"}
        ):

            prepared = scheduled.prepare_schedule_creation(
                db, TEST_USER_ID, cid
            )

            claimed = scheduled.claim_schedule_creation(
                db, TEST_USER_ID, cid
            )

            assert claimed["operation_id"] == (
                prepared["operation_id"]
            )

            assert claimed["status"] == "processing"
            assert claimed["started_at"] is not None

            print("PASS: Prepared operation claimed exactly once")

            expect_error(
                lambda: scheduled.claim_schedule_creation(
                    db, TEST_USER_ID, cid
                ),
                status=409
            )

            print("PASS: Duplicate execution claim blocked")

            response = {
                "id": f"sub_sched_test_{cid.hex}",
                "object": "subscription_schedule",
                "livemode": False,
                "status": "active",
                "subscription": sub["stripe_subscription_id"],
                "customer": sub["stripe_customer_id"]
            }

            bad = {
                **response,
                "customer": "cus_wrong"
            }

            expect_error(
                lambda: scheduled.record_schedule_creation(
                    db, TEST_USER_ID, cid, bad
                ),
                status=409
            )

            print("PASS: Mismatched Stripe response rejected")

            result = scheduled.record_schedule_creation(
                db, TEST_USER_ID, cid, response
            )

            assert result["status"] == "succeeded"
            assert result["completed_at"] is not None
            assert result["stripe_schedule_id"] == response["id"]

            current = dict(change(db, cid))

            assert current["stripe_schedule_id"] == response["id"]
            assert current["status"] == "processing"

            print("PASS: Stripe schedule ID recorded durably")
            print("PASS: Creation alone cannot mark change scheduled")

            duplicate = scheduled.record_schedule_creation(
                db, TEST_USER_ID, cid, response
            )

            assert duplicate["operation_id"] == result["operation_id"]
            assert duplicate["completed_at"] == result["completed_at"]

            print("PASS: Duplicate verified response is idempotent")

            now = db.execute(
                text("SELECT clock_timestamp()")
            ).scalar_one()

            assert has_sandbox_financial_coverage(
                db, sid, now
            )

            assert subscription(db, sid)["plan_revision"] == (
                sub["plan_revision"]
            )

            print("PASS: Schedule creation preserves paid access")

    # --------------------------------------------------------
    # Uncertain Stripe result
    # --------------------------------------------------------

    with fixture() as (db, sid, plans):

        cid = authorize(
            db, plans["pro"], "at_renewal"
        )

        with patch.dict(
            os.environ,
            {scheduled.EXECUTION_FLAG: "true"}
        ):

            scheduled.prepare_schedule_creation(
                db, TEST_USER_ID, cid
            )

            scheduled.claim_schedule_creation(
                db, TEST_USER_ID, cid
            )

            uncertain = scheduled.mark_schedule_creation_uncertain(
                db, TEST_USER_ID, cid
            )

            assert uncertain["status"] == "uncertain"
            assert uncertain["started_at"] is not None
            assert change(db, cid)["status"] == "processing"

            expect_error(
                lambda: scheduled.claim_schedule_creation(
                    db, TEST_USER_ID, cid
                ),
                status=409
            )

            assert len(scheduled.get_operation_history(
                db, TEST_USER_ID, cid
            )) == 1

            print("PASS: Uncertain Stripe result preserved")
            print("PASS: Blind execution retry blocked")


    from scheduled_executor_test_helpers import run_executor_tests
    run_executor_tests()

    from scheduled_recovery_test_helpers import run_recovery_tests
    run_recovery_tests()

    from scheduled_configuration_test_helpers import run_configuration_tests
    run_configuration_tests()

    from scheduled_configuration_execution_tests import run_tests as run_config_execution_tests
    run_config_execution_tests()

    from scheduled_renewal_tests import run_tests as run_renewal_tests
    run_renewal_tests()

    from scheduled_release_tests import run_tests as run_release_tests
    run_release_tests()

    from scheduled_plan_change_api_tests import run_tests as run_scheduled_api_tests
    run_scheduled_api_tests()

    print("\nALL SCHEDULED PLAN CHANGE TESTS PASSED")


if __name__ == "__main__":

    if not globals().get("APPLYJO_GUARDED_RUN"):
        raise SystemExit(
            "Use run_payment_regressions.py "
            "--only test_scheduled_plan_change.py"
        )

    run_tests()
