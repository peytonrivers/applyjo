"""Read-only catalogue and privilege audit. Run with the backend DATABASE_URL."""
from collections import defaultdict
import re
from sqlalchemy import text
from database.database import engine
from payment_environment import BILLING_TABLES, billing_schema_issues

SHARED = {
    'checkout_authorizations': 'authorization_id user_id livemode status created_at expires_at closed_at updated_at',
    'checkout_creation_attempts': 'attempt_id user_id authorization_id plan_id livemode request_params created_at',
    'checkout_sessions': 'checkout_id stripe_session_id authorization_id user_id plan_id status payment_status livemode created_at expires_at completed_at updated_at',
    'stripe_webhook_events': 'stripe_event_id event_type stripe_object_id financial_charge_id livemode api_version event_created_at received_at processed_at status attempt_count next_attempt_at last_error',
    'account_routing_requests': 'token_hash current_destination goal_destination selected_plan_id expires_at',
    'subscription_plans': 'plan_id plan_name price_cents currency billing_interval stripe_price_id weekly_swipe_limit is_active',
    'users': 'user_id signup_complete',
    'user_jobs': 'user_id',
    'application_queue': 'user_id',
}

def main():
    failures, review = [], []
    tables = sorted(set(BILLING_TABLES) | set(SHARED))
    with engine.connect() as c, c.begin():
        c.execute(text('SET TRANSACTION READ ONLY'))
        c.execute(text("SET LOCAL statement_timeout = '30s'"))
        failures.extend(billing_schema_issues(c))
        def q(sql, **params):
            return c.execute(text(sql), params).mappings().all()
        rows = q('''SELECT n.nspname AS s, t.relname AS t, t.oid, t.relrowsecurity AS rls,
            t.relforcerowsecurity AS force_rls, pg_get_userbyid(t.relowner) AS owner,
            has_schema_privilege(n.oid,'USAGE') AS schema_usage,
            has_table_privilege(t.oid,'SELECT') AS sel,
            has_table_privilege(t.oid,'INSERT') AS ins,
            has_table_privilege(t.oid,'UPDATE') AS upd,
            has_table_privilege(t.oid,'DELETE') AS del,
            row_security_active(t.oid) AS rls_active
            FROM pg_class t JOIN pg_namespace n ON n.oid=t.relnamespace
            WHERE n.nspname IN ('public','sandbox') AND t.relname=ANY(:tables)
            AND t.relkind IN ('r','p')''', tables=tables)
        by = {(r['s'],r['t']):r for r in rows}
        role = q('SELECT current_user AS role')[0]['role']
        print('DATABASE ROLE:', role)
        print('\nTABLE ACCESS (effective privileges, not row visibility)')
        for t in tables:
            r=by.get(('public',t))
            if not r:
                failures.append('Missing production table public.'+t); continue
            required = ('sel',) if t in ('users','subscription_plans') else ('sel','ins','upd')
            if t == 'application_queue': required += ('del',)
            for p in required:
                if not r[p]: failures.append(f'Backend role lacks {p} on public.{t}')
            if not r['schema_usage']: failures.append('Backend role lacks public schema USAGE')
            if r['rls_active']: review.append(f'RLS applies to backend on public.{t}; exercise real service-role access')
            print(f"  public.{t}: RLS={r['rls']} active_for_backend={r['rls_active']} SELECT={r['sel']} INSERT={r['ins']} UPDATE={r['upd']} DELETE={r['del']}")
            if t in BILLING_TABLES and not r['rls']: review.append('RLS disabled on public.'+t)
        cols=q('''SELECT n.nspname AS s,t.relname AS t,a.attname AS col,
            pg_get_expr(d.adbin,d.adrelid) AS def
            FROM pg_class t JOIN pg_namespace n ON n.oid=t.relnamespace
            JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum>0 AND NOT a.attisdropped
            LEFT JOIN pg_attrdef d ON d.adrelid=t.oid AND d.adnum=a.attnum
            WHERE n.nspname IN ('public','sandbox') AND t.relname=ANY(:tables)''',tables=tables)
        colmap={(r['s'],r['t'],r['col']):r['def'] for r in cols}
        for t, names in SHARED.items():
            for name in names.split():
                if ('public',t,name) not in colmap: failures.append(f'Missing shared column public.{t}.{name}')
        def norm(s): return ' '.join((s or '').split())
        for (s,t,col), val in colmap.items():
            if s=='public' and re.search(r'\bsandbox\s*\.',val or '',re.I): failures.append(f'Sandbox reference in public.{t}.{col} default')
            if s=='sandbox' and t in BILLING_TABLES and ('public',t,col) in colmap:
                if norm((val or '').replace('sandbox.','public.')) != norm(colmap['public',t,col]): review.append(f'Default expression differs: {t}.{col}')
        triggers=q('''SELECT n.nspname AS s,t.relname AS t,g.tgname AS name,g.tgenabled AS enabled,
            pg_get_triggerdef(g.oid) AS def, pn.nspname AS fn_schema,p.proname AS fn,
            pg_get_functiondef(p.oid) AS body, p.prosecdef AS security_definer, p.proconfig AS config,
            has_function_privilege(p.oid,'EXECUTE') AS executable
            FROM pg_trigger g JOIN pg_class t ON t.oid=g.tgrelid JOIN pg_namespace n ON n.oid=t.relnamespace
            JOIN pg_proc p ON p.oid=g.tgfoid JOIN pg_namespace pn ON pn.oid=p.pronamespace
            WHERE NOT g.tgisinternal AND n.nspname IN ('public','sandbox') AND t.relname=ANY(:tables)''',tables=tables)
        print('\nUSER-DEFINED TRIGGERS')
        prod={(r['t'],norm(r['def'])):r for r in triggers if r['s']=='public'}
        for r in triggers:
            print(f"  {r['s']}.{r['t']}.{r['name']} -> {r['fn_schema']}.{r['fn']} ({r['enabled']})")
            if r['s']=='sandbox' and r['t'] in BILLING_TABLES:
                peer=prod.get((r['t'],norm(r['def'].replace('sandbox.','public.'))))
                if not peer: review.append(f'No exact production trigger match for sandbox.{r["t"]}.{r["name"]}')
                elif peer['enabled']!=r['enabled'] or norm(peer['body'])!=norm(r['body'].replace('sandbox.','public.')): review.append(f'Trigger behavior differs for {r["t"]}.{r["name"]}')
            if r['s']=='public':
                if r['fn_schema']=='sandbox' or re.search(r'\bsandbox\s*\.',r['body'],re.I): review.append(f'Production trigger references sandbox: {r["t"]}.{r["name"]}')
                if r['enabled']=='D': review.append(f'Disabled production trigger {r["t"]}.{r["name"]}')
                if r['security_definer'] and not any(x.startswith('search_path=') for x in (r['config'] or [])): review.append(f'SECURITY DEFINER trigger without explicit search_path: {r["fn"]}')
        if not triggers: print('  No user-defined triggers found on scoped tables.')
        routines=q('''SELECT n.nspname AS s,p.proname AS name,pg_get_function_identity_arguments(p.oid) AS args,
            pg_get_functiondef(p.oid) AS def,p.prosecdef AS sd,p.proconfig AS config,
            has_function_privilege(p.oid,'EXECUTE') AS executable
            FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
            WHERE n.nspname IN ('public','sandbox') AND p.prokind IN ('f','p')
            AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid='pg_proc'::regclass AND d.objid=p.oid AND d.deptype='e')''')
        print('\nBILLING-RELATED ROUTINES (heuristic match)')
        pattern=re.compile(r'\b(?:'+'|'.join(map(re.escape,sorted(set(BILLING_TABLES)|set(SHARED)-{'users'})))+r')\b',re.I)
        pr={(r['name'],r['args']):r for r in routines if r['s']=='public'}
        for r in routines:
            if not pattern.search(r['def']): continue
            ident=f"{r['s']}.{r['name']}({r['args']})"
            print(f"  {ident}: executable={r['executable']} security_definer={r['sd']}")
            if r['s']=='sandbox':
                peer=pr.get((r['name'],r['args'].replace('sandbox.','public.')))
                if not peer: review.append('Sandbox routine without same-signature production counterpart: '+ident)
                elif norm(peer['def'])!=norm(r['def'].replace('sandbox.','public.')): review.append('Routine definitions differ: '+ident)
            elif re.search(r'\bsandbox\s*\.',r['def'],re.I): review.append('Public routine references sandbox (may be intentional): '+ident)
        policies=q('''SELECT schemaname AS s,tablename AS t,policyname,roles,cmd,permissive,qual,with_check
            FROM pg_policies WHERE schemaname IN ('public','sandbox') AND tablename=ANY(:tables)''',tables=tables)
        print('\nRLS POLICIES (names, roles and commands only)')
        for r in policies:
            print(f"  {r['s']}.{r['t']}: {r['policyname']} roles={r['roles']} command={r['cmd']}")
            if r['s']=='public' and r['t'] in BILLING_TABLES and any(x in ('public','anon','authenticated') for x in r['roles']) and r['cmd'] in ('ALL','INSERT','UPDATE','DELETE'): review.append(f'Client-write RLS policy requires review: {r["t"]}.{r["policyname"]}')
        if not policies: print('  No policies found on scoped tables.')
        grants=q('''SELECT t.relname AS t,r.rolname AS role,
            has_table_privilege(r.oid,t.oid,'SELECT') AS sel,
            has_table_privilege(r.oid,t.oid,'INSERT') AS ins,
            has_table_privilege(r.oid,t.oid,'UPDATE') AS upd,
            has_table_privilege(r.oid,t.oid,'DELETE') AS del
            FROM pg_class t JOIN pg_namespace n ON n.oid=t.relnamespace
            CROSS JOIN pg_roles r WHERE n.nspname='public' AND t.relname=ANY(:tables)
            AND r.rolname IN ('anon','authenticated','service_role')''',tables=list(BILLING_TABLES)+['checkout_sessions','checkout_authorizations','checkout_creation_attempts','stripe_webhook_events','account_routing_requests'])
        print('\nCLIENT/ SERVICE ROLE TABLE GRANTS (before RLS)')
        for r in grants:
            print(f"  {r['role']} public.{r['t']}: SELECT={r['sel']} INSERT={r['ins']} UPDATE={r['upd']} DELETE={r['del']}")
            if r['role'] in ('anon','authenticated') and (r['ins'] or r['upd'] or r['del']):
                msg=f'Client has raw write grant on public.{r["t"]}: {r["role"]}'
                if not by['public',r['t']]['rls']: failures.append(msg+' with RLS disabled')
                else: review.append(msg+'; inspect applicable policies')
        print('\nSUMMARY')
        for msg in sorted(set(failures)): print('FAIL:',msg)
        for msg in sorted(set(review)): print('REVIEW:',msg)
        print(f'{len(set(failures))} failures; {len(set(review))} items requiring review.')
        print('No data rows changed; no Stripe requests submitted.')
        print('Catalogue audit only; does not prove runtime permissions under every RLS policy, webhook delivery, or payment behavior.')
    return 1 if failures else 0

if __name__=='__main__':
    raise SystemExit(main())
