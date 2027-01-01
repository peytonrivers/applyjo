"""Rollback-only plan-change fixtures; use the guarded regression runner."""
from contextlib import contextmanager
from datetime import timedelta
from uuid import UUID, uuid4
from sqlalchemy import text, event
from fastapi import HTTPException
from unittest.mock import patch
import checkout
import plan_change_service as service
from applyjo_test_helpers import insert_verified_payment
from test_webhook_database import (database_session, verify_test_environment,
                                   TEST_USER_ID, STARTER_PLAN_ID, insert_subscription)


def one(db, sql, **params):
    return dict(db.execute(text(sql), params).mappings().one())


def clock(db):
    return db.execute(text('SELECT clock_timestamp()')).scalar_one()


def expect_error(fn, kind=HTTPException, status=None, message=None):
    try:
        fn()
    except kind as exc:
        if status is not None:
            assert exc.status_code == status, (exc.status_code, exc.detail)
        if message is not None:
            assert message.lower() in str(getattr(exc, 'detail', exc)).lower(), str(exc)
        return
    raise AssertionError(f'Expected {kind}: {message or status}')


@contextmanager
def fixture():
    verify_test_environment()
    sid = uuid4()
    with database_session() as db:
        def reject_commit(session):
            raise AssertionError('Plan-change fixture must not commit')
        event.listen(db, 'before_commit', reject_commit)
        try:
            user = one(db, 'SELECT signup_complete FROM public.users WHERE user_id=:uid FOR UPDATE', uid=TEST_USER_ID)
            assert user['signup_complete'] is True, 'Dedicated test account must have completed signup'
            assert not db.execute(text('SELECT EXISTS(SELECT 1 FROM sandbox.user_subscriptions WHERE user_id=:uid)'), dict(uid=TEST_USER_ID)).scalar_one(), 'Dedicated test account must have no sandbox subscriptions'
            plans = db.execute(text('SELECT plan_id, plan_name, price_cents, weekly_swipe_limit FROM public.subscription_plans WHERE is_active AND currency=\'usd\' AND billing_interval=\'month\'')).mappings().all()
            plans = {p['plan_name'].lower(): dict(p) for p in plans}
            for name, amount, limit in [('starter',1999,50),('pro',2999,75),('elite',3999,100)]:
                assert (plans[name]['price_cents'], plans[name]['weekly_swipe_limit']) == (amount,limit), f'Unexpected {name} plan configuration'
                assert checkout.STRIPE_TEST_PRICE_IDS.get(plans[name]['plan_name'], '').startswith('price_'), f'Missing {name} test price'
            assert str(plans['starter']['plan_id']) == STARTER_PLAN_ID
            start = clock(db).replace(microsecond=0) - timedelta(days=1)
            end = start + timedelta(days=30)
            insert_subscription(db, sid, 'active', start, end, start, end)
            insert_verified_payment(db, sid, start, end)
            yield db, sid, plans
        finally:
            event.remove(db, 'before_commit', reject_commit)
            db.rollback()
    with database_session() as db:
        for table in ('subscription_plan_changes','payments','user_application_allowances','user_subscriptions'):
            assert db.execute(text(f'SELECT count(*) FROM sandbox.{table} WHERE subscription_id=:sid'), dict(sid=sid)).scalar_one() == 0, f'Leaked {table} fixture'
    print('PASS: All plan-change fixtures rolled back')


def subscription(db, sid):
    return one(db, 'SELECT * FROM sandbox.user_subscriptions WHERE subscription_id=:sid', sid=sid)


def change(db, cid):
    return one(db, 'SELECT * FROM sandbox.subscription_plan_changes WHERE change_id=:cid', cid=cid)


def preview(db, plan, timing='immediate'):
    return service.preview_plan_change(db, TEST_USER_ID, service.PlanChangePreviewRequest(selected_plan_id=plan['plan_id'], change_timing=timing))


def payload(p, **updates):
    fields = dict(selected_plan_id=p['target_plan']['plan_id'], change_timing=p['change_timing'],
                  expected_plan_revision=p['expected_plan_revision'], expected_billing_period_end=p['expected_billing_period_end'],
                  expected_amount_cents=p['expected_amount_cents'], expected_currency=p['currency'],
                  expected_weekly_swipe_limit=p['new_weekly_swipe_limit'], idempotency_key=uuid4())
    fields.update(updates)
    return service.PlanChangeAuthorizationRequest(**fields)


def authorize(db, plan, timing='immediate'):
    return service.authorize_plan_change(db, TEST_USER_ID, payload(preview(db, plan, timing)))['change_id']


def config(db, cid):
    import stripe
    verified = service.validate_immediate_plan_change(db, TEST_USER_ID, cid)
    c, s = verified['change'], verified['subscription']
    return {**verified, 'stripe_subscription_id': s['stripe_subscription_id'],
            'stripe_customer_id': s['stripe_customer_id'], 'stripe_subscription_item_id': f'si_test_{cid.hex}',
            'stripe_previous_invoice_id': f'in_applyjo_test_{s["subscription_id"].hex}', 'stripe_api_version': stripe.api_version,
            'stripe_request_params': dict(items=[dict(id=f'si_test_{cid.hex}',price=c['target_stripe_price_id'],quantity=1)],
                                         payment_behavior='pending_if_incomplete',proration_behavior='none',billing_cycle_anchor={'type': 'now'})}


def prepare(db, cid):
    cfg = config(db, cid)
    verified = {**cfg, 'invoice_preview': dict(amount_due_cents=cfg['change']['expected_amount_cents'],currency='usd',verified_at=clock(db))}
    with patch.object(service, 'verify_plan_change_invoice_preview', return_value=verified):
        return service.prepare_immediate_plan_change(db, TEST_USER_ID, cid)


def bind_invoice(db, cid):
    """Direct fixture for allowance/activation tests, not a Stripe operation."""
    iid = f'in_test_change_{cid.hex}'
    db.execute(text("UPDATE sandbox.subscription_plan_changes SET status='awaiting_payment', stripe_invoice_id=:iid WHERE change_id=:cid"), dict(iid=iid,cid=cid))
    return iid


def next_payment(db, sid, cid, **overrides):
    c = change(db,cid)
    start = clock(db).replace(microsecond=0)
    fields = dict(sid=sid, rev=c['expected_plan_revision']+1, amount=c['expected_amount_cents'], iid=c['stripe_invoice_id'],
                  pi=f'pi_test_{cid.hex}', ch=f'ch_test_{cid.hex}', start=start,end=start+timedelta(days=30),paid=start,blocked=False)
    fields.update(overrides)
    return db.execute(text('''INSERT INTO sandbox.payments (subscription_id,plan_revision,amount_cents,currency,status,stripe_invoice_id,stripe_payment_intent_id,stripe_charge_id,billing_period_start,billing_period_end,paid_at,refunded_amount_cents,financial_access_blocked,financial_verified_at)
    VALUES (:sid,:rev,:amount,'usd','succeeded',:iid,:pi,:ch,:start,:end,:paid,0,:blocked,:paid) RETURNING payment_id'''),fields).scalar_one()
