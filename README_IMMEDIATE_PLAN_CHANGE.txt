APPLYJO — IMMEDIATE PLAN CHANGE BACKEND CANDIDATE
Install from clean reviewed source after the previous test patches. API and workers stopped.
No database migration or environment edit. Keep STRIPE_MODE=test, STRIPE_WEBHOOK_ENABLED=false,
STRIPE_PLAN_CHANGE_EXECUTION_ENABLED=false. The last flag must remain off through mocked tests.

Changed: main.py, plan_change_service.py, stripe_webhook_worker.py, checkout.py,
run_payment_regressions.py. Added immediate_plan_change_api.py, immediate_plan_change_routes.py,
test_plan_change_api.py. Checkout now explicitly requests classic billing for new sandbox
subscriptions, because current API defaults flexible and existing immediate preflight supports
classic only. No existing Stripe subscription is migrated or modified by install.

HTTP contract (authenticated access-token user, exact frontend Origin on all POST requests):
POST /subscriptions/change/{change_id}/confirm — initial execution once; repeated returns local status.
GET  /subscriptions/change/{change_id}/status — local status only, no client secret.
POST /subscriptions/change/{change_id}/refresh — reconcile existing paid/void invoice, search for exact
  Stripe invoice.created event proof if needed, or return action for verified open invoice. Only
  returns payment_action.client_secret if requires_action and execution gate is enabled. Do not
  log/persist the secret. Use Stripe.js authentication in frontend and refresh afterward.
POST /subscriptions/change/{change_id}/cancel — cancel only never-executed authorization.
All routes sandbox-only, no-store. No user ID, Stripe ID, amount, or payment data accepted from client.
A declined card returns payment_method_required; this patch does not attach new payment methods or
retry charges. Wait for verified expiration or administrative resolution. Missing recovery evidence,
Stripe version mismatch, changed latest invoice, late ambiguous operation, or state drift remains
blocked for review. No blind replay. Bounded event search; events may omit request proof. No automatic
release of unknown Stripe outcome. Scheduled plan changes not implemented by this patch.

Run python3.14 -u run_payment_regressions.py --group plan-changes, then full runner.
All Python syntax and installer checked offline. Runtime DB/Stripe verification is still required.
The new test suite uses mocked Stripe responses and isolated rollback-only DB fixtures; its HTTP
checks use TestClient. It does not test independent committed transactions or actual 3DS.
