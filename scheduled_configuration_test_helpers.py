"""Durable schedule configuration preparation tests."""

import os
import stripe

from copy import deepcopy
from unittest.mock import patch

from applyjo_plan_change_test_helpers import *

import scheduled_plan_change_service as scheduled


def run_configuration_tests():

    with fixture() as (db, sid, plans):

        cid = authorize(
            db, plans["pro"], "at_renewal"
        )

        sub = dict(subscription(db, sid))
        authorized = dict(change(db, cid))

        start = int(
            sub["billing_period_start"].timestamp()
        )

        renewal = int(
            sub["billing_period_end"].timestamp()
        )

        schedule_id = f"sub_sched_test_{cid.hex}"

        configuration = {
            "change": authorized,
            "stripe_subscription_id":
                sub["stripe_subscription_id"],
            "stripe_customer_id":
                sub["stripe_customer_id"],
            "current_stripe_price_id":
                "price_test_current",
            "target_stripe_price_id":
                authorized["target_stripe_price_id"],
            "default_payment_method":
                "pm_test_configuration",
            "current_period_start": start,
            "current_period_end": renewal
        }

        schedule = {
            "id": schedule_id,
            "object": "subscription_schedule",
            "livemode": False,
            "status": "active",
            "subscription": sub["stripe_subscription_id"],
            "customer": sub["stripe_customer_id"],
            "current_phase": {
                "start_date": start,
                "end_date": renewal
            },
            "phases": [{
                "start_date": start,
                "end_date": renewal,
                "items": [{
                    "price": "price_test_current",
                    "quantity": 1
                }]
            }]
        }

        with patch.dict(
            os.environ,
            {scheduled.EXECUTION_FLAG: "true"}
        ):

            expect_error(
                lambda: scheduled.prepare_schedule_configuration(
                    db, TEST_USER_ID, cid,
                    configuration, schedule
                ),
                status=409
            )

            print("PASS: Configuration requires schedule creation")

            scheduled.prepare_schedule_creation(
                db, TEST_USER_ID, cid
            )

            scheduled.claim_schedule_creation(
                db, TEST_USER_ID, cid
            )

            scheduled.record_schedule_creation(
                db, TEST_USER_ID, cid, schedule
            )

            bad_schedule = deepcopy(schedule)
            bad_schedule["id"] = "sub_sched_wrong"

            expect_error(
                lambda: scheduled.prepare_schedule_configuration(
                    db, TEST_USER_ID, cid,
                    configuration, bad_schedule
                ),
                status=409
            )

            print("PASS: Incorrect schedule identifier rejected")

            bad_configuration = deepcopy(configuration)
            bad_configuration["target_stripe_price_id"] = (
                "price_wrong"
            )

            expect_error(
                lambda: scheduled.prepare_schedule_configuration(
                    db, TEST_USER_ID, cid,
                    bad_configuration, schedule
                ),
                status=409
            )

            print("PASS: Altered target price rejected")

            operation = scheduled.prepare_schedule_configuration(
                db,
                TEST_USER_ID,
                cid,
                configuration,
                schedule
            )

            assert operation["status"] == "prepared"

            assert operation["operation_type"] == (
                "configure_schedule"
            )

            assert operation["stripe_schedule_id"] == (
                schedule_id
            )

            assert operation["stripe_idempotency_key"] == (
                f"applyjo-schedule-configure-{cid}"
            )

            assert operation["stripe_api_version"] == (
                stripe.api_version
            )

            assert operation["started_at"] is None
            assert operation["completed_at"] is None

            print("PASS: Configuration operation durably prepared")

            params = operation["request_params"]

            first, second = params["phases"]

            assert params["end_behavior"] == "release"
            assert params["proration_behavior"] == "none"

            assert first["start_date"] == start
            assert first["end_date"] == renewal

            assert first["items"][0]["price"] == (
                configuration["current_stripe_price_id"]
            )

            assert second["start_date"] == renewal

            assert second["items"][0]["price"] == (
                authorized["target_stripe_price_id"]
            )

            assert all(
                p["proration_behavior"] == "none"
                for p in params["phases"]
            )

            print("PASS: Exact two-phase request persisted")

            history = scheduled.get_operation_history(
                db, TEST_USER_ID, cid
            )

            assert len(history) == 2

            assert history[0]["operation_type"] == (
                "create_schedule"
            )

            assert history[0]["status"] == "succeeded"

            assert history[1]["operation_type"] == (
                "configure_schedule"
            )

            assert history[1]["status"] == "prepared"

            assert history[0]["stripe_idempotency_key"] != (
                history[1]["stripe_idempotency_key"]
            )

            print("PASS: Separate durable operations and idempotency keys")

            expect_error(
                lambda: scheduled.prepare_schedule_configuration(
                    db, TEST_USER_ID, cid,
                    configuration, schedule
                ),
                status=409
            )

            print("PASS: Duplicate configuration preparation blocked")

            assert change(db, cid)["status"] == "processing"

            updated = dict(subscription(db, sid))

            for field in (
                "plan_id",
                "plan_revision",
                "billing_period_start",
                "billing_period_end",
                "paid_through",
                "status"
            ):
                assert updated[field] == sub[field]

            print("PASS: Existing subscription remains unchanged")
            print("PASS: Preparation cannot activate scheduled change")

    print("PASS: All schedule configuration preparation tests")
