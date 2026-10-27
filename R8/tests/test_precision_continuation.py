"""Isolated synthetic file fixtures; no EDA, SSH or real permission is used."""
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest

from genus_random import precision_continuation as p
from genus_random.engine import assert_native_allowed
from genus_random.ledger import atomic_json

PROJECT=Path(__file__).resolve().parents[1]


class PrecisionTests(unittest.TestCase):
    def setUp(self):
        base=PROJECT/'runs/software_validation/precision_fixtures';base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base);self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve(); r=self.root
        def put(name,text):
            path=r/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text);return path
        self.put=put
        draft=json.loads((PROJECT/'config/project_contract.json').read_text())
        atomic_json(r/'config/project_contract.json',draft)
        script=put('flow/precision_readback.tcl',(PROJECT/'flow/precision_readback.tcl').read_text())
        fixture=put('runs/remote/asap7_discovery_002/native/discovery_fixture.v','// isolated fixture only\n')
        blocker={'active':True,'bounded_diagnosis_expired':True,'classification':'native_precision_not_qualified_within_bounded_diagnosis',
                 'diagnosis_deadline_utc':100,'reason':'fixture native load unresolved',
                 'tool':{'build':'21.16-s062_1','executable':'/tools/cadence/GENUS/21.16/bin/genus'}}
        atomic_json(r/'runs/admission/blocker.json',blocker)
        native=p.NATIVE_ROOT+'/operations/'+p.OPERATION
        proposal={'operation_id':p.OPERATION,'max_wall_seconds':120,'max_allocated_cores':8,'concurrent_native_jobs':1,
            'synthesis_launch':False,'argv':[blocker['tool']['executable'],'-no_gui','-batch','-files','{run_dir}/precision.tcl'],
            'input_text_files':{'precision.tcl':script.read_text()},'environment':{'SHA_ROOT':p.NATIVE_ROOT,
                'SHA_OUT':'{run_dir}/native','SHA_FIXTURE':p.NATIVE_ROOT+'/operations/asap7_discovery_002/native/discovery_fixture.v'}}
        atomic_json(r/'proposal.json',proposal)
        scope={'schema':'sha256_precision_continuation_scope_v1','protocol':p.PROTOCOL,'session_id':'fixture_session',
            'operation_id':p.OPERATION,'approved':True,'max_native_jobs':1,'max_native_seconds':120,
            'automatic_retry_allowed':False,'old_diagnosis_deadline_utc':100,'reset_used_costs':False,
            'human_answer':'synthetic software permission fixture','authorization_observed_utc':135,
            'phase_deadline_utc':2000,'proposal':p._bound(r,r/'proposal.json')}
        atomic_json(r/'scope.json',scope)
        self.approval={'schema':'sha256_precision_continuation_approval_v1','protocol':p.PROTOCOL,'session_id':'fixture_session',
            'operation_id':p.OPERATION,'approved':True,'max_native_jobs':1,'max_native_seconds':120,
            'approved_utc':140,'deadline_utc':260,'automatic_retry_allowed':False,'reset_used_costs':False,
            'old_diagnosis_deadline_utc':100,'blocker':p._bound(r,r/'runs/admission/blocker.json'),
            'script':p._bound(r,script),'fixture':p._bound(r,fixture),'scope':p._bound(r,r/'scope.json'),
            'proposal':p._bound(r,r/'proposal.json')}
        atomic_json(r/p.APPROVAL,self.approval)
        self.events=[{'event':'phase_started','phase':'admission','phase_id':'fixture_session','started_utc':130,'deadline_utc':2000},
            {'event':'protocol_continuation_authorized',**scope}, {'event':'precision_continuation_deadline_bound',**self.approval}]
        put('runs/ledger.jsonl',''.join(json.dumps(row)+'\n' for row in self.events))
        request={'protocol':p.PROTOCOL,'operation_id':p.OPERATION,'timeout_seconds':120,'cores_max':8,'expensive_jobs_max':1,
            'synthesis_launch':False,'input_text_files':proposal['input_text_files'],'argv':proposal['argv'],
            'environment':{k:p._expanded(v,native) for k,v in proposal['environment'].items()},'deadline_utc':260,
            'client_created_utc':149,'client_spec_hash':'fixture-only-client-id'}
        directory=r/'runs/remote'/p.OPERATION;directory.mkdir(parents=True)
        atomic_json(directory/'request.json',request)
        argv=[p._expanded(v,native) for v in proposal['argv']]
        raw={'operation_id':p.OPERATION,'argv':argv,'host':p.HOST,'status':'complete','returncode':0,
            'allocated_cpu_ids':list(range(8)),'remaining_owned_after_termination':[],'elapsed_seconds':30,
            'started_utc':datetime.fromtimestamp(150,timezone.utc).isoformat(),
            'ended_utc':datetime.fromtimestamp(180,timezone.utc).isoformat()}
        atomic_json(directory/'state.json',raw)
        execution={'protocol':p.PROTOCOL,'operation_id':p.OPERATION,'native_state':dict(raw,manager_alive_now=False,
            native_leader_alive_now=False,owned_alive_now=[]),'argv':argv,'terminal':True,'started':True,
            'execution_status':'completed','exit_code':0,'actual_host':p.HOST,'actual_user':p.USER,
            'remaining_owned':[],'allocated_cpu_ids':list(range(8)),'operation_deadline':260,
            'received_utc':181,'elapsed_seconds':30,'accepted_before_deadline':True,
            'artifacts_received_before_phase_deadline':True,'client_spec_hash':'fixture-only-client-id'}
        atomic_json(r/p.EXECUTION,execution)
        (directory/'precision.tcl').write_text(script.read_text())
        (directory/'stdout.log').write_text('native software fixture\n@file(precision.tcl)180: if {$pr_code} { puts stderr "SHA_PRECISION_READBACK_FAILED $pr_error" }\n'+p.MARKER+'\n')
        (directory/'stderr.log').write_text('')
        self.out=directory/'native';self.out.mkdir()
        context={'role':'proposed_readonly_tiny_numeric_diagnostic_not_SHA_measurement','fixture':request['environment']['SHA_FIXTURE'].replace('/user/','/homes/user/',1),
            'started_utc':'151','completed_utc':'179','tool_build':'21.16-s062_1','allocated_tool_cores':'8',
            'change_cap_precision_before_library':'true','change_cap_precision_after_library':'true',
            'output_ports':' '.join(sorted(p.PORTS)),'input_capacitance_unit':'pF','native_getter_capacitance_unit':'fF',
            'unchanged_nominal_command_pF':'0.002572712','nearest_representable_command_pF':'0.002573',
            'required_actual_each_rise_fall_fF':'2.573','official_fine_quantum_fF':'0.001','nominal_to_grid_residual_fF':'0.000288',
            'status':'diagnostic_complete_not_measurement_qualified',
            'case_nominal_requested':'pass_all_8_output_rise_fall_pairs_exact_2.573fF',
            'case_representable_requested':'pass_all_8_output_rise_fall_pairs_exact_2.573fF'}
        for key,suffix in (('loaded_libraries','.lib'),('loaded_lefs','.lef'),('loaded_qrc',None)):
            paths=[p.NATIVE_ROOT+'/'+name for name in draft['technology']['default_paths'] if (name.endswith(suffix) if suffix else not name.endswith(('.lib','.lef')))]
            context[key]=' '.join(paths).replace('/user/','/homes/user/')
        (self.out/'precision_context.tsv').write_text('key\tvalue\n'+''.join(k+'\t'+v+'\n' for k,v in context.items())+'END_NATIVE_TABLE\n')
        header='case\trequested_command_pF\tport\traw_external_capacitance_max_fF\trise_fF\tfall_fF\tstatus\n'
        for name,value in (('nominal_requested','0.002572712'),('representable_requested','0.002573')):
            (self.out/('precision_'+name+'.tsv')).write_text(header+''.join(name+'\t'+value+'\t'+port+'\t2.573 2.573\t2.573\t2.573\tpass\n' for port in sorted(p.PORTS))+'END_NATIVE_TABLE\n')
        (self.out/'precision_readback_complete.txt').write_text(p.MARKER+'\n')

    def test_complete_native_shape_resolution_and_later_guard_reparse(self):
        original=(self.root/'runs/admission/blocker.json').read_bytes()
        with self.assertRaises(ValueError):assert_native_allowed(self.root)
        receipt=p.write_resolution(self.root,clock=lambda:182)
        self.assertTrue(receipt['numerical_readback_qualified'])
        self.assertFalse(receipt['full_M1_qualified'])
        self.assertFalse(receipt['search_admission_qualified'])
        self.assertEqual(2.573e-15,receipt['output_load_representation']['effective_output_load_F'])
        self.assertEqual(receipt,p.write_resolution(self.root,clock=lambda:10000))
        assert_native_allowed(self.root)
        self.assertEqual(original,(self.root/'runs/admission/blocker.json').read_bytes())
        path=self.out/'precision_nominal_requested.tsv';path.write_text(path.read_text().replace('2.573 2.573','2.6 2.6',1))
        with self.assertRaises(ValueError):assert_native_allowed(self.root)

    def test_late_parse_or_partial_or_wrong_actual_load_never_resolves(self):
        with self.assertRaises(ValueError):p.write_resolution(self.root,clock=lambda:261)
        self.assertFalse((self.root/p.RESOLUTION).exists())
        path=self.out/'precision_nominal_requested.tsv';original=path.read_text()
        path.write_text(original.replace('END_NATIVE_TABLE\n',''))
        with self.assertRaises(ValueError):p.write_resolution(self.root,clock=lambda:182)
        path.write_text(original.replace('2.573 2.573','2.6 2.6',1))
        with self.assertRaises(ValueError):p.write_resolution(self.root,clock=lambda:182)
        self.assertFalse((self.root/p.RESOLUTION).exists())

    def test_living_manager_or_unbound_approval_never_resolves(self):
        ep=self.root/p.EXECUTION;execution=json.loads(ep.read_text())
        execution['native_state']['manager_alive_now']=True;atomic_json(ep,execution)
        with self.assertRaises(ValueError):p.write_resolution(self.root,clock=lambda:182)
        execution['native_state']['manager_alive_now']=False;atomic_json(ep,execution)
        self.approval['max_native_jobs']=2;atomic_json(self.root/p.APPROVAL,self.approval)
        with self.assertRaises(ValueError):p.write_resolution(self.root,clock=lambda:182)

    def test_parse_or_durable_write_crossing_deadline_leaves_no_resolution(self):
        times=iter([182,261])
        with self.assertRaises(ValueError):p.write_resolution(self.root,clock=lambda:next(times))
        self.assertFalse((self.root/p.RESOLUTION).exists())
        times=iter([182,183,261])
        with self.assertRaises(ValueError):p.write_resolution(self.root,clock=lambda:next(times))
        self.assertFalse((self.root/p.RESOLUTION).exists())


if __name__=='__main__':unittest.main()
