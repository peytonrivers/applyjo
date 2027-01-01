"""Run standalone integration suites with Stripe transport blocked."""
import argparse
import os
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack

REGRESSION_SUITES = (
    "test_webhook_database.py", "test_invoice_pipeline.py",
    "test_payment_persistence.py", "test_checkout_lifecycle.py",
    "test_on_demand_allowance.py", "test_resubscription.py",
    "test_checkout_expiration.py",
)


PLAN_CHANGE_SUITES = (
    "test_plan_change_authorization.py", "test_plan_change_execution.py",
    "test_plan_change_allowances.py", "test_plan_change_api.py",
    "test_scheduled_plan_change.py",
)
SUITES = REGRESSION_SUITES + PLAN_CHANGE_SUITES

def run_guarded(filename):
    for key in ("STRIPE_WEBHOOK_ENABLED", "STRIPE_PLAN_CHANGE_EXECUTION_ENABLED", "STRIPE_SCHEDULED_PLAN_CHANGE_EXECUTION_ENABLED"):
        os.environ.setdefault(key, "false")
    import checkout
    import stripe
    if (checkout.STRIPE_MODE != "test" or
        not isinstance(stripe.api_key, str) or
        not stripe.api_key.startswith(("sk_test_", "rk_test_")) or
        any(os.getenv(key, "false").lower() != "false" for key in (
            "STRIPE_WEBHOOK_ENABLED", "STRIPE_PLAN_CHANGE_EXECUTION_ENABLED",
            "STRIPE_SCHEDULED_PLAN_CHANGE_EXECUTION_ENABLED"))):
        raise RuntimeError("Unsafe test environment")
    checkout.validate_checkout_environment()
    from stripe._api_requestor import _APIRequestor
    attempts = []
    def blocked(*args, **kwargs):
        attempts.append(1)
        raise AssertionError("UNMOCKED STRIPE NETWORK REQUEST BLOCKED")
    with ExitStack() as stack:
        # Fail closed if SDK request boundary does not exist.
        stack.enter_context(patch.object(_APIRequestor, "request", side_effect=blocked))
        if hasattr(_APIRequestor, "request_async"):
            stack.enter_context(patch.object(_APIRequestor, "request_async", side_effect=blocked))
        # Additional transport boundary for SDK implementations using raw requests.
        if hasattr(_APIRequestor, "request_raw"):
            stack.enter_context(patch.object(_APIRequestor, "request_raw", side_effect=blocked))
        if hasattr(_APIRequestor, "request_raw_async"):
            stack.enter_context(patch.object(_APIRequestor, "request_raw_async", side_effect=blocked))
        try:
            runpy.run_path(filename, run_name="__main__", init_globals={"APPLYJO_GUARDED_RUN": True})
        finally:
            if attempts:
                raise RuntimeError(f"{len(attempts)} unexpected Stripe transport calls blocked")
    print("PASS: No unmocked Stripe network calls")


def main():
    parser = argparse.ArgumentParser()
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--only", choices=SUITES)
    selection.add_argument("--group", choices=("original", "plan-changes", "all"), default="all")
    parser.add_argument("--child", choices=SUITES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    os.chdir(Path(__file__).resolve().parent)
    if args.child:
        run_guarded(args.child)
        return
    suites = (args.only,) if args.only else {"original": REGRESSION_SUITES, "plan-changes": PLAN_CHANGE_SUITES, "all": SUITES}[args.group]
    passed = 0
    for filename in suites:
        print(f"\n=== {filename} ===", flush=True)
        result = subprocess.run([sys.executable, "-u", __file__, "--child", filename])
        if result.returncode:
            print(f"STOP: {filename} failed; {passed}/{len(suites)} suites passed.")
            raise SystemExit(result.returncode)
        passed += 1
    print(f"ALL {passed}/{len(suites)} SELECTED SUITES PASSED")

if __name__ == "__main__":
    main()
