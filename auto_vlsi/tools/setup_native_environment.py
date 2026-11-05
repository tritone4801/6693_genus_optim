"""Bounded offline installation and actual-host confinement qualification."""
import argparse
import getpass
import json
import os
from pathlib import Path
import socket
import sys
import time
from auto_vlsi.common import ContractError, file_ref, identity, read_json, write_json
from auto_vlsi.resources import GIB, HostRegistry, LegacyHostLease, ResourceAdmission, lock_identity
from auto_vlsi.runtime import NativeStageRunner
from auto_vlsi.state import BoundedExecutionClock, StateStore
from auto_vlsi.tools.qualify_native_smoke import prior_terminal


def run(root, inherited_lock_fd):
    root, checkout = Path(root).resolve(), Path(__file__).parents[2].resolve()
    pool, lane = [10, 11, 12, 13], [10, 11]
    os.sched_setaffinity(0, pool)
    os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
    lease = LegacyHostLease(lock_identity('/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/.expensive_job.lock'))
    lease.fd = inherited_lock_fd
    lease.check()
    clock = BoundedExecutionClock.start_bounded(7200)
    context_id = 'auto_vlsi_offline_setup_'+checkout.name
    inputs = checkout/'dependency_inputs'
    st = checkout.stat()
    request = {'scope':'OFFLINE_TASK_OWNED_SETUP_ONLY', 'main_campaign_permission':False,
               'execution_budget_s':7200, 'stage_cap_s':3600, 'stage_memory_stop_bytes':4*GIB,
               'input_manifest':file_ref(inputs/'dependency_inputs.json')}
    write_json(checkout/'setup_request.json', request)
    stage_profiles = {'INSTALL':{'memory_bound_bytes':4*GIB, 'cap_s':3600,
        'qualification_evidence':file_ref(checkout/'setup_request.json'), 'incremental_peak_bytes':2*GIB,
        'incremental_peak_inodes':30000, 'license_features':[]}}
    stage_profiles['PREPARE'] = dict(stage_profiles['INSTALL'], memory_bound_bytes=128*1024**2, cap_s=20,
                                     incremental_peak_bytes=1024**2, incremental_peak_inodes=100)
    profile = {'schema_version':'auto_vlsi.resource_profile.v1', 'execution_context':'QUALIFICATION',
        'host':socket.getfqdn(), 'user':getpass.getuser(), 'uid':os.getuid(), 'cpu_pool':pool, 'lane_masks':[lane],
        'serial_fallback_authorized':True, 'memory_soft_bytes':12*GIB, 'system_reserve_bytes':6*GIB,
        'helper_memory_bound_bytes':GIB, 'user_resource_amendment':{'version':'user_actual_resources_20261104_v1',
            'authority':'Explicit user permission to adapt validation resources and report actual resources.', 'report_actual_resources':True},
        'writable_root':str(checkout), 'writable_root_identity':{'path':str(checkout),'dev':st.st_dev,'ino':st.st_ino,'uid':st.st_uid},
        'shared_lock':lease.binding, 'stage_profiles':stage_profiles, 'qualified_license_capacities':{},
        'unknown_license_policy':'deny', 'observation_max_age_s':60, 'observation_interval_s':.25, 'cleanup_allowance_s':15}
    write_json(checkout/'resource_profile.json', profile)
    implementation = [file_ref(p) for p in sorted((checkout/'auto_vlsi').glob('*.py'))]
    implementation += [file_ref(p) for p in sorted((checkout/'auto_vlsi/tools').glob('*.py'))]
    dependency_files = [file_ref(p) for p in sorted(inputs.rglob('*')) if p.is_file()]
    registry = HostRegistry(checkout.parent/'AUTO_VLSI_HOST_REGISTRY_20261104.json',lease,project_id='AUTO_VLSI_20261104')
    with StateStore(root,create=True,campaign_id=context_id,protocol_sha256=identity('auto_vlsi.offline_setup.v1',request),clock=clock,context_kind='QUALIFICATION') as store:
        actor = registry.claim(context_id=context_id,context_kind='QUALIFICATION',campaign_root=root,
            clock_anchor=clock.checkpoint(),protocol_sha256=store.metadata()['protocol_sha256'],prior_terminal=prior_terminal)
        authority = {'schema_version':'auto_vlsi.execution_authority.v1','campaign_id':context_id,'context_kind':'QUALIFICATION',
            'resource_profile_sha256':identity('auto_vlsi.resource_profile.v1',profile),'registry_actor':actor,
            'scope':'CONTROLLED_QUALIFICATION_ONLY','main_campaign_permission':False,'bounds_are_calibrated_predictions':False,
            'qualification_purpose':'Offline native Python/Icarus installation and selected-CPU confinement',
            'execution_budget_s':7200,'implementation_files':implementation,'tools':[file_ref(sys.executable)],
            'allowed_python_modules':['auto_vlsi.tools.native_guard_fixture','auto_vlsi.tools.install_native_dependencies']}
        write_json(root/'execution_authority.json',authority)
        runner = NativeStageRunner(root,store,admission=ResourceAdmission(profile,clock,lease),registry=registry,
                                   execution_authority=file_ref(root/'execution_authority.json'))
        result = {'schema_version':'auto_vlsi.offline_setup_result.v1','status':'RUNNING','main_campaign_started':False,
                  'native_eda_attempts':0,'resource_profile':profile,'stages':[]}
        def publish(**fields):
            result.update(fields,elapsed_s=clock.elapsed())
            write_json(root/'status.json',result,replace=(root/'status.json').exists())
            print(json.dumps(fields),flush=True)
        def execute(stage_id,kind,module,arguments,refs):
            spec = {'schema_version':'auto_vlsi.stage_spec.v1','campaign_id':context_id,'trial_id':stage_id,
                'stage_id':stage_id,'kind':kind,'input_key':identity('auto_vlsi.offline_setup_stage.v1',{'module':module,'arguments':arguments,'inputs':refs}),
                'argv':[sys.executable,'-m',module]+arguments,'inputs':refs,'cwd':str(checkout),'environment':{},'lane':0,
                'required_path_s':stage_profiles[kind]['cap_s']+30}
            while True:
                observed = runner.launch(spec)
                if observed['state'] != 'ADMISSION_WAIT':
                    break
                publish(current_state='ADMISSION_WAIT',pending_stage=stage_id,reasons=observed['admission']['reasons'])
                if clock.remaining() < spec['required_path_s']:
                    raise ContractError('Offline setup no longer fits its original bounded envelope')
                time.sleep(1)
            publish(current_state='STAGE_RUNNING',pending_stage=stage_id)
            while observed['state'] in ('RUNNING','OWNERSHIP_PENDING'):
                time.sleep(.25)
                observed = runner.reconcile(stage_id)
            store.stage_update(stage_id,observed['state'],receipt=observed.get('receipt_ref'))
            result['stages'].append({'stage_id':stage_id,'state':observed['state'],'receipt':observed.get('receipt_ref')})
            if observed['state'] != 'SUCCEEDED':
                raise ContractError('Offline setup stage did not complete: '+stage_id+' '+observed['state'])
            return observed['receipt']
        try:
            guard = execute('guard','PREPARE','auto_vlsi.tools.native_guard_fixture',[],implementation)
            facts = json.loads(Path(guard['stdout']['path']).read_text())
            if facts['before'] != lane or facts['after'] != lane or facts['widened'] or facts['escaped']:
                raise ContractError('Selected physical-core representative confinement did not qualify')
            execute('offline_install','INSTALL','auto_vlsi.tools.install_native_dependencies',
                    ['--inputs',str(inputs),'--out',str(checkout/'native_environment')],implementation+dependency_files)
            installed = read_json(checkout/'native_environment/installation.json')
            result.update(status='OFFLINE_ENVIRONMENT_BUILT',installation=file_ref(checkout/'native_environment/installation.json'),
                          python=installed['python_file'],icarus=installed['icarus'],runtime_guard='PASS_ON_ACTUAL_SELECTED_CPUS')
        except BaseException as error:
            result.update(status='FAILED',error=type(error).__name__+': '+str(error))
        finally:
            publish(current_state='TERMINAL',clock=clock.checkpoint())
            if not runner.active_resources():
                store.seal({'status':result['status'],'scope':request['scope']})
            store.export_events(root/'events.jsonl')
            write_json(root/'result.json',result)
    lease.close()
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',required=True)
    parser.add_argument('--inherited-lock-fd',type=int,required=True)
    args=parser.parse_args()
    result=run(args.root,args.inherited_lock_fd)
    raise SystemExit(0 if result['status']=='OFFLINE_ENVIRONMENT_BUILT' else 1)
