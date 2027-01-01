"""Exercise durable preparation, mocked execution, invoice binding and reconciliation."""
import os
from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch
import stripe
import stripe_webhook_worker as worker
from applyjo_test_helpers import StripeResponse
from applyjo_plan_change_test_helpers import *


def run_tests():
    with fixture() as (db,sid,plans):
        cid=authorize(db,plans['pro'])
        cfg=config(db,cid)
        c=cfg['change']
        start=int(clock(db).timestamp())
        end=start+30*86400
        iid=f'in_test_change_{cid.hex}'
        sub=dict(id=cfg['stripe_subscription_id'],customer=cfg['stripe_customer_id'],livemode=False,latest_invoice=iid,pending_update={'expires_at':end})
        line=dict(livemode=False,quantity=1,amount=2999,currency='usd',pricing={'price_details':{'price':c['target_stripe_price_id']}},parent={'type':'subscription_item_details','subscription_item_details':{'subscription_item':cfg['stripe_subscription_item_id'],'proration':False}},period={'start':start,'end':end})
        invoice=dict(id=iid,livemode=False,subscription=sub['id'],customer=sub['customer'],billing_reason='subscription_update',status='open',amount_due=2999,subtotal=2999,total=2999,currency='usd',created=start,lines={'has_more':False,'data':[line]})
        quote={**deepcopy(invoice),'id':f'upcoming_in_{cid.hex}','object':'invoice','status':'draft','billing_reason':'upcoming','amount_remaining':2999,'total_excluding_tax':2999,'amount_paid':0,'amount_shipping':0,'starting_balance':0,'pre_payment_credit_notes_amount':0,'post_payment_credit_notes_amount':0,'automatic_tax':{'enabled':False},'collection_method':'charge_automatically'}
        with patch.object(service,'verify_stripe_plan_change_configuration',return_value=cfg), patch.object(stripe.Invoice,'create_preview',return_value=StripeResponse(quote)) as mock_preview:
            v=service.verify_plan_change_invoice_preview(db,TEST_USER_ID,cid)
            assert v['invoice_preview']['amount_due_cents']==2999
            assert mock_preview.call_args.kwargs['subscription_details']['proration_behavior']=='none'
            assert mock_preview.call_args.kwargs['subscription_details']['billing_cycle_anchor']=={'type':'now'}
            print('PASS: Endive billing cycle anchor preview format verified')
            for field,value in [('amount_due',1),('customer','cus_wrong'),('starting_balance',-1),('livemode',True)]:
                bad={**quote,field:value}
                mock_preview.return_value=StripeResponse(bad)
                expect_error(lambda:service.verify_plan_change_invoice_preview(db,TEST_USER_ID,cid),kind=(HTTPException,worker.ReconciliationError))
            mock_preview.return_value=StripeResponse(quote)
            # A stale verified quote must not create an operation.
            stale=deepcopy(v); stale['invoice_preview']['verified_at']=clock(db)-timedelta(minutes=2)
            with patch.object(service,'verify_plan_change_invoice_preview',return_value=stale):
                expect_error(lambda:service.prepare_immediate_plan_change(db,TEST_USER_ID,cid),status=409)
            assert change(db,cid)['status']=='pending'
            op=service.prepare_immediate_plan_change(db,TEST_USER_ID,cid)
        invoice['created']=int(op['stripe_operation_started_at'].timestamp())
        assert op['status']=='processing' and op['stripe_operation_key']==f'applyjo-plan-change-{cid}'
        assert change(db,cid)['stripe_request_params']==op['stripe_request_params']
        assert subscription(db,sid)['plan_revision']==1
        print('PASS: Preview verification, unsafe quotes rejected, exact operation persisted in transaction')
        with patch.object(stripe.Subscription,'modify',return_value=StripeResponse(sub)) as modify:
            with patch.dict(os.environ,{'STRIPE_PLAN_CHANGE_EXECUTION_ENABLED':'false'}):
                expect_error(lambda:service.execute_immediate_plan_change(op),status=503)
            modify.assert_not_called()
            # Enable only inside this isolated mock, never for an actual Stripe request.
            with patch.dict(os.environ,{'STRIPE_PLAN_CHANGE_EXECUTION_ENABLED':'true'}):
                for bad in ({**op,'stripe_operation_key':'wrong'},{**op,'stripe_operation_started_at':clock(db)-timedelta(minutes=2)},{**op,'stripe_request_params':{**op['stripe_request_params'],'proration_behavior':'create_prorations'}}):
                    expect_error(lambda:service.execute_immediate_plan_change(bad),status=409)
                modify.assert_not_called()
                from datetime import datetime, timezone

                # Reject timestamps beyond the clock-skew tolerance.
                future = {
                    **op,
                    'stripe_operation_started_at':
                        datetime.now(timezone.utc) + timedelta(seconds=10)
                }

                expect_error(
                    lambda: service.execute_immediate_plan_change(future),
                    status=409,
                    message='Prepared operation requires recovery'
                )

                modify.assert_not_called()

                # Accept small clock skew using a mocked Stripe request.
                skewed = {
                    **op,
                    'stripe_operation_started_at':
                        datetime.now(timezone.utc) + timedelta(seconds=1)
                }

                result=service.execute_immediate_plan_change(skewed)
                modify.assert_called_once()
                modify.reset_mock()

                print('PASS: Bounded clock skew accepted; excessive future timestamp rejected')

                # Reject legacy and unauthorized billing cycle anchors.
                for invalid_anchor in (
                    'now',
                    {'type': 'unchanged'},
                    {'type': 'timestamp', 'timestamp': 0},
                    {'type': 'now', 'unexpected': True},
                    {},
                    None
                ):
                    bad = {
                        **op,
                        'stripe_request_params': {
                            **op['stripe_request_params'],
                            'billing_cycle_anchor': invalid_anchor
                        }
                    }

                    expect_error(
                        lambda: service.execute_immediate_plan_change(bad),
                        status=409,
                        message='Invalid subscription update configuration'
                    )

                modify.assert_not_called()

                print('PASS: Invalid billing cycle anchor formats rejected')

                result=service.execute_immediate_plan_change(op)
                modify.assert_called_once_with(sub['id'],**op['stripe_request_params'],idempotency_key=op['stripe_operation_key'])
        assert result['stripe_invoice_id']==iid
        print('PASS: Disabled, stale, altered operations blocked; exact mocked Stripe request')
        with patch.object(worker,'retrieve_stripe_subscription',return_value=sub):
            r=service.recover_plan_change_operation(db,TEST_USER_ID,cid)
        assert r['requires_recovery'] and not r['can_retry'] and change(db,cid)['stripe_invoice_id'] is None
        print('PASS: Lost response does not blindly bind invoice or retry')
        with patch.object(worker,'retrieve_stripe_invoice',return_value={**invoice,'amount_due':1}):
            expect_error(lambda:service.record_plan_change_stripe_result(db,TEST_USER_ID,result),status=409)
        assert change(db,cid)['stripe_invoice_id'] is None
        with patch.object(worker,'retrieve_stripe_invoice',return_value=invoice):
            r=service.record_plan_change_stripe_result(db,TEST_USER_ID,result)
            assert r['status']=='awaiting_payment' and not r['reused']
            assert service.record_plan_change_stripe_result(db,TEST_USER_ID,result)['reused']
        expect_error(lambda:service.record_plan_change_stripe_result(db,TEST_USER_ID,{**result,'stripe_invoice_id':'in_conflict'}),status=409)
        assert worker.resolve_plan_change_invoice(db,invoice)['change_id']==cid
        expect_error(lambda:worker.resolve_plan_change_invoice(db,{**invoice,'id':'in_unknown'}),kind=worker.ReconciliationError)
        expect_error(lambda:worker.resolve_plan_change_invoice(db,{**invoice,'customer':'cus_wrong'}),kind=worker.ReconciliationError)
        print('PASS: Invoice association, duplicate binding and invoice routing')
        with patch.object(worker,'retrieve_stripe_invoice',return_value=invoice),patch.object(worker,'verify_plan_change_invoice',return_value=dict(paid=False,subscription_id=sid,invoice=invoice)),patch.object(worker,'persist_verified_paid_invoice') as persist:
            r=worker.reconcile_plan_change_invoice(db,cid,iid)
            assert not r['applied'] and r['reason']=='payment_not_completed'
            persist.assert_not_called()
        assert subscription(db,sid)['plan_revision']==1
        print('PASS: Unpaid update never activates or persists successful payment')
        # Exercise the real payment persistence and activation with verified-input mocks.
        paid_invoice={**invoice,'status':'paid'}
        payment=dict(amount_cents=2999,currency='usd',period_start=worker.stripe_timestamp(start),period_end=worker.stripe_timestamp(end),paid_at=worker.stripe_timestamp(start))
        tx=dict(stripe_payment_intent_id=f'pi_test_{cid.hex}',stripe_charge_id=f'ch_test_{cid.hex}')
        verified=dict(paid=True,subscription_id=sid,invoice=paid_invoice,ownership={'plan_revision':2},payment=payment,transaction=tx)
        # This mock replaces only the financial verification boundary. It never creates a Stripe charge.
        blocked = True
        def mark_financial(db,charge_id):
            pid=db.execute(text('UPDATE sandbox.payments SET financial_verified_at=clock_timestamp(),financial_access_blocked=:blocked WHERE subscription_id=:sid AND stripe_charge_id=:ch RETURNING payment_id'),dict(sid=sid,ch=charge_id,blocked=blocked)).scalar_one()
            return {'payment_id':pid}
        with patch.object(worker,'retrieve_stripe_invoice',return_value=paid_invoice),patch.object(worker,'verify_plan_change_invoice',return_value=verified),patch.object(worker,'reconcile_charge_financial_state',side_effect=mark_financial):
            held=worker.reconcile_plan_change_invoice(db,cid,iid)
            assert not held['applied'] and held['requires_recovery']
            assert subscription(db,sid)['plan_revision']==1
            blocked=False
            r=worker.reconcile_plan_change_invoice(db,cid,iid)
            assert r['applied'] and r['plan_revision']==2
            duplicate=worker.reconcile_plan_change_invoice(db,cid,iid)
            assert duplicate['already_applied'] and duplicate['payment_id']==r['payment_id']
        assert db.execute(text('SELECT count(*) FROM sandbox.payments WHERE subscription_id=:sid'),dict(sid=sid)).scalar_one()==2
        assert subscription(db,sid)['stripe_subscription_id']==sub['id']
        print('PASS: Verified-input reconciliation persists next-revision payment and activates once')
    print('ALL PLAN CHANGE EXECUTION TESTS PASSED')

if __name__=='__main__':
    if not globals().get('APPLYJO_GUARDED_RUN'):
        raise SystemExit('Use run_payment_regressions.py --group plan-changes')
    run_tests()
