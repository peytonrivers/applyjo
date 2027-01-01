"""Rollback-only release and conversion regression tests; Stripe calls mocked."""
import os
from copy import deepcopy
from datetime import timedelta
from unittest.mock import Mock, patch
from contextlib import contextmanager
from uuid import uuid4
from sqlalchemy import text
import stripe
import scheduled_plan_change_service as s
import scheduled_release_service as r
import plan_change_service as service
import subscription_service as credits
import stripe_webhook_worker as w
from applyjo_plan_change_test_helpers import (
    fixture, clock, authorize, subscription, change, expect_error,
    preview, payload, TEST_USER_ID,
)


def setup(db,sid,plans,target):
    if target=='starter':
        db.execute(text('UPDATE sandbox.user_subscriptions SET plan_id=:pid WHERE subscription_id=:sid'),dict(pid=plans['pro']['plan_id'],sid=sid))
        db.execute(text('UPDATE sandbox.payments SET amount_cents=:amount WHERE subscription_id=:sid'),dict(amount=plans['pro']['price_cents'],sid=sid))
    cid=authorize(db,plans[target],'at_renewal'); sub=subscription(db,sid); c=change(db,cid)
    start=int(sub['billing_period_start'].timestamp()); end=int(sub['billing_period_end'].timestamp())
    price=w.get_stripe_price_id(w.get_subscription_plan(db,sub['plan_id']))
    schedule_id=f'sub_sched_test_{cid.hex}'
    config=dict(change=c,stripe_subscription_id=sub['stripe_subscription_id'],stripe_customer_id=sub['stripe_customer_id'],
                current_stripe_price_id=price,target_stripe_price_id=c['target_stripe_price_id'],default_payment_method='pm_test_release',
                current_period_start=start,current_period_end=end)
    schedule=dict(id=schedule_id,object='subscription_schedule',livemode=False,status='active',subscription=sub['stripe_subscription_id'],
                  customer=sub['stripe_customer_id'],current_phase=dict(start_date=start,end_date=end),
                  phases=[dict(start_date=start,end_date=end,items=[dict(price=price,quantity=1)])])
    s.prepare_schedule_creation(db,TEST_USER_ID,cid);s.claim_schedule_creation(db,TEST_USER_ID,cid)
    s.record_schedule_creation(db,TEST_USER_ID,cid,schedule);config['change']=change(db,cid)
    op=s.prepare_schedule_configuration(db,TEST_USER_ID,cid,config,schedule)
    db.execute(text("UPDATE sandbox.subscription_schedule_operations SET status='processing',started_at=clock_timestamp() WHERE operation_id=:oid"),dict(oid=op['operation_id']))
    s.finish_schedule_configuration(db,cid,op)
    schedule.update(end_behavior='release',phases=deepcopy(op['request_params']['phases']))
    schedule['phases'][1].pop('duration');schedule['phases'][1]['end_date']=int(w.scheduled_phase_end(sub['billing_period_end']).timestamp())
    ctx=r._context(db,TEST_USER_ID,cid)
    remote=dict(id=sub['stripe_subscription_id'],object='subscription',livemode=False,status='active',customer=sub['stripe_customer_id'],
                schedule=schedule_id,cancel_at_period_end=False,collection_method='charge_automatically',billing_mode=dict(type='classic'),
                latest_invoice=ctx['previous_invoice'],default_payment_method='pm_test_release',automatic_tax=dict(enabled=False),
                billing_cycle_anchor=start,items=dict(has_more=False,data=[dict(id=f'si_test_{cid.hex}',price=dict(id=price),quantity=1,current_period_start=start,current_period_end=end)]))
    return cid,sub,schedule,remote


@contextmanager
def remote_fixture(db,cid,schedule,remote):
    events=[]; state={'released':False,'lost':False}
    def wrap(obj):
        result=Mock();result.to_dict.return_value=deepcopy(obj);return result
    def released():
        return dict(schedule,status='released',subscription=None,released_subscription=remote['id'],
                    released_at=state['released_at'],current_phase=None)
    def release(**kwargs):
        assert events[:2]==['commit','commit']
        assert kwargs==dict(r.RELEASE_PARAMS,idempotency_key=f'applyjo-schedule-release-{cid}')
        events.append('release');state.update(released=True,released_at=int(clock(db).timestamp()))
        if state['lost']: raise TimeoutError('lost release response')
        return wrap(released())
    def retrieve_schedule(sid):
        assert sid==schedule['id']; result=wrap(released() if state['released'] else schedule)
        result.release.side_effect=release;return result
    def retrieve_sub(sid):
        assert sid==remote['id'];return wrap(dict(remote,schedule=None) if state['released'] else remote)
    with patch.object(stripe.Subscription,'retrieve',side_effect=retrieve_sub), \
         patch.object(stripe.SubscriptionSchedule,'retrieve',side_effect=retrieve_schedule), \
         patch.object(stripe.SubscriptionSchedule,'create') as create, \
         patch.object(stripe.SubscriptionSchedule,'modify') as modify, \
         patch.object(stripe.Subscription,'modify') as charge, \
         patch.object(r.checkout,'stripe_api_call',side_effect=lambda fn,*a,**kw:fn(*a,**kw)), \
         patch.object(db,'commit',side_effect=lambda:events.append('commit')):
        yield state,events,released
        create.assert_not_called();modify.assert_not_called();charge.assert_not_called()


def run_tests():
    with fixture() as (db,sid,plans):
        cid=authorize(db,plans['pro'],'at_renewal')
        expect_error(lambda:r.cancel_scheduled_change(db,TEST_USER_ID,cid),status=409)
        print('PASS: Release execution disabled by default')
    with fixture() as (db,sid,plans), patch.dict(os.environ,{s.EXECUTION_FLAG:'true'}):
        cid=authorize(db,plans['pro'],'at_renewal')
        with patch.object(db,'commit'),patch.object(stripe.SubscriptionSchedule,'retrieve') as retrieve:
            assert r.cancel_scheduled_change(db,TEST_USER_ID,cid)['status']=='canceled'
            assert r.cancel_scheduled_change(db,TEST_USER_ID,cid)['status']=='canceled'
            retrieve.assert_not_called()
        print('PASS: Unused scheduled authorization canceled without Stripe')
    for target, cancel_first in (('pro',True),('pro',False),('starter',False)):
        with fixture() as (db,sid,plans), patch.dict(os.environ,{s.EXECUTION_FLAG:'true'}):
            cid,sub,schedule,remote=setup(db,sid,plans,target)
            allowance=credits.ensure_sandbox_weekly_allowance(db,sid)
            assert credits.consume_sandbox_application_credit(db,TEST_USER_ID)['success']
            quote=payload(preview(db,plans[target],'immediate'))
            with remote_fixture(db,cid,schedule,remote) as (state,events,released):
                bad=quote.model_copy(update={'expected_amount_cents':1})
                # Validate at the pre-release boundary; no destructive rollback of the fixture.
                expect_error(lambda:r._validate_conversion_preview(db,TEST_USER_ID,change(db,cid),bad),status=409)
                assert not state['released']
                if cancel_first:
                    result=r.cancel_scheduled_change(db,TEST_USER_ID,cid)
                    assert result['status']=='canceled'
                    assert r.cancel_scheduled_change(db,TEST_USER_ID,cid)['status']=='canceled'
                    print('PASS: Verified cancellation preserves underlying subscription')
                auth=r.prepare_immediate_conversion(db,TEST_USER_ID,cid,quote)
                assert auth['status']=='pending' and auth['change_timing']=='immediate'
                assert auth['change_id']!=cid and auth['expected_amount_cents']==plans[target]['price_cents']
                assert change(db,cid)['status']=='canceled' and r._operation(db,cid)['status']=='succeeded'
                assert r.prepare_immediate_conversion(db,TEST_USER_ID,cid,quote)['change_id']==auth['change_id']
                assert events.count('release')==1
                current=subscription(db,sid)
                for field in ('plan_id','plan_revision','billing_period_start','billing_period_end','paid_through','status'):
                    assert current[field]==sub[field]
                after=credits.ensure_sandbox_weekly_allowance(db,sid)
                assert after['allowance_id']==allowance['allowance_id'] and after['remaining_swipes']==allowance['remaining_swipes']-1
                print(f'PASS: Delayed {target} conversion creates one immediate authorization; no charge or credit reset')
    with fixture() as (db,sid,plans), patch.dict(os.environ,{s.EXECUTION_FLAG:'true'}):
        cid,sub,schedule,remote=setup(db,sid,plans,'pro')
        with remote_fixture(db,cid,schedule,remote) as (state,events,released):
            # Simulate a committed attempt whose response was lost. Fixture never commits.
            op,_,_=r.prepare_release(db,TEST_USER_ID,cid)
            when=clock(db)-timedelta(seconds=120)
            db.execute(text("""UPDATE sandbox.subscription_schedule_operations SET status='uncertain',created_at=:created,
                started_at=:started WHERE operation_id=:oid"""),dict(created=when-timedelta(seconds=1),started=when,oid=op['operation_id']))
            state.update(released=True,released_at=int(when.timestamp())+1)
            expect_error(lambda:r.prepare_release(db,TEST_USER_ID,cid),status=409)
            event=dict(id=f'evt_test_{cid.hex}',object='event',livemode=False,type='subscription_schedule.released',
                       api_version=stripe.api_version,created=state['released_at'],request=dict(id='req_test_release',idempotency_key='wrong'),data=dict(object=released()))
            result=Mock();result.to_dict.side_effect=lambda:deepcopy(event)
            with patch.object(stripe.Event,'retrieve',return_value=result):
                assert r.recover_release(db,TEST_USER_ID,cid,event['id']) is False
                assert change(db,cid)['status']=='scheduled'
                event['request']['idempotency_key']=op['stripe_idempotency_key']
                assert r.recover_release(db,TEST_USER_ID,cid,event['id']) is True
                assert r.recover_release(db,TEST_USER_ID,cid,event['id']) is False
                assert change(db,cid)['status']=='canceled'
                assert r._operation(db,cid)['status']=='succeeded'
                assert 'release' not in events
            print('PASS: Lost release response recovered only with exact event; no blind retry')
    print('PASS: Scheduled cancellation and conversion tests')
