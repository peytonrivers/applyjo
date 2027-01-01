"""One process-wide Stripe environment; never derive billing schema from user input."""
import os
from functools import lru_cache
from dotenv import load_dotenv
from sqlalchemy import text as sql_text

load_dotenv()
STRIPE_MODE = os.getenv("STRIPE_MODE", "test").strip().lower()
if STRIPE_MODE not in ("test", "live"):
    raise RuntimeError("STRIPE_MODE must be test or live")
STRIPE_LIVEMODE = STRIPE_MODE == "live"
BILLING_SCHEMA = "public" if STRIPE_LIVEMODE else "sandbox"

# Both replacement values are fixed constants, not request data.
def billing_text(statement):
    return sql_text(statement.replace("__BILLING_SCHEMA__", BILLING_SCHEMA)
                    .replace("__STRIPE_LIVEMODE__", "true" if STRIPE_LIVEMODE else "false"))

def mode_webhook_secret():
    """Select the signing secret for this process, with no cross-mode fallback."""
    if not STRIPE_LIVEMODE:
        secret = os.getenv("STRIPE_WEBHOOK_TEST_SECRET", "").strip()
    else:
        canonical = os.getenv("STRIPE_WEBHOOK_SECRET", "").strip()
        alternate = os.getenv("STRIPE_WEBHOOK_LIVE_SECRET", "").strip()
        if canonical and alternate and canonical != alternate:
            raise ValueError("Conflicting live webhook configuration")
        secret = canonical or alternate
    if not secret.startswith("whsec_") or len(secret) <= len("whsec_"):
        raise ValueError("Webhook configuration unavailable")
    return secret


BILLING_TABLES = (
    "user_subscriptions", "payments", "user_application_allowances",
    "subscription_plan_changes", "subscription_schedule_operations",
    "payment_refunds", "payment_disputes", "excluded_financial_charges",
)


def billing_schema_issues(connection):
    """Read-only catalogue comparison. No rows or payment credentials are read."""
    rows = connection.execute(sql_text("""
        SELECT n.nspname AS schema_name, c.relname AS table_name,
               a.attname AS column_name, pg_catalog.format_type(a.atttypid,a.atttypmod) AS data_type,
               a.attnotnull AS not_null, (d.adbin IS NOT NULL OR a.attidentity <> '' OR a.attgenerated <> '') AS has_default
        FROM pg_catalog.pg_class c
        JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        JOIN pg_catalog.pg_attribute a ON a.attrelid=c.oid AND a.attnum>0 AND NOT a.attisdropped
        LEFT JOIN pg_catalog.pg_attrdef d ON d.adrelid=c.oid AND d.adnum=a.attnum
        WHERE n.nspname IN ('sandbox','public') AND c.relname=ANY(:tables) AND c.relkind IN ('r','p')
    """), {"tables": list(BILLING_TABLES)}).mappings().all()
    cols = {(r['schema_name'],r['table_name'],r['column_name']):r for r in rows}
    issues = []
    for table in BILLING_TABLES:
        expected = {k[2]:v for k,v in cols.items() if k[:2]==('sandbox',table)}
        actual = {k[2]:v for k,v in cols.items() if k[:2]==('public',table)}
        if not expected:
            issues.append(f"Missing reference table sandbox.{table}")
        if not actual:
            issues.append(f"Missing table public.{table}")
            continue
        for name, ref in expected.items():
            target = actual.get(name)
            if target is None:
                issues.append(f"Missing column public.{table}.{name}")
            elif target['data_type'] != ref['data_type']:
                issues.append(f"Type mismatch public.{table}.{name}")
            elif ref['not_null'] and not target['not_null']:
                issues.append(f"Missing NOT NULL public.{table}.{name}")
            elif ref['has_default'] and not target['has_default']:
                issues.append(f"Missing default public.{table}.{name}")
            elif not ref['not_null'] and target['not_null']:
                issues.append(f"Unexpected NOT NULL public.{table}.{name}")
        for name in actual.keys()-expected.keys():
            if actual[name]['not_null'] and not actual[name]['has_default']:
                issues.append(f"Extra required column public.{table}.{name}")
    rls = connection.execute(sql_text("""
        SELECT n.nspname AS schema_name,c.relname AS table_name,c.relrowsecurity AS enabled
        FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname IN ('sandbox','public') AND c.relname=ANY(:tables)
          AND c.relkind IN ('r','p')
    """), {"tables":list(BILLING_TABLES)}).mappings().all()
    protected = {(r['schema_name'],r['table_name']) for r in rls if r['enabled']}
    for table in BILLING_TABLES:
        if ('sandbox',table) in protected and ('public',table) not in protected:
            issues.append(f"Row level security missing public.{table}")
    # A fixed search path makes catalogue expressions comparable across schemas.
    connection.execute(sql_text("SET LOCAL search_path = pg_catalog"))
    constraints = connection.execute(sql_text("""
        SELECT n.nspname AS schema_name,c.relname AS table_name,con.contype AS kind,
               pg_catalog.pg_get_constraintdef(con.oid) AS definition,con.convalidated AS validated
        FROM pg_catalog.pg_constraint con
        JOIN pg_catalog.pg_class c ON c.oid=con.conrelid
        JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname IN ('sandbox','public') AND c.relname=ANY(:tables)
    """), {"tables":list(BILLING_TABLES)}).mappings().all()
    def norm(value, expected=False):
        if expected:
            value = value.replace('sandbox.','public.')
        return ' '.join(value.split())
    prod = {(r['table_name'],r['kind'],norm(r['definition'])) for r in constraints if r['schema_name']=='public' and r['validated']}
    for r in constraints:
        if r['schema_name']=='public' and r['kind']=='f' and 'REFERENCES sandbox.' in r['definition']:
            issues.append(f"Cross-mode foreign key public.{r['table_name']}: {r['definition']}")
    for r in constraints:
        if r['schema_name']=='sandbox' and r['validated'] and (r['table_name'],r['kind'],norm(r['definition'], expected=True)) not in prod:
            issues.append(f"Missing equivalent constraint public.{r['table_name']}: {norm(r['definition'], expected=True)}")
    indexes = connection.execute(sql_text("""
        SELECT n.nspname AS schema_name,c.relname AS table_name,
               pg_catalog.pg_get_indexdef(i.indexrelid) AS definition
        FROM pg_catalog.pg_index i
        JOIN pg_catalog.pg_class c ON c.oid=i.indrelid
        JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname IN ('sandbox','public') AND c.relname=ANY(:tables)
          AND i.indisunique AND i.indisvalid AND i.indisready
    """), {"tables":list(BILLING_TABLES)}).mappings().all()
    def index_shape(r):
        # Ignore index names, preserve table, columns, predicate and index method.
        return norm(r['definition'].split(' ON ',1)[-1], expected=r['schema_name']=='sandbox')
    prod_indexes={(r['table_name'],index_shape(r)) for r in indexes if r['schema_name']=='public'}
    for r in indexes:
        if r['schema_name']=='sandbox' and (r['table_name'],index_shape(r)) not in prod_indexes:
            issues.append(f"Missing equivalent unique index public.{r['table_name']}: {index_shape(r)}")
    return sorted(set(issues))


@lru_cache(maxsize=1)
def require_live_billing_schema():
    """Fail closed before live financial execution if required schema is not ready.
    Cache success only; restart payment services after schema changes.
    """
    if not STRIPE_LIVEMODE:
        return
    from database.database import engine
    from fastapi import HTTPException
    import logging
    try:
        with engine.connect() as connection:
            with connection.begin():
                connection.execute(sql_text("SET TRANSACTION READ ONLY"))
                issues = billing_schema_issues(connection)
    except Exception as exc:
        logging.getLogger(__name__).error("Billing schema check failed: %s", type(exc).__name__)
        raise HTTPException(503, "Billing database verification unavailable") from None
    if issues:
        logging.getLogger(__name__).error("Live billing schema not ready: %s", "; ".join(issues))
        raise HTTPException(503, "Live billing database schema is not ready")
