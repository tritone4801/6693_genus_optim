"""Explicit synthetic model-export boundary for software tests only.

The archived PPA/proof files remain exact. These separate files exercise the
effective-model comparison format; they are not recovered native RC evidence.
"""
from datetime import datetime, timezone
from pathlib import Path
import csv
import io
import json

from genus_random import contracts as c
from genus_random.advance_evidence import ref
from genus_random.ledger import atomic_json


def model_probe(root, directory, operation_id, plan, *, index=0, kind='model_load_probe'):
    root=Path(root).resolve();directory=root/directory;directory.mkdir(parents=True,exist_ok=True)
    argv=['/NOT_EXECUTED/SYNTHETIC_MODEL_FIXTURE',operation_id]
    start=1792770000.0+index*3
    stamp=lambda n:datetime.fromtimestamp(n,timezone.utc).isoformat()
    state={'status':'complete','operation_id':operation_id,'returncode':0,'argv':argv,
        'started_utc':stamp(start),'ended_utc':stamp(start+1),'boot_id':'SYNTHETIC_MODEL_EXPORT_ONLY',
        'manager_pid':600000+index*2,'manager_birth':str(index*2+1),
        'native_process':{'pid':600001+index*2,'birth':str(index*2+2)},
        'remaining_owned_after_termination':[],'software_fixture_only':True}
    request={'operation_id':operation_id,'argv':argv,'deadline_utc':start+30,
        'input_refs':plan['inputs']+[plan['native_script']],'software_fixture_only':True}
    execution={'operation_id':operation_id,'execution_status':'completed','exit_code':0,'terminal':True,
        'started':True,'accepted_before_deadline':True,'remaining_owned':[],'argv':argv,
        'elapsed_s':1,'software_fixture_only':True}
    for name,value in (('state',state),('request',request),('execution',execution)):
        atomic_json(directory/(name+'.json'),value)
    (directory/'native.log').write_text('SYNTHETIC SOFTWARE MODEL-EXPORT FIXTURE, NOT NATIVE EVIDENCE\n'
        +plan['tool_build']+'\nMODEL_EXPORT_COMPLETE\n')
    (directory/'scalars.tsv').write_text('name\tvalue\n'+''.join(str(k)+'\t'+str(v)+'\n' for k,v in plan['scalars'].items()))
    from genus_random.model_validation import LAYER_COLUMNS
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=LAYER_COLUMNS,delimiter='\t',lineterminator='\n')
    writer.writeheader();writer.writerows(plan['layers']);(directory/'layers.tsv').write_text(stream.getvalue())
    return {'kind':kind,'operation_id':operation_id,**{key:ref(directory/name,root) for key,name in
        (('scalars','scalars.tsv'),('layers','layers.tsv'),('native_log','native.log'),('request','request.json'),
         ('state','state.json'),('execution','execution.json'))}}


def build_equivalence_witness(root, current_plan, current_probes, historical_trials, *, path_mappings=None):
    root=Path(root).resolve();plan=c._load(current_plan,root)
    historical=[]
    for i,trial_ref in enumerate(historical_trials):
        trial=c._load(trial_ref,root)
        trial=trial.get('outcome',{}).get('result',trial)
        operation=trial['synthesis_execution']['operation_id']
        row=model_probe(root,'synthetic_effective_model/historical_%d'%i,operation,plan,
            index=100+i,kind='historical_synthesis_model_export')
        # The old job/process identity itself remains the exact original data.
        native=c._path(trial['synthesis_execution']['output_dir'],root,path_mappings)
        row['state']=c._bound(native/'state.json');row['request']=c._bound(native/'request.json')
        execution=root/'synthetic_effective_model'/('historical_%d'%i)/'actual_execution.json'
        atomic_json(execution,trial['synthesis_execution']);row['execution']=ref(execution,root)
        historical.append(row)
    witness={'schema':'sha256_effective_model_equivalence_v1','current_plan':current_plan,
        'current_exports':current_probes,'historical_exports':historical,
        'scope':'Synthetic old/current native-format comparison premise only; no RC/model qualification claim'}
    path=root/'synthetic_effective_model/equivalence.json';atomic_json(path,witness)
    atomic_json(root/'synthetic_effective_model/FIXTURE_PROVENANCE.json',{'software_fixture_only':True,
        'actual_historical_technology_status':'unresolved','witness':ref(path,root),
        'scope':'Separate synthetic model-log/RC-export premise, never actual recovered historical RC evidence'})
    return ref(path,root)
