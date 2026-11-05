"""Reparse a closed native matrix, then run fresh integrated qualification.

Retained cases qualify the current parser only after exact current command
rederivation. No retained PPA or target proof enters the formal search cache.
"""
import argparse
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import sys
from auto_vlsi.common import ContractError,file_ref,read_json,write_json
from auto_vlsi.configuration import resolved_protocol
from auto_vlsi.contracts import AES_SOURCES,DesignSpec
from auto_vlsi.controller import Session
from auto_vlsi.entry import NEGATIVE_CASES,POSITIVE_CASES,freeze,verify_source_fault,verify_terminal_stage
from auto_vlsi.frontend import ElaboratedDesign
from auto_vlsi.leaf_check import Icarus
from auto_vlsi.proof import consume_native_proof
from auto_vlsi.qualification_replay import verify_case_binding
from auto_vlsi.report import seal
from auto_vlsi.resources import GIB
from auto_vlsi.technology_store import TechnologyStore,consume_native_measurement
from auto_vlsi.tools.qualify_integration import QualificationOwner
from auto_vlsi.tools.qualify_native_smoke import platform


def run(root,fd):
    checkout=Path(__file__).parents[2].resolve()
    os.sched_setaffinity(0,{10,11,12,13})
    os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
    installed=read_json(read_json(checkout/'native_environment_pointer.json')['installation']['path'])
    icarus=installed['icarus']
    owner=QualificationOwner(checkout,checkout/'qualification_checks',fd,icarus)
    try:
        retained=read_json(checkout/'retained_native_cases.json')
        if retained['schema_version']!='auto_vlsi.retained_native_cases.v1':
            raise ContractError('Unknown retained qualification evidence contract')
        for key in ('report','resolved_protocol','original_inventory','measurement','synthesis_binding'):
            if file_ref(retained[key]['path'])!=retained[key]:
                raise ContractError('Retained qualification artifact changed: '+key)
        old=read_json(retained['report']['path'])
        if old['status']!='NATIVE_CASES_COMPLETE_PENDING_INDEPENDENT_ENTRY' or old['main_campaign_started']:
            raise ContractError('Retained qualification is not a closed, separate native matrix')
        original=ElaboratedDesign(checkout/'qualification_inputs/original',DesignSpec('aes',AES_SOURCES)).inventory()
        tech=platform(checkout)
        resolved=TechnologyStore(checkout/'technology_store').resolve([r['path'] for r in tech['libraries']],
            [r['path'] for r in tech['lefs']],{'profile':'ASAP7_LVT_TT_exact_library_area_and_scaled_LEF_v1'})
        synthesis=read_json(retained['synthesis_binding']['path'])
        measured,policy=consume_native_measurement(synthesis['output_directory'],
            dict(synthesis['expected_identity'],artifact_sha256=file_ref(synthesis['actual_netlist_path'])['sha256']),resolved)
        write_json(owner.root/'qualification_measurement_recheck.json',{'measurement':measured,'cell_policy':policy,
            'scope':'qualification only, never a formal baseline or training row'})
        # Only source/model/command qualification is borrowed. Native settings,
        # C0, runtime guard and both integrated trials run in this new context.
        from auto_vlsi.configuration import proof_contract,proof_profile
        check_protocol={'design_spec':DesignSpec('aes',AES_SOURCES).record(),'original_sources':original['source_manifest'],
            'equivalence_contract':proof_contract(original),'proof_profile':proof_profile(checkout,owner.tools['lec'],resolved)}
        cases={r['case_id']:r for r in old['native_proofs']}
        if set(cases)!=POSITIVE_CASES|NEGATIVE_CASES:
            raise ContractError('Retained matrix is incomplete')
        verdicts={}
        for name,case in cases.items():
            replay=verify_case_binding(case['binding']['path'],case=name,original_inventory=original,protocol=check_protocol)
            _,receipt=verify_terminal_stage(case['receipt'])
            binding=read_json(case['binding']['path'])
            verify_source_fault(name,binding,original['source_manifest'])
            result=consume_native_proof(case['binding']['path'],receipt,receipt['stdout']['path'],campaign_id=binding['campaign_id'])
            if name in POSITIVE_CASES and result['status']!='PASS_PROVEN':
                raise ContractError('Retained complete positive did not requalify: '+name+' '+str(result['reasons']))
            if name in NEGATIVE_CASES and result['status'] in ('PASS_PROVEN','PASS_IDENTITY','TIMEOUT'):
                raise ContractError('Retained native fault was accepted or timed out: '+name)
            if name in ('wrong_leaf_bit','swapped_byte','c2_corrupt') and result['status']!='NEQ':
                raise ContractError('Retained complete functional counterexample did not close: '+name+' '+str(result['reasons']))
            write_json(owner.root/(name+'_requalified.json'),{'command_derivation':replay,'proof':result})
            verdicts[name]=result['status']
        owner.report.update(native_proofs=old['native_proofs'],retained_native_cases=retained,
                            retained_case_verdicts=verdicts,referenced_qualification_stages=old['stages'])
        owner.publish(current_state='RETAINED_NATIVE_MATRIX_REQUALIFIED',verdicts=verdicts)
        def successful(receipt):
            if receipt['state']!='SUCCEEDED' or receipt['exit_code']!=0:
                raise ContractError('Fresh native qualification helper failed: '+receipt['stage_id'])
            return receipt
        successful(owner.execute('guard','PREPARE',[sys.executable,'-m','auto_vlsi.tools.native_guard_fixture'],owner.implementation))
        settings=checkout/'native_settings.tsv'
        script=file_ref(checkout/'auto_vlsi/native/qualify_settings.tcl')
        successful(owner.execute('native_settings','GENUS',[owner.tools['genus']['executable'],'-no_gui','-batch','-files',script['path']],
            [script],environment={'AV_SETTINGS_TABLE':str(settings)}))
        settings_case={'script':script,'table':file_ref(settings),'receipt':file_ref(owner.root/'stages/native_settings/receipt.json')}
        environment={'AUTO_VLSI_IVERILOG':icarus['executable'],'AUTO_VLSI_VVP':icarus['vvp'],'AUTO_VLSI_IVL_ROOT':icarus['ivl_root']}
        compiler_refs=Icarus(**icarus).fingerprint()['files']
        vendor_refs=[file_ref(p) for p in (checkout/'auto_vlsi/vendor').rglob('*') if p.is_file()]
        catalog_root=checkout/'generic_catalog'
        successful(owner.execute('catalog','CATALOG',[sys.executable,'-m','auto_vlsi.tools.qualify_catalog','--out',str(catalog_root)],
            vendor_refs+compiler_refs,environment=environment))
        matrix_root=checkout/'target_c0_matrix'
        catalog=read_json(catalog_root/'catalog.json')
        catalog_refs=[file_ref(catalog_root/r['path']) for e in catalog['entries'] for r in e['sources']]
        successful(owner.execute('target_c0','TARGET_C0',[sys.executable,'-m','auto_vlsi.tools.qualify_target_c0','--catalog',str(catalog_root),'--out',str(matrix_root)],
            vendor_refs+compiler_refs+catalog_refs+[file_ref(catalog_root/'catalog.json')],environment=environment))
        final_profile=deepcopy(owner.profile)
        final_profile.update(execution_context='MAIN',unknown_license_policy='qualified_single_no_wait_attempt')
        stages={}
        for kind in ('C1','GENUS','C2'):
            refs=[s['receipt'] for s in old['stages'] if s['kind']==kind]
            samples=[read_json(ref['path']) for ref in refs]
            stages[kind]=dict(owner.profile['stage_profiles'][kind],
                cap_s=max(300 if kind!='GENUS' else 600,math.ceil(max(r['service_wall_s'] for r in samples)*3+60)),
                memory_bound_bytes=max(2*GIB,math.ceil(max(r['memory_peak_sampled_rss_sum_bytes'] for r in samples)*2+256*1024**2)),
                qualification_evidence={'observed_receipts':refs,'method':'3x observed wall plus 60s; max(2GiB,2x sampled RSS sum plus 256MiB); conservative engineering bounds'})
        stages['C0']=dict(stages['C1'],cap_s=180,memory_bound_bytes=2*GIB,license_features=[])
        final_profile['stage_profiles']=stages
        protocol=resolved_protocol(checkout,catalog_root=catalog_root,original=original,platform=tech,resolved=resolved,
            resource_profile=final_profile,tools=owner.tools,icarus=icarus,cell_policy=policy)
        config=checkout/'resolved_protocol.json'
        write_json(config,protocol)
        qualification_clock=owner.clock.checkpoint()
        owner.finish('NATIVE_CASES_COMPLETE_PENDING_INDEPENDENT_ENTRY')
        session=Session(root,config,create=True,campaign_id=owner.context_id+'_integration',context_kind='QUALIFICATION',
            bounded_seconds=21600,inherited_lock_fd=os.dup(fd))
        write_json(checkout/'observation_context.json',{'campaign_root':str(Path(root).resolve())},replace=True)
        try:
            integration=seal(session,session.run_search(maximum_trials=2))
        finally:
            session.close()
        request={'schema_version':'auto_vlsi.entry_request.v1','resolved_protocol':file_ref(config),'implementation_files':owner.implementation,
            'native_guard':file_ref(owner.root/'stages/guard/receipt.json'),'native_settings':settings_case,'native_proofs':old['native_proofs'],
            'target_c0_matrix':file_ref(matrix_root/'result.json'),'qualification_started_utc':qualification_clock['started_utc'],
            'qualification_deadline_utc':qualification_clock['deadline_utc'],'retained_native_cases':retained,
            'software_tests':{'execution':file_ref(checkout/'software_qualification/execution.json'),'xml':file_ref(checkout/'software_qualification/local_software_tests.xml')},
            'integration_root':str(Path(root).resolve()),'integrated_trial_id':'trial_0002'}
        write_json(checkout/'entry_evidence.json',request)
        owner.lease.check()
        frozen=freeze(config,checkout/'entry_evidence.json',checkout/'frozen_protocol')
        write_json(checkout/'qualification_result.json',{'status':'QUALIFIED','main_campaign_started':False,
            'frozen_protocol':file_ref(checkout/'frozen_protocol/protocol.json'),'integration_status':integration['campaign_status']})
        return frozen
    except BaseException as error:
        if owner.store.db is not None and not owner.store.metadata()['sealed']:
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
