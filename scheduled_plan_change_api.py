"""Sandbox scheduled-change API orchestration. No arbitrary Stripe IDs from clients."""
import os
from payment_environment import billing_text as text, STRIPE_LIVEMODE
import stripe
import checkout
import scheduled_plan_change_service as s
import scheduled_release_service as release
import plan_change_service as plans
import stripe_webhook_worker as worker


def _now(db):
    return db.execute(text('SELECT clock_timestamp()')).scalar_one()


def _journal(db, user_id, cid):
    rows = s.get_operation_history(db, user_id, cid)
    result = {}
    for row in rows:
        kind = row['operation_type']
        s.require(kind not in result, 'Ambiguous schedule operation history.')
        result[kind] = row
    return result


def _created(c, sub, journal):
    op = journal.get('create_schedule') or {}
    return bool(c['stripe_schedule_id'] and op.get('status') == 'succeeded'
                and op.get('stripe_schedule_id') == c['stripe_schedule_id']
                and op.get('completed_at') is not None
                and op.get('stripe_api_version') == stripe.api_version
                and op.get('stripe_idempotency_key') == f"applyjo-schedule-create-{c['change_id']}"
                and op.get('request_params') == {'from_subscription':sub['stripe_subscription_id']})


def public_state(c, sub, journal, now):
    status = c['status']
    expires = c['authorization_expires_at']
    effective = c['scheduled_effective_at']
    expired = expires is None or expires <= now
    enabled = os.getenv(s.EXECUTION_FLAG, "true").lower() == 'true'
    ready = (status == 'processing' and _created(c, sub, journal)
             and 'configure_schedule' not in journal and 'release_schedule' not in journal)
    fresh = (status == 'pending' and not journal and c['stripe_schedule_id'] is None
             and c['stripe_invoice_id'] is None and c['payment_id'] is None and c['stripe_operation_key'] is None)
    unresolved = any(o['status'] in ('prepared','processing','uncertain') for o in journal.values())
    same_plan = (sub['status'] == 'active' and not sub['cancel_at_period_end']
                 and sub['plan_revision'] == c['expected_plan_revision']
                 and sub['plan_id'] == c['from_plan_id']
                 and sub['billing_period_end'] == effective)
    before_renewal = effective is not None and effective > now
    releasable = (status == 'scheduled' and same_plan and before_renewal
                  and (effective-now).total_seconds() > release.RENEWAL_BUFFER_SECONDS
                  and _created(c,sub,journal) and (journal.get('configure_schedule') or {}).get('status') == 'succeeded'
                  and 'release_schedule' not in journal and c['stripe_invoice_id'] is None and c['payment_id'] is None)
    can_confirm = bool(enabled and same_plan and before_renewal and not expired and (fresh or ready) and not unresolved)
    return {**plans.build_plan_change_response(c),
            'current_plan_id': sub['plan_id'], 'plan_revision': sub['plan_revision'],
            'from_plan_id': c['from_plan_id'], 'expected_plan_revision': c['expected_plan_revision'],
            'expected_billing_period_end': c['expected_billing_period_end'],
            'paid_through': sub['paid_through'], 'authorization_expired': status in ('pending','processing') and expired,
            'amount_due_today_cents': 0, 'payment_action': None,
            'requires_recovery': bool(unresolved or (status == 'processing' and (not ready or expired or not same_plan or not before_renewal))),
            'requires_reconciliation': status == 'awaiting_payment' or (status == 'scheduled' and not before_renewal),
            'can_confirm': can_confirm, 'can_cancel': bool(enabled and (fresh or releasable)),
            'can_convert': bool(enabled and releasable),
            'can_resume_conversion': bool(enabled and status=='canceled' and same_plan and before_renewal
                and c['failure_reason']==release.RELEASE_REASON
                and (journal.get('release_schedule') or {}).get('status')=='succeeded'), 'can_retry': False,
            'execution_enabled': enabled}


def local_status(db, user_id, cid):
    c, sub = s.owned_change(db,user_id,cid)
    return public_state(c,sub,_journal(db,user_id,cid),_now(db))


def current(db,user_id):
    """Restore an unresolved change after reload, including conversion authorizations."""
    s.validate_environment()
    worker.lock_checkout_user(db=db,user_id=user_id)
    rows=db.execute(text("""SELECT c.change_id,c.change_timing FROM __BILLING_SCHEMA__.subscription_plan_changes c
        JOIN __BILLING_SCHEMA__.user_subscriptions u ON u.subscription_id=c.subscription_id
        WHERE u.user_id=:uid AND c.status IN ('pending','processing','awaiting_payment','scheduled')"""),
        {'uid':user_id}).mappings().all()
    s.require(len(rows)<=1,'Ambiguous pending subscription changes.')
    if not rows: return {'pending_change':None}
    row=rows[0]; cid=row['change_id']
    if row['change_timing']=='at_renewal':
        return {'pending_change':local_status(db,user_id,cid)}
    s.require(row['change_timing']=='immediate','Unsupported plan change timing.')
    import immediate_plan_change_api as immediate
    c,sub=immediate.owned_change(db,user_id,cid)
    return {'pending_change':{**plans.build_plan_change_response(c),**immediate.public_state(c,sub,_now(db)),
            'expected_plan_revision':c['expected_plan_revision'],'expected_billing_period_end':c['expected_billing_period_end']}}


def confirm(db,user_id,cid):
    """Start each operation at most once; only a verified creation can start configuration."""
    s.validate_environment(require_execution=True)
    state = local_status(db,user_id,cid)
    if state['status'] == 'pending':
        s.require(state['can_confirm'], 'Scheduled authorization is no longer executable.')
        s.execute_schedule_creation(db,user_id,cid)
        state = local_status(db,user_id,cid)
    if state['status'] == 'processing' and state['can_confirm']:
        s.execute_schedule_configuration(db,user_id,cid)
        state = local_status(db,user_id,cid)
    return state


def _find_event(db, op, event_type):
    """Bounded lookup, exact journal key, fail closed on incomplete/ambiguous results."""
    now = _now(db)
    started = op.get('started_at')
    if (op.get('status') not in ('processing','uncertain') or started is None
            or op.get('stripe_api_version') != stripe.api_version
            or not 60 <= (now-started).total_seconds() < 29*86400):
        return None
    low = int(started.timestamp()) - 2
    high = min(int(now.timestamp()), low + 600)
    params = dict(type=event_type,created=dict(gte=low,lte=high),limit=100)
    matches=[]; seen=set()
    for _ in range(5):
        page=checkout.stripe_api_call(stripe.Event.list,**params).to_dict()
        events=page.get('data')
        if not isinstance(events,list): return None
        for event in events:
            if not isinstance(event,dict): return None
            eid=event.get('id')
            if not isinstance(eid,str) or not eid.startswith('evt_') or eid in seen: return None
            seen.add(eid)
            req=event.get('request') or {}
            if not isinstance(req,dict) or req.get('idempotency_key') != op['stripe_idempotency_key']: continue
            created=event.get('created')
            if not (event.get('object')=='event' and event.get('type')==event_type
                    and event.get('livemode') is STRIPE_LIVEMODE and not event.get('account')
                    and event.get('api_version')==op['stripe_api_version']
                    and isinstance(req.get('id'),str) and req['id'].startswith('req_')
                    and type(created) is int and low<=created<=high): return None
            matches.append(eid)
        if page.get('has_more') is False:
            return matches[0] if len(matches)==1 else None
        if page.get('has_more') is not True or not events: return None
        params['starting_after']=events[-1]['id']
    return None


def refresh(db,user_id,cid):
    """Only read Stripe and reconcile existing operations; never create/modify/release."""
    c, sub = s.owned_change(db,user_id,cid)
    journal = _journal(db,user_id,cid)
    now = _now(db)
    if c['status']=='pending' and not journal:
        plans.expire_unused_plan_change_authorizations(db,sub['subscription_id'])
    elif c['status']=='processing':
        if not c['stripe_schedule_id']:
            s.recover_schedule_creation(db,user_id,cid)
        elif c['scheduled_effective_at'] > now:
            op=journal.get('configure_schedule')
            if op:
                eid=_find_event(db,op,'subscription_schedule.updated')
                if eid: s.recover_schedule_configuration(db,user_id,cid,eid)
    elif c['status'] in ('scheduled','awaiting_payment'):
        op=journal.get('release_schedule')
        if op and op['status'] in ('prepared','processing','uncertain'):
            if c['scheduled_effective_at'] > now:
                eid=_find_event(db,op,'subscription_schedule.released')
                if eid: release.recover_release(db,user_id,cid,eid)
        elif c['scheduled_effective_at'] <= now:
            # Reuse verified renewal reconciliation; never grant credits based on price alone.
            remote=worker.retrieve_stripe_subscription(sub['stripe_subscription_id'])
            worker.verify_sandbox_resource(remote)
            s.require(remote.get('id')==sub['stripe_subscription_id'] and worker.get_stripe_object_id(remote.get('customer'))==sub['stripe_customer_id'], 'Subscription ownership mismatch.')
            worker.coordinate_scheduled_renewal(db,c,sub,remote)
    return local_status(db,user_id,cid)


def cancel(db,user_id,cid):
    state=local_status(db,user_id,cid)
    if state['status']!='canceled':
        s.require(state['can_cancel'],'Scheduled change cannot be canceled automatically.')
        release.cancel_scheduled_change(db,user_id,cid)
    return local_status(db,user_id,cid)


def convert(db,user_id,cid,payload):
    """Release and authorize only. Immediate confirm remains a separate explicit POST."""
    result=release.prepare_immediate_conversion(db,user_id,cid,payload)
    # Only fields from the public authorization response; never expose journal or Stripe identifiers.
    keys=('change_id','status','selected_plan_id','change_timing','expected_amount_cents','currency',
          'new_weekly_swipe_limit','authorization_expires_at','scheduled_effective_at')
    public={k:result[k] for k in keys}
    public.update(released_change_id=cid,confirmation_required=result['status']=='pending',payment_action=None)
    return public
