# ApplyJo scheduled plan-change HTTP API (sandbox)

This patch adds six endpoints using the existing cookie-authenticated FastAPI application, registered in main.py. It leaves the existing immediate routes and webhook worker unchanged. No migration or new dependency is required. Keep STRIPE_SCHEDULED_PLAN_CHANGE_EXECUTION_ENABLED, STRIPE_PLAN_CHANGE_EXECUTION_ENABLED and STRIPE_WEBHOOK_ENABLED false while running the guarded regression suite. This patch is not a production enablement.

## Installation

Back up main.py and test_scheduled_plan_change.py, then replace them and copy the three new Python files into the root of applyjo. manifest.json records SHA-256 hashes of the original files to be replaced; null means the file did not exist in the supplied source snapshot. The ZIP's README and manifest are documentation, not Python application modules.

    python3.14 -m py_compile main.py scheduled_plan_change_api.py scheduled_plan_change_routes.py scheduled_plan_change_api_tests.py test_scheduled_plan_change.py && python3.14 run_payment_regressions.py

## Routes

Existing `POST /subscriptions/change/preview` and `POST /subscriptions/change/authorize` accept `change_timing: "at_renewal"`; retain their returned change_id. Immediate changes keep their existing confirmation/status/refresh/cancel routes.

| Method | Path | Meaning |
|---|---|---|
| GET | /subscriptions/change/current | Restore the authenticated user's unresolved change (immediate or scheduled), or pending_change: null. Local read only. |
| GET | /subscriptions/change/{change_id}/scheduled/status | Local scheduled state. No Stripe calls. |
| POST | /subscriptions/change/{change_id}/scheduled/confirm | Create and configure a schedule; no immediate payment. If creation succeeded and configuration never started, an explicit confirm can start configuration while authorization remains valid. |
| POST | /subscriptions/change/{change_id}/scheduled/refresh | Read Stripe to reconcile existing operations or verified renewal. Never issue a new Stripe mutation. |
| POST | /subscriptions/change/{change_id}/scheduled/cancel | Cancel unused authorization or release verified schedule without canceling the underlying subscription. |
| POST | /subscriptions/change/{change_id}/scheduled/convert | Release schedule and authorize an immediate change; no charge here. |

All calls use the existing access cookie; POST requires the configured frontend Origin. JSON mutation responses are private/no-store. A conversion uses the same strict PlanChangeAuthorizationRequest as authorize: selected_plan_id, change_timing (must be immediate), expected_plan_revision, expected_billing_period_end, expected_amount_cents, expected_currency, expected_weekly_swipe_limit, idempotency_key. Use a fresh immediate preview, and preserve the same client idempotency key across retry of that conversion. A successful conversion returns the NEW immediate change_id, released_change_id, confirmation_required and payment_action: null. Show explicit payment consent and call the existing POST /subscriptions/change/{new_change_id}/confirm only after user confirmation. Never confirm automatically. If release succeeds but authorization fails, the original paid subscription remains active and the schedule is not automatically restored.

Responses include success: true. Scheduled status contains status, change_timing, selected_plan_id, current_plan_id, from_plan_id, plan_revision, expected_plan_revision, expected_billing_period_end, paid_through, expected_amount_cents (renewal amount), currency, new_weekly_swipe_limit (future limit), scheduled_effective_at, authorization_expires_at, authorization_expired, amount_due_today_cents (zero for scheduled action), payment_action (null), can_confirm, can_cancel, can_convert, can_resume_conversion, requires_recovery, requires_reconciliation, can_retry (false), execution_enabled. These flags are advisory; server checks are authoritative. For pending conversion recovery, retain the original change_id and original payload/idempotency key until the new immediate authorization is returned. The current route can also restore an unresolved immediate authorization after reload; retrieve payment action through existing immediate refresh, not GET.

Status values are the existing database states. `scheduled` does not mean activated; current credits and plan remain until verified renewal. `processing` may require recovery or a separately confirmed configuration operation. `awaiting_payment` means renewal has not yet been verified. `applied` means verified activation. Never treat a successful HTTP response or Stripe price change alone as paid access. Refresh returns updated status; do not automatically retry a mutation on HTTP 502. Re-fetch status and use explicit actions only when allowed.

## Limitations / remaining verification

- Real Stripe schedule creation, phase transition, release and conversion have not been executed in this environment. Cross-connection commit durability, actual Stripe event evidence and API acceptance must be tested in sandbox.
- Configuration/release recovery searches at most five pages of Stripe events, accepts only one exact request-key match, then uses the existing independent event retrieval and verification functions. Ambiguous, missing, delayed or old evidence stays unresolved. Existing pre-renewal recovery restrictions remain in effect.
- A crash leaving only a prepared operation, an expired partially configured schedule, post-renewal release recovery, and terminal/unresolved renewal invoices outside the authorized first phase remain manual recovery cases; the patch does not silently retry or release those schedules. Do not expose this as a production-ready system until those cases have a tested operational procedure.
- Local syntax checked for all five Python files; five API orchestration/HTTP test groups executed with dependency stubs (not real auth/database/Stripe). Real rollback-only fixture and full integration suite must run on the user's machine. No network or database mutations were performed during patch generation.
