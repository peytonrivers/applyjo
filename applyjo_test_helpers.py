"""Shared sandbox test fixtures. No real Stripe resources are created."""
from copy import deepcopy
from sqlalchemy import text
from unittest.mock import patch
from contextlib import contextmanager, ExitStack


class StripeResponse:
    def __init__(self, data):
        self.data = deepcopy(data)

    def to_dict(self):
        return deepcopy(self.data)

    def __getattr__(self, name):
        if name not in self.data:
            raise AttributeError(name)
        value = self.data[name]
        return StripeResponse(value) if isinstance(value, dict) else value


def insert_verified_payment(db, subscription_id, period_start, period_end,
                            amount_cents=1999, plan_revision=1):
    """Insert only a synthetic test payment in the caller's transaction."""
    identifier = f"applyjo_test_{subscription_id.hex}"
    return db.execute(text("""
        INSERT INTO sandbox.payments (
            subscription_id, plan_revision, amount_cents, currency, status,
            stripe_invoice_id, stripe_payment_intent_id, stripe_charge_id,
            billing_period_start, billing_period_end, paid_at,
            refunded_amount_cents, financial_access_blocked, financial_verified_at
        ) VALUES (
            :subscription_id, :revision, :amount, 'usd', 'succeeded',
            :invoice, :intent, :charge, :start, :end, :start, 0, false, :start
        ) RETURNING payment_id
    """), dict(subscription_id=subscription_id, revision=plan_revision,
              amount=amount_cents, invoice=f"in_{identifier}",
              intent=f"pi_{identifier}", charge=f"ch_{identifier}",
              start=period_start, end=period_end)).scalar_one()


@contextmanager
def mock_stripe_wrappers(handler):
    """Patch imported aliases as well as the original wrapper."""
    with ExitStack() as stack:
        for module in ("checkout", "stripe_webhook_worker", "financial_service", "plan_change_service"):
            # Some modules may not import the wrapper.
            import importlib
            obj = importlib.import_module(module)
            if hasattr(obj, "stripe_api_call"):
                stack.enter_context(patch.object(obj, "stripe_api_call", side_effect=handler))
        yield


def verified_charge(charge_id, intent_id, customer_id, amount):
    return dict(id=charge_id, payment_intent=intent_id, customer=customer_id,
                livemode=False, status="succeeded", paid=True, captured=True,
                currency="usd", amount=amount, amount_captured=amount,
                refunded=False, amount_refunded=0, disputed=False)
