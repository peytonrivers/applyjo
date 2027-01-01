"""Sandbox scheduled subscription changes.

Durable operation preparation and authorization validation.
Stripe mutation execution is intentionally separate.
"""

import os
import json

import stripe
import checkout
import plan_change_service as service
import stripe_webhook_worker as worker

from fastapi import HTTPException
from sqlalchemy import text


EXECUTION_FLAG = (
    "STRIPE_SCHEDULED_PLAN_CHANGE_EXECUTION_ENABLED"
)


def validate_environment(require_execution=False):

    checkout.validate_checkout_environment()
    service.get_plan_change_schema()

    if (
        checkout.STRIPE_MODE != "test"
        or checkout.STRIPE_LIVEMODE is not False
        or not isinstance(stripe.api_key, str)
        or not stripe.api_key.startswith(
            ("sk_test_", "rk_test_")
        )
    ):
        raise HTTPException(
            409, "Scheduled changes require sandbox mode."
        )

    if require_execution and (
        os.getenv(
            EXECUTION_FLAG, "false"
        ).lower() != "true"
    ):
        raise HTTPException(
            409, "Scheduled execution is disabled."
        )


def owned_change(db, user_id, change_id):

    validate_environment()

    worker.lock_checkout_user(
        db=db,
        user_id=user_id
    )

    subscription = db.execute(text("""
        SELECT s.*
        FROM sandbox.user_subscriptions AS s
        JOIN sandbox.subscription_plan_changes AS c
            ON c.subscription_id = s.subscription_id
        WHERE c.change_id = :cid
          AND s.user_id = :uid
        FOR UPDATE OF s
    """), {
        "cid": change_id,
        "uid": user_id
    }).mappings().one_or_none()

    if subscription is None:
        raise HTTPException(
            404, "Plan change not found."
        )

    change = db.execute(text("""
        SELECT *
        FROM sandbox.subscription_plan_changes
        WHERE change_id = :cid
          AND subscription_id = :sid
        FOR UPDATE
    """), {
        "cid": change_id,
        "sid": subscription["subscription_id"]
    }).mappings().one()

    if change["change_timing"] != "at_renewal":
        raise HTTPException(
            409, "Not a scheduled plan change."
        )

    return dict(change), dict(subscription)


def validate_authorization(db, user_id, change_id):

    change, subscription = owned_change(
        db, user_id, change_id
    )

    now = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()

    if change["status"] != "pending":
        raise HTTPException(
            409, "Plan change is not pending."
        )

    if (
        change["authorization_expires_at"] is None
        or change["authorization_expires_at"] <= now
    ):
        raise HTTPException(
            410, "Plan change authorization expired."
        )

    if (
        subscription["status"] != "active"
        or subscription["cancel_at_period_end"]
        or subscription["plan_id"] != change["from_plan_id"]
        or subscription["plan_revision"]
            != change["expected_plan_revision"]
        or subscription["billing_period_end"]
            != change["expected_billing_period_end"]
        or change["scheduled_effective_at"]
            != subscription["billing_period_end"]
        or subscription["billing_period_end"] <= now
        or subscription["paid_through"] is None
        or subscription["paid_through"] <= now
        or change["stripe_schedule_id"] is not None
    ):
        raise HTTPException(
            409, "Subscription snapshot mismatch."
        )

    from subscription_service import (
        has_sandbox_financial_coverage
    )

    if not has_sandbox_financial_coverage(
        db=db,
        subscription_id=subscription["subscription_id"],
        now=now
    ):
        raise HTTPException(
            409, "Verified paid coverage required."
        )

    return {
        "change": change,
        "subscription": subscription,
        "now": now
    }


def prepare_schedule_creation(db, user_id, change_id):

    validate_environment(require_execution=True)

    context = validate_authorization(
        db, user_id, change_id
    )

    subscription = context["subscription"]

    stripe_subscription_id = (
        subscription["stripe_subscription_id"]
    )

    if (
        not isinstance(stripe_subscription_id, str)
        or not stripe_subscription_id.startswith("sub_")
    ):
        raise HTTPException(
            409, "Invalid Stripe subscription."
        )

    if not stripe.api_version:
        raise HTTPException(
            409, "Stripe API version must be configured."
        )

    params = {
        "from_subscription": stripe_subscription_id
    }

    operation = db.execute(text("""
        INSERT INTO sandbox.subscription_schedule_operations (
            change_id,
            operation_type,
            status,
            stripe_idempotency_key,
            stripe_api_version,
            request_params
        )
        VALUES (
            :cid,
            'create_schedule',
            'prepared',
            :operation_key,
            :api_version,
            CAST(:params AS jsonb)
        )
        RETURNING *
    """), {
        "cid": change_id,
        "operation_key":
            f"applyjo-schedule-create-{change_id}",
        "api_version": stripe.api_version,
        "params": json.dumps(params)
    }).mappings().one()

    updated = db.execute(text("""
        UPDATE sandbox.subscription_plan_changes
        SET status = 'processing',
            updated_at = clock_timestamp()
        WHERE change_id = :cid
          AND status = 'pending'
        RETURNING change_id
    """), {
        "cid": change_id
    }).scalar_one_or_none()

    if updated is None:
        raise HTTPException(
            409, "Unable to prepare scheduled change."
        )

    return dict(operation)


def get_operation_history(db, user_id, change_id):

    owned_change(db, user_id, change_id)

    return [
        dict(row)
        for row in db.execute(text("""
            SELECT *
            FROM sandbox.subscription_schedule_operations
            WHERE change_id = :cid
            ORDER BY created_at, operation_id
        """), {
            "cid": change_id
        }).mappings().all()
    ]


def require(condition, detail):

    if not condition:
        raise HTTPException(409, detail)


def verify_remote_configuration(
    db, user_id, change_id, *, attached=False, allow_expired=False
):

    context = (configuration_context(db, user_id, change_id, allow_expired=allow_expired)
               if attached else validate_authorization(db, user_id, change_id))

    change = context["change"]
    local = context["subscription"]

    remote = checkout.stripe_api_call(
        stripe.Subscription.retrieve,
        local["stripe_subscription_id"]
    ).to_dict()

    worker.verify_sandbox_resource(remote)

    require(
        remote.get("id") ==
            local["stripe_subscription_id"]
        and worker.get_stripe_object_id(
            remote.get("customer")
        ) == local["stripe_customer_id"],
        "Stripe subscription ownership mismatch."
    )

    require(
        remote.get("status") == "active"
        and worker.get_stripe_object_id(remote.get("schedule")) == (change["stripe_schedule_id"] if attached else None)
        and remote.get("pending_update") is None
        and remote.get("cancel_at") is None
        and remote.get("cancel_at_period_end") is False
        and remote.get("pause_collection") is None
        and remote.get("trial_end") is None,
        "Stripe subscription has conflicting billing operations."
    )

    require(
        remote.get("collection_method") ==
            "charge_automatically"
        and (remote.get("billing_mode") or {}).get(
            "type"
        ) == "classic",
        "Unsupported subscription billing configuration."
    )

    require(
        (remote.get("automatic_tax") or {}).get(
            "enabled"
        ) is False
        and not remote.get("default_tax_rates")
        and not remote.get("discounts"),
        "Unsupported tax or discount configuration."
    )

    items = remote.get("items") or {}
    data = items.get("data") or []

    require(
        len(data) == 1
        and items.get("has_more") is False,
        "Exactly one subscription item is required."
    )

    item = data[0]

    require(
        item.get("quantity") == 1
        and not item.get("tax_rates")
        and not item.get("discounts"),
        "Unsupported subscription item configuration."
    )

    require(
        item.get("current_period_start") ==
            int(local["billing_period_start"].timestamp())
        and item.get("current_period_end") ==
            int(local["billing_period_end"].timestamp())
        and item.get("current_period_end") ==
            int(change["scheduled_effective_at"].timestamp()),
        "Stripe billing period mismatch."
    )

    current_price = item.get("price") or {}

    current_plan = db.execute(text("""
        SELECT price_cents, currency, plan_name
        FROM public.subscription_plans
        WHERE plan_id = :pid
    """), {
        "pid": change["from_plan_id"]
    }).mappings().one()

    latest_payment = db.execute(text("""
        SELECT stripe_invoice_id, amount_cents, currency
        FROM sandbox.payments
        WHERE subscription_id = :sid
          AND plan_revision = :revision
          AND status = 'succeeded'
          AND financial_verified_at IS NOT NULL
          AND financial_access_blocked = false
          AND refunded_amount_cents = 0
          AND billing_period_end = :period_end
    """), {
        "sid": local["subscription_id"],
        "revision": local["plan_revision"],
        "period_end": local["billing_period_end"]
    }).mappings().one_or_none()

    require(
        latest_payment is not None,
        "Current verified payment not found."
    )

    require(
        worker.get_stripe_object_id(
            remote.get("latest_invoice")
        ) == latest_payment["stripe_invoice_id"],
        "Stripe latest invoice mismatch."
    )

    invoice = checkout.stripe_api_call(
        stripe.Invoice.retrieve,
        latest_payment["stripe_invoice_id"]
    ).to_dict()

    worker.verify_sandbox_resource(invoice)

    require(
        invoice.get("status") == "paid"
        and invoice.get("amount_remaining") == 0
        and invoice.get("amount_paid") ==
            latest_payment["amount_cents"]
        and invoice.get("currency") ==
            latest_payment["currency"]
        and worker.get_invoice_subscription_id(invoice) ==
            local["stripe_subscription_id"]
        and worker.get_stripe_object_id(
            invoice.get("customer")
        ) == local["stripe_customer_id"],
        "Current Stripe invoice verification failed."
    )

    require(
        current_price.get("id") == checkout.STRIPE_TEST_PRICE_IDS.get(current_plan["plan_name"])
        and current_price.get("unit_amount") ==
            current_plan["price_cents"]
        and current_price.get("currency") ==
            current_plan["currency"]
        and latest_payment["amount_cents"] ==
            current_plan["price_cents"],
        "Current plan pricing mismatch."
    )

    target_plan = db.execute(text("""SELECT * FROM public.subscription_plans WHERE plan_id=:pid AND is_active"""), {"pid": change["to_plan_id"]}).mappings().one_or_none()
    require(target_plan is not None and checkout.STRIPE_TEST_PRICE_IDS.get(target_plan["plan_name"]) == change["target_stripe_price_id"]
            and target_plan["price_cents"] == change["expected_amount_cents"]
            and target_plan["currency"] == change["currency"]
            and target_plan["weekly_swipe_limit"] == change["new_weekly_swipe_limit"]
            and target_plan["billing_interval"] == "month", "Target plan changed.")

    target = checkout.stripe_api_call(
        stripe.Price.retrieve,
        change["target_stripe_price_id"]
    ).to_dict()

    worker.verify_sandbox_resource(target)

    require(
        target.get("id") ==
            change["target_stripe_price_id"]
        and target.get("active") is True
        and target.get("unit_amount") ==
            change["expected_amount_cents"]
        and target.get("currency") ==
            change["currency"]
        and target.get("id") != current_price.get("id"),
        "Target Stripe price mismatch."
    )

    for price in (current_price, target):

        recurring = price.get("recurring") or {}

        require(
            recurring.get("interval") == "month"
            and recurring.get("interval_count") == 1
            and recurring.get("usage_type") == "licensed",
            "Unsupported recurring price configuration."
        )

    product = checkout.stripe_api_call(
        stripe.Product.retrieve,
        worker.get_stripe_object_id(
            target.get("product")
        )
    ).to_dict()

    worker.verify_sandbox_resource(product)

    require(
        product.get("active") is True,
        "Target Stripe product inactive."
    )

    payment_method_id = worker.get_stripe_object_id(
        remote.get("default_payment_method")
    )

    require(
        isinstance(payment_method_id, str)
        and payment_method_id.startswith("pm_"),
        "Saved payment method required."
    )

    payment_method = checkout.stripe_api_call(
        stripe.PaymentMethod.retrieve,
        payment_method_id
    ).to_dict()

    worker.verify_sandbox_resource(payment_method)

    require(
        worker.get_stripe_object_id(
            payment_method.get("customer")
        ) == local["stripe_customer_id"]
        and payment_method.get("type") in (
            "card", "link"
        ),
        "Invalid saved payment method."
    )

    method_types = (
        remote.get("payment_settings") or {}
    ).get("payment_method_types")

    require(
        method_types is None
        or payment_method.get("type") in method_types,
        "Saved payment method is not supported."
    )

    return {
        **context,
        "stripe_subscription_id": remote["id"],
        "stripe_customer_id": local["stripe_customer_id"],
        "stripe_subscription_item_id": item["id"],
        "stripe_previous_invoice_id": invoice["id"],
        "current_stripe_price_id": current_price["id"],
        "target_stripe_price_id": target["id"],
        "default_payment_method": payment_method_id,
        "payment_method_type": payment_method["type"],
        "current_period_start": item["current_period_start"],
        "current_period_end": item["current_period_end"],
        "remote_snapshot": {k: remote.get(k) for k in ("billing_cycle_anchor", "billing_mode", "collection_method", "payment_settings", "invoice_settings", "automatic_tax", "default_payment_method", "default_source", "metadata", "description", "billing_thresholds", "transfer_data", "application_fee_percent", "pending_invoice_item_interval", "on_behalf_of")},
    }


def build_schedule_configuration(configuration, schedule):

    change = configuration["change"]

    worker.verify_sandbox_resource(schedule)

    require(
        schedule.get("status") == "active",
        "Stripe schedule must be active."
    )

    require(
        worker.get_stripe_object_id(
            schedule.get("subscription")
        ) == configuration["stripe_subscription_id"]
        and worker.get_stripe_object_id(
            schedule.get("customer")
        ) == configuration["stripe_customer_id"],
        "Stripe schedule ownership mismatch."
    )

    schedule_id = schedule.get("id")

    require(
        isinstance(schedule_id, str)
        and schedule_id.startswith("sub_sched_"),
        "Invalid Stripe schedule identifier."
    )

    phases = schedule.get("phases") or []

    require(
        len(phases) == 1,
        "Unexpected existing schedule phases."
    )

    current = phases[0]
    current_phase = schedule.get("current_phase") or {}

    require(
        current_phase.get("start_date")
            == current.get("start_date")
        and current_phase.get("end_date")
            == current.get("end_date"),
        "Current schedule phase mismatch."
    )

    start = current.get("start_date")
    renewal = configuration["current_period_end"]

    require(
        type(start) is int
        and start < renewal
        and start == configuration["current_period_start"]
        and renewal == int(
            change["scheduled_effective_at"].timestamp()
        ),
        "Scheduled billing period mismatch."
    )

    items = current.get("items") or []

    require(
        len(items) == 1
        and worker.get_stripe_object_id(
            items[0].get("price")
        ) == configuration["current_stripe_price_id"]
        and items[0].get("quantity") == 1,
        "Existing schedule price mismatch."
    )

    require(
        not current.get("discounts")
        and not current.get("add_invoice_items")
        and not current.get("default_tax_rates")
        and not items[0].get("discounts")
        and not items[0].get("tax_rates")
        and not current.get("trial_end"),
        "Unsupported existing phase configuration."
    )

    payment_method = configuration[
        "default_payment_method"
    ]

    common = {
        "collection_method": "charge_automatically",
        "default_payment_method": payment_method,
        "proration_behavior": "none"
    }

    return {
        "end_behavior": "release",
        "proration_behavior": "none",
        "phases": [
            {
                **common,
                "start_date": start,
                "end_date": renewal,
                "items": [
                    {
                        "price": configuration[
                            "current_stripe_price_id"
                        ],
                        "quantity": 1
                    }
                ],
                "billing_cycle_anchor": "automatic"
            },
            {
                **common,
                "start_date": renewal,
                "duration": {
                    "interval": "month",
                    "interval_count": 1
                },
                "items": [
                    {
                        "price": configuration[
                            "target_stripe_price_id"
                        ],
                        "quantity": 1
                    }
                ],
                "billing_cycle_anchor": "phase_start"
            }
        ]
    }


def claim_schedule_creation(db, user_id, change_id):

    validate_environment(require_execution=True)

    change, subscription = owned_change(
        db, user_id, change_id
    )

    now = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()

    require(
        change["status"] == "processing"
        and change["stripe_schedule_id"] is None,
        "Schedule creation is not available."
    )

    require(
        change["authorization_expires_at"] is not None
        and change["authorization_expires_at"] > now,
        "Schedule authorization expired."
    )

    require(
        subscription["status"] == "active"
        and not subscription["cancel_at_period_end"]
        and subscription["plan_revision"]
            == change["expected_plan_revision"]
        and subscription["plan_id"]
            == change["from_plan_id"]
        and subscription["billing_period_end"]
            == change["expected_billing_period_end"]
        and subscription["billing_period_end"] > now,
        "Subscription snapshot changed."
    )

    from subscription_service import (
        has_sandbox_financial_coverage
    )

    require(
        has_sandbox_financial_coverage(
            db=db,
            subscription_id=subscription["subscription_id"],
            now=now
        ),
        "Verified financial coverage required."
    )

    operation = db.execute(text("""
        SELECT *
        FROM sandbox.subscription_schedule_operations
        WHERE change_id = :cid
          AND operation_type = 'create_schedule'
        FOR UPDATE
    """), {
        "cid": change_id
    }).mappings().one_or_none()

    require(
        operation is not None,
        "Prepared schedule operation not found."
    )

    require(
        operation["status"] == "prepared"
        and operation["started_at"] is None
        and operation["completed_at"] is None
        and operation["stripe_schedule_id"] is None,
        "Schedule operation already attempted. Recovery required."
    )

    require(
        operation["stripe_api_version"]
            == stripe.api_version
        and operation["stripe_idempotency_key"]
            == f"applyjo-schedule-create-{change_id}"
        and operation["request_params"] == {
            "from_subscription":
                subscription["stripe_subscription_id"]
        },
        "Prepared operation parameters changed."
    )

    claimed = db.execute(text("""
        UPDATE sandbox.subscription_schedule_operations
        SET status = 'processing',
            started_at = clock_timestamp(),
            updated_at = clock_timestamp()
        WHERE operation_id = :oid
          AND status = 'prepared'
        RETURNING *
    """), {
        "oid": operation["operation_id"]
    }).mappings().one_or_none()

    require(
        claimed is not None,
        "Schedule operation could not be claimed."
    )

    return dict(claimed)


def record_schedule_creation(
    db, user_id, change_id, schedule
):

    validate_environment(require_execution=True)

    change, subscription = owned_change(
        db, user_id, change_id
    )

    worker.verify_sandbox_resource(schedule)

    schedule_id = schedule.get("id")

    require(
        schedule.get("object") == "subscription_schedule"
        and schedule.get("status") == "active"
        and isinstance(schedule_id, str)
        and schedule_id.startswith("sub_sched_")
        and worker.get_stripe_object_id(
            schedule.get("subscription")
        ) == subscription["stripe_subscription_id"]
        and worker.get_stripe_object_id(
            schedule.get("customer")
        ) == subscription["stripe_customer_id"],
        "Stripe schedule response verification failed."
    )

    operation = db.execute(text("""
        SELECT *
        FROM sandbox.subscription_schedule_operations
        WHERE change_id = :cid
          AND operation_type = 'create_schedule'
        FOR UPDATE
    """), {
        "cid": change_id
    }).mappings().one_or_none()

    require(
        operation is not None,
        "Schedule operation not found."
    )

    # An identical verified response may be recorded twice
    # without creating another operation.
    if operation["status"] == "succeeded":

        require(
            operation["stripe_schedule_id"] == schedule_id
            and change["stripe_schedule_id"] == schedule_id,
            "Conflicting schedule response."
        )

        return dict(operation)

    require(
        change["status"] == "processing"
        and change["stripe_schedule_id"] is None
        and operation["status"] == "processing"
        and operation["started_at"] is not None,
        "Unexpected schedule operation state."
    )

    result = db.execute(text("""
        UPDATE sandbox.subscription_schedule_operations
        SET status = 'succeeded',
            stripe_schedule_id = :schedule_id,
            completed_at = clock_timestamp(),
            updated_at = clock_timestamp(),
            failure_reason = NULL
        WHERE operation_id = :oid
          AND status = 'processing'
        RETURNING *
    """), {
        "oid": operation["operation_id"],
        "schedule_id": schedule_id
    }).mappings().one()

    db.execute(text("""
        UPDATE sandbox.subscription_plan_changes
        SET stripe_schedule_id = :schedule_id,
            updated_at = clock_timestamp()
        WHERE change_id = :cid
          AND status = 'processing'
          AND stripe_schedule_id IS NULL
    """), {
        "cid": change_id,
        "schedule_id": schedule_id
    })

    # Leave the plan change in processing.
    # Configuration must succeed before it becomes scheduled.

    return dict(result)


def mark_schedule_creation_uncertain(
    db, user_id, change_id
):

    validate_environment()

    change, subscription = owned_change(
        db, user_id, change_id
    )

    require(
        change["status"] == "processing",
        "Unexpected plan change recovery state."
    )

    result = db.execute(text("""
        UPDATE sandbox.subscription_schedule_operations
        SET status = 'uncertain',
            failure_reason = 'stripe_result_unverified',
            updated_at = clock_timestamp()
        WHERE change_id = :cid
          AND operation_type = 'create_schedule'
          AND status IN ('processing', 'uncertain')
        RETURNING *
    """), {
        "cid": change_id
    }).mappings().one_or_none()

    require(
        result is not None,
        "Schedule operation cannot be marked uncertain."
    )

    return dict(result)


def execute_schedule_creation(db, user_id, change_id):

    validate_environment(require_execution=True)

    # Verify authoritative configuration before preparing
    # any external operation.
    configuration = verify_remote_configuration(
        db, user_id, change_id
    )

    prepared = prepare_schedule_creation(
        db, user_id, change_id
    )

    db.commit()

    claimed = claim_schedule_creation(
        db, user_id, change_id
    )

    require(
        claimed["operation_id"] == prepared["operation_id"],
        "Schedule operation identity changed."
    )

    db.commit()

    try:

        validate_environment(require_execution=True)

        change, local = owned_change(
            db, user_id, change_id
        )

        now = db.execute(
            text("SELECT clock_timestamp()")
        ).scalar_one()

        require(
            change["status"] == "processing"
            and change["stripe_schedule_id"] is None
            and change["authorization_expires_at"] > now
            and local["status"] == "active"
            and not local["cancel_at_period_end"]
            and local["plan_revision"] ==
                change["expected_plan_revision"]
            and local["plan_id"] ==
                change["from_plan_id"]
            and local["billing_period_end"] ==
                change["expected_billing_period_end"]
            and local["billing_period_end"] > now,
            "Subscription changed before schedule execution."
        )

        operation = db.execute(text("""
            SELECT *
            FROM sandbox.subscription_schedule_operations
            WHERE operation_id = :oid
              AND change_id = :cid
            FOR UPDATE
        """), {
            "oid": claimed["operation_id"],
            "cid": change_id
        }).mappings().one()

        require(
            operation["status"] == "processing"
            and operation["operation_type"] ==
                "create_schedule"
            and operation["request_params"] ==
                claimed["request_params"]
            and operation["stripe_idempotency_key"] ==
                claimed["stripe_idempotency_key"]
            and operation["stripe_api_version"] ==
                stripe.api_version
            and operation["started_at"] ==
                claimed["started_at"],
            "Durable schedule operation changed."
        )

        from subscription_service import (
            has_sandbox_financial_coverage,
            has_unresolved_sandbox_financial_events
        )

        require(
            has_sandbox_financial_coverage(
                db=db,
                subscription_id=local["subscription_id"],
                now=now
            )
            and not has_unresolved_sandbox_financial_events(
                db=db,
                subscription_id=local["subscription_id"]
            ),
            "Financial verification required."
        )

        remote = checkout.stripe_api_call(
            stripe.Subscription.retrieve,
            configuration["stripe_subscription_id"]
        ).to_dict()

        worker.verify_sandbox_resource(remote)

        require(
            remote.get("id") ==
                configuration["stripe_subscription_id"]
            and worker.get_stripe_object_id(
                remote.get("customer")
            ) == configuration["stripe_customer_id"]
            and remote.get("status") == "active"
            and remote.get("schedule") is None
            and remote.get("pending_update") is None
            and remote.get("cancel_at") is None
            and remote.get("cancel_at_period_end") is False
            and remote.get("pause_collection") is None
            and remote.get("trial_end") is None
            and worker.get_stripe_object_id(
                remote.get("latest_invoice")
            ) == configuration["stripe_previous_invoice_id"]
            and worker.get_stripe_object_id(
                remote.get("default_payment_method")
            ) == configuration["default_payment_method"],
            "Stripe subscription changed before execution."
        )

        items = remote.get("items") or {}
        data = items.get("data") or []

        require(
            len(data) == 1
            and items.get("has_more") is False,
            "Stripe subscription items changed."
        )

        item = data[0]

        require(
            item.get("id") ==
                configuration["stripe_subscription_item_id"]
            and worker.get_stripe_object_id(
                item.get("price")
            ) == configuration["current_stripe_price_id"]
            and item.get("quantity") == 1
            and item.get("current_period_start") ==
                configuration["current_period_start"]
            and item.get("current_period_end") ==
                configuration["current_period_end"],
            "Stripe subscription snapshot changed."
        )

        now = db.execute(
            text("SELECT clock_timestamp()")
        ).scalar_one()

        age = (
            now - operation["started_at"]
        ).total_seconds()

        require(
            -2 <= age <= 60
            and change["authorization_expires_at"] > now
            and local["billing_period_end"] > now,
            "Schedule operation requires recovery."
        )

        validate_environment(require_execution=True)

        # Only the exact, previously committed request
        # may be submitted.
        response = checkout.stripe_api_call(
            stripe.SubscriptionSchedule.create,
            **operation["request_params"],
            idempotency_key=operation[
                "stripe_idempotency_key"
            ]
        ).to_dict()

        worker.verify_sandbox_resource(response)

        schedule_id = response.get("id")

        require(
            isinstance(schedule_id, str)
            and schedule_id.startswith("sub_sched_"),
            "Invalid Stripe schedule identifier."
        )

        # Retrieve the resource independently instead
        # of relying exclusively on the create response.
        verified = checkout.stripe_api_call(
            stripe.SubscriptionSchedule.retrieve,
            schedule_id
        ).to_dict()

        worker.verify_sandbox_resource(verified)

        require(
            verified.get("id") == schedule_id,
            "Stripe schedule retrieval mismatch."
        )

        result = record_schedule_creation(
            db,
            user_id,
            change_id,
            verified
        )

        db.commit()

    except Exception:

        db.rollback()

        # Never automatically repeat the external mutation.
        try:

            mark_schedule_creation_uncertain(
                db, user_id, change_id
            )

            db.commit()

        except Exception:

            db.rollback()

        raise

    return {
        "change_id": change_id,
        "operation_id": result["operation_id"],
        "stripe_schedule_id": schedule_id,
        "status": "processing",
        "configuration_required": True
    }


def match_schedule_creation_event(
    event, operation, subscription,
    schedule_id, low, high
):

    request = event.get("request") or {}
    obj = (event.get("data") or {}).get("object") or {}
    created = event.get("created")

    return (
        event.get("object") == "event"
        and event.get("livemode") is False
        and event.get("type") ==
            "subscription_schedule.created"
        and event.get("api_version") ==
            operation["stripe_api_version"]
        and not event.get("account")
        and isinstance(event.get("id"), str)
        and event["id"].startswith("evt_")
        and isinstance(request, dict)
        and request.get("idempotency_key") ==
            operation["stripe_idempotency_key"]
        and isinstance(request.get("id"), str)
        and request["id"].startswith("req_")
        and type(created) is int
        and low <= created <= high
        and obj.get("object") == "subscription_schedule"
        and obj.get("livemode") is False
        and obj.get("id") == schedule_id
        and worker.get_stripe_object_id(
            obj.get("subscription")
        ) == subscription["stripe_subscription_id"]
        and worker.get_stripe_object_id(
            obj.get("customer")
        ) == subscription["stripe_customer_id"]
    )


def recover_schedule_creation(db, user_id, change_id):

    validate_environment()

    change, subscription = owned_change(
        db, user_id, change_id
    )

    if (
        change["status"] != "processing"
        or change["stripe_schedule_id"] is not None
    ):
        return False

    operation = db.execute(text("""
        SELECT *
        FROM sandbox.subscription_schedule_operations
        WHERE change_id = :cid
          AND operation_type = 'create_schedule'
        FOR UPDATE
    """), {
        "cid": change_id
    }).mappings().one_or_none()

    if operation is None:
        return False

    if (
        operation["status"] not in (
            "processing", "uncertain"
        )
        or operation["started_at"] is None
        or operation["completed_at"] is not None
        or operation["stripe_schedule_id"] is not None
        or operation["stripe_api_version"] != stripe.api_version
        or operation["stripe_idempotency_key"] !=
            f"applyjo-schedule-create-{change_id}"
        or operation["request_params"] != {
            "from_subscription":
                subscription["stripe_subscription_id"]
        }
    ):
        return False

    now = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()

    age = (
        now - operation["started_at"]
    ).total_seconds()

    # Avoid racing an operation that may still be running.
    if not 60 <= age < 29 * 86400:
        return False

    remote = checkout.stripe_api_call(
        stripe.Subscription.retrieve,
        subscription["stripe_subscription_id"]
    ).to_dict()

    worker.verify_sandbox_resource(remote)

    require(
        remote.get("id") ==
            subscription["stripe_subscription_id"]
        and worker.get_stripe_object_id(
            remote.get("customer")
        ) == subscription["stripe_customer_id"],
        "Recovery subscription ownership mismatch."
    )

    schedule_id = worker.get_stripe_object_id(
        remote.get("schedule")
    )

    if (
        not isinstance(schedule_id, str)
        or not schedule_id.startswith("sub_sched_")
    ):
        return False

    low = int(operation["started_at"].timestamp()) - 2

    high = min(
        int(now.timestamp()),
        low + 600
    )

    params = {
        "type": "subscription_schedule.created",
        "created": {
            "gte": low,
            "lte": high
        },
        "limit": 100
    }

    matches = []

    # Bounded search. Incomplete pagination is not proof.
    for _ in range(5):

        page = checkout.stripe_api_call(
            stripe.Event.list,
            **params
        ).to_dict()

        events = page.get("data") or []

        for event in events:

            request = event.get("request") or {}

            if not isinstance(request, dict):
                continue

            if request.get("idempotency_key") != (
                operation["stripe_idempotency_key"]
            ):
                continue

            if not match_schedule_creation_event(
                event, operation, subscription,
                schedule_id, low, high
            ):
                return False

            matches.append(event)

        if page.get("has_more") is False:
            break

        if (
            page.get("has_more") is not True
            or not events
            or not events[-1].get("id")
        ):
            return False

        params["starting_after"] = events[-1]["id"]

    else:
        return False

    if len(matches) != 1:
        return False

    schedule = checkout.stripe_api_call(
        stripe.SubscriptionSchedule.retrieve,
        schedule_id
    ).to_dict()

    worker.verify_sandbox_resource(schedule)

    require(
        schedule.get("id") == schedule_id
        and schedule.get("object") ==
            "subscription_schedule"
        and schedule.get("status") == "active"
        and worker.get_stripe_object_id(
            schedule.get("subscription")
        ) == subscription["stripe_subscription_id"]
        and worker.get_stripe_object_id(
            schedule.get("customer")
        ) == subscription["stripe_customer_id"],
        "Recovered schedule ownership mismatch."
    )

    # Bind only the schedule proven by the exact Stripe event.
    recovered = db.execute(text("""
        UPDATE sandbox.subscription_schedule_operations
        SET status = 'succeeded',
            stripe_schedule_id = :schedule_id,
            completed_at = clock_timestamp(),
            updated_at = clock_timestamp(),
            failure_reason = NULL
        WHERE operation_id = :oid
          AND status IN ('processing', 'uncertain')
          AND stripe_schedule_id IS NULL
        RETURNING operation_id
    """), {
        "oid": operation["operation_id"],
        "schedule_id": schedule_id
    }).scalar_one_or_none()

    require(
        recovered is not None,
        "Unable to recover schedule operation."
    )

    updated = db.execute(text("""
        UPDATE sandbox.subscription_plan_changes
        SET stripe_schedule_id = :schedule_id,
            updated_at = clock_timestamp()
        WHERE change_id = :cid
          AND status = 'processing'
          AND stripe_schedule_id IS NULL
        RETURNING change_id
    """), {
        "cid": change_id,
        "schedule_id": schedule_id
    }).scalar_one_or_none()

    require(
        updated is not None,
        "Unable to associate recovered schedule."
    )

    # Caller controls commit or rollback.
    # Configuration is still required.

    return True


def prepare_schedule_configuration(
    db, user_id, change_id, configuration, schedule
):

    validate_environment(require_execution=True)

    change, subscription = owned_change(
        db, user_id, change_id
    )

    now = db.execute(
        text("SELECT clock_timestamp()")
    ).scalar_one()

    require(
        change["status"] == "processing"
        and change["stripe_schedule_id"] is not None,
        "Created schedule required before configuration."
    )

    require(
        change["authorization_expires_at"] is not None
        and change["authorization_expires_at"] > now,
        "Schedule authorization expired."
    )

    require(
        subscription["status"] == "active"
        and not subscription["cancel_at_period_end"]
        and subscription["plan_id"] ==
            change["from_plan_id"]
        and subscription["plan_revision"] ==
            change["expected_plan_revision"]
        and subscription["billing_period_end"] ==
            change["expected_billing_period_end"]
        and subscription["billing_period_end"] > now,
        "Subscription snapshot changed."
    )

    from subscription_service import (
        has_sandbox_financial_coverage,
        has_unresolved_sandbox_financial_events
    )

    require(
        has_sandbox_financial_coverage(
            db=db,
            subscription_id=subscription["subscription_id"],
            now=now
        )
        and not has_unresolved_sandbox_financial_events(
            db=db,
            subscription_id=subscription["subscription_id"]
        ),
        "Verified financial coverage required."
    )

    creation = db.execute(text("""
        SELECT *
        FROM sandbox.subscription_schedule_operations
        WHERE change_id = :cid
          AND operation_type = 'create_schedule'
        FOR UPDATE
    """), {
        "cid": change_id
    }).mappings().one_or_none()

    require(
        creation is not None
        and creation["status"] == "succeeded"
        and creation["completed_at"] is not None
        and creation["stripe_schedule_id"] ==
            change["stripe_schedule_id"],
        "Verified schedule creation required."
    )

    existing = db.execute(text("""
        SELECT count(*)
        FROM sandbox.subscription_schedule_operations
        WHERE change_id = :cid
          AND operation_type = 'configure_schedule'
    """), {
        "cid": change_id
    }).scalar_one()

    require(
        existing == 0,
        "Schedule configuration already prepared."
    )

    require(
        schedule.get("id") ==
            change["stripe_schedule_id"]
        and configuration["stripe_subscription_id"] ==
            subscription["stripe_subscription_id"]
        and configuration["stripe_customer_id"] ==
            subscription["stripe_customer_id"]
        and configuration["target_stripe_price_id"] ==
            change["target_stripe_price_id"]
        and configuration["current_period_start"] ==
            int(subscription["billing_period_start"].timestamp())
        and configuration["current_period_end"] ==
            int(subscription["billing_period_end"].timestamp()),
        "Schedule configuration snapshot mismatch."
    )

    # Use the locked database authorization rather than
    # a caller-supplied copy of the plan change.
    verified_context = {
        **configuration,
        "change": change
    }

    params = build_schedule_configuration(
        verified_context,
        schedule
    )

    operation = db.execute(text("""
        INSERT INTO sandbox.subscription_schedule_operations (
            change_id,
            operation_type,
            status,
            stripe_idempotency_key,
            stripe_api_version,
            stripe_schedule_id,
            request_params
        )
        VALUES (
            :cid,
            'configure_schedule',
            'prepared',
            :operation_key,
            :api_version,
            :schedule_id,
            CAST(:params AS jsonb)
        )
        RETURNING *
    """), {
        "cid": change_id,
        "operation_key":
            f"applyjo-schedule-configure-{change_id}",
        "api_version": stripe.api_version,
        "schedule_id": change["stripe_schedule_id"],
        "params": json.dumps(params)
    }).mappings().one()

    return dict(operation)


def configuration_context(db, user_id, change_id, *, allow_expired=False):
    """Locked local snapshot for the second operation; no caller-supplied prices."""
    change, sub = owned_change(db, user_id, change_id)
    now = db.execute(text('SELECT clock_timestamp()')).scalar_one()
    require(change['status'] == 'processing' and change['stripe_schedule_id']
            and (allow_expired or (change['authorization_expires_at'] is not None and change['authorization_expires_at'] > now))
            and sub['status'] == 'active' and not sub['cancel_at_period_end']
            and sub['plan_id'] == change['from_plan_id']
            and sub['plan_revision'] == change['expected_plan_revision']
            and sub['billing_period_end'] == change['expected_billing_period_end']
            == change['scheduled_effective_at'] and sub['billing_period_end'] > now,
            'Configuration authorization or subscription snapshot changed.')
    from subscription_service import has_sandbox_financial_coverage, has_unresolved_sandbox_financial_events
    require(has_sandbox_financial_coverage(db=db, subscription_id=sub['subscription_id'], now=now)
            and not has_unresolved_sandbox_financial_events(db=db, subscription_id=sub['subscription_id']),
            'Verified financial coverage required.')
    return {'change': change, 'subscription': sub, 'now': now}


def configuration_operation(db, change_id):
    return db.execute(text("""SELECT * FROM sandbox.subscription_schedule_operations
        WHERE change_id=:cid AND operation_type='configure_schedule' FOR UPDATE"""),
        {'cid': change_id}).mappings().one_or_none()


def fetch_schedule(schedule_id):
    result = checkout.stripe_api_call(stripe.SubscriptionSchedule.retrieve, schedule_id).to_dict()
    worker.verify_sandbox_resource(result)
    require(result.get('id') == schedule_id and result.get('object') == 'subscription_schedule',
            'Schedule retrieval mismatch.')
    return result


def verify_configured_schedule(configuration, schedule, params):
    """Check response semantics; Stripe returns end_date instead of duration."""
    import calendar
    from datetime import datetime, timezone
    worker.verify_sandbox_resource(schedule)
    oid = worker.get_stripe_object_id
    require(schedule.get('id') == configuration['change']['stripe_schedule_id']
            and schedule.get('object') == 'subscription_schedule'
            and schedule.get('status') == 'active'
            and schedule.get('end_behavior') == 'release'
            and oid(schedule.get('subscription')) == configuration['stripe_subscription_id']
            and oid(schedule.get('customer')) == configuration['stripe_customer_id'],
            'Configured schedule identity mismatch.')
    phases = schedule.get('phases') or []
    expected = params['phases']
    require(len(phases) == len(expected) == 2, 'Configured phases mismatch.')
    start = datetime.fromtimestamp(expected[1]['start_date'], timezone.utc)
    month = start.month % 12 + 1
    year = start.year + (start.month == 12)
    end = int(start.replace(year=year, month=month, day=min(start.day, calendar.monthrange(year, month)[1])).timestamp())
    defaults = schedule.get('default_settings') or {}
    require((schedule.get('current_phase') or {}) == {'start_date': expected[0]['start_date'], 'end_date': expected[0]['end_date']}, 'Current phase changed.')
    for index, (actual, wanted) in enumerate(zip(phases, expected)):
        items = actual.get('items') or []
        require(actual.get('start_date') == wanted['start_date']
                and actual.get('end_date') == (wanted['end_date'] if index == 0 else end)
                and len(items) == 1 and oid(items[0].get('price')) == wanted['items'][0]['price']
                and items[0].get('quantity') == 1
                and actual.get('proration_behavior') == 'none'
                and (actual.get('billing_cycle_anchor') or defaults.get('billing_cycle_anchor') or 'automatic') == wanted['billing_cycle_anchor']
                and (actual.get('collection_method') or defaults.get('collection_method')) == 'charge_automatically'
                and oid(actual.get('default_payment_method') or defaults.get('default_payment_method')) == wanted['default_payment_method']
                and not any(actual.get(k) for k in ('discounts','add_invoice_items','default_tax_rates','trial_end','billing_thresholds','transfer_data','application_fee_percent'))
                and not any(items[0].get(k) for k in ('discounts','tax_rates','billing_thresholds')),
                'Configured phase does not match authorized request.')
    return True


def verify_supported_inheritance(configuration, schedule):
    """Reject settings not explicitly supported by the current simple-plan builder."""
    remote = configuration['remote_snapshot']
    require(not any(remote.get(k) for k in ('default_source','description','billing_thresholds','transfer_data','application_fee_percent','pending_invoice_item_interval','on_behalf_of')), 'Unsupported subscription settings.')
    defaults = schedule.get('default_settings') or {}
    for phase in [defaults, *(schedule.get('phases') or [])]:
        require(not any(phase.get(k) for k in ('billing_thresholds','transfer_data','application_fee_percent','on_behalf_of','description','metadata','add_invoice_items','discounts','default_tax_rates','trial_end'))
                and not (phase.get('automatic_tax') or {}).get('enabled'), 'Unsupported inherited schedule settings.')
        require(phase.get('collection_method') in (None, 'charge_automatically')
                and worker.get_stripe_object_id(phase.get('default_payment_method')) in (None, configuration['default_payment_method']), 'Inherited payment settings mismatch.')
        invoice = phase.get('invoice_settings') or {}
        require(not any(invoice.get(k) for k in ('account_tax_ids','custom_fields','description','footer','days_until_due'))
                and (invoice.get('issuer') or {}).get('type') in (None,'self'), 'Unsupported inherited invoice settings.')


def execute_schedule_configuration(db, user_id, change_id):
    """Trusted backend only. Owns transaction boundaries; never blindly retries."""
    validate_environment(require_execution=True)
    attempted = False
    try:
        config = verify_remote_configuration(db, user_id, change_id, attached=True)
        schedule_id = config['change']['stripe_schedule_id']
        before = fetch_schedule(schedule_id)
        verify_supported_inheritance(config, before)
        prepared = prepare_schedule_configuration(db, user_id, change_id, config, before)
        db.commit()
        configuration_context(db, user_id, change_id)
        op = configuration_operation(db, change_id)
        require(op is not None and op['operation_id'] == prepared['operation_id']
                and op['status'] == 'prepared' and op['started_at'] is None
                and op['stripe_api_version'] == stripe.api_version
                and op['stripe_idempotency_key'] == f'applyjo-schedule-configure-{change_id}'
                and op['stripe_schedule_id'] == schedule_id
                and op['request_params'] == prepared['request_params'], 'Configuration journal mismatch.')
        claimed = db.execute(text("""UPDATE sandbox.subscription_schedule_operations
            SET status='processing', started_at=clock_timestamp(), updated_at=clock_timestamp()
            WHERE operation_id=:oid AND status='prepared' RETURNING *"""), {'oid': op['operation_id']}).mappings().one()
        claimed = dict(claimed)
        db.commit()
        attempted = True
        fresh = verify_remote_configuration(db, user_id, change_id, attached=True)
        current = fetch_schedule(schedule_id)
        verify_supported_inheritance(fresh, current)
        op = configuration_operation(db, change_id)
        require(op is not None and dict(op) == claimed
                and fresh['remote_snapshot'] == config['remote_snapshot']
                and fresh['stripe_previous_invoice_id'] == config['stripe_previous_invoice_id']
                and build_schedule_configuration(fresh, current) == op['request_params']
                and current == before, 'Configuration changed before execution.')
        now = db.execute(text('SELECT clock_timestamp()')).scalar_one()
        require(-2 <= (now-op['started_at']).total_seconds() <= 60
                and fresh['change']['authorization_expires_at'] > now
                and fresh['change']['scheduled_effective_at'] > now, 'Configuration execution expired.')
        validate_environment(require_execution=True)
        response = checkout.stripe_api_call(stripe.SubscriptionSchedule.modify, schedule_id,
                    **op['request_params'], idempotency_key=op['stripe_idempotency_key']).to_dict()
        verify_configured_schedule(fresh, response, op['request_params'])
        verified = fetch_schedule(schedule_id)
        verify_configured_schedule(fresh, verified, op['request_params'])
        after = verify_remote_configuration(db, user_id, change_id, attached=True)
        require(after['remote_snapshot'] == fresh['remote_snapshot']
                and after['stripe_previous_invoice_id'] == fresh['stripe_previous_invoice_id']
                and after['stripe_subscription_item_id'] == fresh['stripe_subscription_item_id'], 'Current billing configuration changed.')
        finish_schedule_configuration(db, change_id, op)
        db.commit()
        return {'change_id': change_id, 'stripe_schedule_id': schedule_id, 'status':'scheduled'}
    except Exception:
        db.rollback()
        if attempted:
            try:
                owned_change(db, user_id, change_id)
                db.execute(text("""UPDATE sandbox.subscription_schedule_operations
                    SET status='uncertain', failure_reason='stripe_configuration_unverified', updated_at=clock_timestamp()
                    WHERE change_id=:cid AND operation_type='configure_schedule' AND status='processing'"""), {'cid':change_id})
                db.commit()
            except Exception:
                db.rollback()
        raise


def finish_schedule_configuration(db, change_id, operation):
    """Only after trusted independent verification; caller owns transaction."""
    result = db.execute(text("""UPDATE sandbox.subscription_schedule_operations
        SET status='succeeded', completed_at=clock_timestamp(), updated_at=clock_timestamp(), failure_reason=NULL
        WHERE operation_id=:oid AND change_id=:cid AND status IN ('processing','uncertain') RETURNING operation_id"""),
        {'oid':operation['operation_id'],'cid':change_id}).scalar_one_or_none()
    require(result is not None, 'Configuration operation no longer unresolved.')
    result = db.execute(text("""UPDATE sandbox.subscription_plan_changes SET status='scheduled', updated_at=clock_timestamp()
        WHERE change_id=:cid AND status='processing' AND stripe_schedule_id=:sid RETURNING change_id"""),
        {'cid':change_id,'sid':operation['stripe_schedule_id']}).scalar_one_or_none()
    require(result is not None, 'Unable to record scheduled change.')


def recover_schedule_configuration(db, user_id, change_id, event_id):
    """Read-only Stripe recovery using an independently retrieved exact update event.

    No mutation retry. Caller commits or rolls back. Only pre-renewal recovery.
    """
    validate_environment()
    context = configuration_context(db, user_id, change_id, allow_expired=True)
    op = configuration_operation(db, change_id)
    if not op or op['status'] not in ('processing','uncertain') or not op['started_at']:
        return False
    age = (context['now'] - op['started_at']).total_seconds()
    if not 60 <= age < 29*86400:
        return False
    require(op['stripe_api_version'] == stripe.api_version
            and op['stripe_idempotency_key'] == f'applyjo-schedule-configure-{change_id}'
            and op['stripe_schedule_id'] == context['change']['stripe_schedule_id'], 'Recovery journal mismatch.')
    require(isinstance(event_id, str) and event_id.startswith('evt_'), 'Invalid event identifier.')
    event = checkout.stripe_api_call(stripe.Event.retrieve, event_id).to_dict()
    request = event.get('request') or {}
    created = event.get('created')
    low = int(op['started_at'].timestamp()) - 2
    if not (event.get('id') == event_id and event.get('object') == 'event'
            and event.get('livemode') is False and not event.get('account')
            and event.get('type') == 'subscription_schedule.updated'
            and event.get('api_version') == op['stripe_api_version']
            and isinstance(request, dict) and request.get('idempotency_key') == op['stripe_idempotency_key']
            and isinstance(request.get('id'), str) and request['id'].startswith('req_')
            and type(created) is int and low <= created <= min(low+600, int(context['now'].timestamp()))):
        return False
    config = verify_remote_configuration(db, user_id, change_id, attached=True, allow_expired=True)
    params = op['request_params']
    # Rebuild the authorized request from the locked current subscription snapshot.
    synthetic = {'id': op['stripe_schedule_id'], 'livemode': False, 'status':'active',
                 'subscription':config['stripe_subscription_id'], 'customer':config['stripe_customer_id'],
                 'current_phase':{'start_date':config['current_period_start'],'end_date':config['current_period_end']},
                 'phases':[{'start_date':config['current_period_start'],'end_date':config['current_period_end'],
                            'items':[{'price':config['current_stripe_price_id'],'quantity':1}]}]}
    require(build_schedule_configuration(config, synthetic) == params, 'Recovery request mismatch.')
    verify_configured_schedule(config, (event.get('data') or {}).get('object') or {}, params)
    actual = fetch_schedule(op['stripe_schedule_id'])
    verify_supported_inheritance(config, actual)
    verify_configured_schedule(config, actual, params)
    finish_schedule_configuration(db, change_id, op)
    return True
