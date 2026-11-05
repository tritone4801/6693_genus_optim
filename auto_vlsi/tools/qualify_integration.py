"""Finite native entry workload, separate from every formal target history."""
from __future__ import annotations
import argparse
from dataclasses import asdict
import getpass
import json
import math
import os
from pathlib import Path
import socket
import sys
import time
from auto_vlsi.catalog import materialize
from auto_vlsi.common import ContractError, durable_bytes, file_ref, identity, read_json, sha256, write_json
from auto_vlsi.configuration import implementation_files, proof_contract, proof_profile, resolved_protocol
from auto_vlsi.contracts import AES_SOURCES, DesignSpec, G0
from auto_vlsi.controller import Session, prior_context_terminal
from auto_vlsi.entry import freeze
from auto_vlsi.frontend import ElaboratedDesign
from auto_vlsi.mutations import SOURCE_MUTATIONS, mutate_sources
from auto_vlsi.native import prepare_synthesis
from auto_vlsi.proof import consume_native_proof, prepare_native_proof
from auto_vlsi.report import seal
from auto_vlsi.resources import GIB, HostRegistry, LegacyHostLease, ResourceAdmission, lock_identity
from auto_vlsi.runtime import NativeStageRunner
from auto_vlsi.state import BoundedExecutionClock, StateStore
from auto_vlsi.technology_store import TechnologyStore, consume_native_measurement
from auto_vlsi.tools.qualify_native_smoke import platform


class QualificationOwner:
    def __init__(self, checkout, root, fd, icarus):
        self.checkout, self.root = checkout, root
        self.clock = BoundedExecutionClock.start_bounded(28800)
        self.lease = LegacyHostLease(lock_identity('/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/.expensive_job.lock'))
        self.lease.fd = fd
        self.lease.check()
        self.context_id = 'auto_vlsi_native_entry_'+checkout.name
        self.implementation = implementation_files(checkout)
        st = checkout.stat()
        request = {'schema_version':'auto_vlsi.controlled_entry_workload.v1','main_campaign_permission':False,
                   'budget_s':28800,'profile_scope':'controlled stop budgets, not calibrated target predictions'}
        write_json(checkout/'native_entry_request.json',request)
        stages = {kind:{'cap_s':1800 if kind!='GENUS' else 3600,'memory_bound_bytes':4*GIB,
            'incremental_peak_bytes':GIB,'incremental_peak_inodes':1000,'qualification_evidence':file_ref(checkout/'native_entry_request.json'),
            'license_features':features} for kind,features in (('C1',['Conformal_Ultra','Conformal_Asic']),('C2',['Conformal_Ultra','Conformal_Asic']),('GENUS',['Genus_Synthesis']))}
        for kind,cap,memory in (('PREPARE',20,128*1024**2),('CATALOG',600,2*GIB),('TARGET_C0',600,2*GIB)):
            stages[kind] = dict(stages['C1'],cap_s=cap,memory_bound_bytes=memory,license_features=[])
        self.profile = {'schema_version':'auto_vlsi.resource_profile.v1','execution_context':'QUALIFICATION',
            'host':socket.getfqdn(),'user':getpass.getuser(),'uid':os.getuid(),'cpu_pool':[10,11,12,13],'lane_masks':[[10,11]],
            'serial_fallback_authorized':True,'memory_soft_bytes':12*GIB,'system_reserve_bytes':3*GIB,'helper_memory_bound_bytes':GIB,
            'user_resource_amendment':{'version':'user_actual_resources_20261104_v1','authority':'Explicit user actual-resource and serial-validation authorization.','report_actual_resources':True},
            'writable_root':str(checkout),'writable_root_identity':{'path':str(checkout),'dev':st.st_dev,'ino':st.st_ino,'uid':st.st_uid},
            'shared_lock':self.lease.binding,'stage_profiles':stages,'qualified_license_capacities':{'Genus_Synthesis':1,'Conformal_Ultra':1,'Conformal_Asic':1},
            'unknown_license_policy':'bounded_single_checkout_probe','lmutil':'/tools/cadence/IC23.10.000/bin/lmutil',
            'observation_max_age_s':60,'observation_interval_s':.25,'cleanup_allowance_s':15}
        self.store = StateStore(root,create=True,campaign_id=self.context_id,protocol_sha256=identity('auto_vlsi.entry_workload.v1',request),clock=self.clock,context_kind='QUALIFICATION')
        self.registry = HostRegistry(checkout.parent/'AUTO_VLSI_HOST_REGISTRY_20261104.json',self.lease,project_id='AUTO_VLSI_20261104')
        actor = self.registry.claim(context_id=self.context_id,context_kind='QUALIFICATION',campaign_root=root,clock_anchor=self.clock.checkpoint(),
                                    protocol_sha256=self.store.metadata()['protocol_sha256'],prior_terminal=prior_context_terminal)
        self.tools = {name:{'executable':path,'build':build,'file':file_ref(path)} for name,path,build in (
            ('genus','/tools/cadence/GENUS/21.16/bin/genus','21.16-s062_1'),('lec','/tools/cadence/CONFRML/21.20/bin/lec','21.20-s200'))}
        authority = {'schema_version':'auto_vlsi.execution_authority.v1','campaign_id':self.context_id,'context_kind':'QUALIFICATION',
            'resource_profile_sha256':identity('auto_vlsi.resource_profile.v1',self.profile),'registry_actor':actor,
            'scope':'CONTROLLED_QUALIFICATION_ONLY','main_campaign_permission':False,'bounds_are_calibrated_predictions':False,
            'qualification_purpose':'Complete native proof/settings/fault cases and emitted-target integration', 'execution_budget_s':28800,
            'implementation_files':self.implementation,'tools':[file_ref(sys.executable)]+[t['file'] for t in self.tools.values()],
            'allowed_python_modules':['auto_vlsi.tools.native_guard_fixture','auto_vlsi.tools.qualify_catalog','auto_vlsi.tools.qualify_target_c0']}
        write_json(root/'execution_authority.json',authority)
        self.runner = NativeStageRunner(root,self.store,admission=ResourceAdmission(self.profile,self.clock,self.lease),registry=self.registry,
                                        execution_authority=file_ref(root/'execution_authority.json'))
        self.report = {'schema_version':'auto_vlsi.native_entry_workload_result.v1','status':'RUNNING','main_campaign_started':False,
                       'native_eda_attempts':0,'stages':[],'resource_profile':self.profile,'native_proofs':[]}
        self.icarus = icarus
        write_json(checkout/'observation_context.json',{'campaign_root':str(root)})

    def publish(self,**fields):
        self.report.update(fields,elapsed_s=self.clock.elapsed())
        write_json(self.root/'status.json',self.report,replace=(self.root/'status.json').exists())
        print(json.dumps(fields),flush=True)

    def execute(self,stage_id,kind,argv,refs,*,cwd=None,environment=None,key=None):
        spec = {'schema_version':'auto_vlsi.stage_spec.v1','campaign_id':self.context_id,'trial_id':stage_id,'stage_id':stage_id,'kind':kind,
            'input_key':key or identity('auto_vlsi.qualification_stage.v1',{'argv':argv,'inputs':refs}),'argv':argv,'inputs':refs,
            'cwd':str(cwd or self.checkout),'environment':environment or {},'lane':0,'required_path_s':self.profile['stage_profiles'][kind]['cap_s']+30}
        while True:
            if self.clock.remaining()<spec['required_path_s']:
                raise ContractError('The finite qualification envelope has no complete remaining stage path')
            observed=self.runner.launch(spec)
            if observed['state']!='ADMISSION_WAIT':
                break
            self.publish(current_state='ADMISSION_WAIT',pending_stage=stage_id,reasons=observed['admission']['reasons'])
            time.sleep(1)
        if kind in ('C1','C2','GENUS'):
            self.report['native_eda_attempts']+=1
        self.publish(current_state='STAGE_RUNNING',pending_stage=stage_id)
        while observed['state'] in ('RUNNING','OWNERSHIP_PENDING'):
            time.sleep(.25)
            observed=self.runner.reconcile(stage_id)
        self.store.stage_update(stage_id,observed['state'],receipt=observed.get('receipt_ref'))
        self.report['stages'].append({'stage_id':stage_id,'kind':kind,'state':observed['state'],'receipt':observed.get('receipt_ref')})
        return observed['receipt']

    def finish(self,status):
        self.publish(status=status,current_state='TERMINAL',clock=self.clock.checkpoint())
        if self.runner.active_resources():
            raise ContractError('Qualification descendants remain unresolved')
        self.store.seal({'status':status,'main_campaign_started':False})
        self.store.export_events(self.root/'events.jsonl')
        write_json(self.root/'result.json',self.report)
        self.store.close()


def run(root,fd):
    checkout=Path(__file__).parents[2].resolve()
    os.sched_setaffinity(0,{10,11,12,13})
    os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
    installation=read_json(checkout/'native_environment_pointer.json')
    installed=read_json(installation['installation']['path'])
    if file_ref(installation['installation']['path'])!=installation['installation']:
        raise ContractError('Offline native environment installation identity changed')
    icarus=installed['icarus']
    owner=QualificationOwner(checkout,checkout/'qualification_checks',fd,icarus)
    try:
        def successful(r):
            if r['state']!='SUCCEEDED' or r['exit_code']!=0:
                raise ContractError('Native qualification helper/synthesis failed: '+r['stage_id'])
            return r
        guard=successful(owner.execute('guard','PREPARE',[sys.executable,'-m','auto_vlsi.tools.native_guard_fixture'],owner.implementation))
        facts=json.loads(Path(guard['stdout']['path']).read_text())
        if facts['before']!=[10,11] or facts['after']!=[10,11] or facts['widened'] or facts['escaped']:
            raise ContractError('The actual selected-CPU guard failed')
        settings=checkout/'native_settings.tsv'
        script=file_ref(checkout/'auto_vlsi/native/qualify_settings.tcl')
        receipt=successful(owner.execute('native_settings','GENUS',[owner.tools['genus']['executable'],'-no_gui','-batch','-files',script['path']],
            [script],environment={'AV_SETTINGS_TABLE':str(settings)}))
        settings_case={'script':script,'table':file_ref(settings),'receipt':file_ref(owner.root/'stages/native_settings/receipt.json')}
        compiler_environment={'AUTO_VLSI_IVERILOG':icarus['executable'],'AUTO_VLSI_VVP':icarus['vvp'],'AUTO_VLSI_IVL_ROOT':icarus['ivl_root']}
        from auto_vlsi.leaf_check import Icarus
        compiler_refs=Icarus(**icarus).fingerprint()['files']
        vendor_refs=[file_ref(p) for p in (checkout/'auto_vlsi/vendor').rglob('*') if p.is_file()]
        catalog_root=checkout/'generic_catalog'
        successful(owner.execute('catalog','CATALOG',[sys.executable,'-m','auto_vlsi.tools.qualify_catalog','--out',str(catalog_root)],
            vendor_refs+compiler_refs,environment=compiler_environment))
        matrix_root=checkout/'target_c0_matrix'
        catalog=read_json(catalog_root/'catalog.json')
        catalog_refs=[file_ref(catalog_root/r['path']) for e in catalog['entries'] for r in e['sources']]
        successful(owner.execute('target_c0','TARGET_C0',[sys.executable,'-m','auto_vlsi.tools.qualify_target_c0','--catalog',str(catalog_root),'--out',str(matrix_root)],
            vendor_refs+compiler_refs+catalog_refs+[file_ref(catalog_root/'catalog.json')],environment=compiler_environment))
        spec=DesignSpec('aes',AES_SOURCES)
        original_root=checkout/'qualification_inputs/original'
        original=ElaboratedDesign(original_root,spec).inventory()
        write_json(owner.root/'original_inventory.json',original)
        technology=TechnologyStore(checkout/'technology_store')
        tech=platform(checkout)
        resolved=technology.resolve([r['path'] for r in tech['libraries']],[r['path'] for r in tech['lefs']],
            {'profile':'ASAP7_LVT_TT_exact_library_area_and_scaled_LEF_v1'})
        profile=proof_profile(checkout,owner.tools['lec'],resolved)
        contract=proof_contract(original)
        r0=materialize(original_root,spec,original,catalog_root,catalog,'forward:original','inverse:original',owner.root/'r0')
        canright=materialize(original_root,spec,original,catalog_root,catalog,'forward:canright','inverse:original',owner.root/'canright')
        def prove(case,kind,revised_root,revised_sources,candidate_key,*,golden_root=original_root,golden_sources=AES_SOURCES,models=None):
            actual_profile=dict(profile,models=[file_ref(p) for p in models]) if models is not None else profile
            libraries=models if models is not None else resolved['libraries']
            directory=owner.root/'jobs'/case
            b=prepare_native_proof(directory,campaign_id=owner.context_id,kind=kind,spec=spec,golden_root=golden_root,golden_sources=golden_sources,
                revised_root=revised_root,revised_sources=revised_sources,candidate_elaboration=candidate_key,original_elaboration=original['elaboration_key'],
                original_inventory=original,libraries=libraries,contract=contract,profile=actual_profile)
            refs=b['golden_sources']+b['revised_sources']+b['models']+[b['script'],b['template'],file_ref(directory/'binding.json')]
            r=owner.execute(case,kind,b['argv'],refs,key=b['cache_key'])
            result=consume_native_proof(directory/'binding.json',r,r['stdout']['path'],campaign_id=owner.context_id)
            write_json(directory/'independent_proof.json',result)
            owner.report['native_proofs'].append({'case_id':case,'binding':file_ref(directory/'binding.json'),
                'receipt':file_ref(owner.root/'stages'/case/'receipt.json')})
            owner.publish(current_state='PROOF_CONSUMED',proof_case=case,proof_status=result['status'])
            return result
        if prove('c1_original_clone','C1',checkout/'qualification_inputs/clone',AES_SOURCES,original['elaboration_key'])['status']!='PASS_PROVEN':
            raise ContractError('Original-clone complete native C1 failed')
        if prove('c1_canright','C1',owner.root/'canright',canright['design_spec']['sources'],canright['elaboration_key'])['status']!='PASS_PROVEN':
            raise ContractError('Canright complete native C1 failed')
        smoke_protocol={'configuration_state':'CONTROLLED_QUALIFICATION','qualification_probe_recipes':['MHH'],'platform':tech,'resource_profile':owner.profile,
            'timing':{'period_s':1e-9,'output_load_F':2.5727120000000004e-15},'genus_profile':{'producer':file_ref(checkout/'auto_vlsi/native/synthesize.tcl'),'tool':owner.tools['genus']}}
        b=prepare_synthesis(owner.root/'jobs/g0_original',campaign_id=owner.context_id,candidate_root=owner.root/'r0',candidate=r0,recipe=G0,protocol=smoke_protocol)
        successful(owner.execute('g0_original','GENUS',b['argv'],b['inputs']+[file_ref(owner.root/'jobs/g0_original/binding.json')],
            cwd=b['cwd'],environment=b['environment'],key=b['input_key']))
        actual=Path(b['actual_netlist_path'])
        measured,policy=consume_native_measurement(b['output_directory'],dict(b['expected_identity'],artifact_sha256=sha256(actual)),resolved)
        write_json(owner.root/'jobs/g0_original/independent_measurement.json',{'measurement':measured,'cell_policy':policy})
        if prove('c2_original','C2',actual.parent,[actual.name],original['elaboration_key'])['status']!='PASS_PROVEN':
            raise ContractError('Mapped original complete native C2 failed')
        source_contents={p:(original_root/p).read_bytes() for p in AES_SOURCES}
        for case in SOURCE_MUTATIONS:
            faulty=owner.root/'mutations'/case
            for path,raw in mutate_sources(source_contents,case).items():
                durable_bytes(faulty/path,raw)
            prove(case,'C1',faulty,AES_SOURCES,identity('auto_vlsi.deliberate_fault.v1',{'case':case,'sources':[file_ref(faulty/p) for p in AES_SOURCES]}))
        missing=owner.root/'mutations/missing_module'
        for path,raw in source_contents.items():
            if not path.endswith('/aes_sbox.v'):
                durable_bytes(missing/path,raw)
        prove('missing_module','C1',missing,[p for p in AES_SOURCES if not p.endswith('/aes_sbox.v')],identity('auto_vlsi.deliberate_fault.v1','missing_module'))
        # Preserve top-level interface, invert one actual mapped output bit.
        import re
        raw=actual.read_text()
        match=re.search(r'(?s)(module\s+aes\b.*?;)(.*?)(endmodule)',raw)
        if not match:
            raise ContractError('Actual mapped top cannot support the fixed output-corruption fixture')
        body=match[2]
        declarations=[]
        def preserve_output(m):
            declarations.append(m[0]); return '\nAV_PRESERVED_OUTPUT_%d\n' % (len(declarations)-1)
        body=re.sub(r'(?m)^\s*output\b[^;]*;',preserve_output,body)
        body=re.sub(r'\bread_data\b','av_fault_original_read_data',body)
        for n,declaration in enumerate(declarations):
            body=body.replace('AV_PRESERVED_OUTPUT_%d'%n,declaration)
        corrupt=owner.root/'mutations/c2_corrupt/final.v'
        declaration='' if re.search(r'\b(?:wire|tri)\b[^;]*\bav_fault_original_read_data\b[^;]*;',body) else 'wire [31:0] av_fault_original_read_data;\n'
        changed=raw[:match.start()]+match[1]+body+'\n'+declaration+"assign read_data = av_fault_original_read_data ^ 32'h1;\n"+match[3]+raw[match.end():]
        durable_bytes(corrupt,changed.encode())
        prove('c2_corrupt','C2',corrupt.parent,[corrupt.name],original['elaboration_key'])
        empty=owner.root/'mutations/missing_models/empty.lib'
        durable_bytes(empty,b'library (empty_qualification_model) { }\n')
        defective_models=list(resolved['libraries'])
        defective_models[3]=str(empty)
        prove('missing_models','C2',actual.parent,[actual.name],original['elaboration_key'],models=defective_models)
        # Conservative serial profile is supported by the observed workload.
        final_profile=dict(owner.profile,execution_context='MAIN',unknown_license_policy='qualified_single_no_wait_attempt')
        qualified_stages={}
        for kind in ('C1','GENUS','C2'):
            samples=[read_json(s['receipt']['path']) for s in owner.report['stages'] if s['kind']==kind]
            cap=max(300 if kind!='GENUS' else 600,math.ceil(max(r['service_wall_s'] for r in samples)*3+60))
            qualified_stages[kind]=dict(owner.profile['stage_profiles'][kind],cap_s=cap,
                memory_bound_bytes=max(2*GIB,math.ceil(max(r['memory_peak_sampled_rss_sum_bytes'] for r in samples)*2+256*1024**2)),
                qualification_evidence={'observed_receipts':[s['receipt'] for s in owner.report['stages'] if s['kind']==kind],
                'method':'3x observed wall plus 60s; max(2GiB,2x sampled RSS sum plus 256MiB); representative conservative engineering envelope, no probabilistic guarantee'})
        qualified_stages['C0']=dict(qualified_stages['C1'],cap_s=180,memory_bound_bytes=2*GIB,license_features=[])
        final_profile['stage_profiles']=qualified_stages
        protocol=resolved_protocol(checkout,catalog_root=catalog_root,original=original,platform=tech,resolved=resolved,
            resource_profile=final_profile,tools=owner.tools,icarus=icarus,cell_policy=policy)
        config=checkout/'resolved_protocol.json'
        write_json(config,protocol)
        proof_cases=owner.report['native_proofs'][:]
        qualification_clock=owner.clock.checkpoint()
        owner.finish('NATIVE_CASES_COMPLETE_PENDING_INDEPENDENT_ENTRY')
        session=Session(root,config,create=True,campaign_id=owner.context_id+'_integration',context_kind='QUALIFICATION',bounded_seconds=21600,inherited_lock_fd=os.dup(fd))
        write_json(checkout/'observation_context.json',{'campaign_root':str(Path(root).resolve())},replace=True)
        try:
            status=session.run_search(maximum_trials=2)
            integration=seal(session,status)
        finally:
            session.close()
        request={'schema_version':'auto_vlsi.entry_request.v1','resolved_protocol':file_ref(config),'implementation_files':owner.implementation,
            'native_guard':file_ref(owner.root/'stages/guard/receipt.json'),'native_settings':settings_case,'native_proofs':proof_cases,'target_c0_matrix':file_ref(matrix_root/'result.json'),
            'qualification_started_utc':qualification_clock['started_utc'],'qualification_deadline_utc':qualification_clock['deadline_utc'],
            'software_tests':{'execution':file_ref(checkout/'software_qualification/execution.json'),'xml':file_ref(checkout/'software_qualification/local_software_tests.xml')},
            'integration_root':str(Path(root).resolve()),'integrated_trial_id':'trial_0002'}
        request_path=checkout/'entry_evidence.json'
        write_json(request_path,request)
        # The original descriptor retains the same exclusion across both
        # contexts; Session owns only its duplicate and cannot release it.
        owner.lease.check()
        frozen=freeze(config,request_path,checkout/'frozen_protocol')
        write_json(checkout/'qualification_result.json',{'status':'QUALIFIED','main_campaign_started':False,
            'frozen_protocol':file_ref(checkout/'frozen_protocol/protocol.json'),'integration_status':integration['campaign_status']})
        return frozen
    except BaseException as error:
        if owner.store.db is not None and not owner.store.metadata()['sealed']:
            owner.publish(status='FAILED',current_state='TERMINAL',error=type(error).__name__+': '+str(error))
            if not owner.runner.active_resources():
                owner.finish('FAILED')
        raise
    finally:
        owner.lease.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',required=True)
    parser.add_argument('--inherited-lock-fd',required=True,type=int)
    args=parser.parse_args()
    run(args.root,args.inherited_lock_fd)
