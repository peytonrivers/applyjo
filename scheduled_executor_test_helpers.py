"""Mocked orchestration tests for scheduled Stripe execution."""

import os

from datetime import datetime, timezone, timedelta
from uuid import uuid4
from unittest.mock import Mock, patch
from contextlib import ExitStack

from fastapi import HTTPException

import stripe
import scheduled_plan_change_service as scheduled
import subscription_service


def run_executor_tests():

    for scenario in (
        "success",
        "changed_subscription",
        "financial_hold",
        "expired_operation",
        "lost_response",
        "retrieval_failure",
        "persistence_failure"
    ):

        events = []

        cid = uuid4()
        sid = uuid4()
        oid = uuid4()

        now = datetime.now(timezone.utc)
        end = now + timedelta(days=25)

        started = (
            now - timedelta(seconds=120)
            if scenario == "expired_operation"
            else now
        )

        change = {
            "status": "processing",
            "stripe_schedule_id": None,
            "authorization_expires_at":
                now + timedelta(minutes=10),
            "expected_plan_revision": 3,
            "from_plan_id": uuid4(),
            "expected_billing_period_end": end
        }

        local = {
            "subscription_id": sid,
            "status": "active",
            "cancel_at_period_end": False,
            "plan_revision": 3,
            "plan_id": change["from_plan_id"],
            "billing_period_end": end
        }

        configuration = {
            "stripe_subscription_id": "sub_test_executor",
            "stripe_customer_id": "cus_test_executor",
            "stripe_subscription_item_id": "si_test_executor",
            "stripe_previous_invoice_id": "in_test_executor",
            "default_payment_method": "pm_test_executor",
            "current_stripe_price_id": "price_test_starter",
            "current_period_start":
                int(now.timestamp()) - 86400,
            "current_period_end": int(end.timestamp())
        }

        operation = {
            "operation_id": oid,
            "status": "processing",
            "operation_type": "create_schedule",
            "stripe_api_version": stripe.api_version,
            "stripe_idempotency_key":
                f"applyjo-schedule-create-{cid}",
            "request_params": {
                "from_subscription":
                    configuration["stripe_subscription_id"]
            },
            "started_at": started
        }

        remote = {
            "id": configuration["stripe_subscription_id"],
            "livemode": False,
            "customer": configuration["stripe_customer_id"],
            "status": "active",
            "schedule": None,
            "pending_update": None,
            "cancel_at": None,
            "cancel_at_period_end": False,
            "pause_collection": None,
            "trial_end": None,
            "latest_invoice":
                configuration["stripe_previous_invoice_id"],
            "default_payment_method":
                configuration["default_payment_method"],
            "items": {
                "has_more": False,
                "data": [{
                    "id":
                        configuration["stripe_subscription_item_id"],
                    "price": {
                        "id":
                            configuration["current_stripe_price_id"]
                    },
                    "quantity": 1,
                    "current_period_start":
                        configuration["current_period_start"],
                    "current_period_end":
                        configuration["current_period_end"]
                }]
            }
        }

        if scenario == "changed_subscription":
            remote["latest_invoice"] = "in_unexpected"

        response = {
            "id": "sub_sched_test_executor",
            "object": "subscription_schedule",
            "livemode": False,
            "status": "active",
            "subscription":
                configuration["stripe_subscription_id"],
            "customer":
                configuration["stripe_customer_id"]
        }

        db = Mock()

        db.commit.side_effect = lambda: events.append("commit")
        db.rollback.side_effect = lambda: events.append("rollback")

        def execute_sql(statement, *args, **kwargs):

            result = Mock()
            sql = str(statement)

            if "SELECT clock_timestamp()" in sql:
                result.scalar_one.return_value = now

            elif "subscription_schedule_operations" in sql:
                result.mappings.return_value.one.return_value = (
                    operation
                )

            else:
                raise AssertionError("Unexpected SQL: " + sql)

            return result

        db.execute.side_effect = execute_sql

        def prepare(*args, **kwargs):
            events.append("prepare")
            return operation

        def claim(*args, **kwargs):
            events.append("claim")
            return operation

        def create(*args, **kwargs):

            events.append("stripe_create")

            assert events[:5] == [
                "prepare",
                "commit",
                "claim",
                "commit",
                "stripe_create"
            ]

            assert kwargs == {
                **operation["request_params"],
                "idempotency_key":
                    operation["stripe_idempotency_key"]
            }

            if scenario == "lost_response":
                raise TimeoutError("Simulated lost Stripe response")

            result = Mock()
            result.to_dict.return_value = response
            return result

        def retrieve_schedule(*args, **kwargs):

            events.append("stripe_retrieve")

            assert args == (response["id"],)

            if scenario == "retrieval_failure":
                raise TimeoutError("Simulated retrieval failure")

            result = Mock()
            result.to_dict.return_value = response
            return result

        def record(*args, **kwargs):

            events.append("record")

            assert args[-1] == response

            if scenario == "persistence_failure":
                raise RuntimeError("Simulated persistence failure")

            return operation

        def uncertain(*args, **kwargs):

            events.append("uncertain")

            return {
                **operation,
                "status": "uncertain"
            }

        with ExitStack() as stack:

            stack.enter_context(patch.dict(
                os.environ,
                {scheduled.EXECUTION_FLAG: "true"}
            ))

            stack.enter_context(patch.object(
                scheduled,
                "verify_remote_configuration",
                return_value=configuration
            ))

            stack.enter_context(patch.object(
                scheduled,
                "prepare_schedule_creation",
                side_effect=prepare
            ))

            stack.enter_context(patch.object(
                scheduled,
                "claim_schedule_creation",
                side_effect=claim
            ))

            stack.enter_context(patch.object(
                scheduled,
                "owned_change",
                return_value=(change, local)
            ))

            stack.enter_context(patch.object(
                subscription_service,
                "has_sandbox_financial_coverage",
                return_value=True
            ))

            stack.enter_context(patch.object(
                subscription_service,
                "has_unresolved_sandbox_financial_events",
                return_value=(scenario == "financial_hold")
            ))

            remote_result = Mock()
            remote_result.to_dict.return_value = remote

            stack.enter_context(patch.object(
                stripe.Subscription,
                "retrieve",
                return_value=remote_result
            ))

            create_mock = stack.enter_context(patch.object(
                stripe.SubscriptionSchedule,
                "create",
                side_effect=create
            ))

            stack.enter_context(patch.object(
                stripe.SubscriptionSchedule,
                "retrieve",
                side_effect=retrieve_schedule
            ))

            stack.enter_context(patch.object(
                scheduled.checkout,
                "stripe_api_call",
                side_effect=lambda fn, *a, **kw: fn(*a, **kw)
            ))

            record_mock = stack.enter_context(patch.object(
                scheduled,
                "record_schedule_creation",
                side_effect=record
            ))

            uncertain_mock = stack.enter_context(patch.object(
                scheduled,
                "mark_schedule_creation_uncertain",
                side_effect=uncertain
            ))

            if scenario == "success":

                result = scheduled.execute_schedule_creation(
                    db, "test-user", cid
                )

                assert result["status"] == "processing"
                assert result["configuration_required"] is True
                assert result["stripe_schedule_id"] == response["id"]

                assert events == [
                    "prepare",
                    "commit",
                    "claim",
                    "commit",
                    "stripe_create",
                    "stripe_retrieve",
                    "record",
                    "commit"
                ]

                create_mock.assert_called_once()
                record_mock.assert_called_once()
                uncertain_mock.assert_not_called()

                print("PASS: Commit ordering precedes Stripe mutation")
                print("PASS: Exact stored Stripe request submitted")
                print("PASS: Independent Stripe retrieval precedes persistence")
                print("PASS: Creation requires further configuration")

            else:

                try:
                    scheduled.execute_schedule_creation(
                        db, "test-user", cid
                    )

                except (
                    HTTPException,
                    TimeoutError,
                    RuntimeError
                ):
                    pass

                else:
                    raise AssertionError(
                        f"Unsafe success: {scenario}"
                    )

                uncertain_mock.assert_called_once()

                assert events[-3:] == [
                    "rollback",
                    "uncertain",
                    "commit"
                ]

                if scenario in (
                    "changed_subscription",
                    "financial_hold",
                    "expired_operation"
                ):
                    create_mock.assert_not_called()
                    record_mock.assert_not_called()

                else:
                    create_mock.assert_called_once()

                print("PASS: Safe failure handling —", scenario)

    print("PASS: All executor orchestration tests")
