"""Mode-aware release and conversion. Internal service, not an HTTP endpoint.

Release is a durable, one-attempt operation. Conversion creates a separate immediate
payment authorization; the existing immediate confirmation service executes it.
Call transaction-owning entry points with a dedicated session.
"""
import json
from uuid import UUID, uuid5, NAMESPACE_URL

from payment_environment import billing_text as text, STRIPE_LIVEMODE
import stripe
import scheduled_plan_change_service as s
import plan_change_service as plans
import stripe_webhook_worker as w
import checkout

RELEASE_PARAMS = {'preserve_cancel_date': False}
RENEWAL_BUFFER_SECONDS = 300
RELEASE_REASON = 'user_canceled_verified_schedule_release'


def _now(db):
    return db.execute(text('SELECT clock_timestamp()')).scalar_one()


def _operation(db, cid):
    rows = db.execute(text("""SELECT * FROM __BILLING_SCHEMA__.subscription_schedule_operations
        WHERE change_id=:cid AND operation_type='release_schedule' FOR UPDATE"""),
        {'cid': cid}).mappings().all()
    s.require(len(rows) <= 1, 'Ambiguous release journal.')
    return dict(rows[0]) if rows else None


def _context(db, user_id, cid):
    c, sub = s.owned_change(db,user_id,cid)
    now = _now(db)
    s.require(c['status']=='scheduled' and c['stripe_schedule_id']
              and c['stripe_invoice_id'] is None and c['payment_id'] is None
              and sub['status']=='active' and not sub['cancel_at_period_end']
              and sub['plan_id']==c['from_plan_id'] and sub['plan_revision']==c['expected_plan_revision']
              and sub['billing_period_end']==c['expected_billing_period_end']==c['scheduled_effective_at']
              and (c['scheduled_effective_at']-now).total_seconds()>0,
              'Schedule is no longer safely releasable.')
    history = s.get_operation_history(db,user_id,cid)
    created = [o for o in history if o['operation_type']=='create_schedule']
    configured = [o for o in history if o['operation_type']=='configure_schedule']
    s.require(len(created)==len(configured)==1, 'Missing schedule history.')
    for op, kind in ((created[0],'create'),(configured[0],'configure')):
        s.require(op['status']=='succeeded' and op['completed_at'] is not None
                  and op['stripe_schedule_id']==c['stripe_schedule_id']
                  and op['stripe_api_version']==stripe.api_version
                  and op['stripe_idempotency_key']==f'applyjo-schedule-{kind}-{cid}', 'Invalid schedule history.')
    s.require(created[0]['request_params']=={'from_subscription':sub['stripe_subscription_id']}, 'Creation history mismatch.')
    current = w.get_subscription_plan(db,sub['plan_id'])
    price = w.get_stripe_price_id(current)
    params = configured[0]['request_params']
    phases = params.get('phases') or []
    s.require(len(phases)==2, 'Invalid schedule phases.')
    pm = phases[0].get('default_payment_method')
    start = int(sub['billing_period_start'].timestamp()); end = int(sub['billing_period_end'].timestamp())
    common = dict(collection_method='charge_automatically', default_payment_method=pm, proration_behavior='none')
    expected = dict(end_behavior='release',proration_behavior='none',phases=[
        dict(common,start_date=start,end_date=end,items=[dict(price=price,quantity=1)],billing_cycle_anchor='automatic'),
        dict(common,start_date=end,duration=dict(interval='month',interval_count=1),items=[dict(price=c['target_stripe_price_id'],quantity=1)],billing_cycle_anchor='phase_start')])
    s.require(isinstance(pm,str) and pm.startswith('pm_') and params==expected, 'Schedule authorization mismatch.')
    payment = db.execute(text("""SELECT stripe_invoice_id FROM __BILLING_SCHEMA__.payments WHERE subscription_id=:sid
        AND plan_revision=:rev AND status='succeeded' AND financial_verified_at IS NOT NULL
        AND billing_period_start=:start AND billing_period_end=:end"""),
        dict(sid=sub['subscription_id'],rev=sub['plan_revision'],start=sub['billing_period_start'],end=sub['billing_period_end'])).scalar_one_or_none()
    s.require(isinstance(payment,str) and payment.startswith('in_'), 'Current invoice history missing.')
    return dict(change=c,subscription=sub,now=now,stripe_subscription_id=sub['stripe_subscription_id'],
                stripe_customer_id=sub['stripe_customer_id'],current_stripe_price_id=price,
                current_period_start=start,current_period_end=end,default_payment_method=pm,
                params=params,previous_invoice=payment)


def verify_current_subscription(ctx, remote, *, attached):
    w.verify_sandbox_resource(remote)
    oid=w.get_stripe_object_id
    c=ctx['change']; items=remote.get('items') or {}; data=items.get('data') or []
    s.require(remote.get('id')==ctx['stripe_subscription_id'] and oid(remote.get('customer'))==ctx['stripe_customer_id']
              and remote.get('status')=='active' and oid(remote.get('schedule'))==(c['stripe_schedule_id'] if attached else None)
              and remote.get('cancel_at_period_end') is False and remote.get('cancel_at') is None
              and remote.get('pending_update') is None and remote.get('pause_collection') is None
              and remote.get('trial_end') is None and remote.get('collection_method')=='charge_automatically'
              and (remote.get('billing_mode') or {}).get('type')=='classic'
              and oid(remote.get('latest_invoice'))==ctx['previous_invoice']
              and oid(remote.get('default_payment_method'))==ctx['default_payment_method']
              and (remote.get('automatic_tax') or {}).get('enabled') is False
              and not remote.get('discounts') and not remote.get('default_tax_rates')
              and items.get('has_more') is False and len(data)==1, 'Current Stripe subscription mismatch.')
    item=data[0]
    s.require(oid(item.get('price'))==ctx['current_stripe_price_id'] and item.get('quantity')==1
              and item.get('current_period_start')==ctx['current_period_start']
              and item.get('current_period_end')==ctx['current_period_end']
              and not item.get('discounts') and not item.get('tax_rates'), 'Current Stripe price or period mismatch.')
    # Compare billing-relevant settings, not schedule attachment itself.
    return {k:remote.get(k) for k in ('billing_cycle_anchor','billing_mode','collection_method','payment_settings',
        'invoice_settings','automatic_tax','default_payment_method','default_source','metadata','description',
        'billing_thresholds','transfer_data','application_fee_percent','pending_invoice_item_interval','on_behalf_of')} | {'item':item}


def _remote(ctx, attached):
    remote=checkout.stripe_api_call(stripe.Subscription.retrieve,ctx['stripe_subscription_id']).to_dict()
    return verify_current_subscription(ctx,remote,attached=attached)


def verify_released(ctx, schedule, *, started_at, now):
    w.verify_sandbox_resource(schedule)
    oid=w.get_stripe_object_id; when=schedule.get('released_at')
    s.require(schedule.get('object')=='subscription_schedule' and schedule.get('id')==ctx['change']['stripe_schedule_id']
              and schedule.get('status')=='released' and schedule.get('subscription') is None
              and oid(schedule.get('released_subscription'))==ctx['stripe_subscription_id']
              and oid(schedule.get('customer'))==ctx['stripe_customer_id']
              and type(when) is int and int(started_at.timestamp())-2 <= when <= int(now.timestamp())+2
              and when < ctx['current_period_end'], 'Unverified schedule release.')
    return True


def prepare_release(db,user_id,cid):
    s.validate_environment(require_execution=True)
    ctx=_context(db,user_id,cid)
    s.require((ctx['change']['scheduled_effective_at']-ctx['now']).total_seconds()>RENEWAL_BUFFER_SECONDS,
              'Too close to renewal to safely release.')
    s.require(_operation(db,cid) is None,'Release already prepared; recover instead.')
    before=_remote(ctx,True)
    schedule=s.fetch_schedule(ctx['change']['stripe_schedule_id'])
    s.verify_configured_schedule(ctx,schedule,ctx['params'])
    row=db.execute(text("""INSERT INTO __BILLING_SCHEMA__.subscription_schedule_operations
        (change_id,operation_type,status,stripe_idempotency_key,stripe_api_version,stripe_schedule_id,request_params)
        VALUES (:cid,'release_schedule','prepared',:key,:version,:schedule,CAST(:params AS jsonb)) RETURNING *"""),
        dict(cid=cid,key=f'applyjo-schedule-release-{cid}',version=stripe.api_version,
             schedule=ctx['change']['stripe_schedule_id'],params=json.dumps(RELEASE_PARAMS))).mappings().one()
    return dict(row),before,schedule


def _check_operation(ctx,op,cid,states):
    s.require(op is not None and op['status'] in states and op['stripe_schedule_id']==ctx['change']['stripe_schedule_id']
              and op['stripe_api_version']==stripe.api_version and op['stripe_idempotency_key']==f'applyjo-schedule-release-{cid}'
              and op['request_params']==RELEASE_PARAMS and op['completed_at'] is None,'Release journal mismatch.')


def finish_release(db,user_id,cid,schedule):
    """Trusted independently retrieved response only; transaction owned by caller."""
    ctx=_context(db,user_id,cid); op=_operation(db,cid)
    _check_operation(ctx,op,cid,('processing','uncertain'))
    verify_released(ctx,schedule,started_at=op['started_at'],now=ctx['now'])
    _remote(ctx,False)
    changed=db.execute(text("""UPDATE __BILLING_SCHEMA__.subscription_schedule_operations SET status='succeeded',
        completed_at=clock_timestamp(),updated_at=clock_timestamp(),failure_reason=NULL
        WHERE operation_id=:oid AND status IN ('processing','uncertain') RETURNING operation_id"""),
        dict(oid=op['operation_id'])).scalar_one_or_none()
    s.require(changed is not None,'Release operation no longer unresolved.')
    changed=db.execute(text("""UPDATE __BILLING_SCHEMA__.subscription_plan_changes SET status='canceled',canceled_at=clock_timestamp(),
        updated_at=clock_timestamp(),failure_reason=:reason WHERE change_id=:cid AND status='scheduled'
        AND stripe_invoice_id IS NULL AND payment_id IS NULL RETURNING change_id"""),dict(cid=cid,reason=RELEASE_REASON)).scalar_one_or_none()
    s.require(changed is not None,'Unable to cancel released change.')
    return plans.build_plan_change_response(s.owned_change(db,user_id,cid)[0])


def cancel_scheduled_change(db,user_id,cid):
    """Release only a verified configured schedule, or cancel an unused authorization."""
    s.validate_environment(require_execution=True)
    claimed=None
    try:
        c,_=s.owned_change(db,user_id,cid)
        if c['status']=='canceled':
            result=plans.build_plan_change_response(c); db.commit(); return result
        if c['status']=='pending':
            s.require(c['stripe_schedule_id'] is None and c['stripe_invoice_id'] is None and c['payment_id'] is None
                      and c['stripe_operation_key'] is None and not s.get_operation_history(db,user_id,cid),
                      'Authorization has execution history.')
            db.execute(text("""UPDATE __BILLING_SCHEMA__.subscription_plan_changes SET status='canceled',canceled_at=clock_timestamp(),
                updated_at=clock_timestamp(),failure_reason='user_canceled_before_execution' WHERE change_id=:cid AND status='pending'"""),dict(cid=cid))
            result=plans.build_plan_change_response(s.owned_change(db,user_id,cid)[0]); db.commit(); return result
        prepared,before,original=prepare_release(db,user_id,cid)
        db.commit()
        ctx=_context(db,user_id,cid); op=_operation(db,cid)
        _check_operation(ctx,op,cid,('prepared',))
        s.require(op==prepared and op['started_at'] is None,'Prepared release changed.')
        claimed=dict(db.execute(text("""UPDATE __BILLING_SCHEMA__.subscription_schedule_operations SET status='processing',
            started_at=clock_timestamp(),updated_at=clock_timestamp() WHERE operation_id=:oid AND status='prepared' RETURNING *"""),
            dict(oid=op['operation_id'])).mappings().one())
        db.commit()
        ctx=_context(db,user_id,cid); op=_operation(db,cid)
        _check_operation(ctx,op,cid,('processing',))
        s.require(op==claimed and _remote(ctx,True)==before,'Subscription changed before release.')
        resource=checkout.stripe_api_call(stripe.SubscriptionSchedule.retrieve,op['stripe_schedule_id'])
        current=resource.to_dict()
        s.verify_configured_schedule(ctx,current,ctx['params'])
        s.require(current==original,'Schedule changed before release.')
        now=_now(db)
        s.require(-2 <= (now-op['started_at']).total_seconds() <= 60
                  and (ctx['change']['scheduled_effective_at']-now).total_seconds()>RENEWAL_BUFFER_SECONDS,'Release window expired.')
        s.validate_environment(require_execution=True)
        response=checkout.stripe_api_call(resource.release,**op['request_params'],idempotency_key=op['stripe_idempotency_key']).to_dict()
        verify_released(ctx,response,started_at=op['started_at'],now=_now(db))
        actual=s.fetch_schedule(op['stripe_schedule_id'])
        s.require(_remote(ctx,False)==before,'Current subscription changed during release.')
        result=finish_release(db,user_id,cid,actual)
        db.commit(); return result
    except Exception:
        db.rollback()
        if claimed is not None:
            try:
                s.owned_change(db,user_id,cid)
                db.execute(text("""UPDATE __BILLING_SCHEMA__.subscription_schedule_operations SET status='uncertain',
                    failure_reason='stripe_release_unverified',updated_at=clock_timestamp()
                    WHERE operation_id=:oid AND status='processing'"""),dict(oid=claimed['operation_id']))
                db.commit()
            except Exception:
                db.rollback()
        raise


def recover_release(db,user_id,cid,event_id):
    """Read-only Stripe calls. Caller commits/rolls back. Never reissues release."""
    s.validate_environment()
    c,_=s.owned_change(db,user_id,cid)
    if c['status']=='canceled': return False
    ctx=_context(db,user_id,cid); op=_operation(db,cid)
    if not op or op['status'] not in ('processing','uncertain') or not op['started_at']: return False
    _check_operation(ctx,op,cid,('processing','uncertain'))
    age=(ctx['now']-op['started_at']).total_seconds()
    if not 60 <= age < 29*86400: return False
    s.require(isinstance(event_id,str) and event_id.startswith('evt_'),'Invalid event ID.')
    event=checkout.stripe_api_call(stripe.Event.retrieve,event_id).to_dict()
    req=event.get('request') or {}; created=event.get('created'); low=int(op['started_at'].timestamp())-2
    if not (event.get('id')==event_id and event.get('object')=='event' and event.get('livemode') is STRIPE_LIVEMODE
            and not event.get('account') and event.get('type')=='subscription_schedule.released'
            and event.get('api_version')==op['stripe_api_version'] and isinstance(req,dict)
            and req.get('idempotency_key')==op['stripe_idempotency_key'] and isinstance(req.get('id'),str)
            and req['id'].startswith('req_') and type(created) is int
            and low<=created<=min(low+600,int(ctx['now'].timestamp()))): return False
    verify_released(ctx,(event.get('data') or {}).get('object') or {},started_at=op['started_at'],now=ctx['now'])
    finish_release(db,user_id,cid,s.fetch_schedule(op['stripe_schedule_id']))
    return True


def _validate_conversion(c,payload):
    s.require(payload.change_timing=='immediate' and payload.selected_plan_id==UUID(str(c['to_plan_id']))
              and payload.expected_plan_revision==c['expected_plan_revision']
              and payload.expected_billing_period_end==c['expected_billing_period_end']
              and payload.expected_amount_cents==c['expected_amount_cents'] and payload.expected_currency==c['currency']
              and payload.expected_weekly_swipe_limit==c['new_weekly_swipe_limit']
              and payload.idempotency_key!=c['idempotency_key'],'Conversion authorization mismatch.')


def _validate_conversion_preview(db,user_id,c,payload):
    _validate_conversion(c,payload)
    preview=plans.preview_plan_change(db,user_id,plans.PlanChangePreviewRequest(selected_plan_id=payload.selected_plan_id,change_timing='immediate'))
    s.require(preview['expected_plan_revision']==payload.expected_plan_revision
              and preview['expected_billing_period_end']==payload.expected_billing_period_end
              and preview['amount_due_today_cents']==payload.expected_amount_cents
              and preview['currency']==payload.expected_currency
              and preview['new_weekly_swipe_limit']==payload.expected_weekly_swipe_limit
              and preview['target_stripe_price_id']==c['target_stripe_price_id'], 'Immediate quote changed.')
    pending=preview['pending_change']
    s.require(pending is None or pending['change_id']==c['change_id'],'Another plan change is pending.')


def conversion_key(cid, client_key):
    return uuid5(NAMESPACE_URL, f'applyjo:scheduled-conversion:{cid}:{client_key}')


def prepare_immediate_conversion(db,user_id,cid,payload):
    """Fresh explicit immediate consent, then verified release, then new authorization.

    This does NOT charge. Client must confirm the returned immediate change ID
    through the existing immediate confirmation flow. If release succeeds but
    authorization fails, the old plan remains active and no schedule is recreated.
    """
    s.validate_environment(require_execution=True)
    try:
        c,sub=s.owned_change(db,user_id,cid)
        _validate_conversion(c,payload)
        payload=payload.model_copy(update={'idempotency_key':conversion_key(cid,payload.idempotency_key)})
        s.require(c['status'] in ('scheduled','canceled'),'Schedule is not convertible.')
        if c['status']=='canceled':
            s.require(c['failure_reason']==RELEASE_REASON,'No verified release for conversion.')
            op=_operation(db,cid)
            s.require(op is not None and op['status']=='succeeded','Verified release journal missing.')
            # Existing exact immediate authorization can be returned even after activation.
            existing=db.execute(text("""SELECT * FROM __BILLING_SCHEMA__.subscription_plan_changes WHERE subscription_id=:sid
                AND idempotency_key=:key FOR UPDATE"""),dict(sid=sub['subscription_id'],key=payload.idempotency_key)).mappings().one_or_none()
            if existing is not None:
                s.require(existing['change_timing']=='immediate','Conversion key already used.')
                result=plans.authorize_plan_change(db,user_id,payload); db.commit(); return {**result, 'released_change_id':cid, 'confirmation_required':result['status']=='pending'}
        _validate_conversion_preview(db,user_id,c,payload)
        # Reject key collisions before removing a schedule.
        collision=db.execute(text("""SELECT count(*) FROM __BILLING_SCHEMA__.subscription_plan_changes WHERE subscription_id=:sid AND idempotency_key=:key"""),
            dict(sid=sub['subscription_id'],key=payload.idempotency_key)).scalar_one()
        s.require(collision==0,'Conversion idempotency key already used.')
        if c['status']=='scheduled':
            cancel_scheduled_change(db,user_id,cid)
        c,sub=s.owned_change(db,user_id,cid)
        s.require(c['status']=='canceled' and c['failure_reason']==RELEASE_REASON,'Verified schedule release required.')
        _validate_conversion_preview(db,user_id,c,payload)
        result=plans.authorize_plan_change(db,user_id,payload)
        db.commit(); return result
    except Exception:
        db.rollback(); raise
