"""Mode-aware immediate plan changes: owned status, evidence-based recovery and SCA.
No Stripe mutation in this module; only the existing prepared executor can charge.
"""
import os
from fastapi import HTTPException
from payment_environment import billing_text as text, STRIPE_LIVEMODE
import stripe
import checkout
import plan_change_service as service
import stripe_webhook_worker as worker


def owned_change(db, user_id, change_id):
    checkout.validate_checkout_environment()
    service.get_plan_change_schema()
    worker.lock_checkout_user(db=db, user_id=user_id)
    sub = db.execute(text('''SELECT s.* FROM __BILLING_SCHEMA__.user_subscriptions s
        JOIN __BILLING_SCHEMA__.subscription_plan_changes c ON c.subscription_id=s.subscription_id
        WHERE c.change_id=:cid AND s.user_id=:uid FOR UPDATE OF s'''),
        dict(cid=change_id,uid=user_id)).mappings().one_or_none()
    if sub is None:
        raise HTTPException(404, 'Plan change not found.')
    c = db.execute(text('''SELECT * FROM __BILLING_SCHEMA__.subscription_plan_changes
        WHERE change_id=:cid AND subscription_id=:sid FOR UPDATE'''),
        dict(cid=change_id,sid=sub['subscription_id'])).mappings().one()
    if c['change_timing'] != 'immediate':
        raise HTTPException(409, 'Not an immediate plan change.')
    return dict(c),dict(sub)


def public_state(c, sub, now):
    status = c['status']
    expired = status == 'pending' and c['authorization_expires_at'] <= now
    return dict(change_id=c['change_id'], status=status,
                authorization_expired=expired,
                expected_amount_cents=c['expected_amount_cents'], currency=c['currency'],
                new_weekly_swipe_limit=c['new_weekly_swipe_limit'],
                plan_revision=sub['plan_revision'],
                requires_recovery=status=='processing' and not c['stripe_invoice_id'],
                requires_reconciliation=status=='awaiting_payment',
                can_retry=False, can_confirm=status=='pending' and not expired and os.getenv(
                    'STRIPE_PLAN_CHANGE_EXECUTION_ENABLED',"true").lower()=='true',
                can_cancel=status=='pending' and not expired, payment_action=None)


def local_status(db,user_id,change_id):
    c,s=owned_change(db,user_id,change_id)
    return public_state(c,s,db.execute(text('SELECT clock_timestamp()')).scalar_one())


def match_event(event, c, s, latest, low, high):
    """Only an authoritative invoice.created event for the exact request qualifies."""
    req=event.get('request') or {}
    obj=(event.get('data') or {}).get('object') or {}
    created=event.get('created')
    return (event.get('livemode') is STRIPE_LIVEMODE and event.get('type')=='invoice.created'
            and event.get('api_version')==c['stripe_api_version']
            and event.get('object')=='event' and not event.get('account')
            and isinstance(event.get('id'),str) and event['id'].startswith('evt_')
            and isinstance(req,dict) and req.get('idempotency_key')==c['stripe_operation_key']
            and isinstance(req.get('id'),str) and req['id'].startswith('req_')
            and type(created) is int and low<=created<=high
            and obj.get('object')=='invoice' and obj.get('livemode') is STRIPE_LIVEMODE
            and obj.get('id')==latest and obj.get('billing_reason')=='subscription_update'
            and worker.get_invoice_subscription_id(obj)==s['stripe_subscription_id']
            and worker.get_stripe_object_id(obj.get('customer'))==s['stripe_customer_id'])


def recover_association(db,user_id,c,s,expected_invoice_id=None):
    """Bounded read-only Stripe search. No matching proof means no automatic binding."""
    if c['status']!='processing' or c['stripe_invoice_id'] is not None:
        return False
    if (c['stripe_operation_key']!=f"applyjo-plan-change-{c['change_id']}"
        or c['stripe_api_version']!=stripe.api_version or not c['stripe_operation_started_at']
        or not c['stripe_previous_invoice_id']):
        return False
    now=db.execute(text('SELECT clock_timestamp()')).scalar_one()
    age=(now-c['stripe_operation_started_at']).total_seconds()
    # Avoid searching an operation which may still be executing; Stripe event retention is limited.
    if not 60<=age<29*86400:
        return False
    remote=worker.retrieve_stripe_subscription(s['stripe_subscription_id'])
    worker.verify_sandbox_resource(remote)
    if remote.get('id')!=s['stripe_subscription_id'] or worker.get_stripe_object_id(remote.get('customer'))!=s['stripe_customer_id']:
        raise HTTPException(409,'Subscription ownership mismatch.')
    latest=worker.get_stripe_object_id(remote.get('latest_invoice'))
    if (not isinstance(latest,str) or not latest.startswith('in_') or latest==c['stripe_previous_invoice_id']
        or (expected_invoice_id is not None and latest!=expected_invoice_id)):
        return False
    low=int(c['stripe_operation_started_at'].timestamp())
    # Initial mutation is allowed only within 60 seconds, but events may arrive later.
    high=int(now.timestamp())
    # Search a limited creation window. If proof is absent, preserve manual recovery state.
    high=min(high,low+600)
    params=dict(type='invoice.created',created=dict(gte=low,lte=high),limit=100)
    matches=[]
    for _ in range(5):
        page=checkout.stripe_api_call(stripe.Event.list,**params).to_dict()
        data=page.get('data') or []
        for e in data:
            req=e.get('request') or {}
            if isinstance(req,dict) and req.get('idempotency_key')==c['stripe_operation_key']:
                # Any other event carrying this key in the invoice.created search is ambiguous.
                if not match_event(e,c,s,latest,low,high):
                    return False
                matches.append(e)
        if page.get('has_more') is False:
            break
        if page.get('has_more') is not True or not data or not data[-1].get('id'):
            return False
        params['starting_after']=data[-1]['id']
    else:
        return False
    if len(matches)!=1:
        return False
    # Reuse existing authoritative invoice/price/period verification and DB association.
    # An uncollectible or changed latest invoice remains manual review.
    service.record_plan_change_stripe_result(db,user_id,dict(change_id=c['change_id'],
        stripe_subscription_id=s['stripe_subscription_id'],stripe_operation_key=c['stripe_operation_key'],
        stripe_invoice_id=latest,stripe_subscription=remote))
    return True


def verify_pending_update(db,c,remote):
    """Only the exact authorized pending item can be paid or offered for authentication."""
    pending=remote.get('pending_update') or {}
    now=db.execute(text('SELECT clock_timestamp()')).scalar_one()
    expires=pending.get('expires_at')
    items=pending.get('subscription_items') or []
    stored=c['stripe_request_params']['items'][0]
    if (worker.get_stripe_object_id(remote.get('latest_invoice'))!=c['stripe_invoice_id']
        or remote.get('cancel_at_period_end') is not False or remote.get('cancel_at') is not None
        or type(expires) is not int or expires<=int(now.timestamp())
        or not isinstance(items,list) or len(items)!=1
        or items[0].get('id')!=stored['id']
        or worker.get_stripe_object_id(items[0].get('price'))!=stored['price']
        or items[0].get('quantity')!=1):
        raise HTTPException(409,'Pending Stripe update requires review.')
    return expires


def payment_action(db,c,s,invoice):
    """Expose an existing intent secret only for the authenticated, verified open invoice.
    Never create a PaymentIntent, confirm it, or charge a card here.
    """
    if os.getenv('STRIPE_PLAN_CHANGE_EXECUTION_ENABLED',"true").lower()!='true':
        return {'type':'disabled'}
    if c['stripe_api_version']!=stripe.api_version or not c['stripe_request_params']:
        raise HTTPException(409,'Payment operation requires review.')
    verified=worker.verify_plan_change_invoice(db=db,change_id=c['change_id'],stripe_invoice_id=c['stripe_invoice_id'])
    if verified['paid'] or verified['invoice'].get('status')!='open':
        return {'type':'wait'}
    invoice=verified['invoice']
    remote=verified['ownership']['subscription']
    expires=verify_pending_update(db,c,remote)
    amount=c['expected_amount_cents']
    if (invoice.get('amount_paid')!=0 or invoice.get('amount_remaining')!=amount
        or invoice.get('total')!=amount or invoice.get('currency')!=c['currency']):
        raise HTTPException(409,'Invoice payment amount requires review.')
    page=checkout.stripe_api_call(stripe.InvoicePayment.list,invoice=c['stripe_invoice_id'],limit=100).to_dict()
    rows=page.get('data') or []
    if page.get('has_more') is not False or len(rows)!=1:
        raise HTTPException(409,'Invoice payment requires review.')
    p=rows[0]
    worker.verify_sandbox_resource(p)
    if (worker.get_stripe_object_id(p.get('invoice'))!=c['stripe_invoice_id']
        or p.get('status')!='open' or p.get('currency')!=c['currency']
        or p.get('is_default') is not True or not str(p.get('id','')).startswith('inpay_')
        or p.get('amount_requested')!=amount or p.get('amount_paid') not in (None,0)):
        raise HTTPException(409,'Invoice payment identity mismatch.')
    ref=p.get('payment') or {}
    pi_id=worker.get_stripe_object_id(ref.get('payment_intent'))
    if ref.get('type')!='payment_intent' or not isinstance(pi_id,str) or not pi_id.startswith('pi_'):
        raise HTTPException(409,'Unsupported invoice payment.')
    intent=checkout.stripe_api_call(stripe.PaymentIntent.retrieve,pi_id).to_dict()
    worker.verify_sandbox_resource(intent)
    if (intent.get('id')!=pi_id or worker.get_stripe_object_id(intent.get('customer'))!=s['stripe_customer_id']
        or intent.get('amount')!=amount or intent.get('currency')!=c['currency']
        or intent.get('capture_method') not in ('automatic','automatic_async')
        or not {'card', 'link'}.intersection(intent.get('payment_method_types') or [])):
        raise HTTPException(409,'PaymentIntent verification failed.')
    state=intent.get('status')
    if state=='requires_action':
        if intent.get('amount_received')!=0 or not str(worker.get_stripe_object_id(intent.get('payment_method')) or '').startswith('pm_'):
            raise HTTPException(409,'Partial payment requires review.')
        secret=intent.get('client_secret')
        if not isinstance(secret,str) or not secret.startswith(pi_id+'_secret_'):
            raise HTTPException(409,'Payment authentication unavailable.')
        return dict(type='authenticate',client_secret=secret,expires_at=expires)
    if state=='requires_payment_method':
        # No automatic retries or replacement payment methods in this patch.
        return dict(type='payment_method_required',expires_at=expires)
    if state in ('processing','requires_confirmation','succeeded'):
        return dict(type='wait',expires_at=expires)
    raise HTTPException(409,'PaymentIntent state requires review.')


def refresh_status(db,user_id,change_id):
    """Explicit POST: may reconcile an existing payment; never initiate another charge."""
    c,s=owned_change(db,user_id,change_id)
    if c['status']=='pending' and c['authorization_expires_at']<=db.execute(text('SELECT clock_timestamp()')).scalar_one():
        service.expire_unused_plan_change_authorizations(db, s['subscription_id'])
        c,s=owned_change(db,user_id,change_id)
    if c['status']=='processing' and not c['stripe_invoice_id']:
        if recover_association(db,user_id,c,s):
            c,s=owned_change(db,user_id,change_id)
    if c['status'] in ('processing','awaiting_payment') and c['stripe_invoice_id']:
        inv=worker.retrieve_stripe_invoice(c['stripe_invoice_id'])
        worker.verify_sandbox_resource(inv)
        if (inv.get('id')!=c['stripe_invoice_id'] or worker.get_invoice_subscription_id(inv)!=s['stripe_subscription_id']
            or worker.get_stripe_object_id(inv.get('customer'))!=s['stripe_customer_id']
            or inv.get('billing_reason')!='subscription_update'):
            raise HTTPException(409,'Invoice ownership mismatch.')
        if inv.get('status') in ('paid','void'):
            result=worker.reconcile_plan_change_invoice(db=db,change_id=change_id,stripe_invoice_id=c['stripe_invoice_id'])
            c,s=owned_change(db,user_id,change_id)
            state=public_state(c,s,db.execute(text('SELECT clock_timestamp()')).scalar_one())
            state['requires_recovery']=bool(result.get('requires_recovery'))
            return state
        state=public_state(c,s,db.execute(text('SELECT clock_timestamp()')).scalar_one())
        if inv.get('status')=='open':
            state['payment_action']=payment_action(db,c,s,inv)
            state['requires_reconciliation']=False
        else:
            state['requires_recovery']=True
        return state
    return public_state(c,s,db.execute(text('SELECT clock_timestamp()')).scalar_one())


def recheck_prepared_operation(db,user_id,operation):
    """Re-lock committed operation, verify financial and Stripe snapshot again.
    Caller retains locks through the one initial Stripe request and invoice association.
    The initial operation row must already be committed by the caller.
    """
    from subscription_service import is_subscription_eligible, has_unresolved_mode_financial_events
    c,s=owned_change(db,user_id,operation['change_id'])
    now=db.execute(text('SELECT clock_timestamp()')).scalar_one()
    if (c['status']!='processing' or c['stripe_invoice_id'] is not None
        or c['stripe_operation_completed_at'] is not None
        or c['authorization_expires_at']<=now or c['expected_billing_period_end']<=now
        or not 0<=(now-c['stripe_operation_started_at']).total_seconds()<=60
        or s['subscription_id']!=operation['subscription_id']
        or s['stripe_subscription_id']!=operation['stripe_subscription_id']
        or s['plan_id']!=c['from_plan_id'] or s['plan_revision']!=c['expected_plan_revision']
        or s['billing_period_end']!=c['expected_billing_period_end']
        or s['cancel_at_period_end'] or not is_subscription_eligible(s,now)):
        raise HTTPException(409,'Prepared operation is no longer eligible; recovery required.')
    for key in ('stripe_operation_key','stripe_request_params','stripe_api_version',
                'stripe_previous_invoice_id','stripe_operation_started_at'):
        if c[key]!=operation[key]:
            raise HTTPException(409,'Prepared operation changed; recovery required.')
    # Verify old revision coverage without the intentional processing-state credit freeze.
    funded=db.execute(text('''SELECT EXISTS (SELECT 1 FROM __BILLING_SCHEMA__.payments p
        WHERE p.subscription_id=:sid AND p.plan_revision=:rev AND p.status='succeeded'
        AND p.financial_access_blocked=false AND p.financial_verified_at IS NOT NULL
        AND p.refunded_amount_cents=0 AND p.paid_at IS NOT NULL AND p.paid_at<=:now
        AND p.stripe_payment_intent_id IS NOT NULL AND p.stripe_charge_id IS NOT NULL
        AND p.billing_period_start<=:now AND p.billing_period_end>:now)'''),
        dict(sid=s['subscription_id'],rev=s['plan_revision'],now=now)).scalar_one()
    if not funded or has_unresolved_mode_financial_events(db,s['subscription_id']):
        raise HTTPException(409,'Financial eligibility changed; recovery required.')
    target=db.execute(text('''SELECT plan_id,plan_name,stripe_price_id,price_cents,currency,billing_interval,weekly_swipe_limit
        FROM public.subscription_plans WHERE plan_id=:pid AND is_active=true FOR SHARE'''),
        dict(pid=c['to_plan_id'])).mappings().one_or_none()
    if (target is None or target['price_cents']!=c['expected_amount_cents'] or target['currency']!=c['currency']
        or target['billing_interval']!='month' or target['weekly_swipe_limit']!=c['new_weekly_swipe_limit']
        or checkout.get_stripe_price_id(target)!=c['target_stripe_price_id']):
        raise HTTPException(409,'Authorized price changed; recovery required.')
    configuration=service.verify_stripe_plan_change_configuration(db,user_id,c['change_id'],
        _prepared_validation=dict(change=c,subscription=s,target_plan=dict(target)))
    for key in ('stripe_subscription_id','stripe_request_params','stripe_previous_invoice_id','stripe_api_version'):
        if configuration[key]!=operation[key]:
            raise HTTPException(409,'Stripe configuration changed; recovery required.')
    quote=service.verify_plan_change_invoice_preview(db,user_id,c['change_id'],_configuration=configuration)
    if (quote['invoice_preview']['amount_due_cents']!=c['expected_amount_cents']
        or quote['invoice_preview']['currency']!=c['currency']):
        raise HTTPException(409,'Invoice preview changed; recovery required.')
    now=db.execute(text('SELECT clock_timestamp()')).scalar_one()
    if (not 0<=(now-quote['invoice_preview']['verified_at']).total_seconds()<=60
        or now>=c['authorization_expires_at'] or now>=c['expected_billing_period_end']
        or not 0<=(now-c['stripe_operation_started_at']).total_seconds()<=60
        or not is_subscription_eligible(s,now)
        or has_unresolved_mode_financial_events(db,s['subscription_id'])):
        raise HTTPException(409,'Prepared operation expired or financial state changed; recovery required.')
    return {**operation,'authorization_expires_at':c['authorization_expires_at'],
            'expected_billing_period_end':c['expected_billing_period_end']}


def recover_invoice_for_webhook(db,invoice):
    """Only look for proof on a known unassociated immediate operation."""
    subid=worker.get_invoice_subscription_id(invoice)
    if not subid:
        return False
    candidate=db.execute(text('''SELECT c.change_id,s.user_id FROM __BILLING_SCHEMA__.subscription_plan_changes c
        JOIN __BILLING_SCHEMA__.user_subscriptions s ON s.subscription_id=c.subscription_id
        WHERE s.stripe_subscription_id=:sub AND s.stripe_customer_id=:customer
        AND c.change_timing='immediate' AND c.status='processing' AND c.stripe_invoice_id IS NULL'''),
        dict(sub=subid,customer=worker.get_stripe_object_id(invoice.get('customer')))).mappings().one_or_none()
    if candidate is None:
        return False
    c,s=owned_change(db,candidate['user_id'],candidate['change_id'])
    # If a concurrent request bound it while the account lock was awaited, route that invoice.
    if c['stripe_invoice_id'] is not None:
        return c['stripe_invoice_id']==invoice.get('id')
    if not recover_association(db,candidate['user_id'],c,s,expected_invoice_id=invoice.get('id')):
        return False
    c,_=owned_change(db,candidate['user_id'],candidate['change_id'])
    return c['stripe_invoice_id']==invoice.get('id')


def cancel_unused_authorization(db,user_id,change_id):
    """Cancel only a never-executed authorization. Never void a Stripe invoice here."""
    c,s=owned_change(db,user_id,change_id)
    if c['status']=='canceled':
        return public_state(c,s,db.execute(text('SELECT clock_timestamp()')).scalar_one())
    if c['status']!='pending' or any(c[k] is not None for k in (
        'stripe_operation_key','stripe_request_params','stripe_invoice_id','stripe_operation_started_at')):
        raise HTTPException(409,'Payment may already have been initiated; refresh its status instead.')
    db.execute(text("""UPDATE __BILLING_SCHEMA__.subscription_plan_changes SET status='canceled',
        canceled_at=clock_timestamp(),updated_at=clock_timestamp(),failure_reason='user_canceled_before_execution'
        WHERE change_id=:cid AND status='pending' AND stripe_operation_key IS NULL AND stripe_invoice_id IS NULL"""),
        dict(cid=change_id))
    return local_status(db,user_id,change_id)
