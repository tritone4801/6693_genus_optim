"""Raw-parser fixture backed by exact, read-only R1 scientific files.

This deliberately *conditions* baseline validation on synthetic same-format
old/current effective-model exports. It does NOT requalify the historical RC model. The
model/RC consumer must supply its own independent positive/negative boundary.
No metrics, preservation, functional, or common validator is mocked here.
"""
from tests.fixture_paths import TASKPACK
from pathlib import Path
import json
from genus_random import contracts as c,science_validation as s
from genus_random.ledger import atomic_json,digest
from genus_random.advance_evidence import ref
from tests.model_equivalence_fixture import model_probe,build_equivalence_witness

PROJECT=Path(__file__).resolve().parents[1]


def build_parent_raw_fixture(target,parent_root):
    target=Path(target).resolve();parent=Path(parent_root).resolve()
    for name in ('config/project_contract.json','src/genus_random/preservation.py',
                 'flow/prove_template.do','flow/prove_sha_state_mapping.do','flow/synthesize.tcl'):
        p=target/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((PROJECT/name).read_bytes())
    draft=json.loads((target/'config/project_contract.json').read_text())
    for name in draft['design']['rtl_paths']:
        p=target/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((PROJECT/name).read_bytes())
    manifest=json.loads((parent/'repair/closure_20261024_r1/qualification/technology_qualification.json').read_text())
    inputs=[]
    for row in manifest['input_hashes_and_load_order']:
        native_ref=c._bound(parent/row['path'])
        if native_ref['sha256']!=row['sha256']:raise ValueError('Exact declared parent PDK differs')
        inputs.append(dict(target=row['path'],**native_ref))
    for name in [*draft['design']['rtl_paths'],'flow/synthesize.tcl','flow/prove_template.do',
                 'flow/prove_sha_state_mapping.do','src/genus_random/preservation.py','tools/remote_operation.py']:
        source=target/name if (target/name).exists() else PROJECT/name
        inputs.append(dict(target=name,**c._bound(source)))
    input_hash=digest([{'target':r['target'],'sha256':r['sha256']} for r in inputs])
    mappings={
        '/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1':str(parent),
        'D:/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1':str(parent),
        '/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1':str(parent),
        '/homes/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1':str(parent)}
    for prefix in ('/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1',
                   '/homes/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1'):
        mappings[prefix+'/operations']=str(parent/'runs/remote')
    mappings[str(parent)]=str(parent)
    mappings[str(target)]=str(target)
    overlay=json.loads((parent/'repair/closure_20261024_r1/assessments/functional_tool_external_overlay_C2.json').read_text())
    for item in overlay['entries']:
        archived=parent/item['path']
        if c._sha(archived)!=item['sha256']:raise ValueError('Exact parent functional runtime overlay differs')
        mappings[item['original_path']]=str(archived)
        # A Windows textual alias can occur inside the immutable old receipt.
        mappings[item['source_path']]=str(archived)
    q=target/'synthetic_model_qualification.json'
    atomic_json(q,{'physical_status':'qualified_equivalent','model_id':'CONDITIONAL_RAW_PARSER_FIXTURE',
        'input_set_sha256':input_hash,'software_fixture_only':True,
        'actual_historical_technology_status':'unresolved','scope':'parser integration only, no RC qualification claim'})
    physical={'schema':'fixed_physical_contract_v1','technology_status':'qualified_equivalent',
        'model_id':'CONDITIONAL_RAW_PARSER_FIXTURE','experiment_id':'CONDITIONAL_RAW_PARSER_FIXTURE',
        'inputs':inputs,'profile_load_order':[x['path'] for x in manifest['input_hashes_and_load_order']],
        'qualification':c._bound(q),'period_s':1e-9,'output_load_F':2.5727120000000004e-15,
        'tools':{'genus':{'build':'21.16-s062_1'},'conformal':{'build':'21.20-s200'}}}
    atomic_json(target/'physical.json',physical)
    baseline=TASKPACK/'config/baseline_contract.json'
    base=json.loads((parent/'baseline_receipt.json').read_text())
    functional=base['functional']['workflow']
    atomic_json(target/'functional.json',functional)
    ctx={'schema':s.CONTEXT,'protocol_id':s.R3,'physical_contract':c._bound(target/'physical.json'),
        'baseline_contract':c._bound(baseline),'functional_receipt':c._bound(target/'functional.json'),
        'path_mappings':mappings,'fixture_only_conditional_model':True,'external_evidence_roots':[str(parent)]}
    refs=[c._bound(parent/'results/trials'/(name+'.json')) for name in
          ('seed_11_reference_medium','seed_29_reference_medium','seed_47_reference_medium')]
    for name in ('equivalence_source','instrumentation_source'):
        atomic_json(target/(name+'.json'),{'software_fixture_only':True,'model_truth_not_asserted':True,
            'purpose':'Exact old native parser consumer exercise, no new EDA or historical requalification'})
    from genus_random.model_validation import LAYER_COLUMNS
    (target/'synthetic_model_script.tcl').write_text('# SOFTWARE FIXTURE ONLY, NEVER EXECUTED\n')
    plan={'schema':'sha256_model_qualification_plan_v3','route':'documented_matched_collateral',
        'model_id':physical['model_id'],'tool_build':'21.16-s062_1','inputs':inputs,
        'native_script':ref(target/'synthetic_model_script.tcl',target),
        'scalars':{'tool_build':'21.16-s062_1','model_id':physical['model_id'],'time_unit_s':'1e-12',
            'capacitance_unit_F':'1e-15','length_unit_um':'1','rc_model':'SYNTHETIC_CONDITIONAL_SAME_FORMAT_ONLY'},
        'layers':[dict(zip(LAYER_COLUMNS,('M1','M1','routing','horizontal','0.1','0.2','1','1','1e-16','true','')))]}
    atomic_json(target/'synthetic_model_plan.json',plan);plan_ref=ref(target/'synthetic_model_plan.json',target)
    current=[model_probe(target,'synthetic_effective_model/current_%d'%i,'synthetic_current_model_%d'%i,
        plan,index=i,kind=kind) for i,kind in enumerate(('model_load_probe','model_tiny_probe'))]
    history=refs+[c._bound(parent/'results/trials/seed_11_strong_high.json'),c._bound(parent/'results/trials/seed_11_random_07.json')]
    witness=build_equivalence_witness(target,plan_ref,current,history,path_mappings=mappings)
    qualification=json.loads(q.read_text());qualification.update(plan=plan_ref,probes=current,equivalence_obligations=witness)
    atomic_json(q,qualification);physical['qualification']=c._bound(q);atomic_json(target/'physical.json',physical)
    ctx['physical_contract']=c._bound(target/'physical.json')
    obligations={'schema':'sha256_equivalent_obligations_v3','model_equivalence_evidence':witness,
        'instrumentation_semantics':c._bound(target/'instrumentation_source.json'),'functional_receipt':c._bound(target/'functional.json'),
        'MMM':refs,'HHH':c._bound(parent/'results/trials/seed_11_strong_high.json'),
        'HME':c._bound(parent/'results/trials/seed_11_random_07.json'),
        'historical_representative':c._bound(parent/'results/trials/seed_11_random_07.json')}
    atomic_json(target/'obligations.json',obligations)
    sequence={'schema':'sha256_fixed_sequence_v3','branch':'qualified_equivalent','model_id':physical['model_id'],
        'experiment_id':physical['experiment_id'],'input_set_sha256':input_hash,
        'equivalent_obligations':c._bound(target/'obligations.json')}
    atomic_json(target/'sequence.json',sequence);ctx['plan_lock']=c._bound(target/'sequence.json')
    atomic_json(target/'science_context.json',ctx)
    return {'root':target,'context':c._bound(target/'science_context.json'),
            'sequence':c._bound(target/'sequence.json'),'obligations':c._bound(target/'obligations.json'),
            'parent_root_explicit_readonly':str(parent),'scope':'Conditional parser-only fixture; actual model remains unresolved'}
