"""Install the plan-change test-only patch; refuse unexpected source changes."""
from pathlib import Path
from datetime import datetime
import hashlib
import shutil
import sys

EXPECTED = {'run_payment_regressions.py': '21a87322114e35a61442b0d3824b96fa3ef63a77c6bb3c4881f1039bafad38ab', 'applyjo_test_helpers.py': 'f2d30daac3af8846c7a05dd863d6fbd34735586ec53ab664ae81dbc2664e1900', 'test_webhook_database.py': '353ec8f4ada46cba06c4b6f4bb16b34f1406574e985ee0528ec6b9d393339f65', 'plan_change_service.py': '76377810e893837a3f7335683323092ced7aef33760003425418c4405e8a7355', 'stripe_webhook_worker.py': 'b99e17b4dd325d49301e5dbc511148dc4b97c9c5db225fea9734713b9aa8d9bf', 'subscription_service.py': '763b95e5bdd60e3470ee05aa9139fd0f584343887f6ee84088411db9b9324a23', 'checkout.py': '9bf66e8bf45700f2df84214067edc8cd287a8a41bdc61e9f5df2d2a18d176b43', 'account_service.py': 'e05a0e226e40da204d2a96ff1e03e7f7d57e844419f50b4abdd38519573bf6a1', 'financial_service.py': 'f1f119ab88f9ec3a134adc30bfcbb6b999e2e81df35b6a096147f83a9f37f3b4'}
NEW = ("applyjo_plan_change_test_helpers.py", "test_plan_change_authorization.py", "test_plan_change_execution.py", "test_plan_change_allowances.py")
REPLACE = "run_payment_regressions.py"
source = Path(__file__).resolve().parent
if len(sys.argv) != 2:
    raise SystemExit("Usage: python install_plan_change_tests.py /path/to/applyjo")
root = Path(sys.argv[1]).expanduser().resolve()
for name, expected in EXPECTED.items():
    path = root / name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"STOP: {name} differs from reviewed source; no files changed")
for name in NEW:
    if (root/name).exists():
        raise SystemExit(f"STOP: {name} already exists; no files changed")
for name in (*NEW, REPLACE):
    compile((source/name).read_text(), name, "exec")
backup = root / "backups" / ("plan_change_tests_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
backup.mkdir(parents=True, exist_ok=False)
shutil.copy2(root/REPLACE, backup/REPLACE)
for name in (*NEW, REPLACE):
    shutil.copy2(source/name, root/name)
print("Installed 3 new plan-change suites, shared fixture module and updated runner.")
print(f"Backup: {backup}")
