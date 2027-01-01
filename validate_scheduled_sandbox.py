"""ApplyJo sandbox validation, one explicitly authorized scenario per invocation.
Never retry an unresolved operation. No production configuration changes.
"""
import argparse
import os
from uuid import uuid4
import stripe
import checkout
from sqlalchemy import text
from database.database import Session
import plan_change_service as plans
import scheduled_plan_change_service as scheduled
import scheduled_plan_change_api as api
import immediate_plan_change_api as immediate

FLAGS = (scheduled.EXECUTION_FLAG, 'STRIPE_PLAN_CHANGE_EXECUTION_ENABLED', 'STRIPE_WEBHOOK_ENABLED')
SID = '965113be-9eeb-49fb-a38c-78cd48966902'
REMOTE = 'sub_1Usl8hRmrNkWF0UeMwdaRTtO'


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def snapshot(db, user):
    sub = dict(db.execute(text('''SELECT s.*, p.plan_name FROM sandbox.user_subscriptions s
        JOIN public.subscription_plans p ON p.plan_id=s.plan_id
        WHERE s.user_id=:uid AND s.subscription_id=:sid'''), dict(uid=user,sid=SID)).mappings().one())
    check(sub['stripe_subscription_id']==REMOTE and sub['status']=='active','Unexpected test subscription')
    payments = [dict(r) for r in db.execute(text('SELECT * FROM sandbox.payments WHERE subscription_id=:sid'),dict(sid=SID)).mappings()]
    allowances = [dict(r) for r in db.execute(text('SELECT * FROM sandbox.user_application_allowances WHERE subscription_id=:sid'),dict(sid=SID)).mappings()]
    remote = stripe.Subscription.retrieve(REMOTE).to_dict()
    check(remote['livemode'] is False and remote['customer']==sub['stripe_customer_id'] and remote['status']=='active','Stripe identity mismatch')
    return sub, payments, allowances, remote


def same_paid(before, after):
    a,p,w,r=before; b,q,x,t=after
    for k in ('plan_id','plan_revision','billing_period_start','billing_period_end','paid_through','status'):
        check(a[k]==b[k], 'Unexpected subscription change: '+k)
    check({str(i['payment_id']):i for i in p}=={str(i['payment_id']):i for i in q},'Payment records changed')
    check({str(i['allowance_id']):i for i in w}=={str(i['allowance_id']):i for i in x},'Allowance records changed')
    for k in ('latest_invoice','billing_cycle_anchor','default_payment_method'):
        check(r[k]==t[k], 'Unexpected Stripe change: '+k)
    check(r['items']['data'][0]['price']['id']==t['items']['data'][0]['price']['id'],'Stripe price changed')


def payload(preview, target, timing):
    return plans.PlanChangeAuthorizationRequest(selected_plan_id=target,change_timing=timing,
        expected_plan_revision=preview['expected_plan_revision'],expected_billing_period_end=preview['expected_billing_period_end'],
        expected_amount_cents=preview['expected_amount_cents'],expected_currency=preview['currency'],
        expected_weekly_swipe_limit=preview['new_weekly_swipe_limit'],idempotency_key=uuid4())


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('scenario', choices=['cancel','upgrade','downgrade'])
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    scheduled.validate_environment()
    check(checkout.STRIPE_PUBLISHABLE_KEY.startswith('pk_test_'),'Not a sandbox publishable key')
    check(all(os.getenv(f,'false').lower()=='false' for f in FLAGS),'Disable execution and webhook flags first')
    user=os.environ['CHECKOUT_TEST_USER_B']
    current_name='pro' if args.scenario=='downgrade' else 'starter'
    target_name='starter' if args.scenario=='downgrade' else 'pro'
    amount,limit=(1999,50) if target_name=='starter' else (2999,75)
    cid=None; immediate_id=None
    with Session() as db:
        try:
            before=snapshot(db,user)
            sub,_,_,remote=before
            check(sub['plan_name'].lower()==current_name,'Unexpected starting plan')
            check(remote.get('schedule') is None and remote.get('pending_update') is None,'Existing Stripe operation; inspect before retrying')
            check(api.current(db,user)['pending_change'] is None,'Existing local operation; inspect before retrying')
            target=db.execute(text('SELECT plan_id FROM public.subscription_plans WHERE lower(plan_name)=:name AND is_active=true AND currency=\'usd\' AND billing_interval=\'month\''),dict(name=target_name)).scalar_one()
            quote=plans.preview_plan_change(db,user,plans.PlanChangePreviewRequest(selected_plan_id=target,change_timing='at_renewal'))
            check(quote['amount_due_today_cents']==0 and quote['expected_amount_cents']==amount and quote['new_weekly_swipe_limit']==limit,'Quote mismatch')
            print(f'SANDBOX {current_name} -> {target_name}; renewal {quote["expected_billing_period_end"]}; schedule today $0.00')
            print('Scenario:',args.scenario)
            if not args.execute:
                print('PREVIEW ONLY: no Stripe mutation or committed authorization'); return
            phrase=f'SANDBOX {args.scenario.upper()}'
            if input(f'Type {phrase} to authorize schedule creation and release: ')!=phrase:
                return
            cid=plans.authorize_plan_change(db,user,payload(quote,target,'at_renewal'))['change_id']
            db.commit(); print('Scheduled change ID:',cid,flush=True)
            os.environ[scheduled.EXECUTION_FLAG]='true'
            state=api.confirm(db,user,cid); db.commit()
            check(state['status']=='scheduled','Schedule not verified as scheduled')
            after=snapshot(db,user); same_paid(before,after)
            check(after[3].get('schedule'),'Stripe schedule missing')
            db.rollback()
            print('PASS: Scheduled change, original paid coverage and allowances preserved; no new invoice or payment')
            if args.scenario=='cancel':
                state=api.cancel(db,user,cid); db.commit()
                check(state['status']=='canceled','Cancellation not verified')
                after=snapshot(db,user); same_paid(before,after)
                check(after[3].get('schedule') is None,'Schedule remains attached')
                print('PASS: Schedule released, subscription unchanged')
                return
            quote=plans.preview_plan_change(db,user,plans.PlanChangePreviewRequest(selected_plan_id=target,change_timing='immediate'))
            check(quote['amount_due_today_cents']==amount,'Immediate quote mismatch')
            result=api.convert(db,user,cid,payload(quote,target,'immediate')); db.commit()
            immediate_id=result['change_id']; print('Immediate change ID:',immediate_id,flush=True)
            check(result['confirmation_required'],'Expected new immediate authorization')
            after=snapshot(db,user); same_paid(before,after)
            check(after[3].get('schedule') is None,'Schedule remains attached')
            db.rollback(); print('PASS: Conversion releases schedule without charging or resetting credits')
            phrase=f'PAY SANDBOX {amount}'
            if input(f'Type {phrase} to submit one simulated ${amount/100:.2f} payment: ')!=phrase:
                print('Payment not submitted; immediate authorization remains pending.'); return
            os.environ['STRIPE_PLAN_CHANGE_EXECUTION_ENABLED']='true'
            plans.confirm_immediate_plan_change(db=db,user_id=user,change_id=immediate_id); db.commit()
            state=immediate.refresh_status(db,user,immediate_id); db.commit()
            check(state['status']=='applied','Payment not yet applied; inspect status, do not retry')
            after=snapshot(db,user); new,payments,allowances,r=after
            check(new['plan_name'].lower()==target_name and new['plan_revision']==sub['plan_revision']+1,'Wrong activated plan/revision')
            new_payments=[p for p in payments if p['payment_id'] not in {q['payment_id'] for q in before[1]}]
            check(len(new_payments)==1,'Expected exactly one new payment')
            p=new_payments[0]
            check(p['amount_cents']==amount and p['status']=='succeeded' and p['financial_verified_at'] is not None and not p['financial_access_blocked'],'Payment not financially verified')
            fresh=[a for a in allowances if a['allowance_id'] not in {q['allowance_id'] for q in before[2]} and a['plan_revision']==new['plan_revision']]
            check(len(fresh)==1 and fresh[0]['weekly_swipe_limit']==limit and fresh[0]['swipes_used']==0 and fresh[0]['swipes_refunded']==0,'Fresh allowance mismatch')
            print('PASS: One financially verified payment, target activated and fresh allowance created')
        except Exception as exc:
            db.rollback()
            print('STOP:',type(exc).__name__,getattr(exc,'detail',str(exc)) if isinstance(exc,(RuntimeError,plans.HTTPException)) else 'Inspect local operation and Stripe dashboard')
            print('Scheduled change:',cid,'Immediate change:',immediate_id)
            print('Do not rerun execution until existing operations are reviewed.')
            raise SystemExit(1) from None
        finally:
            db.rollback()
            for f in FLAGS: os.environ[f]='false'

if __name__=='__main__': main()
