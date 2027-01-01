"""Read-only database schema audit. Does not import checkout or contact Stripe."""
from sqlalchemy import text
from database.database import engine
from payment_environment import billing_schema_issues

if __name__ == "__main__":
    with engine.connect() as connection:
        with connection.begin():
            connection.execute(text("SET TRANSACTION READ ONLY"))
            issues = billing_schema_issues(connection)
    if issues:
        print("LIVE BILLING SCHEMA CHECK FAILED")
        for issue in issues:
            print("-", issue)
        raise SystemExit(1)
    print("PASS: Required billing table/column/constraint/unique-index parity")
    print("No data rows changed; no Stripe requests submitted.")
