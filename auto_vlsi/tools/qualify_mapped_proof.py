"""Bounded C2 normalization qualification using a completed actual netlist.

No synthesis is repeated or imported into formal optimization history. The
probe verifies full coverage and a deliberate mapped-output counterexample.
"""
import argparse
import json
import os
from pathlib import Path
import re
from auto_vlsi.common import ContractError,durable_bytes,file_ref,identity,read_json,write_json
from auto_vlsi.configuration import proof_contract,proof_profile
from auto_vlsi.contracts import AES_SOURCES,DesignSpec
from auto_vlsi.frontend import ElaboratedDesign
from auto_vlsi.proof import consume_native_proof,prepare_native_proof
from auto_vlsi.technology_store import TechnologyStore
from auto_vlsi.tools.qualify_integration import QualificationOwner
from auto_vlsi.tools.qualify_native_smoke import platform


def run(root,fd):
    checkout=Path(__file__).parents[2].resolve()
    os.sched_setaffinity(0,{10,11,12,13})
    os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
    installed=read_json(read_json(checkout/'native_environment_pointer.json')['installation']['path'])
    owner=QualificationOwner(checkout,Path(root).resolve(),fd,installed['icarus'])
    owner.report.update(scope='Mapped proof normalization probe only; not complete entry qualification',native_entry_ready=False)
    try:
        fixture=read_json(checkout/'mapped_fixture.json')
        actual=Path(fixture['actual_netlist']['path'])
        if file_ref(actual)!=fixture['actual_netlist']:
            raise ContractError('Completed actual synthesis artifact changed')
        spec=DesignSpec('aes',AES_SOURCES)
        original_root=checkout/'qualification_inputs/original'
        original=ElaboratedDesign(original_root,spec).inventory()
        if original['elaboration_key']!=fixture['candidate_elaboration']:
            raise ContractError('Mapped probe does not use the exact synthesized source identity')
        tech=platform(checkout)
        resolved=TechnologyStore(checkout/'technology_store').resolve([r['path'] for r in tech['libraries']],
            [r['path'] for r in tech['lefs']],{'profile':'ASAP7_LVT_TT_exact_library_area_and_scaled_LEF_v1'})
        profile=proof_profile(checkout,owner.tools['lec'],resolved)
        def prove(case,kind,revised_root,revised_sources):
            directory=owner.root/'jobs'/case
            b=prepare_native_proof(directory,campaign_id=owner.context_id,kind=kind,spec=spec,golden_root=original_root,golden_sources=AES_SOURCES,
                revised_root=revised_root,revised_sources=revised_sources,candidate_elaboration=original['elaboration_key'],
                original_elaboration=original['elaboration_key'],original_inventory=original,libraries=resolved['libraries'],
                contract=proof_contract(original),profile=profile)
            refs=b['golden_sources']+b['revised_sources']+b['models']+[b['script'],b['template'],file_ref(directory/'binding.json')]
            receipt=owner.execute(case,kind,b['argv'],refs,key=b['cache_key'])
            result=consume_native_proof(directory/'binding.json',receipt,receipt['stdout']['path'],campaign_id=owner.context_id)
            write_json(directory/'independent_proof.json',result)
            owner.report[case]={'status':result['status'],'coverage_complete':result['coverage_complete'],'reasons':result['reasons']}
            owner.publish(current_state='PROOF_CONSUMED',proof_case=case,proof_status=result['status'])
            return result
        prove('c1_original_clone','C1',checkout/'qualification_inputs/clone',AES_SOURCES)
        prove('c2_original','C2',actual.parent,[actual.name])
        raw=actual.read_text()
        match=re.search(r'(?s)(module\s+aes\b.*?;)(.*?)(endmodule)',raw)
        if not match:
            raise ContractError('Actual mapped top is unsupported for the fixed corruption probe')
        declarations=[]
        def save(m):
            declarations.append(m[0]);return '\nAV_PRESERVED_OUTPUT_%d\n'%(len(declarations)-1)
        body=re.sub(r'(?m)^\s*output\b[^;]*;',save,match[2])
        body=re.sub(r'\bread_data\b','av_fault_original_read_data',body)
        for n,value in enumerate(declarations): body=body.replace('AV_PRESERVED_OUTPUT_%d'%n,value)
        declaration='' if re.search(r'\b(?:wire|tri)\b[^;]*\bav_fault_original_read_data\b[^;]*;',body) else 'wire [31:0] av_fault_original_read_data;\n'
        text=raw[:match.start()]+match[1]+body+'\n'+declaration+"assign read_data = av_fault_original_read_data ^ 32'h1;\n"+match[3]+raw[match.end():]
        corrupted=owner.root/'corrupt/final.v'
        durable_bytes(corrupted,text.encode())
        prove('c2_corrupt','C2',corrupted.parent,[corrupted.name])
        statuses={case:owner.report[case]['status'] for case in ('c1_original_clone','c2_original','c2_corrupt')}
        good=statuses=={'c1_original_clone':'PASS_PROVEN','c2_original':'PASS_PROVEN','c2_corrupt':'NEQ'}
        owner.finish('MAPPED_PROFILE_PROBE_PASS_NOT_COMPLETE_ENTRY' if good else 'MAPPED_PROFILE_PROBE_INCOMPLETE')
        return owner.report
    except BaseException as error:
        if owner.store.db is not None:
            owner.publish(status='FAILED',current_state='TERMINAL',error=type(error).__name__+': '+str(error))
            if not owner.runner.active_resources(): owner.finish('FAILED')
        raise
    finally:
        owner.lease.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',required=True)
    parser.add_argument('--inherited-lock-fd',required=True,type=int)
    args=parser.parse_args()
    run(args.root,args.inherited_lock_fd)
