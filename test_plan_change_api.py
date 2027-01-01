"""Sandbox DB fixtures, authenticated routes and recovery. No unmocked Stripe requests."""
import os
from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch, MagicMock
from uuid import uuid4
from urllib.parse import urlsplit
import stripe
import stripe_webhook_worker as worker
from applyjo_test_helpers import StripeResponse
from applyjo_plan_change_test_helpers import *
import immediate_plan_change_api as api


def test_unused():
    with fixture() as (db,sid,plans):
        cid=authorize(db,plans['pro'])
        state=api.local_status(db,TEST_USER_ID,cid)
        assert state['status']=='pending' and state['payment_action'] is None and not state['can_confirm']
        expect_error(lambda:api.local_status(db,TEST_USER_ID,uuid4()),status=404)
        expect_error(lambda:api.local_status(db,str(uuid4()),cid),status=404)
        assert api.cancel_unused_authorization(db,TEST_USER_ID,cid)['status']=='canceled'
        assert api.cancel_unused_authorization(db,TEST_USER_ID,cid)['status']=='canceled'
        expired=authorize(db,plans['pro'])
        db.execute(text("UPDATE sandbox.subscription_plan_changes SET created_at=clock_timestamp()-interval '20 minutes', authorization_expires_at=clock_timestamp()-interval '1 minute' WHERE change_id=:cid"),dict(cid=expired))
        assert api.local_status(db,TEST_USER_ID,expired)['authorization_expired']
        # Expiry must not permanently occupy the unresolved-change uniqueness slot.
        new=authorize(db,plans['elite'])
        assert new!=expired and change(db,expired)['status']=='expired'
        print('PASS: Owned status, cancellation idempotency, unused expiry and new authorization')


def test_recheck():
    with fixture() as (db,sid,plans):
        cid=authorize(db,plans['pro']); cfg=config(db,cid); op=prepare(db,cid)
        with patch.object(service,'verify_stripe_plan_change_configuration',return_value=cfg),patch.object(service,'verify_plan_change_invoice_preview',return_value={**cfg,'invoice_preview':dict(amount_due_cents=2999,currency='usd',verified_at=clock(db))}):
            assert api.recheck_prepared_operation(db,TEST_USER_ID,op)['stripe_operation_key']==op['stripe_operation_key']
            expect_error(lambda:api.recheck_prepared_operation(db,TEST_USER_ID,{**op,'stripe_previous_invoice_id':'in_wrong'}),status=409)
            db.execute(text('UPDATE sandbox.payments SET financial_access_blocked=true WHERE subscription_id=:sid'),dict(sid=sid))
            expect_error(lambda:api.recheck_prepared_operation(db,TEST_USER_ID,op),status=409)
            db.execute(text('UPDATE sandbox.payments SET financial_access_blocked=false WHERE subscription_id=:sid'),dict(sid=sid))
        with patch.object(service,'verify_stripe_plan_change_configuration',return_value={**cfg,'stripe_previous_invoice_id':'in_changed'}):
            expect_error(lambda:api.recheck_prepared_operation(db,TEST_USER_ID,op),status=409)
        with patch.dict(os.environ,{'STRIPE_PLAN_CHANGE_EXECUTION_ENABLED':'true'}),patch.object(stripe.Subscription,'modify') as modify:
            expect_error(lambda:service.execute_immediate_plan_change({**op,'authorization_expires_at':clock(db)-timedelta(seconds=1)}),status=409)
            modify.assert_not_called()
        expect_error(lambda:api.cancel_unused_authorization(db,TEST_USER_ID,cid),status=409)
        print('PASS: Final recheck rejects altered operation, financial hold, changed Stripe snapshot and expired execution')


def test_recovery_and_authentication():
    with fixture() as (db,sid,plans):
        cid=authorize(db,plans['pro']); cfg=config(db,cid); op=prepare(db,cid)
        db.execute(text("UPDATE sandbox.subscription_plan_changes SET created_at=clock_timestamp()-interval '3 minutes',stripe_operation_started_at=clock_timestamp()-interval '2 minutes' WHERE change_id=:cid"),dict(cid=cid))
        c=change(db,cid); s=subscription(db,sid)
        start=int(c['stripe_operation_started_at'].timestamp()); end=start+30*86400
        iid=f'in_recovery_{cid.hex}'; pi=f'pi_recovery_{cid.hex}'; secret=f'{pi}_secret_synthetic'
        line=dict(livemode=False,quantity=1,amount=2999,currency='usd',pricing={'price_details':{'price':c['target_stripe_price_id']}},parent={'type':'subscription_item_details','subscription_item_details':{'subscription_item':cfg['stripe_subscription_item_id'],'proration':False}},period={'start':start,'end':end})
        inv=dict(id=iid,object='invoice',livemode=False,subscription=s['stripe_subscription_id'],customer=s['stripe_customer_id'],billing_reason='subscription_update',status='open',amount_due=2999,subtotal=2999,total=2999,currency='usd',created=start,amount_paid=0,amount_remaining=2999,lines={'has_more':False,'data':[line]})
        remote=dict(id=s['stripe_subscription_id'],customer=s['stripe_customer_id'],livemode=False,latest_invoice=iid,cancel_at_period_end=False,cancel_at=None,pending_update=dict(expires_at=int(clock(db).timestamp())+3600,subscription_items=[dict(id=cfg['stripe_subscription_item_id'],price=c['target_stripe_price_id'],quantity=1)]))
        ev=dict(id='evt_recovery_'+cid.hex,object='event',type='invoice.created',livemode=False,api_version=stripe.api_version,created=start,request=dict(id='req_recovery',idempotency_key=c['stripe_operation_key']),data={'object':inv})
        with patch.object(worker,'retrieve_stripe_subscription',return_value=remote),patch.object(worker,'retrieve_stripe_invoice',return_value=inv),patch.object(stripe.Event,'list') as events,patch.object(stripe.Subscription,'modify') as modify:
            bad_key={**ev,'request':{'id':'req_other','idempotency_key':'other'}}
            for rows in ([],[bad_key],[{**ev,'livemode':True}],[{**ev,'api_version':'wrong'}],[ev,deepcopy(ev)],[ev,{**ev,'data':{'object':{**inv,'id':'in_other'}}}]):
                events.return_value=StripeResponse(dict(data=rows,has_more=False))
                state=api.refresh_status(db,TEST_USER_ID,cid)
                assert state['requires_recovery'] and not state['can_retry'] and change(db,cid)['stripe_invoice_id'] is None
            events.return_value=StripeResponse(dict(data=[ev],has_more=False))
            # Actual worker invoice routing uses the same proof, real invoice binding SQL.
            assert worker.resolve_plan_change_invoice(db,inv)['change_id']==cid
            assert change(db,cid)['stripe_invoice_id']==iid
            events.reset_mock()
            assert worker.resolve_plan_change_invoice(db,inv)['change_id']==cid
            events.assert_not_called()
            assert api.refresh_status(db,TEST_USER_ID,cid)['payment_action']=={'type':'disabled'}
            modify.assert_not_called()
        print('PASS: Exact Stripe event evidence recovers association; ambiguous/missing proof never binds or recharges')
        payment=dict(id='inpay_recovery_'+cid.hex,livemode=False,is_default=True,invoice=iid,status='open',currency='usd',amount_requested=2999,amount_paid=None,payment=dict(type='payment_intent',payment_intent=pi))
        intent=dict(id=pi,livemode=False,customer=s['stripe_customer_id'],currency='usd',amount=2999,amount_received=0,capture_method='automatic_async',payment_method_types=['card'],payment_method='pm_synthetic',status='requires_action',client_secret=secret)
        verified=dict(paid=False,invoice=inv,ownership={'subscription':remote})
        with patch.dict(os.environ,{'STRIPE_PLAN_CHANGE_EXECUTION_ENABLED':'true'}),patch.object(worker,'retrieve_stripe_invoice',return_value=inv),patch.object(worker,'verify_plan_change_invoice',return_value=verified),patch.object(stripe.InvoicePayment,'list',return_value=StripeResponse(dict(data=[payment],has_more=False))) as payments,patch.object(stripe.PaymentIntent,'retrieve',return_value=StripeResponse(intent)) as intents,patch.object(stripe.Subscription,'modify') as modify:
            state=api.refresh_status(db,TEST_USER_ID,cid)
            assert state['payment_action']['type']=='authenticate' and state['payment_action']['client_secret']==secret
            assert api.local_status(db,TEST_USER_ID,cid)['payment_action'] is None
            for supported_types in (['link'], ['card', 'link'], ['card']):
                intents.return_value = StripeResponse({
                    **intent,
                    'payment_method_types': supported_types
                })
                action = api.refresh_status(db, TEST_USER_ID, cid)['payment_action']
                assert action['type'] == 'authenticate'
                assert action['client_secret'] == secret

            for unsupported_types in ([], ['us_bank_account'], ['sepa_debit'], None):
                intents.return_value = StripeResponse({
                    **intent,
                    'payment_method_types': unsupported_types
                })
                expect_error(
                    lambda: api.refresh_status(db, TEST_USER_ID, cid),
                    status=409
                )

            intents.return_value = StripeResponse(intent)
            print('PASS: Card and Link authentication; unsupported payment methods blocked')

            for bad in ({**intent,'customer':'cus_wrong'},{**intent,'amount':1},{**intent,'livemode':True}):
                intents.return_value=StripeResponse(bad)
                expect_error(lambda:api.refresh_status(db,TEST_USER_ID,cid),kind=(HTTPException,worker.ReconciliationError))
            intents.return_value=StripeResponse({**intent,'status':'requires_payment_method'})
            assert api.refresh_status(db,TEST_USER_ID,cid)['payment_action']['type']=='payment_method_required'
            assert 'client_secret' not in api.refresh_status(db,TEST_USER_ID,cid)['payment_action']
            payments.return_value=StripeResponse(dict(data=[{**payment,'invoice':'in_wrong'}],has_more=False))
            expect_error(lambda:api.refresh_status(db,TEST_USER_ID,cid),status=409)
            modify.assert_not_called()
        assert subscription(db,sid)['plan_revision']==1
        print('PASS: Authentication secret restricted to verified open invoice/intent; declines and mismatches never activate')


def test_confirmation_order():
    # Mock commit and boundaries, not Stripe execution in the application environment.
    db=MagicMock(); cid=uuid4(); order=[]
    db.execute.return_value.mappings.return_value.one_or_none.return_value={'status':'pending'}
    db.commit.side_effect=lambda:order.append('commit')
    db.rollback.side_effect=lambda:order.append('rollback')
    op={'change_id':cid}
    def step(name,value):
        def call(*args,**kwargs):
            order.append(name)
            return value
        return call
    with patch.dict(os.environ,{'STRIPE_PLAN_CHANGE_EXECUTION_ENABLED':'true'}),patch.object(worker,'lock_checkout_user'),patch.object(service,'prepare_immediate_plan_change',side_effect=step('prepare',op)),patch.object(api,'recheck_prepared_operation',side_effect=step('recheck',op)),patch.object(service,'execute_immediate_plan_change',side_effect=step('execute',op)) as execute,patch.object(service,'record_plan_change_stripe_result',side_effect=step('record',{'change_id':cid,'status':'awaiting_payment'})),patch.object(api,'local_status',return_value={'change_id':cid,'status':'processing'}):
        assert service.confirm_immediate_plan_change(db,TEST_USER_ID,cid)['status']=='awaiting_payment'
        assert order==['prepare','commit','recheck','execute','record','commit'],order
        db.execute.return_value.mappings.return_value.one_or_none.return_value={'status':'processing'}
        assert service.confirm_immediate_plan_change(db,TEST_USER_ID,cid)['status']=='processing'
        execute.assert_called_once()
    assert checkout.build_stripe_session_params(TEST_USER_ID,'test@example.invalid','price_synthetic',str(uuid4()))['subscription_data']['billing_mode']=={'type':'classic'}
    print('PASS: Durable commit precedes recheck and execution; duplicate confirmation never executes; sandbox checkout requests classic mode')


def test_http_routes():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    import auth
    import immediate_plan_change_routes as routes
    app=FastAPI(); app.include_router(routes.router)
    db=MagicMock(); app.dependency_overrides[routes.get_db]=lambda:db
    cid=uuid4(); url=f'/subscriptions/change/{cid}'
    with TestClient(app) as client:
        # Real auth dependency (no auth cookie or token) should reject.
        assert client.get(url+'/status').status_code in (401,403)
        app.dependency_overrides[routes.get_current_user_id]=lambda:TEST_USER_ID
        base=urlsplit(auth.FRONTEND_URL); origin=f'{base.scheme}://{base.netloc}'
        state=dict(change_id=cid,status='awaiting_payment',payment_action=None)
        with patch.object(api,'local_status',return_value=state) as local,patch.object(service,'confirm_immediate_plan_change') as confirm,patch.object(api,'refresh_status',return_value={**state,'payment_action':{'type':'authenticate','client_secret':'synthetic'}}) as refresh,patch.object(api,'cancel_unused_authorization',return_value={**state,'status':'canceled'}) as cancel:
            for suffix in ('confirm','refresh','cancel'):
                assert client.post(url+'/'+suffix,headers={'Origin':'https://wrong.example'}).status_code==403
                assert client.post(url+'/'+suffix).status_code==403
            confirm.assert_not_called(); refresh.assert_not_called(); cancel.assert_not_called()
            response=client.get(url+'/status'); assert response.status_code==200 and response.json()['payment_action'] is None
            assert 'no-store' in response.headers['cache-control']
            response=client.post(url+'/confirm',headers={'Origin':origin}); assert response.status_code==200
            assert confirm.call_args.kwargs['user_id']==TEST_USER_ID and confirm.call_args.kwargs['change_id']==cid
            assert 'no-store' in response.headers['cache-control']
            response=client.post(url+'/refresh',headers={'Origin':origin}); assert response.status_code==200
            assert 'no-store' in response.headers['cache-control'] and response.json()['payment_action']['client_secret']=='synthetic'
            response=client.post(url+'/cancel',headers={'Origin':origin}); assert response.status_code==200
    print('PASS: HTTP auth dependency, strict origin, identity derivation and private no-store responses')


def run_tests():
    test_unused(); test_recheck(); test_recovery_and_authentication(); test_confirmation_order(); test_http_routes()
    print('ALL IMMEDIATE PLAN CHANGE API TESTS PASSED')

if __name__=='__main__':
    if not globals().get('APPLYJO_GUARDED_RUN'):
        raise SystemExit('Use run_payment_regressions.py --only test_plan_change_api.py')
    run_tests()
