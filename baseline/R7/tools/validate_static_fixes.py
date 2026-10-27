"""Focused software checks for the actual static continuation changes only."""
from pathlib import Path
import json,time,unittest,sys
from genus_random.ledger import atomic_json
ROOT=Path(__file__).resolve().parents[1]
patterns=['test_contracts.py','test_qualification.py','test_reporting.py','test_engine_blocker.py','test_campaign.py']
suite=unittest.TestSuite()
for pattern in patterns:suite.addTests(unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern=pattern))
directory=ROOT/'runs/software_validation';started=time.time()
with (directory/'static_continuation_002.log').open('w') as log:
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
receipt={'schema':'static_integration_software_checks_v1','patterns':patterns,'tests_run':result.testsRun,
    'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),
    'passed':result.wasSuccessful(),'elapsed_seconds':time.time()-started,
    'native_EDA_jobs':0,'SSH_connections':0,'claims':'software fixture behavior only; no native qualification'}
atomic_json(directory/'static_continuation_002.json',receipt)
print(json.dumps(receipt));raise SystemExit(0 if result.wasSuccessful() else 1)
