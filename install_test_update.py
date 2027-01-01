"""Install reviewed test-only changes from an extracted update directory."""
from pathlib import Path
from datetime import datetime
import hashlib
import shutil
import sys

EXPECTED = {'test_webhook_database.py': '92d6924a864bcfa17884a933b7ed2759c63442dbead2ab0e09792f9dd8fe38cf', 'test_invoice_pipeline.py': 'd2160f2e2ecab810965b06b812ecbed43a22c6d11d8836b0365f1c42a7c612d8', 'test_payment_persistence.py': '02186ca6aaa76b16e9d43315db21ef618b67833da108c36cad464ae604a53d49', 'test_checkout_lifecycle.py': '999c449456836ea9e274a1759f9f223379fd04074262b66e4a2698ed077202b0', 'test_on_demand_allowance.py': '587c1ca4cd245ecc2bc9a4ed6bfc1cf1a2bcdc8dc5237c53dde576c5997ea4ee', 'test_resubscription.py': 'b4576af72be24ab04245c201ae13dc782f17435762fe30f9ebb5838b229aecc2'}
NEW = ("applyjo_test_helpers.py", "run_payment_regressions.py")
source = Path(__file__).resolve().parent
if len(sys.argv) != 2:
    raise SystemExit("Usage: python install_test_update.py /path/to/applyjo")
root = Path(sys.argv[1]).expanduser().resolve()
for name, expected in EXPECTED.items():
    if hashlib.sha256((root/name).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"STOP: {name} differs from uploaded version; no files changed")
for name in NEW:
    if (root/name).exists():
        raise SystemExit(f"STOP: {name} already exists; no files changed")
for name in (*EXPECTED, *NEW):
    compile((source/name).read_text(), name, "exec")
backup = root / "backups" / ("regression_modernization_"+datetime.now().strftime("%Y%m%d_%H%M%S"))
backup.mkdir(parents=True, exist_ok=False)
for name in EXPECTED:
    shutil.copy2(root/name, backup/name)
for name in (*EXPECTED, *NEW):
    shutil.copy2(source/name, root/name)
print(f"Installed {len(EXPECTED)} updated test files and {len(NEW)} new test utilities")
print(f"Backup: {backup}")
