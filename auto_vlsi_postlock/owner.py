"""Separately bounded post-lock singleton owner using the qualified supervisor."""
from copy import deepcopy
import os
import resource
from pathlib import Path
import sys
import time
from auto_vlsi.common import ContractError, file_ref, identity, read_json, write_json
from auto_vlsi.controller import prior_context_terminal
from auto_vlsi.resources import GIB, HostRegistry, LegacyHostLease, ResourceAdmission
from auto_vlsi.runtime import NativeStageRunner
from auto_vlsi.state import BoundedExecutionClock, StateStore


class PhysicalOwner:
    def __init__(self, root, protocol, inherited_fd, implementation,*,clock_anchor=None,prequalification=False):
        self.root=Path(root).resolve()
        self.lease=LegacyHostLease(protocol['resource_profile']['shared_lock'])
        self.lease.fd=inherited_fd
        self.lease.check()
        self.cpu_started=resource.getrusage(resource.RUSAGE_SELF)
        budget=7200 if prequalification else 21600
        self.clock=BoundedExecutionClock(clock_anchor) if clock_anchor is not None else BoundedExecutionClock.start_bounded(budget)
        if self.clock.BUDGET != budget:
            raise ContractError('Physical context must retain its declared original envelope')
        self.context_id=self.root.parent.name+'_'+self.root.name
        self.store=StateStore(self.root,create=True,campaign_id=self.context_id,
            protocol_sha256=identity('auto_vlsi.postlock_physical.v1',{'parent_protocol':protocol,'budget_s':budget}),
            clock=self.clock,context_kind='QUALIFICATION')
        self.profile=deepcopy(protocol['resource_profile'])
        st=self.root.parent.stat()
        self.profile.update(execution_context='QUALIFICATION',unknown_license_policy='bounded_single_checkout_probe',
            writable_root=str(self.root.parent),writable_root_identity={'path':str(self.root.parent),'dev':st.st_dev,'ino':st.st_ino,'uid':st.st_uid})
        request={'schema_version':'auto_vlsi.physical_execution_request.v1','budget_s':budget,'main_campaign_permission':False,
                 'bounds_are_calibrated_predictions':False,'native_cpu_ceiling':2,'project_cpu_ceiling':4,
                 'license_policy':'one serialized Innovus process, -wait 0, bounded actual checkout; no advance seat availability claim'}
        if clock_anchor is not None:
            request.update(original_clock_preserved=True,clock=self.clock.checkpoint())
        write_json(self.root/'request.json',request)
        def stage(cap,memory):
            return {'cap_s':cap,'memory_bound_bytes':memory,'incremental_peak_bytes':2*GIB,'incremental_peak_inodes':5000,
                    'license_features':[],'qualification_evidence':file_ref(self.root/'request.json')}
        self.profile['stage_profiles']={'INNOVUS_CHECK':stage(180,2*GIB),'INNOVUS':stage(5400,6*GIB),'C2':stage(1800,4*GIB)}
        if prequalification:
            self.profile['stage_profiles']={'INNOVUS_CHECK':stage(180,2*GIB),
                'FLOORPLAN_CHECK':stage(1800,6*GIB),'PLACE_CTS_CHECK':stage(3600,6*GIB)}
        self.registry=HostRegistry(protocol['host_registry_path'],self.lease,project_id=protocol['project_id'])
        actor=self.registry.claim(context_id=self.context_id,context_kind='QUALIFICATION',campaign_root=self.root,
            clock_anchor=self.clock.checkpoint(),protocol_sha256=self.store.metadata()['protocol_sha256'],prior_terminal=prior_context_terminal)
        innovus='/tools/cadence/INNOVUS/21.16/bin/innovus'
        self.tools={'innovus':file_ref(innovus),'lec':protocol['proof_profile']['tool']['file'],'python':file_ref(sys.executable)}
        authority={'schema_version':'auto_vlsi.execution_authority.v1','campaign_id':self.context_id,'context_kind':'QUALIFICATION',
            'resource_profile_sha256':identity('auto_vlsi.resource_profile.v1',self.profile),'registry_actor':actor,
            'scope':'CONTROLLED_QUALIFICATION_ONLY','main_campaign_permission':False,'bounds_are_calibrated_predictions':False,
            'qualification_purpose':'Post-lock matched physical qualification and confirmation; parent read only',
            'execution_budget_s':budget,'implementation_files':implementation,'tools':list(self.tools.values()),'allowed_python_modules':[]}
        write_json(self.root/'execution_authority.json',authority)
        write_json(self.root/'resource_profile.json',self.profile)
        self.runner=NativeStageRunner(self.root,self.store,python=sys.executable,
            admission=ResourceAdmission(self.profile,self.clock,self.lease),registry=self.registry,
            execution_authority=file_ref(self.root/'execution_authority.json'))
        self.report={'schema_version':'auto_vlsi.physical_progress.v1','main_history_modified':False,'stages':[],'status':'RUNNING'}

    def publish(self,**fields):
        self.report.update(fields,elapsed_s=self.clock.elapsed(),remaining_s=self.clock.remaining())
        write_json(self.root/'status.json',self.report,replace=(self.root/'status.json').exists())
        print(fields,flush=True)

    def execute(self,stage_id,kind,argv,refs,*,cwd=None,environment=None,key=None,remaining_path_s=None,phase_end_elapsed_s=None):
        unique={}
        for ref in refs:
            if ref['path'] in unique and ref!=unique[ref['path']]:
                raise ContractError('Contradictory physical input identity')
            unique[ref['path']]=ref
        spec={'schema_version':'auto_vlsi.stage_spec.v1','campaign_id':self.context_id,'trial_id':stage_id,'stage_id':stage_id,'kind':kind,
              'input_key':key or identity('auto_vlsi.physical_stage.v1',{'argv':argv,'inputs':list(unique.values())}),
              'argv':argv,'inputs':list(unique.values()),'cwd':str(cwd or self.root.parent),'environment':environment or {},'lane':0,
              'required_path_s':remaining_path_s or self.profile['stage_profiles'][kind]['cap_s']+30}
        while True:
            if (self.clock.remaining()<spec['required_path_s'] or
                    phase_end_elapsed_s is not None and self.clock.elapsed()>=phase_end_elapsed_s):
                raise ContractError('The declared physical workload no longer fits its original finite deadline')
            observed=self.runner.launch(spec)
            if observed['state']!='ADMISSION_WAIT':
                break
            self.publish(current_state='ADMISSION_WAIT',stage_id=stage_id,reasons=observed['admission']['reasons'])
            time.sleep(1)
        self.publish(current_state='STAGE_RUNNING',stage_id=stage_id)
        cancelled = False
        while observed['state'] in ('RUNNING','OWNERSHIP_PENDING'):
            if (phase_end_elapsed_s is not None and self.clock.elapsed()>=phase_end_elapsed_s and
                    not cancelled and (self.root/'stages'/stage_id/'started.json').is_file()):
                self.runner.cancel(stage_id,'Declared physical qualification milestone expired')
                cancelled = True
            time.sleep(.25)
            observed=self.runner.reconcile(stage_id)
        self.store.stage_update(stage_id,observed['state'],receipt=observed.get('receipt_ref'))
        self.report['stages'].append({'stage_id':stage_id,'state':observed['state'],'receipt':observed.get('receipt_ref')})
        self.publish(current_state='STAGE_TERMINAL',stage_id=stage_id,stage_state=observed['state'])
        return observed['receipt']

    def finish(self,result):
        if self.runner.active_resources():
            raise ContractError('Physical descendants remain unresolved')
        if self.clock.elapsed()>self.clock.BUDGET:
            result.update(status='UNAVAILABLE',cause='Physical execution/consumption exceeded its original separately declared deadline',
                area_gain_percent=None,positive_area_gain_persists=None,strict_3_percent_persists=None,
                completed_within_declared_budget=False)
        else:
            result['completed_within_declared_budget']=True
        self.publish(status=result['status'],current_state='TERMINAL')
        receipts=[read_json(path) for path in sorted((self.root/'stages').glob('*/receipt.json'))]
        usage=resource.getrusage(resource.RUSAGE_SELF)
        accounting={name:sum(receipt.get(name,0.) for receipt in receipts) for name in
            ('service_wall_s','native_process_wall_s','cpu_seconds','supervisor_cpu_seconds','reserved_core_seconds')}
        accounting.update(controller_cpu_seconds=usage.ru_utime+usage.ru_stime-self.cpu_started.ru_utime-self.cpu_started.ru_stime,
            controller_peak_rusage_rss_bytes=usage.ru_maxrss*1024,
            stage_peak_sampled_rss_sum_bytes=max((r['memory_peak_sampled_rss_sum_bytes'] for r in receipts),default=0),
            scope='Unique native/supervisor stage receipts and physical resident RUSAGE_SELF through pre-seal sample; RSS sums are sampled')
        result['accounting']=accounting
        result.update(clock=self.clock.checkpoint(),resource_profile=file_ref(self.root/'resource_profile.json'),stages=self.report['stages'])
        self.store.seal(result)
        self.store.export_events(self.root/'events.jsonl')
        write_json(self.root/'physical_result.json',result)
        self.store.close()
        return result
