"""Database integration tests for scheduled operation recovery."""

import os
import stripe

from copy import deepcopy
from unittest.mock import Mock, patch
from contextlib import ExitStack

from sqlalchemy import text
from applyjo_plan_change_test_helpers import *

import scheduled_plan_change_service as scheduled


def run_recovery_tests():

    scenarios = (
        "success",
        "missing_schedule",
        "missing_event",
        "wrong_idempotency_key",
        "wrong_customer",
        "duplicate_events",
        "incomplete_pagination",
        "recent_operation",
        "expired_recovery_window"
    )

    for scenario in scenarios:

        with fixture() as (db, sid, plans):

            cid = authorize(
                db, plans["pro"], "at_renewal"
            )

            sub = dict(subscription(db, sid))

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

                scheduled.mark_schedule_creation_uncertain(
                    db, TEST_USER_ID, cid
                )

            age = 120

            if scenario == "recent_operation":
                age = 10

            elif scenario == "expired_recovery_window":
                age = 30 * 86400

            # Move only the simulated fixture timestamps.
            db.execute(text("""
                UPDATE sandbox.subscription_schedule_operations
                SET created_at = clock_timestamp()
                        - (:age + 5) * interval '1 second',
                    started_at = clock_timestamp()
                        - :age * interval '1 second'
                WHERE change_id = :cid
            """), {
                "age": age,
                "cid": cid
            })

            operation = scheduled.get_operation_history(
                db, TEST_USER_ID, cid
            )[0]

            schedule_id = f"sub_sched_test_{cid.hex}"

            remote = {
                "id": sub["stripe_subscription_id"],
                "object": "subscription",
                "livemode": False,
                "customer": sub["stripe_customer_id"],
                "status": "active",
                "schedule": schedule_id
            }

            schedule = {
                "id": schedule_id,
                "object": "subscription_schedule",
                "livemode": False,
                "status": "active",
                "subscription": sub["stripe_subscription_id"],
                "customer": sub["stripe_customer_id"]
            }

            event = {
                "id": f"evt_test_{cid.hex}",
                "object": "event",
                "livemode": False,
                "type": "subscription_schedule.created",
                "api_version": stripe.api_version,
                "account": None,
                "created": int(
                    operation["started_at"].timestamp()
                ) + 1,
                "request": {
                    "id": f"req_test_{cid.hex}",
                    "idempotency_key":
                        operation["stripe_idempotency_key"]
                },
                "data": {
                    "object": deepcopy(schedule)
                }
            }

            page = {
                "data": [event],
                "has_more": False
            }

            if scenario == "missing_schedule":
                remote["schedule"] = None

            elif scenario == "missing_event":
                page["data"] = []

            elif scenario == "wrong_idempotency_key":
                event["request"]["idempotency_key"] = (
                    "unrelated-operation"
                )

            elif scenario == "wrong_customer":
                event["data"]["object"]["customer"] = (
                    "cus_wrong"
                )

            elif scenario == "duplicate_events":
                duplicate = deepcopy(event)
                duplicate["id"] += "_duplicate"
                page["data"].append(duplicate)

            elif scenario == "incomplete_pagination":
                page["data"] = []
                page["has_more"] = True

            def stripe_object(value):
                result = Mock()
                result.to_dict.return_value = value
                return result

            with ExitStack() as stack:

                retrieve_subscription = stack.enter_context(
                    patch.object(
                        stripe.Subscription,
                        "retrieve",
                        return_value=stripe_object(remote)
                    )
                )

                list_events = stack.enter_context(
                    patch.object(
                        stripe.Event,
                        "list",
                        return_value=stripe_object(page)
                    )
                )

                retrieve_schedule = stack.enter_context(
                    patch.object(
                        stripe.SubscriptionSchedule,
                        "retrieve",
                        return_value=stripe_object(schedule)
                    )
                )

                create_schedule = stack.enter_context(
                    patch.object(
                        stripe.SubscriptionSchedule,
                        "create"
                    )
                )

                modify_schedule = stack.enter_context(
                    patch.object(
                        stripe.SubscriptionSchedule,
                        "modify"
                    )
                )

                stack.enter_context(
                    patch.object(
                        scheduled.checkout,
                        "stripe_api_call",
                        side_effect=lambda fn, *a, **kw:
                            fn(*a, **kw)
                    )
                )

                recovered = scheduled.recover_schedule_creation(
                    db, TEST_USER_ID, cid
                )

                current = dict(change(db, cid))

                history = scheduled.get_operation_history(
                    db, TEST_USER_ID, cid
                )

                assert len(history) == 1

                if scenario == "success":

                    assert recovered is True

                    assert current["stripe_schedule_id"] == (
                        schedule_id
                    )

                    assert current["status"] == "processing"

                    assert history[0]["status"] == "succeeded"

                    assert history[0]["completed_at"] is not None

                    assert history[0]["stripe_schedule_id"] == (
                        schedule_id
                    )

                    assert history[0]["failure_reason"] is None

                    retrieve_schedule.assert_called_once()

                    print(
                        "PASS: Exact Stripe evidence "
                        "recovers schedule association"
                    )

                    second = scheduled.recover_schedule_creation(
                        db, TEST_USER_ID, cid
                    )

                    assert second is False

                    retrieve_subscription.assert_called_once()
                    list_events.assert_called_once()
                    retrieve_schedule.assert_called_once()

                    print(
                        "PASS: Duplicate recovery performs "
                        "no additional Stripe requests"
                    )

                else:

                    assert recovered is False

                    assert current["stripe_schedule_id"] is None

                    assert current["status"] == "processing"

                    assert history[0]["status"] == "uncertain"

                    assert history[0]["completed_at"] is None

                    retrieve_schedule.assert_not_called()

                    if scenario in (
                        "recent_operation",
                        "expired_recovery_window"
                    ):
                        retrieve_subscription.assert_not_called()
                        list_events.assert_not_called()

                    print(
                        "PASS: Unsafe recovery rejected —",
                        scenario
                    )

                create_schedule.assert_not_called()
                modify_schedule.assert_not_called()

                current_sub = dict(subscription(db, sid))

                for field in (
                    "plan_id",
                    "plan_revision",
                    "billing_period_start",
                    "billing_period_end",
                    "paid_through",
                    "status"
                ):
                    assert current_sub[field] == sub[field]

                print(
                    "PASS: Recovery preserves existing subscription"
                )

    print("PASS: All scheduled recovery integration tests")
