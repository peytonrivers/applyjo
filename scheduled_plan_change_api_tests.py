"""Guarded API tests: real rollback-only local state; mocked Stripe orchestration."""
import os
from datetime import datetime, timezone, timedelta
from uuid import uuid4
from urllib.parse import urlsplit
from unittest.mock import Mock, MagicMock, patch
from copy import deepcopy
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
import stripe
import auth
import scheduled_plan_change_api as api
import scheduled_plan_change_routes as routes
import immediate_plan_change_routes as immediate_routes
import scheduled_plan_change_service as s
import scheduled_release_service as r
from scheduled_release_tests import setup
from applyjo_plan_change_test_helpers import fixture, authorize, change, subscription, clock, expect_error, TEST_USER_ID


def test_local_status():
    with fixture() as (db,sid,plans):
        assert api.current(db,TEST_USER_ID)=={'pending_change':None}
        cid=authorize(db,plans['pro'],'at_renewal')
        with patch.object(stripe.Subscription,'retrieve') as read, patch.object(stripe.Event,'list') as events:
            state=api.local_status(db,TEST_USER_ID,cid)
            assert state['status']=='pending' and not state['can_confirm'] and state['amount_due_today_cents']==0
            assert state['expected_amount_cents']==2999 and state['new_weekly_swipe_limit']==75
            assert state['payment_action'] is None and 'stripe_schedule_id' not in state and 'stripe_idempotency_key' not in state
            assert api.current(db,TEST_USER_ID)['pending_change']==state
            expect_error(lambda:api.local_status(db,str(uuid4()),cid),status=404)
            expect_error(lambda:api.confirm(db,TEST_USER_ID,cid),status=409)
            with patch.dict(os.environ,{s.EXECUTION_FLAG:'true'}):
                assert api.local_status(db,TEST_USER_ID,cid)['can_confirm']
                s.prepare_schedule_creation(db,TEST_USER_ID,cid)
                state=api.local_status(db,TEST_USER_ID,cid)
                assert state['requires_recovery'] and not state['can_confirm'] and not state['can_cancel']
                with patch.object(s,'execute_schedule_creation') as create,patch.object(s,'execute_schedule_configuration') as config:
                    assert api.confirm(db,TEST_USER_ID,cid)==state
                    create.assert_not_called(); config.assert_not_called()
            read.assert_not_called(); events.assert_not_called()
    with fixture() as (db,sid,plans):
        cid=authorize(db,plans['pro'],'immediate')
        state=api.current(db,TEST_USER_ID)['pending_change']
        assert state['change_id']==cid and state['change_timing']=='immediate' and state['payment_action'] is None
        expect_error(lambda:api.local_status(db,TEST_USER_ID,cid),status=409)
    with fixture() as (db,sid,plans),patch.dict(os.environ,{s.EXECUTION_FLAG:'true'}):
        cid,sub,schedule,remote=setup(db,sid,plans,'pro')
        state=api.local_status(db,TEST_USER_ID,cid)
        assert state['status']=='scheduled' and state['can_cancel'] and state['can_convert'] and not state['can_confirm']
        assert state['current_plan_id']==sub['plan_id'] and state['plan_revision']==sub['plan_revision']
        with patch.object(s,'execute_schedule_creation') as create,patch.object(s,'execute_schedule_configuration') as config:
            assert api.confirm(db,TEST_USER_ID,cid)==state
            create.assert_not_called(); config.assert_not_called()
    print('PASS: Owned current/status routes restore pending changes without Stripe, and duplicate confirmation does not replay')


def test_confirmation():
    db=Mock(); cid=uuid4(); calls=[]
    pending=dict(status='pending',can_confirm=True)
    created=dict(status='processing',can_confirm=True)
    scheduled=dict(status='scheduled',can_confirm=False)
    with patch.object(s,'validate_environment'),patch.object(api,'local_status',side_effect=[pending,created,scheduled]), \
         patch.object(s,'execute_schedule_creation',side_effect=lambda *a:calls.append('create')), \
         patch.object(s,'execute_schedule_configuration',side_effect=lambda *a:calls.append('configure')):
        assert api.confirm(db,TEST_USER_ID,cid)==scheduled and calls==['create','configure']
    with patch.object(s,'validate_environment'),patch.object(api,'local_status',side_effect=[created,scheduled]), \
         patch.object(s,'execute_schedule_creation') as create,patch.object(s,'execute_schedule_configuration') as configure:
        assert api.confirm(db,TEST_USER_ID,cid)==scheduled
        create.assert_not_called(); configure.assert_called_once_with(db,TEST_USER_ID,cid)
    with patch.object(s,'validate_environment'),patch.object(api,'local_status',return_value=pending), \
         patch.object(s,'execute_schedule_creation',side_effect=TimeoutError),patch.object(s,'execute_schedule_configuration') as configure:
        expect_error(lambda:api.confirm(db,TEST_USER_ID,cid),kind=TimeoutError)
        configure.assert_not_called()
    print('PASS: Confirmation sequences two operations and resumes only verified creation; failure prevents configuration')


def test_event_lookup():
    from datetime import datetime,timezone
    now=datetime.now(timezone.utc)
    op=dict(status='uncertain',started_at=now-timedelta(seconds=120),stripe_api_version=stripe.api_version,stripe_idempotency_key='applyjo-test-event-key')
    ev=dict(id='evt_mock_config',object='event',livemode=False,account=None,api_version=stripe.api_version,type='subscription_schedule.updated',created=int(now.timestamp())-119,request=dict(id='req_mock',idempotency_key=op['stripe_idempotency_key']))
    def lookup(pages,operation=op):
        def wrapped(page):
            m=Mock();m.to_dict.return_value=page;return m
        with patch.object(api,'_now',return_value=now),patch.object(stripe.Event,'list',side_effect=[wrapped(p) for p in pages]) as listing,patch.object(api.checkout,'stripe_api_call',side_effect=lambda fn,*a,**kw:fn(*a,**kw)):
            result=api._find_event(Mock(),operation,'subscription_schedule.updated')
            return result,listing.call_count
    assert lookup([dict(data=[ev],has_more=False)])==('evt_mock_config',1)
    unrelated={**ev,'id':'evt_unrelated','request':dict(id='req_unrelated',idempotency_key='other')}
    assert lookup([dict(data=[unrelated],has_more=True),dict(data=[ev],has_more=False)])==('evt_mock_config',2)
    for bad in ({**ev,'livemode':True},{**ev,'api_version':'wrong'},{**ev,'created':0}):
        assert lookup([dict(data=[bad],has_more=False)])[0] is None
    assert lookup([dict(data=[ev,{**ev,'id':'evt_second'}],has_more=False)])[0] is None
    assert lookup([dict(data=[],has_more=True)])[0] is None
    assert lookup([dict(data=[ev],has_more=True),dict(data=[ev],has_more=False)])[0] is None
    assert lookup([],{**op,'started_at':now})==(None,0)
    print('PASS: Recovery lookup accepts one exact event, rejects ambiguity, incomplete pages and premature search')


def test_refresh():
    db=Mock(); cid=uuid4(); now=datetime.now(timezone.utc)
    sub=dict(subscription_id=uuid4(),stripe_subscription_id='sub_mock',stripe_customer_id='cus_mock')
    c=dict(status='processing',stripe_schedule_id='sub_sched_mock',scheduled_effective_at=now+timedelta(days=1))
    state=dict(status='processing',requires_recovery=True)
    op=dict(status='uncertain')
    with patch.object(s,'owned_change',return_value=(c,sub)),patch.object(api,'_now',return_value=now),patch.object(api,'_journal',return_value={'configure_schedule':op}),patch.object(api,'_find_event',return_value='evt_exact'),patch.object(s,'recover_schedule_configuration') as recover,patch.object(api,'local_status',return_value=state),patch.object(s,'execute_schedule_creation') as create,patch.object(s,'execute_schedule_configuration') as config:
        assert api.refresh(db,TEST_USER_ID,cid)==state
        recover.assert_called_once_with(db,TEST_USER_ID,cid,'evt_exact'); create.assert_not_called();config.assert_not_called()
    c.update(status='scheduled',scheduled_effective_at=now-timedelta(seconds=1))
    remote=dict(id='sub_mock',customer='cus_mock',livemode=False)
    with patch.object(s,'owned_change',return_value=(c,sub)),patch.object(api,'_now',return_value=now),patch.object(api,'_journal',return_value={}),patch.object(api.worker,'retrieve_stripe_subscription',return_value=remote),patch.object(api.worker,'coordinate_scheduled_renewal') as renew,patch.object(api,'local_status',return_value=state):
        assert api.refresh(db,TEST_USER_ID,cid)==state
        renew.assert_called_once_with(db,c,sub,remote)
    print('PASS: Explicit refresh recovers existing configuration or reconciles renewal, never executes a mutation')


def test_action_wrappers():
    db=Mock();cid=uuid4();new_cid=uuid4();new_plan=uuid4();now=datetime.now(timezone.utc)
    pending={'status':'scheduled','can_cancel':True};canceled={'status':'canceled','can_cancel':False}
    with patch.object(api,'local_status',side_effect=[pending,canceled]),patch.object(r,'cancel_scheduled_change') as cancel:
        assert api.cancel(db,TEST_USER_ID,cid)==canceled
        cancel.assert_called_once_with(db,TEST_USER_ID,cid)
    with patch.object(api,'local_status',return_value=canceled),patch.object(r,'cancel_scheduled_change') as cancel:
        assert api.cancel(db,TEST_USER_ID,cid)==canceled;cancel.assert_not_called()
    with patch.object(api,'local_status',return_value={'status':'processing','can_cancel':False}),patch.object(r,'cancel_scheduled_change') as cancel:
        expect_error(lambda:api.cancel(db,TEST_USER_ID,cid),status=409);cancel.assert_not_called()
    authorization=dict(change_id=new_cid,status='pending',selected_plan_id=new_plan,change_timing='immediate',expected_amount_cents=2999,currency='usd',new_weekly_swipe_limit=75,authorization_expires_at=now,scheduled_effective_at=None,private_field='not public')
    payload=Mock()
    with patch.object(r,'prepare_immediate_conversion',return_value=authorization) as convert,patch.object(api.plans,'confirm_immediate_plan_change') as charge:
        result=api.convert(db,TEST_USER_ID,cid,payload)
        convert.assert_called_once_with(db,TEST_USER_ID,cid,payload);charge.assert_not_called()
        assert result['released_change_id']==cid and result['change_id']==new_cid and result['confirmation_required'] and result['payment_action'] is None
        assert 'private_field' not in result
    c=dict(status='scheduled',scheduled_effective_at=now+timedelta(days=1));sub=dict(subscription_id=uuid4())
    with patch.object(s,'owned_change',return_value=(c,sub)),patch.object(api,'_now',return_value=now),patch.object(api,'_journal',return_value={'release_schedule':{'status':'uncertain'}}),patch.object(api,'_find_event',return_value='evt_release'),patch.object(r,'recover_release') as recover,patch.object(r,'cancel_scheduled_change') as cancel,patch.object(api,'local_status',return_value=canceled):
        assert api.refresh(db,TEST_USER_ID,cid)==canceled
        recover.assert_called_once_with(db,TEST_USER_ID,cid,'evt_release');cancel.assert_not_called()
    print('PASS: Cancellation is idempotent, conversion requires separate payment confirmation, release recovery never retries')


def test_http():
    app=FastAPI();app.include_router(immediate_routes.router);app.include_router(routes.router)
    db=MagicMock();app.dependency_overrides[routes.get_db]=lambda:db
    cid=uuid4(); url=f'/subscriptions/change/{cid}/scheduled'; current='/subscriptions/change/current'
    base=urlsplit(auth.FRONTEND_URL); origin=f'{base.scheme}://{base.netloc}'
    state=dict(change_id=cid,status='scheduled',payment_action=None)
    body=dict(selected_plan_id=str(uuid4()),change_timing='immediate',expected_plan_revision=1,expected_billing_period_end='2027-02-01T00:00:00Z',expected_amount_cents=2999,expected_currency='usd',expected_weekly_swipe_limit=75,idempotency_key=str(uuid4()))
    with TestClient(app) as client:
        assert client.get(url+'/status').status_code in (401,403)
        assert client.get(current).status_code in (401,403)
        app.dependency_overrides[routes.get_current_user_id]=lambda:TEST_USER_ID
        with patch.object(api,'local_status',return_value=state) as status,patch.object(api,'current',return_value={'pending_change':state}) as lookup,patch.object(api,'confirm',return_value=state) as confirm,patch.object(api,'refresh',return_value=state) as refresh,patch.object(api,'cancel',return_value={**state,'status':'canceled'}) as cancel,patch.object(api,'convert',return_value=dict(change_id=uuid4(),status='pending',confirmation_required=True)) as convert:
            for suffix in ('confirm','refresh','cancel','convert'):
                kw={'json':body} if suffix=='convert' else {}
                for headers in ({},{'Origin':'https://wrong.example'}):
                    resp=client.post(url+'/'+suffix,headers=headers,**kw)
                    assert resp.status_code==403 and 'no-store' in resp.headers['cache-control']
            for m in (confirm,refresh,cancel,convert):m.assert_not_called()
            resp=client.get(current);assert resp.status_code==200 and resp.json()['pending_change']['status']=='scheduled'
            lookup.assert_called_once_with(db,TEST_USER_ID)
            resp=client.get(url+'/status');assert resp.status_code==200 and 'no-store' in resp.headers['cache-control']
            status.assert_called_once_with(db,TEST_USER_ID,cid)
            for suffix,m in [('confirm',confirm),('refresh',refresh),('cancel',cancel)]:
                resp=client.post(url+'/'+suffix,headers={'Origin':origin});assert resp.status_code==200 and 'no-store' in resp.headers['cache-control']
                m.assert_called_once_with(db,TEST_USER_ID,cid)
            resp=client.post(url+'/convert',headers={'Origin':origin},json={**body,'user_id':'other'})
            assert resp.status_code==422 and 'no-store' in resp.headers['cache-control'];convert.assert_not_called()
            resp=client.post(url+'/convert',headers={'Origin':origin},json=body)
            assert resp.status_code==200 and resp.json()['confirmation_required'] is True
            assert convert.call_args.args[:3]==(db,TEST_USER_ID,cid)
            confirm.side_effect=RuntimeError('private synthetic secret')
            resp=client.post(url+'/confirm',headers={'Origin':origin});assert resp.status_code==502 and 'private synthetic secret' not in resp.text and 'no-store' in resp.headers['cache-control']
            db.rollback.assert_called()
    print('PASS: HTTP authentication, origin, validation, private errors, current lookup and route dispatch')


def run_tests():
    test_local_status(); test_confirmation(); test_event_lookup(); test_refresh(); test_action_wrappers(); test_http()
    print('PASS: All scheduled API regression tests')
