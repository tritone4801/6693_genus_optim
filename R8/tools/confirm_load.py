from pathlib import Path
from datetime import datetime,timezone
import json
from genus_random.engine import Engine,MEDIUM
ROOT=Path(__file__).resolve().parents[1]
deadline=datetime(2026,10,23,17,21,10,tzinfo=timezone.utc).timestamp()
result=Engine(ROOT).evaluate('asap7_measure_sequential_003',MEDIUM,'sha256_admission_20261023_001',1e-9,2.572712e-15,
    top='sha_discovery',sources=[ROOT/'runs/remote/asap7_discovery_002/native/discovery_fixture.v'],
    role='technology_discovery',diagnosis_deadline=deadline,prove_eligible=False)
print(json.dumps({key:result.get(key) for key in ['run_id','execution_status','evidence_status','ppa_feasible','diagnostics']}),flush=True)
