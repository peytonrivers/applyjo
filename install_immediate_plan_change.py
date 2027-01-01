"""Install immediate plan-change candidate against exact reviewed source. No DB/Stripe operations."""
from pathlib import Path
from datetime import datetime
import hashlib, shutil, sys, os, tempfile

EXPECTED = {'main.py': 'a9f22b2827bf57cd1f99691d41294c077780f72fd456dabf615e8a2bab05ac1c', 'plan_change_service.py': '76377810e893837a3f7335683323092ced7aef33760003425418c4405e8a7355', 'stripe_webhook_worker.py': 'b99e17b4dd325d49301e5dbc511148dc4b97c9c5db225fea9734713b9aa8d9bf', 'checkout.py': '9bf66e8bf45700f2df84214067edc8cd287a8a41bdc61e9f5df2d2a18d176b43', 'subscription_service.py': '763b95e5bdd60e3470ee05aa9139fd0f584343887f6ee84088411db9b9324a23', 'financial_service.py': 'f1f119ab88f9ec3a134adc30bfcbb6b999e2e81df35b6a096147f83a9f37f3b4', 'account_service.py': 'e05a0e226e40da204d2a96ff1e03e7f7d57e844419f50b4abdd38519573bf6a1', 'application_service.py': '595ded4410890f03fe6c04feeebbbaf8ee1d752c03dbd5174c2fc4c83c76cff9', 'database/database.py': '3d5099928e7017e7bae167152352401ba9e37c0f2f30db25d169bab7714a4fe1', 'stripe_webhook.py': 'b37f60c65e9cadd036dc89db55623c12c5dea131e0fce9446c82cb739f7827d9', 'checkout_authorization.py': 'fb71d86413388b4064c43e284d79c5eaff123d8c9acf2ade3567a9e490cd7373', 'run_payment_regressions.py': '45c275e4cce71b8d9ee3ce417f6f43a931ab922d3508cf101ea6ad5c18d7994e', 'applyjo_plan_change_test_helpers.py': '85b9b5a71853e8f5c588a4a8a307b77e2c3d73cd82e5d1bf1041e95d81bbb75f', 'test_plan_change_authorization.py': '2fb5266818cd632d0056935f308d96c2e4f37da07fc4d1dac2d1ffd9700b0a94', 'test_plan_change_execution.py': 'd1920c771c797de8114cc7f303dfd17f09579585ab5bdc5b2e25b91b826a1de9', 'test_plan_change_allowances.py': 'e1de977de032c2aa6f0517c261abd298cb5060ec8b7d3cdcb718736c2598af68', 'applyjo_test_helpers.py': 'f2d30daac3af8846c7a05dd863d6fbd34735586ec53ab664ae81dbc2664e1900', 'test_webhook_database.py': '353ec8f4ada46cba06c4b6f4bb16b34f1406574e985ee0528ec6b9d393339f65', 'test_invoice_pipeline.py': '4e7ffdb93183182d4e65567a81d444b85adb3189980c1363ee3352bcc56db948', 'test_payment_persistence.py': '60846022be4988eed94677f7dd714a0e28778d2582dc9c953dc3c63bb3c750f1', 'test_checkout_lifecycle.py': '47966701a7ec80b50fab9b1fc47a6556c6e1ddece8a1345de7284eb297a0a0e8', 'test_on_demand_allowance.py': '915bed6c3226e954941b662cf8c4bbe20860244b1dfd45983f83a2a5e7110e59', 'test_resubscription.py': '60b93340479cadfcaec350598941cbe670d18754f4cfb1b212a34fe72d6a211e'}
REPLACE = ('main.py', 'plan_change_service.py', 'stripe_webhook_worker.py', 'checkout.py', 'run_payment_regressions.py')
NEW = ('immediate_plan_change_api.py', 'immediate_plan_change_routes.py', 'test_plan_change_api.py')

if len(sys.argv) != 2:
    raise SystemExit('Usage: python install_immediate_plan_change.py /path/to/applyjo')
root=Path(sys.argv[1]).expanduser().resolve()
source=Path(__file__).resolve().parent
for name,expected in EXPECTED.items():
    path=root/name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise SystemExit(f'STOP: {name} differs from reviewed source; no files changed')
for name in NEW:
    if (root/name).exists():
        raise SystemExit(f'STOP: {name} already exists; no files changed')
for name in REPLACE+NEW:
    compile((source/name).read_text(encoding='utf-8'),name,'exec')
backup=root/'backups'/('immediate_plan_change_backend_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
backup.mkdir(parents=True,exist_ok=False)
for name in REPLACE:
    shutil.copy2(root/name,backup/name)
installed=[]
try:
    for name in REPLACE+NEW:
        fd,tmp=tempfile.mkstemp(prefix='.applyjo_patch_',dir=root)
        os.close(fd)
        try:
            shutil.copy2(source/name,tmp)
            os.replace(tmp,root/name)
            installed.append(name)
        finally:
            Path(tmp).unlink(missing_ok=True)
except BaseException:
    for name in reversed(installed):
        if name in REPLACE:
            shutil.copy2(backup/name,root/name)
        else:
            (root/name).unlink(missing_ok=True)
    raise
print('Installed immediate plan-change backend and API test suite.')
print(f'Backup: {backup}')
print('No environment, database or Stripe operations performed.')
