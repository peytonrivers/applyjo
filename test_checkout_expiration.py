"""Integration tests: real DB transactions, simulated Stripe sessions only.
Run through run_payment_regressions.py; all fixtures are rolled back.
"""
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import ExitStack
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import text

import checkout
import checkout_authorization as authz
import stripe_webhook as webhook
import stripe_webhook_worker as worker
from applyjo_test_helpers import StripeResponse
from database.database import (
    engine, Session, CheckoutSessions, CheckoutAuthorizations,
)
from test_webhook_database import (
    verify_test_environment, TEST_USER_ID, STARTER_PLAN_ID,
)


def expect_http(code, fn):
    try:
        fn()
    except HTTPException as exc:
        assert exc.status_code == code, (exc.status_code, exc.detail)
    else:
        raise AssertionError(f"Expected HTTP {code}")


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


class StripeSimulator:
    def __init__(self):
        self.sessions = {}
        self.keys = {}
        self.created = 0
        self.fail = False

    def create(self, request_params, idempotency_key):
        assert request_params['mode'] == 'subscription'
        assert request_params['client_reference_id'] == TEST_USER_ID
        assert request_params['metadata']['user_id'] == TEST_USER_ID
        assert 'expires_at' not in request_params, 'Stripe must own expiry'
        if idempotency_key in self.keys:
            return self.retrieve(self.keys[idempotency_key])
        sid = 'cs_test_expiration_' + uuid4().hex
        self.keys[idempotency_key] = sid
        self.created += 1
        start = now()
        self.sessions[sid] = dict(
            id=sid, livemode=False, mode='subscription', ui_mode='elements',
            status='open', payment_status='unpaid', subscription=None,
            client_secret='synthetic_test_secret', client_reference_id=TEST_USER_ID,
            metadata=request_params['metadata'], created=int(start.timestamp()),
            expires_at=int((start + timedelta(hours=24)).timestamp()),
        )
        return self.retrieve(sid)

    def retrieve(self, stripe_session_id):
        if self.fail:
            raise HTTPException(status_code=502, detail='Simulated Stripe unavailable')
        return StripeResponse(self.sessions[stripe_session_id])

    def expire(self, stripe_session_id):
        data = self.sessions[stripe_session_id]
        if data['status'] == 'open':
            data['status'] = 'expired'
        return self.retrieve(stripe_session_id)


def run_tests():
    checkout.validate_checkout_environment()
    verify_test_environment()
    app = FastAPI()
    app.include_router(checkout.router)
    with TestClient(app) as client:
        assert client.post('/checkout/authorize', headers={'Origin':'https://applyjo.com'}).status_code == 401
        assert client.post('/checkout/authorize', headers={'Origin':'https://malicious.invalid'}).status_code == 403
    print('PASS: Checkout still requires authenticated identity and trusted origin')

    fake = StripeSimulator()
    tracked_sessions = []
    tracked_auths = []
    tracked_events = []
    # Existing functions commit their transactions; savepoints keep all writes inside
    # a single outer rollback-only PostgreSQL transaction.
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(bind=connection, join_transaction_mode='create_savepoint') as db, ExitStack() as stack:
                assert db.execute(text('''
                    SELECT EXISTS(SELECT 1 FROM public.checkout_authorizations
                        WHERE user_id=:u AND livemode=false AND status='active')
                    OR EXISTS(SELECT 1 FROM public.checkout_sessions
                        WHERE user_id=:u AND livemode=false AND status IN ('open','complete'))
                    OR EXISTS(SELECT 1 FROM public.checkout_creation_attempts
                        WHERE user_id=:u AND livemode=false)
                '''), {'u':TEST_USER_ID}).scalar_one() is False, 'Use a clean regression account'
                stack.enter_context(patch.object(checkout, 'create_stripe_session', side_effect=fake.create))
                stack.enter_context(patch.object(checkout, 'retrieve_stripe_session', side_effect=fake.retrieve))
                stack.enter_context(patch.object(checkout, 'expire_stripe_session', side_effect=fake.expire))
                stack.enter_context(patch.object(worker, 'retrieve_stripe_session', side_effect=fake.retrieve))

                def authorize():
                    return checkout.authorize_checkout(user_id=TEST_USER_ID, db=db)

                def create(aid, plan=STARTER_PLAN_ID):
                    return checkout.create_checkout_session(
                        checkout.CheckoutRequest(plan_id=UUID(str(plan)), authorization_id=UUID(str(aid))),
                        user_id=TEST_USER_ID, db=db)

                def owned_auth(aid):
                    return db.query(CheckoutAuthorizations).filter_by(authorization_id=UUID(str(aid))).one()

                def owned_session(sid):
                    return db.query(CheckoutSessions).filter_by(stripe_session_id=sid).one()

                def read_auth(aid):
                    return checkout.get_checkout_authorization(UUID(str(aid)), user_id=TEST_USER_ID, db=db)

                def dispatch_expired(sid):
                    return worker.dispatch_webhook_event(db, SimpleNamespace(
                        event_type='checkout.session.expired', stripe_object_id=sid, livemode=False))

                def age_session(sid, aid, elapsed):
                    start = now() - elapsed
                    fake.sessions[sid].update(created=int(start.timestamp()),
                        expires_at=int((start + timedelta(hours=24)).timestamp()))
                    rec = owned_session(sid)
                    rec.created_at = start
                    rec.expires_at = start + timedelta(hours=24)
                    a = owned_auth(aid)
                    a.created_at = start
                    # Emulate historical records with the old 30-minute deadline.
                    a.expires_at = start + timedelta(minutes=30)
                    db.commit()

                a = authorize()
                aid = a['authorization_id']; tracked_auths.append(aid)
                assert a['expires_at'] is None and owned_auth(aid).expires_at is None
                assert authorize()['authorization_id'] == aid
                expect_http(404, lambda: authz.require_checkout_authorization(db, UUID(aid), 'not-the-owner', False))
                expect_http(404, lambda: authz.require_checkout_authorization(db, UUID(aid), TEST_USER_ID, True))
                s = create(aid); sid = s['session_id']; tracked_sessions.append(sid)
                assert not s['reused'] and s['authorization_expires_at'] is None
                assert s['expires_at'] == s['stripe_expires_at']
                print('PASS: New authorization has no deadline; identity and mode are enforced')

                for elapsed in (timedelta(minutes=15), timedelta(minutes=30), timedelta(minutes=31),
                                timedelta(hours=12), timedelta(hours=23, minutes=59)):
                    age_session(sid, aid, elapsed)
                    assert authorize()['authorization_id'] == aid
                    assert read_auth(aid)['expires_at'] is None
                    reused = create(aid)
                    assert reused['session_id'] == sid and reused['reused']
                    assert reused['expires_at'] == fake.sessions[sid]['expires_at']
                    assert fake.created == 1
                    print(f'PASS: Existing Stripe session reused after simulated {elapsed}')

                age_session(sid, aid, timedelta(hours=25))
                # A missing webhook is not a reason to guess expiry or replace an unknown session.
                fake.fail = True
                expect_http(502, authorize)
                assert owned_session(sid).status == 'open' and owned_auth(aid).status == 'active'
                assert fake.created == 1
                fake.fail = False
                # Open-but-past-deadline is ambiguous; require authoritative terminal state.
                expect_http(409, authorize)
                assert fake.created == 1
                fake.expire(sid)
                expect_http(410, lambda: read_auth(aid))
                assert owned_session(sid).status == 'expired' and owned_auth(aid).status == 'expired'
                a2 = authorize(); aid2 = a2['authorization_id']; tracked_auths.append(aid2)
                assert aid2 != aid
                s2 = create(aid2); sid2 = s2['session_id']; tracked_sessions.append(sid2)
                assert sid2 != sid and fake.created == 2
                assert create(aid2)['session_id'] == sid2 and fake.created == 2
                print('PASS: Hour 25, missed webhook and API failure are handled without deleting or duplicating sessions')

                # Delayed old event must not close the new authorization.
                assert dispatch_expired(sid)['checkout_status'] == 'expired'
                db.commit()
                assert owned_auth(aid2).status == 'active'
                assert owned_session(sid2).status == 'open'
                pro = db.execute(text("SELECT plan_id FROM public.subscription_plans WHERE plan_name='Pro' AND is_active=true")).scalar_one()
                switched = create(aid2, pro); sid3 = switched['session_id']; tracked_sessions.append(sid3)
                assert sid3 != sid2 and fake.created == 3
                assert owned_session(sid2).status == 'expired' and owned_auth(aid2).status == 'active'
                dispatch_expired(sid2); db.commit()
                assert owned_session(sid3).status == 'open' and owned_auth(aid2).status == 'active'
                print('PASS: Plan switch and delayed expiration events preserve the replacement checkout')

                fake.expire(sid3)
                result = dispatch_expired(sid3); db.commit()
                assert result['authorization_closed'] is True
                assert owned_auth(aid2).status == 'expired'
                assert dispatch_expired(sid3)['authorization_closed'] is False
                db.commit()
                print('PASS: Expiration webhook closes authorization; duplicate delivery is harmless')

                a3 = authorize(); aid3 = a3['authorization_id']; tracked_auths.append(aid3)
                s4 = create(aid3); sid4 = s4['session_id']; tracked_sessions.append(sid4)
                # A completed payment discovered after a legacy internal deadline must not
                # open a replacement. Full invoice verification remains in lifecycle suite.
                age_session(sid4, aid3, timedelta(hours=23))
                fake.sessions[sid4].update(status='complete', payment_status='paid', subscription='sub_synthetic_' + uuid4().hex)
                expect_http(409, authorize)
                assert owned_session(sid4).status == 'complete' and fake.created == 4
                assert owned_session(sid4).payment_status == 'paid'
                print('PASS: Completed payment discovered after old deadline blocks replacement')

                # Ingestion must enqueue financial events as well as expiration events.
                for event_type, object_id in [('checkout.session.expired', sid3), ('charge.refunded', 'ch_test_' + uuid4().hex)]:
                    event_id = 'evt_test_expiry_' + uuid4().hex; tracked_events.append(event_id)
                    event = {'id':event_id,'type':event_type,'livemode':False,'created':int(now().timestamp()),'data':{'object':{'id':object_id}}}
                    assert webhook.register_webhook_event(db,event) is True
                    assert webhook.register_webhook_event(db,event) is False
                    state = db.execute(text('SELECT status FROM public.stripe_webhook_events WHERE stripe_event_id=:eid'), {'eid':event_id}).scalar_one()
                    assert state == 'pending', (event_type, state)
                db.commit()
                assert webhook.SUPPORTED_EVENTS | webhook.FINANCIAL_EVENTS == worker.SUPPORTED_WEBHOOK_EVENTS
                print('PASS: Expiration and refund events are queued idempotently')
                assert all(owned_session(s).status in ('expired','complete') for s in tracked_sessions)
                assert len(tracked_sessions) == 4
                print('PASS: All historical checkout records retained within the test transaction')
        finally:
            transaction.rollback()
    with Session() as db:
        for sid in tracked_sessions:
            assert db.execute(text('SELECT COUNT(*) FROM public.checkout_sessions WHERE stripe_session_id=:id'), {'id':sid}).scalar_one() == 0
        for aid in tracked_auths:
            assert db.execute(text('SELECT COUNT(*) FROM public.checkout_authorizations WHERE authorization_id=CAST(:id AS uuid)'), {'id':aid}).scalar_one() == 0
        for eid in tracked_events:
            assert db.execute(text('SELECT COUNT(*) FROM public.stripe_webhook_events WHERE stripe_event_id=:id'), {'id':eid}).scalar_one() == 0
        db.rollback()
    print('PASS: All expiration fixtures rolled back')
    print('ALL CHECKOUT EXPIRATION TESTS PASSED')


if __name__ == '__main__':
    if not globals().get('APPLYJO_GUARDED_RUN'):
        from run_payment_regressions import run_guarded
        run_guarded('test_checkout_expiration.py')
    else:
        run_tests()
