"""Optional real Stripe sandbox lifecycle probe. Creates and expires sessions, never pays.
Requires an explicitly selected dedicated account distinct from regression and paid account B.
Leaves expired historical records in the database on success; never deletes test history.
"""
import os
import sys
from uuid import UUID
from sqlalchemy import text
import stripe
import checkout
import stripe_webhook_worker as worker
from database.database import Session, CheckoutSessions, CheckoutAuthorizations
from test_webhook_database import TEST_USER_ID


def main():
    if sys.argv[1:] != ['--confirm-sandbox-expiration-test']:
        raise SystemExit('Explicit confirmation required: --confirm-sandbox-expiration-test')
    checkout.validate_checkout_environment()
    worker.validate_worker_environment()
    assert checkout.STRIPE_MODE == 'test' and checkout.STRIPE_LIVEMODE is False
    assert stripe.api_key.startswith(('sk_test_', 'rk_test_'))
    assert os.environ.get('STRIPE_WEBHOOK_ENABLED') == 'false'
    assert os.environ.get('STRIPE_PLAN_CHANGE_EXECUTION_ENABLED') == 'false'
    user_id = str(UUID(os.environ['CHECKOUT_EXPIRATION_TEST_USER_ID']))
    assert user_id not in (str(TEST_USER_ID), os.environ['CHECKOUT_TEST_USER_B']), 'Use a separate dedicated account'
    with Session() as db:
        user = checkout.lock_checkout_user(db, user_id)
        assert user.signup_complete is True
        assert db.execute(text('''
            SELECT EXISTS(SELECT 1 FROM sandbox.user_subscriptions WHERE user_id=:u)
            OR EXISTS(SELECT 1 FROM public.user_subscriptions WHERE user_id=:u)
            OR EXISTS(SELECT 1 FROM public.checkout_authorizations WHERE user_id=:u AND livemode=false AND status='active')
            OR EXISTS(SELECT 1 FROM public.checkout_sessions WHERE user_id=:u AND livemode=false AND status IN ('open','complete'))
            OR EXISTS(SELECT 1 FROM public.checkout_creation_attempts WHERE user_id=:u AND livemode=false)
        '''), {'u': user_id}).scalar_one() is False, 'Account has existing or unresolved billing activity'
        plan_id = db.execute(text("SELECT plan_id FROM public.subscription_plans WHERE plan_name='Starter' AND is_active=true")).scalar_one()
        db.rollback()

        def create(aid):
            return checkout.create_checkout_session(checkout.CheckoutRequest(plan_id=UUID(str(plan_id)), authorization_id=UUID(aid)), user_id=user_id, db=db)

        def get_auth(aid):
            return db.query(CheckoutAuthorizations).filter_by(authorization_id=UUID(aid), user_id=user_id, livemode=False).one()

        def get_record(sid):
            return db.query(CheckoutSessions).filter_by(stripe_session_id=sid, user_id=user_id, livemode=False).one()

        def verify_open(sid):
            rec = get_record(sid)
            session = checkout.retrieve_stripe_session(sid)
            checkout.verify_stripe_session(session, user_id, rec.plan_id)
            assert session.id == sid and sid.startswith('cs_test_')
            assert session.status == 'open' and session.payment_status == 'unpaid'
            assert session.subscription is None and session.invoice is None
            assert session.currency == 'usd' and session.amount_total == 1999
            assert abs((session.expires_at - session.created) - 86400) <= 5, 'Unexpected Stripe session lifetime'
            return session

        def expire(sid):
            verify_open(sid)
            session = checkout.expire_stripe_session(sid)
            assert session.id == sid and session.livemode is False
            assert session.status == 'expired' and session.payment_status == 'unpaid'
            assert session.subscription is None and session.invoice is None

        try:
            a1 = checkout.authorize_checkout(user_id=user_id, db=db)['authorization_id']
            sid1 = create(a1)['session_id']
            print('First sandbox session:', sid1, flush=True)
            verify_open(sid1)
            assert get_auth(a1).expires_at is None
            assert checkout.authorize_checkout(user_id=user_id, db=db)['authorization_id'] == a1
            assert create(a1)['session_id'] == sid1
            print('PASS: Genuine open Stripe session has 24-hour lifetime and is reused', flush=True)
            db.rollback()
            expire(sid1)
            # Deliberately omit webhook: next authorize must retrieve Stripe status.
            a2 = checkout.authorize_checkout(user_id=user_id, db=db)['authorization_id']
            assert a2 != a1 and get_auth(a1).status == 'expired' and get_record(sid1).status == 'expired'
            sid2 = create(a2)['session_id']
            print('Replacement sandbox session:', sid2, flush=True)
            assert sid2 != sid1
            verify_open(sid2)
            print('PASS: Genuine expired session retained; replacement created without webhook', flush=True)
            worker.reconcile_checkout_event(db=db, stripe_session_id=sid1)
            db.commit()
            assert get_auth(a2).status == 'active' and get_record(sid2).status == 'open'
            print('PASS: Delayed expiration event cannot close replacement', flush=True)
            db.rollback()
            expire(sid2)
            result = worker.reconcile_checkout_event(db=db, stripe_session_id=sid2)
            assert result['checkout_status'] == 'expired'
            db.commit()
            assert get_record(sid1).status == get_record(sid2).status == 'expired'
            assert get_auth(a1).status == get_auth(a2).status == 'expired'
            assert db.execute(text('SELECT COUNT(*) FROM sandbox.user_subscriptions WHERE user_id=:u'), {'u':user_id}).scalar_one() == 0
            db.rollback()
            print('PASS: Both Stripe sessions and authorization histories retained as expired; no subscription created')
            print('ALL REAL STRIPE EXPIRATION PROBES PASSED (no payments submitted)')
        except Exception:
            db.rollback()
            print('STOP: Inspect the printed session IDs in Stripe before retrying. No automatic cleanup or payment.')
            raise


if __name__ == '__main__':
    main()
