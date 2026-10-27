#!/usr/bin/env python3
"""Serial bounded execution of the prepared public-port functional regression."""
from __future__ import annotations
import argparse
import json
import math
import os
from pathlib import Path
import re
import sys
import time

PROJECT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT/'src'))
from genus_random import functional as f
from genus_random.budget import Budget
from genus_random.ledger import atomic_json
from genus_random.process import run_owned

VERILATOR_SOURCE=Path('/mnt/d/Cadence_projects/6693_PROJECT_R2_20261022/runs/dependencies/verilator-5.050/verilator-5.050')
VERILATOR=VERILATOR_SOURCE.parent/'private/extracted/usr/bin/verilator'
RUNTIME=('verilated.h','verilated.cpp','verilated_timing.h','verilated_timing.cpp',
         'verilated_threads.h','verilated_threads.cpp','verilated_types.h','verilated_funcs.h',
         'verilated_imp.h','verilated_syms.h','verilated_config.h','verilatedos.h','verilated_std.sv')


def normalize_execution(execution):
    result=dict(execution)
    result['elapsed_seconds']=result.get('elapsed_seconds',result.get('elapsed_s'))
    return result


def run(root,output,*,phase_deadline=None,phase_id=None,clock=time.time,runner=run_owned):
    started=clock();root=Path(root).resolve();output=Path(output).resolve()
    output.mkdir(parents=True,exist_ok=False)
    result={'schema':'sha256_public_functional_workflow_v1','status':'invalid','evidence_status':'invalid',
            'functional_status':'unverified','started_utc':started,'steps':{},'diagnostics':[],
            'synthesis_launches':0,'preservation_claim':False}
    try:
        bootstrap=json.loads((root/'runs/bootstrap.json').read_text())
        admission_id=bootstrap['session_id'];session_id=phase_id or admission_id
        budget=Budget(root,clock=clock);phase=budget.phase(session_id)
        if not (phase['phase']=='admission' or
                (session_id=='finalize_47' and phase['phase']=='finalize_47' and phase.get('seed')==47)):
            raise ValueError('Functional workflow requires existing admission or finalize_47 phase')
        if phase['status']!='active':raise ValueError('Original functional phase is not active')
        original=float(phase['deadline_utc'])
        if phase_deadline is None:phase_deadline=original
        if not math.isfinite(float(phase_deadline)) or float(phase_deadline)>original:
            raise ValueError('Phase deadline cannot exceed the original ledger deadline')
        # One reserve is removed from the original phase. Each child shares this
        # same central deadline; run_owned removes the added 60 seconds once.
        central=min(started+600,float(phase_deadline)-60)
        result.update(session_id=session_id,phase_id=session_id,phase_type=phase['phase'],admission_session_id=admission_id,
                      original_phase_deadline_utc=original,
                      phase_deadline_utc=float(phase_deadline),central_deadline_utc=central,
                      max_wall_seconds=600,max_allocated_cores=8)
        if clock()>=central:raise TimeoutError('No time remains inside the central suite deadline')
        environment={'VERILATOR_ROOT':str(VERILATOR_SOURCE),
                     'VERILATOR_BIN':str(VERILATOR_SOURCE/'bin/verilator_bin')}
        for path in (VERILATOR,Path(environment['VERILATOR_BIN'])):
            if not path.is_file():raise ValueError('Required existing private simulator is unavailable: '+str(path))
        budget.heartbeat(session_id,owner={'kind':'functional_workflow','output':str(output)})

        def step(name,argv,*,env=None):
            remaining=central-clock()
            if remaining<=0:raise TimeoutError('Central suite deadline expired before '+name)
            execution=normalize_execution(runner(argv,cwd=root,phase_deadline=central+60,
                stage_cap_s=remaining,cores=8,lock_path=root/'runs/.native.lock',
                output_dir=output/name,cleanup_s=60,env=env,
                on_started=lambda identity:budget.heartbeat(session_id,owner={'kind':'functional_'+name,**identity}),
                on_heartbeat=lambda identity:budget.heartbeat(session_id,owner={'kind':'functional_'+name,**identity})))
            atomic_json(output/name/'functional_execution.json',execution)
            result['steps'][name]=execution
            if execution.get('remaining_owned')!=[]:
                raise ValueError('Owned descendants were not confirmed terminal after '+name)
            return execution

        version_execution=step('version',[str(VERILATOR),'--version'],env=environment)
        if version_execution.get('execution_status')!='completed' or version_execution.get('exit_code')!=0:
            raise ValueError('Actual simulator version readback failed')
        version=Path(version_execution['stdout_path']).read_text().strip()
        if not re.fullmatch(r'Verilator 5\.050(?: [^\r\n]*)?',version):
            raise ValueError('Actual private simulator is not the declared Verilator 5.050: '+version)
        tool_inputs=[f.bound(VERILATOR),f.bound(environment['VERILATOR_BIN'])]
        tool_inputs.append(f.bound(version_execution['stdout_path']))
        tool_inputs.extend(f.bound(VERILATOR_SOURCE/'include'/name) for name in RUNTIME if (VERILATOR_SOURCE/'include'/name).is_file())
        simulator={'family':'verilator','executable':str(VERILATOR),'version':version,
                   'version_readback':f.bound(version_execution['stdout_path']),
                   'environment':environment,'inputs':tool_inputs}
        prepared=f.prepare(root,output/'prepared',simulator)
        result['prepared']=f.bound(output/'prepared/prepared.json')
        build=step('build',prepared['build_argv'],env=environment)
        prepared=f.bind_build(prepared,build)
        atomic_json(output/'built_prepared.json',prepared)
        result['built_prepared']=f.bound(output/'built_prepared.json')
        for name,negative in (('positive',False),('negative',True)):
            execution=step(name,prepared['negative_argv' if negative else 'positive_argv'],env=environment)
            # Keep both original streams and bind the exact concatenation used
            # for parsing. Only mandatory SHA_FUNC records determine coverage.
            stdout=Path(execution['stdout_path']);stderr=Path(execution['stderr_path'])
            combined=output/name/'functional.log'
            combined.write_bytes(stdout.read_bytes()+b'\n'+stderr.read_bytes())
            receipt=f.parse_receipt(combined,prepared,execution,negative=negative)
            receipt['native_streams']={'stdout':f.bound(stdout),'stderr':f.bound(stderr)}
            atomic_json(output/name/'receipt.json',receipt)
            result[name]=f.bound(output/name/'receipt.json')
            expected='negative_control_detected' if negative else 'passed'
            if receipt['status']!=expected:
                result['functional_status']=receipt['functional_status']
                raise ValueError(name+' functional evidence did not qualify: '+str(receipt['diagnostics']))
        if clock()>central:raise TimeoutError('Central suite deadline expired during final parsing')
        result.update(status='passed',evidence_status='valid',functional_status='pass',
                      negative_control_status='negative_control_detected')
    except (OSError,ValueError,KeyError,TypeError,RuntimeError,TimeoutError) as error:
        result['diagnostics'].append(type(error).__name__+': '+str(error))
    finally:
        result.update(ended_utc=clock(),elapsed_seconds=clock()-started)
        result['committed_before_deadline']=result['ended_utc']<=result.get('central_deadline_utc',started)
        if not result['committed_before_deadline'] and result['status']=='passed':
            result.update(status='invalid',evidence_status='invalid',functional_status='unverified')
            result['diagnostics'].append('Final receipt was not committed inside the central suite deadline')
        atomic_json(output/'functional.json',result)
        # Final publication also counts. Preserve a late outcome rather than a
        # pass whose JSON serialization crossed the fixed deadline.
        if clock()>result.get('central_deadline_utc',started) and result['status']=='passed':
            result.update(status='invalid',evidence_status='invalid',functional_status='unverified',
                          committed_before_deadline=False,ended_utc=clock(),elapsed_seconds=clock()-started)
            result['diagnostics'].append('Final receipt publication crossed the central deadline')
            atomic_json(output/'functional.json',result)
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--phase-deadline',type=float)
    parser.add_argument('--phase-id',help='Existing active admission phase or finalize_47; never creates a phase')
    args=parser.parse_args(argv)
    result=run(args.root,args.output,phase_deadline=args.phase_deadline,phase_id=args.phase_id)
    print(json.dumps({key:result.get(key) for key in ('status','evidence_status','functional_status','elapsed_seconds','diagnostics')}))
    return 0 if result['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
