"""Real database allowance isolation and atomic activation tests."""
from datetime import timedelta
from unittest.mock import patch
from sqlalchemy import text
from applyjo_plan_change_test_helpers import *
import subscription_service as credits
import stripe_webhook_worker as worker


def allowance(db,sid):
    return credits.ensure_sandbox_weekly_allowance(db,sid)


def run_tests():
    with fixture() as (db,sid,plans):
        old=allowance(db,sid)
        assert old['plan_revision']==1 and old['remaining_swipes']==50
        first=credits.consume_sandbox_application_credit(db,TEST_USER_ID)
        assert first['success'] and first['remaining_swipes']==49
        cid=authorize(db,plans['pro'])
        assert allowance(db,sid)['remaining_swipes']==49
        prepare(db,cid)
        for status in ('processing','awaiting_payment'):
            db.execute(text('UPDATE sandbox.subscription_plan_changes SET status=:status WHERE change_id=:cid'),dict(status=status,cid=cid))
            assert allowance(db,sid) is None
            assert not credits.consume_sandbox_application_credit(db,TEST_USER_ID)['success']
        print('PASS: Pending authorization preserves access; processing and awaiting-payment freeze new credits')
        iid=bind_invoice(db,cid)
        expect_error(lambda:service.apply_verified_plan_change(db,cid,uuid4()),kind=RuntimeError,message='payment not found')
        pid=next_payment(db,sid,cid,blocked=True)
        expect_error(lambda:service.apply_verified_plan_change(db,cid,pid),kind=RuntimeError,message='financially verified')
        db.execute(text('UPDATE sandbox.payments SET financial_access_blocked=false,plan_revision=1 WHERE payment_id=:pid'),dict(pid=pid))
        expect_error(lambda:service.apply_verified_plan_change(db,cid,pid),kind=RuntimeError,message='revision mismatch')
        db.execute(text('UPDATE sandbox.payments SET plan_revision=2,amount_cents=1 WHERE payment_id=:pid'),dict(pid=pid))
        expect_error(lambda:service.apply_verified_plan_change(db,cid,pid),kind=RuntimeError,message='amount mismatch')
        db.execute(text('UPDATE sandbox.payments SET amount_cents=2999 WHERE payment_id=:pid'),dict(pid=pid))
        before=subscription(db,sid)
        assert before['plan_revision']==1
        print('PASS: Missing, blocked, wrong-revision and wrong-amount payments cannot activate')
        # Simulate a late failure after activation writes and explicitly roll back a savepoint.
        class InjectedFailure(RuntimeError): pass
        try:
            with db.begin_nested():
                with patch.object(credits,'ensure_sandbox_weekly_allowance',side_effect=InjectedFailure('late activation failure')):
                    service.apply_verified_plan_change(db,cid,pid)
        except InjectedFailure:
            pass
        else:
            raise AssertionError('Expected injected activation failure')
        assert subscription(db,sid)['plan_revision']==1 and change(db,cid)['status']=='awaiting_payment'
        assert one(db,'SELECT retired_at FROM sandbox.user_application_allowances WHERE allowance_id=:aid',aid=old['allowance_id'])['retired_at'] is None
        print('PASS: Transaction rollback restores old subscription and allowance after late failure')
        result=service.apply_verified_plan_change(db,cid,pid)
        assert result['applied'] and result['plan_revision']==2 and result['allowance_created']
        new=result['allowance']; after=subscription(db,sid)
        assert new['allowance_id']!=old['allowance_id'] and new['remaining_swipes']==75 and new['swipes_used']==0
        assert new['period_start']==after['allowance_anchor_at'] and new['period_end']-new['period_start']==timedelta(days=7)
        assert after['started_at']==before['started_at'] and after['stripe_subscription_id']==before['stripe_subscription_id']
        retired=one(db,'SELECT * FROM sandbox.user_application_allowances WHERE allowance_id=:aid',aid=old['allowance_id'])
        assert retired['retired_at']==new['period_start'] and retired['swipes_used']==1
        used=credits.consume_sandbox_application_credit(db,TEST_USER_ID)
        assert used['success'] and used['remaining_swipes']==74 and used['allowance_id']==new['allowance_id']
        assert service.apply_verified_plan_change(db,cid,pid)['already_applied']
        assert allowance(db,sid)['remaining_swipes']==74
        print('PASS: Upgrade resets credits, retires old allowance, preserves history; duplicate activation preserves usage')
        down=preview(db,plans['starter'])
        assert down['change_type']=='downgrade' and down['amount_due_today_cents']==1999
        cid2=authorize(db,plans['starter']); prepare(db,cid2); bind_invoice(db,cid2)
        pid2=next_payment(db,sid,cid2)
        r=service.apply_verified_plan_change(db,cid2,pid2)
        assert r['plan_revision']==3 and r['allowance']['remaining_swipes']==50
        assert subscription(db,sid)['plan_id']==plans['starter']['plan_id']
        assert db.execute(text('SELECT count(*) FROM sandbox.payments WHERE subscription_id=:sid'),dict(sid=sid)).scalar_one()==3
        assert db.execute(text('SELECT count(*) FROM sandbox.user_application_allowances WHERE subscription_id=:sid AND retired_at IS NULL'),dict(sid=sid)).scalar_one()==1
        print('PASS: Downgrade creates revision 3, fresh 50 credits and preserves all payment records')
    with fixture() as (db,sid,plans):
        old=allowance(db,sid); cid=authorize(db,plans['pro']); prepare(db,cid); iid=bind_invoice(db,cid)
        s=subscription(db,sid)
        inv=dict(id=iid,livemode=False,subscription=s['stripe_subscription_id'],customer=s['stripe_customer_id'],billing_reason='subscription_update',status='void',amount_paid=0)
        sub=dict(id=s['stripe_subscription_id'],customer=s['stripe_customer_id'],livemode=False,pending_update=None,status='active',cancel_at_period_end=False,cancel_at=None)
        ownership=dict(subscription=sub,plan_id=s['plan_id'],plan_revision=1,subscription_item={})
        with patch.object(worker,'retrieve_stripe_invoice',return_value=inv),patch.object(worker,'retrieve_stripe_subscription',return_value=sub),patch.object(worker,'verify_subscription_ownership',return_value=ownership),patch.object(worker,'get_subscription_billing_period',return_value=(s['billing_period_start'],s['billing_period_end'])):
            with patch.object(worker,'retrieve_stripe_invoice',return_value={**inv,'amount_paid':1}):
                expect_error(lambda:worker.recover_expired_plan_change(db,cid),kind=worker.ReconciliationError)
            assert allowance(db,sid) is None
            r=worker.reconcile_plan_change_invoice(db,cid,iid)
            assert r['status']=='expired' and not r['applied']
            assert worker.reconcile_plan_change_invoice(db,cid,iid)['already_resolved']
        restored=allowance(db,sid)
        assert restored['allowance_id']==old['allowance_id'] and restored['remaining_swipes']==50
        assert subscription(db,sid)['plan_revision']==1
        print('PASS: Verified void expiration restores old allowance without reset; duplicate expiration safe')
    print('ALL PLAN CHANGE ALLOWANCE TESTS PASSED')

if __name__=='__main__':
    if not globals().get('APPLYJO_GUARDED_RUN'):
        raise SystemExit('Use run_payment_regressions.py --group plan-changes')
    run_tests()
