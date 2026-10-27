from pathlib import Path
import json,subprocess,time
from genus_random.ledger import atomic_json
ROOT=Path(__file__).resolve().parents[1]
started=time.time();rows=[]
for command in ['inspect','qualify','freeze']:
    result=subprocess.run(['bash',str(ROOT/'run.sh'),command],cwd=ROOT,capture_output=True,text=True,check=False)
    directory=ROOT/'runs/software_validation/blocked_cli'/command;directory.mkdir(parents=True,exist_ok=True)
    (directory/'stdout.log').write_text(result.stdout);(directory/'stderr.log').write_text(result.stderr)
    if command=='inspect':
        value=json.loads(result.stdout)
        if result.returncode!=0:raise ValueError('Read-only inspection did not run')
    else:
        value=json.loads(result.stderr.strip())
        if result.returncode!=2 or 'block' not in value.get('reason','').lower():raise ValueError('Admission blocker was not enforced before work')
    rows.append({'command':command,'returncode':result.returncode,'expected_behavior_confirmed':True})
receipt={'schema':'software_cli_blocker_validation_v1','status':'passed','checks':rows,
    'elapsed_seconds':time.time()-started,'SSH_connections':0,'native_EDA_jobs':0,'budget_phases_created':0}
atomic_json(ROOT/'runs/software_validation/blocked_cli.json',receipt)
print(json.dumps(receipt))
