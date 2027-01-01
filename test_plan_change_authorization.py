"""Real database authorization tests; no Stripe writes."""
from datetime import timedelta
from uuid import uuid4
from sqlalchemy import text
from pydantic import ValidationError
from applyjo_plan_change_test_helpers import *


def run_tests():
    with fixture() as (db,sid,plans):
        p = preview(db,plans['pro'])
        assert p['subscription_id'] == sid and p['expected_plan_revision'] == 1
        assert p['change_type'] == 'upgrade' and p['amount_due_today_cents'] == 2999
        assert p['new_weekly_swipe_limit'] == 75 and p['reset_billing_cycle'] is True
        assert p['effective_after_payment_verification'] is True
        q = preview(db,plans['elite'],'at_renewal')
        assert q['amount_due_today_cents'] == 0 and q['expected_amount_cents'] == 3999
        assert q['scheduled_effective_at'] == p['expected_billing_period_end'] and not q['reset_billing_cycle']
        print('PASS: Immediate and renewal pricing and timing')
        expect_error(lambda: preview(db,plans['starter']),status=409)
        expect_error(lambda: preview(db,{'plan_id':uuid4()}),status=404)
        expect_error(lambda: service.PlanChangePreviewRequest(selected_plan_id=plans['pro']['plan_id'],change_timing='invalid'),kind=ValidationError)
        expect_error(lambda: service.PlanChangePreviewRequest(selected_plan_id=plans['pro']['plan_id'],change_timing='immediate',user_id=TEST_USER_ID),kind=ValidationError)
        print('PASS: Invalid plan, timing and extra identity rejected')
        for field,value in [('expected_amount_cents',1),('expected_plan_revision',2),('expected_currency','eur'),('expected_weekly_swipe_limit',100),('expected_billing_period_end',p['expected_billing_period_end']+timedelta(days=1))]:
            expect_error(lambda: service.authorize_plan_change(db,TEST_USER_ID,payload(p,**{field:value})),status=409)
        assert db.execute(text('SELECT count(*) FROM sandbox.subscription_plan_changes WHERE subscription_id=:sid'),dict(sid=sid)).scalar_one()==0
        print('PASS: Tampered and stale authorization values rejected without writes')
        request = payload(p)
        first = service.authorize_plan_change(db,TEST_USER_ID,request)
        cid = first['change_id']
        assert first['status']=='pending' and first['reused'] is False
        second=service.authorize_plan_change(db,TEST_USER_ID,request)
        assert second['change_id']==cid and second['reused'] is True
        expect_error(lambda: service.authorize_plan_change(db,TEST_USER_ID,request.model_copy(update={'expected_amount_cents':1})),status=409)
        expect_error(lambda: service.authorize_plan_change(db,TEST_USER_ID,payload(p)),status=409)
        assert db.execute(text('SELECT count(*) FROM sandbox.subscription_plan_changes WHERE subscription_id=:sid'),dict(sid=sid)).scalar_one()==1
        print('PASS: Authorization idempotency and unresolved-change exclusivity')
        v=service.validate_immediate_plan_change(db,TEST_USER_ID,cid)
        assert v['change']['change_id']==cid and v['subscription']['plan_revision']==1
        expect_error(lambda: service.validate_immediate_plan_change(db,TEST_USER_ID,uuid4()),status=404)
        expect_error(lambda: service.validate_immediate_plan_change(db,str(uuid4()),cid),status=404)
        print('PASS: Unknown change and unknown account rejected')
        db.execute(text('UPDATE sandbox.user_subscriptions SET cancel_at_period_end=true WHERE subscription_id=:sid'),dict(sid=sid))
        expect_error(lambda: service.validate_immediate_plan_change(db,TEST_USER_ID,cid),status=409)
        db.execute(text('UPDATE sandbox.user_subscriptions SET cancel_at_period_end=false WHERE subscription_id=:sid'),dict(sid=sid))
        db.execute(text("UPDATE sandbox.subscription_plan_changes SET created_at=clock_timestamp()-interval '20 minutes', authorization_expires_at=clock_timestamp()-interval '1 minute' WHERE change_id=:cid"),dict(cid=cid))
        expect_error(lambda: service.validate_immediate_plan_change(db,TEST_USER_ID,cid),status=410)
        print('PASS: Cancellation and expired authorization block execution')
    with fixture() as (db,sid,plans):
        cid=authorize(db,plans['pro'],'at_renewal')
        assert change(db,cid)['scheduled_effective_at']==subscription(db,sid)['billing_period_end']
        expect_error(lambda: service.validate_immediate_plan_change(db,TEST_USER_ID,cid),status=409)
        print('PASS: Renewal authorization cannot use immediate execution')
    print('ALL PLAN CHANGE AUTHORIZATION TESTS PASSED')

if __name__=='__main__':
    if not globals().get('APPLYJO_GUARDED_RUN'):
        raise SystemExit('Use run_payment_regressions.py --group plan-changes')
    run_tests()
