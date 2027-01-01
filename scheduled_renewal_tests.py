"""Rollback-only scheduled renewal tests. Stripe transport remains blocked."""
from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch, Mock
from sqlalchemy import text
import json
import stripe
import stripe_webhook_worker as w
import subscription_service as credits
from applyjo_plan_change_test_helpers import (
    fixture, clock, authorize, subscription, change, expect_error, TEST_USER_ID,
)


def make_renewal_fixture(db, sid, plans, target):
    # A direct journal fixture represents a previously verified two-phase schedule.
    # Move only test records to model the passage of time; no Stripe test clock.
    old = subscription(db,sid)
    current_plan=w.get_subscription_plan(db,old['plan_id'])
    target_plan=w.get_subscription_plan(db,plans[target]['plan_id'])
    cid=authorize(db,plans[target],'at_renewal')
    c=change(db,cid)
    effective=clock(db).replace(microsecond=0)-timedelta(seconds=5)
    end=w.scheduled_phase_end(effective)
    created=effective-timedelta(minutes=4)
    assert old['billing_period_start']<created
    old_start=old['billing_period_start']
    db.execute(text('''UPDATE sandbox.user_subscriptions SET billing_period_end=:e, paid_through=:e
        WHERE subscription_id=:sid'''),dict(e=effective,sid=sid))
    db.execute(text('''UPDATE sandbox.payments SET billing_period_end=:e
        WHERE subscription_id=:sid AND plan_revision=:rev'''),dict(e=effective,sid=sid,rev=old['plan_revision']))
    schedule_id=f'sub_sched_test_{cid.hex}'
    db.execute(text('''UPDATE sandbox.subscription_plan_changes SET status='scheduled',stripe_schedule_id=:schedule,
        created_at=:created,authorization_expires_at=:expires,expected_billing_period_end=:e,scheduled_effective_at=:e
        WHERE change_id=:cid'''),dict(schedule=schedule_id,created=created,expires=effective-timedelta(seconds=1),e=effective,cid=cid))
    c=change(db,cid); local=subscription(db,sid)
    current_price=w.get_stripe_price_id(current_plan); target_price=c['target_stripe_price_id']
    a=int(old_start.timestamp()); b=int(effective.timestamp()); z=int(end.timestamp())
    common=dict(collection_method='charge_automatically',default_payment_method='pm_test_renewal',proration_behavior='none')
    params=dict(end_behavior='release',proration_behavior='none',phases=[
        dict(common,start_date=a,end_date=b,items=[dict(price=current_price,quantity=1)],billing_cycle_anchor='automatic'),
        dict(common,start_date=b,duration=dict(interval='month',interval_count=1),items=[dict(price=target_price,quantity=1)],billing_cycle_anchor='phase_start')])
    for kind,request,key,offset in (
        ('create_schedule',{'from_subscription':old['stripe_subscription_id']},'create',1),
        ('configure_schedule',params,'configure',4),
    ):
        when=created+timedelta(seconds=offset)
        db.execute(text('''INSERT INTO sandbox.subscription_schedule_operations
            (change_id,operation_type,status,stripe_idempotency_key,stripe_api_version,stripe_schedule_id,request_params,created_at,started_at,completed_at)
            VALUES (:cid,:kind,'succeeded',:key,:version,:schedule,CAST(:request AS jsonb),:created,:started,:completed)'''),
            dict(cid=cid,kind=kind,key=f'applyjo-schedule-{key}-{cid}',version=stripe.api_version,schedule=schedule_id,
                 request=json.dumps(request),created=when,started=when+timedelta(seconds=1),completed=when+timedelta(seconds=2)))
    iid=f'in_test_renewal_{cid.hex}'; itemid=f'si_test_renewal_{cid.hex}'
    schedule=dict(id=schedule_id,object='subscription_schedule',livemode=False,status='active',end_behavior='release',
                  subscription=old['stripe_subscription_id'],customer=old['stripe_customer_id'],current_phase=dict(start_date=b,end_date=z),phases=deepcopy(params['phases']))
    schedule['phases'][1].pop('duration');schedule['phases'][1]['end_date']=z
    remote=dict(id=old['stripe_subscription_id'],object='subscription',livemode=False,customer=old['stripe_customer_id'],
                status='past_due',schedule=schedule_id,latest_invoice=iid,cancel_at_period_end=False,cancel_at=None,pending_update=None,
                collection_method='charge_automatically',billing_mode=dict(type='classic'),automatic_tax=dict(enabled=False),
                metadata=dict(user_id=str(TEST_USER_ID),plan_id=str(old['plan_id'])),
                items=dict(has_more=False,data=[dict(id=itemid,quantity=1,current_period_start=b,current_period_end=z,
                   price=dict(id=target_price,currency='usd',unit_amount=c['expected_amount_cents'],recurring=dict(interval='month',interval_count=1)))]))
    line=dict(quantity=1,amount=c['expected_amount_cents'],currency='usd',pricing=dict(price_details=dict(price=target_price)),
              parent=dict(type='subscription_item_details',subscription_item_details=dict(subscription_item=itemid,proration=False)),period=dict(start=b,end=z))
    invoice=dict(id=iid,object='invoice',livemode=False,customer=old['stripe_customer_id'],subscription=old['stripe_subscription_id'],
                 billing_reason='subscription_cycle',status='open',attempted=True,amount_due=c['expected_amount_cents'],amount_paid=0,
                 amount_remaining=c['expected_amount_cents'],currency='usd',lines=dict(has_more=False,data=[line]))
    return cid,local,schedule,remote,invoice,effective,end


def run_tests():
    # Before renewal, a subscription update must preserve current plan and usage.
    with fixture() as (db,sid,plans):
        cid=authorize(db,plans['pro'],'at_renewal')
        local=subscription(db,sid)
        schedule_id=f'sub_sched_test_{cid.hex}'
        db.execute(text("UPDATE sandbox.subscription_plan_changes SET status='scheduled',stripe_schedule_id=:schedule WHERE change_id=:cid"),
                   dict(schedule=schedule_id,cid=cid))
        old=credits.ensure_sandbox_weekly_allowance(db,sid)
        assert old and credits.consume_sandbox_application_credit(db,TEST_USER_ID)['success']
        current_plan=w.get_subscription_plan(db,local['plan_id'])
        remote=dict(id=local['stripe_subscription_id'],customer=local['stripe_customer_id'],livemode=False,
                    status='active',schedule=schedule_id,cancel_at_period_end=False,cancel_at=None,pending_update=None,
                    items=dict(has_more=False,data=[dict(id=f'si_test_{cid.hex}',quantity=1,
                      current_period_start=int(local['billing_period_start'].timestamp()),
                      current_period_end=int(local['billing_period_end'].timestamp()),
                      price=dict(id=w.get_stripe_price_id(current_plan),unit_amount=current_plan['price_cents'],currency=current_plan['currency'],
                                 recurring=dict(interval='month',interval_count=1)))]))
        with patch.object(w,'retrieve_stripe_subscription',return_value=remote),patch.object(w,'retrieve_stripe_invoice') as retrieve:
            result=w.reconcile_subscription_event(db,remote['id'])
            assert result['plan_change_pending'] and not result['applied']
            retrieve.assert_not_called()
        current=credits.ensure_sandbox_weekly_allowance(db,sid)
        assert current['allowance_id']==old['allowance_id'] and current['remaining_swipes']==old['remaining_swipes']-1
        assert subscription(db,sid)['plan_revision']==local['plan_revision']
        print('PASS: Pre-renewal subscription event preserves old plan and allowance usage')
    for target in ('pro','starter'):
        with fixture() as (db,sid,plans):
            if target=='starter':
                # Model an original Pro subscription in the isolated fixture.
                # Checkout and Stripe financial evidence are mocked below.
                db.execute(text('UPDATE sandbox.user_subscriptions SET plan_id=:pid WHERE subscription_id=:sid'),
                           dict(pid=plans['pro']['plan_id'],sid=sid))
                db.execute(text('UPDATE sandbox.payments SET amount_cents=:amount WHERE subscription_id=:sid'),
                           dict(amount=plans['pro']['price_cents'],sid=sid))
            old=credits.ensure_sandbox_weekly_allowance(db,sid)
            assert old and credits.consume_sandbox_application_credit(db,TEST_USER_ID)['success']
            cid,local,schedule,remote,invoice,effective,end=make_renewal_fixture(db,sid,plans,target)
            before_count=db.execute(text('SELECT count(*) FROM sandbox.payments WHERE subscription_id=:sid'),dict(sid=sid)).scalar_one()
            schedule_response=Mock();schedule_response.to_dict.return_value=schedule
            tx=dict(stripe_payment_intent_id=f'pi_test_renewal_{cid.hex}',stripe_charge_id=f'ch_test_renewal_{cid.hex}')
            blocked=True
            def financial(db,charge_id):
                pid=db.execute(text('''UPDATE sandbox.payments SET financial_verified_at=clock_timestamp(),financial_access_blocked=:blocked
                    WHERE subscription_id=:sid AND stripe_charge_id=:ch RETURNING payment_id'''),dict(sid=sid,ch=charge_id,blocked=blocked)).scalar_one()
                return {'payment_id':pid}
            with patch.object(w,'retrieve_stripe_invoice',side_effect=lambda iid: invoice if iid==invoice['id'] else None), \
                 patch.object(w,'retrieve_stripe_subscription',return_value=remote), \
                 patch.object(w,'verify_subscription_checkout',return_value={}), \
                 patch.object(w,'verify_underlying_payment',return_value=tx) as underlying, \
                 patch.object(w,'reconcile_charge_financial_state',side_effect=financial), \
                 patch.object(stripe.SubscriptionSchedule,'retrieve',return_value=schedule_response), \
                 patch.object(w,'stripe_api_call',side_effect=lambda fn,*a,**kw:fn(*a,**kw)):
                # A wrong price or period, wrong customer or unverified schedule must not bind.
                for bad_field,value in [('customer','cus_wrong'),('amount_due',1),('billing_reason','manual')]:
                    original=invoice[bad_field];invoice[bad_field]=value
                    if bad_field=='billing_reason':
                        # Direct association boundary still requires a cycle invoice.
                        expect_error(lambda:w.associate_scheduled_renewal_invoice(db,invoice),kind=w.ReconciliationError)
                    else:
                        expect_error(lambda:w.reconcile_invoice_event(db,invoice['id'],'invoice.payment_failed'),kind=w.ReconciliationError)
                    invoice[bad_field]=original
                    assert change(db,cid)['stripe_invoice_id'] is None
                line=invoice['lines']['data'][0]
                saved_price=line['pricing']['price_details']['price'];line['pricing']['price_details']['price']='price_wrong'
                expect_error(lambda:w.reconcile_invoice_event(db,invoice['id'],'invoice.payment_failed'),kind=w.ReconciliationError)
                line['pricing']['price_details']['price']=saved_price
                saved=line['period']['start'];line['period']['start']+=1
                expect_error(lambda:w.reconcile_invoice_event(db,invoice['id'],'invoice.payment_failed'),kind=w.ReconciliationError)
                line['period']['start']=saved
                old_phase=deepcopy(schedule['current_phase']);schedule['current_phase']['start_date']+=1
                expect_error(lambda:w.reconcile_invoice_event(db,invoice['id'],'invoice.payment_failed'),kind=w.ReconciliationError)
                schedule['current_phase']=old_phase
                assert change(db,cid)['stripe_invoice_id'] is None
                print('PASS: Wrong scheduled price/amount, invoice identity, period and phase evidence rejected')
                # Failed/unpaid renewal does not change local paid-through or create credits.
                unpaid=w.reconcile_invoice_event(db,invoice['id'],'invoice.payment_failed')
                assert not unpaid['applied'] and change(db,cid)['status']=='awaiting_payment'
                assert change(db,cid)['stripe_invoice_id']==invoice['id']
                assert credits.ensure_sandbox_weekly_allowance(db,sid) is None
                underlying.assert_not_called()
                assert subscription(db,sid)['plan_revision']==local['plan_revision']
                assert subscription(db,sid)['paid_through']==effective
                assert db.execute(text('SELECT count(*) FROM sandbox.payments WHERE subscription_id=:sid'),dict(sid=sid)).scalar_one()==before_count
                print('PASS: Unpaid scheduled renewal binds safely without granting paid access')
                remote['status']='active';invoice.update(status='paid',amount_paid=invoice['amount_due'],amount_remaining=0,
                      status_transitions=dict(paid_at=int(clock(db).timestamp())))
                paid_at=invoice['status_transitions']['paid_at']
                invoice['status_transitions']['paid_at']=int(effective.timestamp())-1
                expect_error(lambda:w.reconcile_invoice_event(db,invoice['id'],'invoice.paid'),kind=w.ReconciliationError)
                invoice['status_transitions']['paid_at']=paid_at
                print('PASS: Payment predating scheduled renewal rejected')
                held=w.reconcile_invoice_event(db,invoice['id'],'invoice.paid')
                assert not held['applied'] and held['requires_recovery']
                assert subscription(db,sid)['plan_revision']==local['plan_revision']
                assert credits.ensure_sandbox_weekly_allowance(db,sid) is None
                print('PASS: Financially blocked scheduled payment cannot activate')
                blocked=False
                result=w.reconcile_subscription_event(db,remote['id'])
                assert result['applied'] and result['plan_revision']==local['plan_revision']+1
                assert result['allowance']['remaining_swipes']==plans[target]['weekly_swipe_limit']
                assert result['billing_period_start']==effective and result['billing_period_end']==end
                assert subscription(db,sid)['plan_id']==plans[target]['plan_id']
                assert subscription(db,sid)['paid_through']==end
                assert change(db,cid)['status']=='applied'
                assert credits.consume_sandbox_application_credit(db,TEST_USER_ID)['success']
                replay=w.reconcile_invoice_event(db,invoice['id'],'invoice.paid')
                assert replay['already_applied'] and replay['payment_id']==result['payment_id']
                assert credits.ensure_sandbox_weekly_allowance(db,sid)['remaining_swipes']==plans[target]['weekly_swipe_limit']-1
                assert db.execute(text('SELECT count(*) FROM sandbox.payments WHERE subscription_id=:sid'),dict(sid=sid)).scalar_one()==before_count+1
                print(f'PASS: Scheduled {target} activation, fresh allowance, and duplicate webhook preserve usage')
    print('PASS: Scheduled renewal integration tests')
