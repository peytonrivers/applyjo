ApplyJo plan-change tests (test-only patch)
Install: python3.14 install_plan_change_tests.py /path/to/applyjo
Run new suites: python3.14 -u run_payment_regressions.py --group plan-changes
Run all nine: python3.14 -u run_payment_regressions.py
Run original six: python3.14 -u run_payment_regressions.py --group original
Run one: python3.14 -u run_payment_regressions.py --only test_plan_change_execution.py
Keep API/workers stopped and Stripe test mode, webhook ingestion and plan-change execution disabled.
Uses the existing dedicated test user; requires completed signup, no sandbox subscriptions, configured Starter/Pro/Elite test price IDs and matching plan prices/limits. No actual Stripe requests, no production changes, no committed fixtures intended. The execution suite temporarily enables the execution flag only while Subscription.modify is patched and transport is blocked. All suites exercise real database SQL in rollback-only transactions. External Stripe configuration, authoritative payment verification and financial checks are mocked at explicitly identified boundaries; real Stripe API compatibility, confirmed transaction commit/recovery, application refund/history and concurrency tests are not established by this patch. The renewal-time test covers authorization only, not scheduled execution. Local syntax and installer smoke test do not prove runtime behavior.
