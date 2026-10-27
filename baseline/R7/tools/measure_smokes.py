from pathlib import Path
import json
from genus_random.engine import Engine,MEDIUM
ROOT=Path(__file__).resolve().parents[1]
engine=Engine(ROOT)
for name,top,sources,reset,kind in [
    ('sequential','sha_discovery',[ROOT/'runs/remote/asap7_discovery_002/native/discovery_fixture.v'],'reset_n','asynchronous_active_low'),
    ('gcd','gcd',[ROOT/'vendor/orfs_smoke/gcd.v'],'reset','synchronous')]:
    result=engine.evaluate('asap7_measure_'+name+('_002' if name=='sequential' else '_001'),MEDIUM,'sha256_admission_20261023_001',1e-9,2.572712e-15,
        top=top,sources=sources,reset=reset,reset_kind=kind,force_proof=True,role='technology_discovery')
    print(json.dumps({key:result.get(key) for key in ['run_id','execution_status','evidence_status','preservation_status','ppa_feasible','eligible','diagnostics']}),flush=True)
    if result['evidence_status']!='valid':break
