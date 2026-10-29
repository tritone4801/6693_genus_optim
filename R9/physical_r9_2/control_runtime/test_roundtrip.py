"""SYNTHETIC SOFTWARE FIXTURES ONLY: complete local physical control round trip.

No SSH, Innovus, Conformal, installed PDK, main owner, or production results are
used. Real owner/payload/RemoteRunner/worker/parser code runs in a temporary R9.
Only main-evidence selection, transport/resource observations, installed tool
bytes, and tool subprocesses are simulated. Synthetic technology hashes replace
the exact-model table for this test process only. No receipt can be published.
"""
from contextlib import ExitStack
import copy
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

REAL=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REAL),str(REAL/'adapter'),str(REAL.parent)]
from control_runtime import config as cfg,owner,context,stage_package,mutation
import control_runtime.test_control as control_test
import build_plan,payload,freeze,main_binding,execute,worker,admission
from identity import canonical,file_ref,source_manifest
from genus_random.remote import RemoteRunner
from genus_random.native_admission import validate_request
from genus_random.closure_budget import ClosureBudget,validate_budget_records
from genus_random.ledger import atomic_json


def proof_text():
    points=[]
    for index,name in enumerate(['error']+[f'read_data[{i}]' for i in range(32)]+['state0'],1):
        kind='DFF' if name=='state0' else 'PO'
        points.append(f'Compared points are: Equivalent (reachable)\n  (G) + {index} {kind} /{name}\n  (R) + {index} {kind} /{name}\n')
    comparison=''.join(points)+'34 compared point(s) reported\n'
    verification='Compare Results: PASS\n'+''.join(f'{i}. diagnostic : 0\n' for i in range(1,6))
    verification+='Number of EQ compare points: 34\nNumber of NON-EQ compare points: 0\nNumber of Aborted compare points: 0\nNumber of Uncompared compare points: 0\n'
    verification+='All primary outputs are mapped: yes\nAll mapped points are added as compare points: yes\nAll compared points are compared: yes\n'
    sections={name:'SYNTHETIC SOFTWARE FIXTURE\n' for name in ('setup_design','outputs_golden','outputs_revised','floating','mapped_golden','mapped_revised')}
    sections.update(blackboxes_golden='0 blackboxes\n',blackboxes_revised='0 blackboxes\n',
        unmapped_golden='0 unmapped points\n',unmapped_revised='0 unmapped points\n',comparison=comparison,verification=verification)
    return '// LEC version 21.20-s200\n// SYNTHETIC SOFTWARE FIXTURE; NOT A REAL PROOF\n'+''.join(
        f'SHA_LEC_REPORT_BEGIN {name}\n{body}SHA_LEC_REPORT_END {name}\n' for name,body in sections.items())+'SHA_LEC_PROOF_COMPLETE\n// Command: exit -f\n'


class LocalFixtureTransport:
    """RemoteRunner transport protocol, contained entirely in the test tempdir."""
    def __init__(self,test,ctx):self.test=test;self.admission_context=ctx;self.request=None;self.state=None
    def inspect(self,op):
        return {'host':'cadpc12.ee.columbia.edu','user':'sh4801','exists':self.state is not None,
            'observed_utc':time.time(),'request':self.request if self.state else None,
            'state':dict(self.state,manager_alive_now=False,native_leader_alive_now=False,owned_alive_now=[]) if self.state else None,
            'synthetic_fixture_only':True}
    def admit(self,request):
        validate_request(request)
        return {'admitted':True,'synthetic_fixture_only':True,'scope':'no actual quota or resource qualification'}
    def upload(self,op,request):
        validate_request(request);self.request=copy.deepcopy(request)
        self.directory=Path(cfg.NATIVE_ROOT)/'operations'/op
        self.directory.mkdir(parents=True,exist_ok=False)
        for name,body in request['input_text_files'].items():
            target=self.directory/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(body)
        atomic_json(self.directory/'request.json',request)
    def launch(self,op):
        self.test.launches+=1
        began=time.time();mono=time.monotonic();before=os.getcwd()
        real_check=worker.check_references;real_popen=subprocess.Popen
        installed={row['path'] for row in self.test.environment['tools']}
        def references(rows):
            out=[]
            for row in rows:
                if row['path'] in installed:
                    out.append(dict(row,actual_sha256=row['sha256'],actual_bytes=row['bytes']))
                else:out.extend(real_check([row]))
            return out
        def fake_tool(argv,**kwargs):
            if argv[0] not in installed:raise AssertionError('Unexpected tool process in isolated fixture: '+str(argv))
            self.test.tool_calls.append(argv[0])
            if argv[0]==worker.INNOVUS:
                from physical_r9_2.tests.raw_fixture import write_reports
                job=json.loads((self.directory/'job.json').read_bytes())
                write_reports(self.directory,job['plan'])
                stamp=int(time.time())
                text='SYNTHETIC SOFTWARE FIXTURE; NOT CADENCE OUTPUT\n'
                text+=f'R9_PROGRAM innovus {job["plan"]["expected_innovus_version"]} fixture\n'
                text+=f'R9_OWNER {job["owner_id"]} PLAN {job["plan_sha256"]} SEED_CONTROL unknown\nR9_UNITS time 1ps capacitance 1ff\n'
                from settings_readback import expected_settings
                for attribute,value in expected_settings(self.directory/'bundle/run.tcl',job['plan']):
                    text+=f'R9_SETTING {attribute} requested {{{value}}} actual {{{value}}}\n'
                for name in ('import','floorplan','place','cts','route'):
                    text+=f'R9_STAGE_BEGIN {name} {stamp}\nR9_STAGE_END {name} {stamp}\n'
                text+=f'R9_TOOL_STAGES_FINISHED {stamp} FINAL_LEC_PENDING RESULT_GATE_PENDING\n'
                output=self.directory/'bundle/output/sha256.postroute.v'
                output.write_text('// SYNTHETIC SOFTWARE FIXTURE\nmodule sha256(output [31:0] read_data, output error); assign read_data=0; assign error=0; endmodule\n')
                if self.test.missing_report:
                    (self.directory/'bundle/output/reports/route/analysis_coverage.rpt').unlink()
                exit_code=7 if self.test.tool_failure else 0
            else:text=proof_text();exit_code=0
            return real_popen([sys.executable,'-c','import sys,time;time.sleep(.05);print('+repr(text)+');sys.exit('+str(exit_code)+')'],**kwargs)
        try:
            with patch.object(worker,'check_references',side_effect=references),patch.object(worker.subprocess,'Popen',side_effect=fake_tool):
                result=worker.execute(self.directory)
        finally:os.chdir(before)
        ended=time.time();pid=os.getpid()
        self.state={'operation_id':op,'status':'complete' if result['execution_status']=='completed' else 'tool_error',
            'started_utc':began,'ended_utc':ended,'elapsed_seconds':time.monotonic()-mono,
            'returncode':0 if result['execution_status']=='completed' else 1,
            'argv':[a.replace('{run_dir}',str(self.directory)).replace('{root}',cfg.NATIVE_ROOT) for a in self.request['argv']],
            'native_process':{'pid':pid,'birth':owner.process_identity()['birth']},
            'boot_id':owner.process_identity()['boot_id'],'allocated_cpu_ids':list(range(8)),
            'remaining_owned_after_termination':[],'cpu_user_seconds':0,'cpu_system_seconds':0,
            'synthetic_fixture_only':True}
        atomic_json(self.directory/'state.json',self.state)
        return {'synthetic_fixture_only':True,'launched':True}
    def fetch(self,op,destination):
        shutil.copytree(self.directory,destination,ignore=shutil.ignore_patterns('decoded_libraries'))


@unittest.skipUnless(sys.platform=='linux','Local Linux subprocess/boot fixture, never native EDA')
class RoundTripTests(unittest.TestCase):
    write=control_test.ControlTests.write
    seed=control_test.ControlTests.seed
    facts=control_test.ControlTests.facts
    def setUp(self):
        control_test.ControlTests.setUp(self)
        self.extra=ExitStack();self.addCleanup(self.extra.close)
        self.launches=0;self.tool_calls=[];self.missing_report=False;self.tool_failure=False
        for name in ('adapter','proof','control_runtime','runtime'):
            for source in (REAL/name).rglob('*'):
                if source.is_file() and source.suffix in {'.py','.tcl','.do'} and '__pycache__' not in source.parts:
                    target=self.physical/source.relative_to(REAL);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
        for source in REAL.glob('*.py'):shutil.copyfile(source,self.physical/source.name)
        for module in (payload,freeze,execute):self.extra.enter_context(patch.object(module,'ROOT',self.physical))
        self.extra.enter_context(patch.object(build_plan,'ROOT',self.root))
        for source in (REAL.parent/'golden').glob('*.v'):
            target=self.root/'golden'/source.name;target.parent.mkdir(exist_ok=True);shutil.copyfile(source,target)
        self.gold=source_manifest(self.root/'golden')
        self.write('main_contract.json',{'test_fixture_only':True,'golden_manifest':self.gold,
            'evidence_contract':{'identity':{'golden_sources_sha256':self.gold['sha256']}}})
        self.handoff['main_contract']=owner.reference(self.root/'main_contract.json');self.write('handoff.json',self.handoff)
        self.synthetic_technology()
        self.extra.enter_context(patch.dict(admission.TECH_SHA,{r['technology_role']:r['sha256'] for r in self.technology},clear=True))
        # The parser imports its package-qualified peer during independent replay.
        import physical_r9_2.admission as package_admission
        self.extra.enter_context(patch.dict(package_admission.TECH_SHA,admission.TECH_SHA,clear=True))
        self.prepared=self.physical/'fixture_input';self.prepared.mkdir()
        self.request=build_plan.template();self.request['power_grid_def']=None
        self.request['main'].update(run_id='r9_synthetic_fixture_baseline',candidate={'variant_id':'original',
            'sources_sha256':self.gold['sha256'],'recipe_id':'MMM','recipe_sha256':'a'*64})
        for key,name in [('contract','main_contract.json'),('receipt','receipt.json'),('selection_lock','baseline_lock.json')]:
            self.request['main'][key]=file_ref(self.root/name)
        netlist=self.root/'mapped.v';netlist.write_text('// SYNTHETIC SOFTWARE FIXTURE\nmodule sha256(); endmodule\n')
        sdc=self.root/'emitted.sdc';sdc.write_text('create_clock -name "primary" -period 1000 [get_ports clk]\n')
        self.request.update(mapped_netlist=file_ref(netlist),emitted_sdc=file_ref(sdc),expected_innovus_version='21.16-s078_1',
            geometry={'die_box':[0,0,100,100],'io_box':[0,0,100,100],'core_box':[4,4,96,96],'site':'asap7sc7p5t'},
            pins=[{'name':n,'layer':'M2','x':0,'y':i+1} for i,n in enumerate(build_plan.PORTS)])
        self.plan=build_plan.prepare(self.request,self.prepared,self.prepared/'bundle')
        atomic_json(self.prepared/'request.json',self.request)
        atomic_json(self.prepared/'layout_basis.json',{'synthetic_fixture_only':True,
            'geometry':self.plan['geometry'],'pins':self.plan['pins']})
        self.environment={'schema':'r9_physical_environment_sources_v1','test_fixture_only':True,
            'tools':[{'path':p,'sha256':'e'*64,'bytes':1} for p in [worker.INNOVUS,worker.preservation_merge.TOOL]],
            'startup_files':[{'path':'/tools/cadence/INNOVUS/21.16/etc/innovus/enc.tcl','exists':False},
                             {'path':str(Path.home()/'enc.tcl'),'exists':False}]}
        atomic_json(self.prepared/'environment.json',self.environment)
        atomic_json(self.prepared/'main_replay_inputs.json',{'schema':'r9_physical_main_replay_inputs_v1',
            'handoff':file_ref(self.handoff_path),
            'main_contract':file_ref(self.root/'main_contract.json'),'baseline_lock':file_ref(self.root/'baseline_lock.json'),
            'ledger':file_ref(self.root/'main_ledger.jsonl'),'receipts_directory':str(self.root), 'trial_control':str(self.root)})
        self.selected={'receipt':{'run_id':self.request['main']['run_id'],'candidate':self.request['main']['candidate']},
            'files':{'final_netlist':[netlist],'sdc':[sdc]},'source_receipt_path':self.root/'receipt.json'}
        self.selection_patch=self.extra.enter_context(patch.object(main_binding,'selected_baseline',return_value=self.selected))
        self.contract_path=self.physical/'control/frozen_contract.json'
        self.contract=freeze.freeze(self.prepared,None,None,self.contract_path)
        self.contract['test_fixture_only']=True;atomic_json(self.contract_path,self.contract)
        self.extra.enter_context(patch.object(cfg,'OWNER',self.physical/'control/roundtrip_owner'))
        native=str(self.root/'synthetic_remote/physical_leaf')
        for module in (cfg,context):
            self.extra.enter_context(patch.object(module,'NATIVE_ROOT',native))
            self.extra.enter_context(patch.object(module,'PARENT',str(Path(native).parent)))
        inherited=owner.load(owner.main_paths()['owner']/'managed_roots.json')
        self.write('physical_r9_2/control/managed_roots.json',list(dict.fromkeys(inherited+[native])))
        self.write('physical_r9_2/control/prestart_facts.json',{'canonical_root':native,'workspace_exists':False,
            'parent_identity':{'dev':10,'ino':20,'uid':35234}})
        owner.prepare(self.contract_path,self.handoff_path)
        stage_package.prepare()
        self.budget=ClosureBudget(cfg.OWNER)
        atomic_json(cfg.OWNER/'keeper_identity.json',owner.make_keeper_identity(self.budget,time.time(),time.monotonic(),owner.process_identity()))
        self.budget.start('setup')
        class SetupTransport:
            def __init__(inner,ctx):context.validate_context(ctx)
            def bootstrap_workspace(inner,manifest):return {'terminal':True,'status':'complete','remote_writes':1,'test_fixture_only':True,
                **{k:manifest[k] for k in ('operation_id','canonical_root','bundle_sha256')}}
            def deploy_bundle(inner,manifest,contents):return {'terminal':True,'status':'complete','remote_writes':len(contents),'test_fixture_only':True,
                **{k:manifest[k] for k in ('operation_id','canonical_root','bundle_sha256')}}
        with patch.object(mutation,'observe',side_effect=[self.facts(False),self.facts(True)]),patch.object(mutation.remote,'SSHTransport',SetupTransport):
            self.assertEqual(mutation.setup()['status'],'complete')
        self.budget.start('P')
        real_runner=RemoteRunner
        def runner(root,**kw):
            return real_runner(root,transport=LocalFixtureTransport(self,kw['admission_context']),sleep=lambda _:None,**kw)
        self.extra.enter_context(patch.object(execute,'RemoteRunner',side_effect=runner))

    def synthetic_technology(self):
        pdk=self.root/'SYNTHETIC_PDK';pdk.mkdir();rows=[];derivations=[]
        cells=['DFF_L','BUF_L','AUX2_L','AUX3_L','AUX4_L']
        for i,role in enumerate(build_plan.LIB_ROLES):
            raw=('/* SYNTHETIC SOFTWARE FIXTURE, NOT ASAP7 */\nlibrary (fixture%d) {\n'%i+
                'revision : "test"; delay_model : table_lookup; time_unit : "1ps"; voltage_unit : "1V"; capacitive_load_unit(1,ff);\n'
                'nom_voltage : 0.7; nom_temperature : 25; nom_process : 1; default_operating_conditions : TT;\n'
                'operating_conditions(TT) { process : 1; voltage : 0.7; temperature : 25; }\n'
                'default_max_transition : 10; default_max_capacitance : 10; default_max_fanout : 10;\n'
                'cell (%s) {\n area : %s;\n pin(Y) { direction : output; }\n}\n}\n'%(cells[i],[10,2,1,1,1][i])).encode()
            p=pdk/('fixture_LVT_TT_%d.lib.gz'%i);p.write_bytes(gzip.compress(raw,mtime=0))
            ref=file_ref(p);rows.append(dict(ref,technology_role=role));derivations.append({'source':ref,
                'decoded':{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}})
        for role in build_plan.VIEW_ROLES[5:]:
            p=pdk/('asap7_tech_4x_201209.lef' if role=='technology_LEF' else role+'.txt')
            text='# SYNTHETIC SOFTWARE FIXTURE\n'
            if role=='technology_LEF':text+='VIA via2 DEFAULT\n LAYER M2 ;\n LAYER V2 ;\n LAYER M3 ;\nEND via2\n'
            if role=='cell_LEF_L':
                for cell,area in zip(cells+["FILL"],[160,32,16,16,16,4]):
                    text+=f'MACRO {cell}\n CLASS CORE ;\n SIZE 1 BY {area} ;\nEND {cell}\n'
            p.write_text(text);rows.append(dict(file_ref(p),technology_role=role))
        self.technology=rows
        self.write('config/native_inputs/selected_inputs.json',{'inputs':rows})
        self.write('config/native_inputs/preparation.json',{'gzip_derivations':derivations,
            'frozen_policy':{'dont_use_cells':[],'cells':[{'cell':'BUF_L','is_usable':True},{'cell':'CKINV_L','is_usable':True}]}})

    def run_trial(self):
        return execute.run(self.prepared/'bundle',self.prepared/'environment.json',self.contract_path,
            cfg.OWNER/'deploy_context.json','synthetic_roundtrip_01')

    def test_complete_synthetic_roundtrip_real_payload_worker_and_gate(self):
        receipt=self.run_trial()
        self.assertEqual(self.launches,1);self.assertEqual(len(self.tool_calls),2)
        self.assertTrue(receipt['qualified'],receipt['admission']['diagnostics'])
        self.assertTrue(receipt['raw_replay_validated'])
        self.assertEqual(receipt['admission']['final_proof']['public_output_bits'],33)
        self.assertGreater(receipt['admission']['measurement']['coordinate_core_area'],0)
        self.assertEqual(receipt['admission']['measurement']['stages']['route']['geometry_check']['violations'],0)
        self.assertFalse((self.physical/'control/pending_operation.json').exists())
        validate_budget_records(self.budget.envelope,self.budget.events(),envelope_sha256=self.budget.envelope_sha256)
        with self.assertRaisesRegex(ValueError,'Consumed attempt'):self.run_trial()
        self.assertEqual(self.launches,1)

    def test_missing_native_report_is_retained_unqualified_not_zero(self):
        self.missing_report=True;receipt=self.run_trial()
        self.assertFalse(receipt['qualified']);self.assertIsNone(receipt['admission']['measurement'])
        self.assertTrue(any('analysis_coverage' in x for x in receipt['admission']['diagnostics']))
        self.assertEqual(self.launches,1)

    def test_real_subprocess_tool_failure_stops_before_proof(self):
        self.tool_failure=True;receipt=self.run_trial()
        self.assertFalse(receipt['qualified']);self.assertEqual(receipt['execution_status'],'tool_error')
        self.assertEqual(len(self.tool_calls),1)

    def test_frozen_bundle_change_rejected_before_consumed_attempt(self):
        target=self.prepared/'bundle/inputs.tcl';target.write_text(target.read_text()+'\n# changed after freeze\n')
        with self.assertRaisesRegex(ValueError,'Frozen bundle'):self.run_trial()
        self.assertEqual(self.launches,0)
        self.assertFalse(any(e.get('event')=='native_admitted' for e in self.budget.events()))

    def test_preparation_and_golden_drift_are_rejected(self):
        original=(self.root/'config/native_inputs/preparation.json').read_bytes()
        (self.root/'config/native_inputs/preparation.json').write_bytes(original+b'\n')
        with self.assertRaisesRegex(ValueError,'derivation source'):self.run_trial()
        (self.root/'config/native_inputs/preparation.json').write_bytes(original)
        golden=self.root/'golden/sha256.v';golden.write_bytes(golden.read_bytes()+b'\n// changed\n')
        with self.assertRaisesRegex(ValueError,'changed'):self.run_trial()
        self.assertEqual(self.launches,0)

    def test_freeze_rejects_stale_embedded_main_authority_and_changed_original(self):
        path=self.prepared/'bundle/plan.json';original=path.read_bytes();plan=json.loads(original)
        plan['main']['contract']['sha256']='0'*64;atomic_json(path,plan)
        with self.assertRaisesRegex(ValueError,'main authority'):
            freeze.freeze(self.prepared,None,None,self.contract_path)
        path.write_bytes(original)
        golden=self.root/'golden/sha256.v';golden.write_bytes(golden.read_bytes()+b'\n// changed before a new freeze\n')
        with self.assertRaisesRegex(ValueError,'golden differs'):
            freeze.freeze(self.prepared,None,None,self.contract_path)
        self.assertEqual(self.launches,0)

    def test_frozen_tool_environment_drift_rejected_before_attempt(self):
        changed=copy.deepcopy(self.environment);changed['tools'][0]['sha256']='f'*64
        atomic_json(self.prepared/'environment.json',changed)
        with self.assertRaisesRegex(ValueError,'environment'):self.run_trial()
        self.assertEqual(self.launches,0)

    def test_returned_artifacts_reconcile_after_terminal_ledger_interruption_and_phase_close(self):
        with patch.object(owner,'record_terminal',side_effect=RuntimeError('SYNTHETIC interrupted terminal append')):
            with self.assertRaisesRegex(RuntimeError,'interrupted terminal append'):self.run_trial()
        self.assertEqual(self.launches,1)
        self.assertTrue((self.physical/'control/pending_operation.json').exists())
        failure=self.physical/'control/trials/synthetic_roundtrip_01/failure.json'
        self.assertTrue(failure.is_file())
        closed=self.budget.finish('P','blocked',{'test_fixture_only':True,'reason':'interrupted terminal append'})
        self.assertIsNone(closed['native_elapsed_nested_s'])
        self.assertEqual(closed['native_pending_count'],1)
        receipt=execute.reconcile('synthetic_roundtrip_01')
        self.assertTrue(receipt['qualified'],receipt.get('admission',{}).get('diagnostics'))
        self.assertEqual(self.launches,1)
        self.assertTrue(failure.is_file())
        self.assertFalse((self.physical/'control/pending_operation.json').exists())
        events=self.budget.events()
        self.assertEqual(len([e for e in events if e.get('event')=='native_admitted']),1)
        terminal=[e for e in events if e.get('event')=='native_terminal']
        self.assertEqual(len(terminal),1);self.assertTrue(terminal[0]['late_reconciliation']['no_new_launch'])
        self.assertIn(closed,events)
        self.assertEqual(self.budget.phases()['P']['unresolved_operations_after_reconciliation'],[])
        with self.assertRaises(ValueError):self.budget.start('P')


if __name__=='__main__':unittest.main()
