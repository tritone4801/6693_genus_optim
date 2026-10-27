from pathlib import Path
import importlib.util,json
from genus_random.engine import Engine,load
from genus_random.ledger import atomic_json
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('observable_mutation',ROOT/'verification/mutate_observable.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
source=ROOT/'runs/remote/asap7_measure_sequential_001_syn/native/final.v'
output=ROOT/'runs/deployment/sha_discovery_negative_001.v'
mutation=module.verify_mutation(str(output)+'.mutation.json') if output.exists() else module.prepare(source,output,'sha_discovery','comb[0]')
engine=Engine(ROOT);engine.deploy_text(output)
receipt,execution=engine.prove('asap7_checker_negative_001','sha256_admission_20261023_001','sha_discovery',
    [ROOT/'runs/remote/asap7_discovery_002/native/discovery_fixture.v'],output,300,'negative_control')
validation=module.validate_negative_receipt(receipt,mutation,path_mappings=engine.mappings)
atomic_json(ROOT/'runs/admission/checker_negative.json',{'mutation':mutation,'preservation':receipt,'execution':execution,'validation':validation})
print(json.dumps(validation),flush=True)
