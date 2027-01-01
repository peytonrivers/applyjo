"""Guarded phase verification and journal state integration tests."""
import os
from copy import deepcopy
from datetime import datetime, timezone
from unittest.mock import patch
from applyjo_plan_change_test_helpers import fixture, authorize, subscription, change, expect_error, TEST_USER_ID
import scheduled_plan_change_service as s


def run_tests():
    with fixture() as (db, sid, plans):
        cid = authorize(db, plans['pro'], 'at_renewal')
        sub = subscription(db, sid)
        c = change(db,cid)
        start = int(sub['billing_period_start'].timestamp())
        end = int(sub['billing_period_end'].timestamp())
        schedule_id = f'sub_sched_test_{cid.hex}'
        config = {'change': c, 'stripe_subscription_id':sub['stripe_subscription_id'],
                  'stripe_customer_id':sub['stripe_customer_id'], 'current_stripe_price_id':'price_test_current',
                  'target_stripe_price_id':c['target_stripe_price_id'], 'default_payment_method':'pm_test',
                  'current_period_start':start,'current_period_end':end}
        schedule = {'id':schedule_id,'object':'subscription_schedule','livemode':False,'status':'active',
                    'subscription':sub['stripe_subscription_id'],'customer':sub['stripe_customer_id'],
                    'current_phase':{'start_date':start,'end_date':end},
                    'phases':[{'start_date':start,'end_date':end,'items':[{'price':'price_test_current','quantity':1}]}]}
        with patch.dict(os.environ,{s.EXECUTION_FLAG:'true'}):
            s.prepare_schedule_creation(db,TEST_USER_ID,cid)
            s.claim_schedule_creation(db,TEST_USER_ID,cid)
            s.record_schedule_creation(db,TEST_USER_ID,cid,schedule)
            config['change']=change(db,cid)
            operation=s.prepare_schedule_configuration(db,TEST_USER_ID,cid,config,schedule)
            params=operation['request_params']
            import calendar
            dt=datetime.fromtimestamp(end,timezone.utc)
            month=dt.month%12+1; year=dt.year+(dt.month==12)
            future=int(dt.replace(year=year,month=month,day=min(dt.day,calendar.monthrange(year,month)[1])).timestamp())
            actual={**schedule,'end_behavior':'release','phases':deepcopy(params['phases'])}
            actual['phases'][1].pop('duration')
            actual['phases'][1]['end_date']=future
            assert s.verify_configured_schedule(config,actual,params)
            for field,value in [('end_behavior','cancel'),('status','released')]:
                bad=deepcopy(actual);bad[field]=value
                expect_error(lambda:s.verify_configured_schedule(config,bad,params),status=409)
            for field,value in [('start_date',end+1),('end_date',future+1),('proration_behavior','always_invoice'),('default_payment_method','pm_wrong')]:
                bad=deepcopy(actual);bad['phases'][1][field]=value
                expect_error(lambda:s.verify_configured_schedule(config,bad,params),status=409)
            bad=deepcopy(actual);bad['phases'][1]['items'][0]['price']='price_wrong'
            expect_error(lambda:s.verify_configured_schedule(config,bad,params),status=409)
            print('PASS: Exact configured phases verified; unsafe mutations rejected')
            from sqlalchemy import text
            db.execute(text("UPDATE sandbox.subscription_schedule_operations SET status='processing', started_at=clock_timestamp() WHERE operation_id=:oid"),{'oid':operation['operation_id']})
            s.finish_schedule_configuration(db,cid,operation)
            assert change(db,cid)['status']=='scheduled'
            assert s.configuration_operation(db,cid)['status']=='succeeded'
            assert subscription(db,sid)['plan_revision']==sub['plan_revision']
            assert subscription(db,sid)['paid_through']==sub['paid_through']
            assert subscription(db,sid)['plan_id']==sub['plan_id']
            expect_error(lambda:s.finish_schedule_configuration(db,cid,operation),status=409)
            print('PASS: Configuration completion preserves current paid plan; duplicate completion blocked')
    print('PASS: Configuration execution state and phase verification tests')
