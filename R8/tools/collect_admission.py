"""Persist the native capability domain before the first SHA256 PPA run."""
from pathlib import Path
import itertools,json
from genus_random.engine import Engine,bindings,sha,load
from genus_random.metrics import parse_discovery,qualify_discovered_units
from genus_random.technology import resolve_tutorial_profile
from genus_random.ledger import atomic_json,digest,canonical_json
ROOT=Path(__file__).resolve().parents[1]
records=[]
for label,value in [('medium','medium'),('low','low'),('high','high'),('extreme','extreme')]:
    operation='asap7_discovery_002' if label=='medium' else 'asap7_effort_'+label+'_001'
    directory=ROOT/'runs/remote'/operation
    parsed=parse_discovery(directory/'native/discovery.tsv')
    rows=parsed['rows'];state=load(directory/'state.json')
    if state['status']!='complete' or state['returncode']!=0:raise ValueError('Capability execution did not complete')
    for attribute in ('syn_generic_effort','syn_map_effort','syn_opt_effort'):
        expected='high' if label=='extreme' and attribute!='syn_opt_effort' else value
        stage=attribute.removesuffix('_effort')
        matches=[row for row in rows if row['name']=='stage_start_'+stage and row['kind']=='required']
        if len(matches)!=1 or matches[0]['status']!='ok' or matches[0]['value']!=expected:raise ValueError('Associated native stage was not executed with requested effort')
        if label!='medium':
            if not any(row['kind']=='proposed_readback' and row['name']==attribute+'='+expected and row['status']=='ok' and row['value']==expected for row in rows):raise ValueError('Missing setter/readback')
        if not any(row['kind']=='attribute_help' and row['name']==attribute and row['status']=='ok' for row in rows):raise ValueError('Installed native help absent')
        records.append({'attribute':attribute,'requested':expected,'actual':expected,'stage':stage,'execution_status':'completed',
            'evidence':bindings([directory/'native/discovery.tsv'])[0], 'native_operation':operation})
space=load(ROOT/'config/search_space.json')
legal=[dict(zip([row['attribute'] for row in space['dimensions']],values)) for values in itertools.product(*[row['proposed_values'] for row in space['dimensions']])]
payload={'schema':'native_capability_domain_v1','probes':records,'aliases':{},'legal_configurations':sorted(legal,key=canonical_json),
    'controls':{name:space[name] for name in ['reference_medium','strong_high']}}
payload['domain_hash']=digest(payload)
path=ROOT/'config/capability_domain.lock.json'
if path.exists():
    if load(path)!=payload:raise ValueError('Capability domain already frozen differently')
else:atomic_json(path,payload)
unit=qualify_discovered_units(ROOT/'runs/remote/asap7_effort_low_001/native')
atomic_json(ROOT/'runs/admission/unit_manifest.json',unit)
atomic_json(ROOT/'runs/admission/technology_profile.json',resolve_tutorial_profile(ROOT))
print(json.dumps({'legal_configs':len(legal),'domain_hash':payload['domain_hash'],'unit_manifest_validated':unit['validated']}))
