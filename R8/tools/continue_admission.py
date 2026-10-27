"""Small sequential admission driver; local WSL ledger retains its original clock."""
from pathlib import Path
import json, os, sys, time
from genus_random.budget import Budget
from genus_random.ledger import atomic_json
from genus_random.remote import RemoteRunner, NATIVE_ROOT, NATIVE_PYTHON

ROOT=Path(__file__).resolve().parents[1]
SESSION='sha256_admission_20261023_001'

def main():
    budget=Budget(ROOT); phase=budget.attach_admission(SESSION)
    deadline=phase['deadline_utc']; remote=RemoteRunner(ROOT)
    mode=sys.argv[1]
    if mode=='efforts':
        text=(ROOT/'flow/probe_efforts.tcl').read_text()
        for label,generic,mapping,opt in [('low','low','low','low'),('high','high','high','high'),('extreme','high','high','extreme')]:
            operation='asap7_effort_'+label+'_001'
            budget.heartbeat(SESSION,owner='admission_effort_probe')
            result=remote.run(operation,['/tools/cadence/GENUS/21.16/bin/genus','-no_gui','-batch','-files','{run_dir}/probe.tcl'],
                {'probe.tcl':text},{'SHA_ROOT':NATIVE_ROOT,'SHA_OUT':'{run_dir}/native','SHA_GENERIC':generic,'SHA_MAP':mapping,'SHA_OPT':opt},
                deadline,600,synthesis_launch=True)
            atomic_json(ROOT/'runs/admission'/('effort_'+label+'.json'),result)
            print(json.dumps({'operation':operation,'execution_status':result['execution_status'],'exit_code':result.get('exit_code'),'elapsed_s':result.get('elapsed_s')}),flush=True)
            if result.get('exit_code')!=0: break
    elif mode=='tiny-proof':
        code=(ROOT/'src/genus_random/preservation.py').read_text()
        template=(ROOT/'flow/prove_template.do').read_text()
        worker='''import os,sys\nfrom pathlib import Path\noperation=Path(sys.argv[1]);sys.path.insert(0,str(operation))\nfrom preservation import prepare_proof\nroot=Path(os.environ['SHA_ROOT']);tiny=root/'operations/asap7_discovery_002/native'\nlibs=[root/'vendor/tutorial_genus/lib'/name for name in ['asap7sc7p5t_AO_LVT_TT_nldm_211120.lib','asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib','asap7sc7p5t_OA_LVT_TT_nldm_211120.lib','asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib','asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib']]\nbinding=prepare_proof(operation,operation/'proof','sha_discovery',[tiny/'discovery_fixture.v'],tiny/'discovery_final.v',libs,'technology_discovery')\nos.execv(binding['argv'][0],binding['argv'])\n'''
        operation='asap7_tiny_proof_001';budget.heartbeat(SESSION,owner='admission_flat_proof')
        result=remote.run(operation,[NATIVE_PYTHON,'{run_dir}/prepare.py','{run_dir}'],
            {'prepare.py':worker,'preservation.py':code,'flow/prove_template.do':template},{'SHA_ROOT':NATIVE_ROOT},deadline,600)
        atomic_json(ROOT/'runs/admission/tiny_proof_execution.json',result)
        print(json.dumps({'operation':operation,'execution_status':result['execution_status'],'exit_code':result.get('exit_code')}),flush=True)
    else: raise SystemExit('Unknown mode')
    budget.heartbeat(SESSION,owner='admission_driver_terminal')

if __name__=='__main__':main()
