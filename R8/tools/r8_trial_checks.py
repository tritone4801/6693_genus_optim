"""Focused local checks of the R8 adapter; no owner writes or native calls."""
from pathlib import Path
import ast
import itertools
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import r8_trial as adapter
from r8_protocol import NATIVE_ROOT


def main():
    for name in ('r8_trial.py','r8_trial_model.py'):ast.parse((ROOT/'tools'/name).read_bytes())
    prior=adapter.load(adapter.R7/'control/fixed_recovery/preparation.json')
    selected=adapter.load(adapter.R7/'model_candidate/input_binding_r7/selected_inputs.json')
    tested=0
    for generic,mapping,opt in itertools.product(('low','medium','high'),('low','medium','high'),('low','medium','high','extreme')):
        config=dict(zip(adapter.EFFORTS,(generic,mapping,opt)))
        metadata={'run_id':'r8_check_s11_00','method':'bo','role':'random','seed':11,'index':0,'configuration':config}
        op,files,env,job=adapter.payload(prior,selected,metadata['run_id'],config,'synthesis',NATIVE_ROOT,trial_metadata=metadata)
        assert op=='r8_check_s11_00_syn' and job['expected_identity']['configuration']==config
        assert env['SHA_GENERIC']==generic and env['SHA_MAP']==mapping and env['SHA_OPT']==opt
        assert env['SHA_PERIOD_S']=='1e-9' and float(env['SHA_LOAD_F'])==2.5727120000000004e-15
        assert env['SHA_LIBRARIES']==' '.join(r['path'] for r in selected['inputs'][:5])
        assert env['SHA_LEFS']==' '.join(r['path'] for r in selected['inputs'][5:9])
        assert env['SHA_OUT']==NATIVE_ROOT+'/operations/'+op+'/native'
        assert json.loads(files['job.json'])['trial_metadata']==metadata
        assert files['worker.py']==(adapter.R7/'tools/r7_fixed_worker.py').read_text()
        assert files['synthesize.tcl']==(adapter.R7/'flow/synthesize.tcl').read_text()
        tested+=1
    for bad in ({},dict(zip(adapter.EFFORTS,('extreme','medium','medium'))),dict(zip(adapter.EFFORTS,('medium','extreme','medium')))):
        try:adapter.configuration(bad)
        except ValueError:pass
        else:raise AssertionError('Unsupported configuration accepted')
    consume=adapter.consumers(NATIVE_ROOT)
    assert all(f.__globals__['ROOT']==ROOT and f.__globals__['NATIVE_ROOT']==NATIVE_ROOT for f in consume.values())
    assert adapter.proven.NATIVE_ROOT!=NATIVE_ROOT
    actual=adapter.load(adapter.R7/'control/fixed_recovery/r7_repair_fixed_MMM_1/result.json')
    actual['terminal']=True
    normalized=adapter.normalized(actual,ROOT/'results/trials/read_only_check.json')
    assert normalized['eligible'] is True and normalized['area_unit']=='library_area'
    assert normalized['area_library_area']==actual['measurement']['mapped_standard_cell_area']
    assert normalized['native_wall_s']==sum(actual[k]['elapsed_s'] for k in ('synthesis_execution','proof_execution'))
    pending=adapter.normalized({'terminal':False,'eligible':False},ROOT/'results/trials/pending_check.json')
    assert pending['eligible'] is False and pending['native_wall_s'] is None and pending['native_cpu_s'] is None
    print(json.dumps({'status':'pass','native_payload_configurations':tested,'source_model_or_worker_changes':0,
        'checks':['named/generic configuration domain','actual method metadata before execution','R8 operation roots',
                  'two canonical model path lists','unchanged worker/flow','isolated consumer globals','real-result normalization','pending cost remains unknown'],
        'native_EDA_launches':0,'remote_calls':0,'owner_writes':0,'output_artifacts_written':0}))


if __name__=='__main__':main()
