import os
import sys
import stripe
import checkout

from uuid import uuid4
from sqlalchemy import text
from database.database import Session

import plan_change_service as service
import immediate_plan_change_api as immediate


checkout.validate_checkout_environment()

assert checkout.STRIPE_MODE == "test"
assert checkout.STRIPE_LIVEMODE is False
assert stripe.api_key.startswith(("sk_test_", "rk_test_"))
assert checkout.STRIPE_PUBLISHABLE_KEY.startswith("pk_test_")
assert os.environ["STRIPE_PLAN_CHANGE_EXECUTION_ENABLED"] == "false"
assert os.environ["STRIPE_WEBHOOK_ENABLED"] == "false"

USER_ID = os.environ["CHECKOUT_TEST_USER_B"]


def main():

    print("APPLYJO IMMEDIATE PLAN CHANGE")
    if sys.argv[1:] not in ([], ["--execute"]):
        raise SystemExit("Unsupported arguments.")

    execute = sys.argv[1:] == ["--execute"]

    print(
        "STRIPE SANDBOX — EXECUTION MODE"
        if execute else
        "STRIPE SANDBOX — PREVIEW ONLY"
    )

    payment_attempted = False

    with Session() as db:

        try:

            subscription = dict(db.execute(text("""
                SELECT s.*, p.plan_name
                FROM sandbox.user_subscriptions s
                JOIN public.subscription_plans p
                    ON p.plan_id = s.plan_id
                WHERE s.user_id = :uid
            """), {"uid": USER_ID}).mappings().one())

            assert str(subscription["subscription_id"]) == (
                "965113be-9eeb-49fb-a38c-78cd48966902"
            )

            assert subscription["stripe_subscription_id"] == (
                "sub_1Usl8hRmrNkWF0UeMwdaRTtO"
            )

            assert subscription["status"] == "active"
            assert subscription["plan_name"].lower() == "pro"
            assert subscription["plan_revision"] == 2
            assert subscription["cancel_at_period_end"] is False

            print("PASS: Existing Pro subscription verified")

            count = db.execute(text("""
                SELECT count(*)
                FROM sandbox.subscription_plan_changes
                WHERE subscription_id = :sid
            """), {
                "sid": subscription["subscription_id"]
            }).scalar_one()

            assert count == 1

            previous = dict(db.execute(text("""
                SELECT change_id, status,
                       expected_plan_revision,
                       expected_amount_cents
                FROM sandbox.subscription_plan_changes
                WHERE subscription_id = :sid
            """), {
                "sid": subscription["subscription_id"]
            }).mappings().one())

            assert str(previous["change_id"]) == (
                "63f43e4d-07c0-47ef-9799-61ca0bdf0bc2"
            )

            assert previous["status"] == "applied"
            assert previous["expected_plan_revision"] == 1
            assert previous["expected_amount_cents"] == 2999

            print("PASS: Previous upgrade applied; no unresolved changes")

            remote = stripe.Subscription.retrieve(
                subscription["stripe_subscription_id"]
            ).to_dict()

            assert remote["livemode"] is False
            assert remote["status"] == "active"
            assert remote["customer"] == subscription["stripe_customer_id"]
            assert not remote.get("pending_update")
            assert remote["cancel_at_period_end"] is False
            assert remote.get("cancel_at") is None

            print("PASS: Stripe sandbox subscription verified")

            target = dict(db.execute(text("""
                SELECT plan_id, plan_name, price_cents,
                       weekly_swipe_limit
                FROM public.subscription_plans
                WHERE lower(plan_name) = 'starter'
                  AND is_active = true
                  AND currency = 'usd'
                  AND billing_interval = 'month'
            """)).mappings().one())

            assert target["price_cents"] == 1999
            assert target["weekly_swipe_limit"] == 50

            preview = service.preview_plan_change(
                db,
                USER_ID,
                service.PlanChangePreviewRequest(
                    selected_plan_id=target["plan_id"],
                    change_timing="immediate"
                )
            )

            assert preview["expected_amount_cents"] == 1999
            assert preview["currency"] == "usd"
            assert preview["expected_plan_revision"] == 2
            assert preview["new_weekly_swipe_limit"] == 50

            print("PASS: Local downgrade preview verified")

            authorization = service.authorize_plan_change(
                db,
                USER_ID,
                service.PlanChangeAuthorizationRequest(
                    selected_plan_id=target["plan_id"],
                    change_timing="immediate",
                    expected_plan_revision=preview["expected_plan_revision"],
                    expected_billing_period_end=preview["expected_billing_period_end"],
                    expected_amount_cents=preview["expected_amount_cents"],
                    expected_currency=preview["currency"],
                    expected_weekly_swipe_limit=preview["new_weekly_swipe_limit"],
                    idempotency_key=uuid4()
                )
            )

            change_id = authorization["change_id"]

            print("PASS: Temporary authorization created")

            verified = service.verify_plan_change_invoice_preview(
                db=db,
                user_id=USER_ID,
                change_id=change_id
            )

            invoice = verified["invoice_preview"]

            assert invoice["amount_due_cents"] == 1999
            assert invoice["currency"] == "usd"
            assert invoice["proration"] is False

            print("PASS: Actual Stripe invoice preview verified")

            print("\nDOWNGRADE PREVIEW")
            print("=" * 60)
            print("Current plan: Pro")
            print("Target plan: Starter")
            print("Expected charge: $19.99")
            print("New weekly allowance: 50")
            print("Proration: Disabled")
            print("Billing cycle: Immediate reset")

            if not execute:
                return

            answer = input(
                "\nType DOWNGRADE PRO TO STARTER to authorize "
                "one $19.99 sandbox payment: "
            )

            if answer != "DOWNGRADE PRO TO STARTER":
                print("Downgrade canceled.")
                return

            # Persist the authorization before execution.
            db.commit()

            print("\nAuthorization committed.")
            print("Change ID:", change_id, flush=True)

            os.environ[
                "STRIPE_PLAN_CHANGE_EXECUTION_ENABLED"
            ] = "true"

            try:

                payment_attempted = True

                print("\nConfirming sandbox downgrade...", flush=True)

                service.confirm_immediate_plan_change(
                    db=db,
                    user_id=USER_ID,
                    change_id=change_id
                )

                db.commit()

                print("Confirmation returned successfully.")

                # Refresh reconciles an existing payment.
                # It must never initiate another charge.
                state = immediate.refresh_status(
                    db, USER_ID, change_id
                )

                db.commit()

                print("\nPLAN CHANGE RESULT")
                print("=" * 60)

                for key in (
                    "change_id",
                    "status",
                    "requires_recovery",
                    "can_retry"
                ):
                    print(f"{key}: {state.get(key)}")

                action = state.get("payment_action") or {}

                print("Payment action:", action.get("type"))

                # Never print the client secret.

                current = dict(db.execute(text("""
                    SELECT s.status, s.plan_revision,
                           s.paid_through, p.plan_name
                    FROM sandbox.user_subscriptions s
                    JOIN public.subscription_plans p
                        ON p.plan_id = s.plan_id
                    WHERE s.subscription_id = :sid
                """), {
                    "sid": subscription["subscription_id"]
                }).mappings().one())

                print("\nCURRENT SUBSCRIPTION")

                for key, value in current.items():
                    print(f"{key}: {value}")

                if (
                    current["plan_name"].lower() == "starter"
                    and current["plan_revision"] == 3
                    and current["status"] == "active"
                ):
                    print("\nPASS: Starter subscription activated.")
                else:
                    print("\nDowngrade not yet verified as applied.")
                    print("Do not submit another payment.")

            except Exception as error:

                db.rollback()

                print("\nEXECUTION REQUIRES REVIEW")
                print("Error type:", type(error).__name__)
                print("Change ID:", change_id)

                if isinstance(error, service.HTTPException):
                    print("HTTP status:", error.status_code)

                print("Do not repeat confirmation.")
                print("Verify the existing operation first.")

                raise SystemExit(1) from None

            finally:

                os.environ[
                    "STRIPE_PLAN_CHANGE_EXECUTION_ENABLED"
                ] = "false"

                print("\nExecution disabled again.")

        finally:

            db.rollback()
            if not payment_attempted:
                print("\nTemporary database changes rolled back.")
                print("No payment submitted.")
            else:
                print("\nRemaining uncommitted changes rolled back.")
                print("Committed billing records preserved.")


if __name__ == "__main__":
    main()
