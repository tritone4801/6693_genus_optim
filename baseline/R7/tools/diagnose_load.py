from pathlib import Path
from datetime import datetime,timezone
import json,time
from genus_random.engine import load
from genus_random.remote import RemoteRunner,NATIVE_ROOT
from genus_random.budget import Budget
from genus_random.ledger import atomic_json
ROOT=Path(__file__).resolve().parents[1]
deadline=datetime(2026,10,23,17,21,10,tzinfo=timezone.utc).timestamp()
if time.time()>=deadline:raise SystemExit('Original load diagnosis window expired')
Budget(ROOT).heartbeat('sha256_admission_20261023_001',owner='load_diagnosis')
result=RemoteRunner(ROOT).run('asap7_load_diagnosis_003',
    ['/tools/cadence/GENUS/21.16/bin/genus','-no_gui','-batch','-files','{run_dir}/diagnose.tcl'],
    {'diagnose.tcl':(ROOT/'flow/diagnose_load_precision.tcl').read_text()},
    {'SHA_DB':NATIVE_ROOT+'/operations/asap7_measure_sequential_002_syn/native/final.db','SHA_OUT':'{run_dir}/native'},
    deadline+60,min(300,deadline-time.time()))
atomic_json(ROOT/'runs/admission/load_precision_execution.json',result)
print(json.dumps({key:result.get(key) for key in ['execution_status','exit_code','elapsed_s']}),flush=True)
