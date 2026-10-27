from pathlib import Path
import json
from genus_random.engine import Engine
ROOT=Path(__file__).resolve().parents[1]
engine=Engine(ROOT)
receipt,execution=engine.prove('asap7_measure_sequential_003_lec','sha256_admission_20261023_001','sha_discovery',
    [ROOT/'runs/remote/asap7_discovery_002/native/discovery_fixture.v'],
    ROOT/'runs/remote/asap7_measure_sequential_001_syn/native/final.v',600,'technology_discovery')
print(json.dumps({key:receipt.get(key) for key in ['status','preservation_status','evidence_status','qualified','diagnostics']}),flush=True)
