"""Software-only regression for the prior keeper's pending-deadline status bug."""
from pathlib import Path
import json,shutil,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.closure_budget import ClosureBudget
started=time.time()
with tempfile.TemporaryDirectory(prefix='keeper_fixture_',dir=ROOT/'control') as temp:
    p=Path(temp);shutil.copyfile(ROOT/'config/cadpc_r5/recovery_budget.json',p/'envelope.json')
    now=[1000.,100.]
    b=ClosureBudget(p,clock=lambda:now[0],monotonic_clock=lambda:now[1],domain={'platform':'linux','boot_id':'software_fixture','clock':'time.monotonic'})
    b.start('B1_resources');b.admit_mutation('B1_resources','workspace_bootstrap','software_only_unresolved',120)
    now[:]=[2200.,1300.]
    try:b.finish('B1_resources','deadline_exhausted')
    except ValueError:pass
    else:raise AssertionError('The old invalid status unexpectedly accepted pending operations')
    result=b.finish('B1_resources','budget_exhausted')
    assert result['native_pending_count']==1 and b.phases()['B1_resources']['status']=='budget_exhausted'
receipt={'schema':'r7_keeper_software_test_v1','passed':True,'checks':2,'synthetic_fixture':True,'native_EDA_launches':0,'remote_writes':0,'started_utc':started,'ended_utc':time.time()}
(ROOT/'control/keeper_pending_test.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt))
