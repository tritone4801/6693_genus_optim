"""Report regression using temporary synthetic records; no native evidence."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'analysis'),str(ROOT/'tests')]
from build_results import Snapshot,build
from protocol import completion
from test_protocol import example_receipt


def put(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value)+'\n',encoding='utf-8')


def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))


def ref(root,path):
    raw=path.read_bytes()
    return {'path':path.relative_to(root).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def lines(path,values):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(''.join(json.dumps(v)+'\n' for v in values))


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.owner=self.root/'control/owner_r9_1_epoch2'
        put(self.root/'PROJECT_STATE.json',{'physical_status':'not_started','development_started_utc':'2026-10-28T10:00:00Z'})

    def attempt(self,name,**failure):
        folder=self.root/'control/epoch2/trials'/name
        put(folder/'plan.json',{'run_id':name,'operation_id':name+'_op','full_started_at':100})
        put(folder/'request_spec.json',{'phase':'screen_and_refine','role':'search','variant_id':'test','recipe_id':'MMM'})
        put(folder/'failure.json',dict(run_id=name,operation_id=name+'_op',started_at=100,observed_at=112,**failure))

    def test_pending_no_launch_and_rejected_rows_survive_with_unknown_costs(self):
        self.attempt('pending',pending=True,terminal=False,cost_final=False,admitted=True,
                     classification='observation_pending',complete_wall_s=12,native_executed=None)
        self.attempt('denied',pending=False,terminal=True,cost_final=True,admitted=True,
                     classification='not_started',complete_wall_s=2,native_executed=False,
                     execution={'started':False,'elapsed_seconds':0,'cpu_seconds':0})
        self.attempt('rejected',pending=False,terminal=True,cost_final=True,admitted=True,
                     classification='rejected_evidence',complete_wall_s=9,native_executed=True)
        out=self.root/'results/analysis/test';result=build(self.root,out)
        self.assertEqual(result['attempts'],3);self.assertEqual(result['accepted_receipts'],0)
        rows={r['run_id']:r for r in read_csv(out/'trial_results.csv')}
        self.assertEqual(rows['pending']['complete_wall_s'],'');self.assertEqual(rows['pending']['observed_partial_wall_s'],'12')
        self.assertEqual(rows['pending']['measured_cpu_s'],'');self.assertEqual(rows['denied']['native_wall_s'],'0')
        self.assertEqual(rows['rejected']['native_wall_s'],'');self.assertEqual(rows['rejected']['area_library_area'],'')
        costs={r['category']:r for r in read_csv(out/'cost_breakdown.csv')}
        self.assertEqual(costs['candidate']['attempts'],'3');self.assertEqual(costs['candidate']['native_wall_s'],'')
        self.assertEqual(costs['candidate']['known_native_wall_subtotal_s'],'0.0')
        self.assertEqual(costs['development']['complete_wall_s'],'');self.assertEqual(costs['physical']['complete_wall_s'],'')
        self.assertFalse(json.loads((out/'evidence_index.json').read_bytes())['report_is_completion_authority'])

    def test_owner_admission_and_lifecycle_without_receipt_still_get_rows(self):
        ledger=self.owner/'ledger.jsonl';ledger.parent.mkdir(parents=True)
        ledger.write_text(json.dumps({'event':'native_admitted','operation_id':'parent',
            'phase_id':'B','bindings':{'operation_id':'opaque_child','run_id':'r9_no_receipt'}})+'\n')
        life=self.root/'results/epoch2/lifecycle.jsonl';life.parent.mkdir(parents=True)
        life.write_text(json.dumps({'operation_id':'other','run_id':'r9_other','phase':'confirmation','state':'planned'})+'\n')
        out=self.root/'results/analysis/union';build(self.root,out)
        rows={r['operation_id']:r for r in read_csv(out/'trial_results.csv')}
        self.assertEqual(set(rows),{'opaque_child','other'})
        self.assertEqual(rows['opaque_child']['admitted'],'true');self.assertEqual(rows['opaque_child']['pending'],'true')
        self.assertEqual(rows['other']['admitted'],'')

    def test_independent_physical_costs_keep_unknown_native_values(self):
        put(self.root/'results/epoch2/physical/cost.json', {'schema':'r9_physical_cost_projection_v1',
            'status':'blocked','cost_final':True,'complete_wall_s':100,'attempts':3,
            'native_cpu_s':[10,None,0],'native_wall_s':[20,None,0]})
        out=self.root/'results/analysis/physical';build(self.root,out)
        physical=next(row for row in read_csv(out/'cost_breakdown.csv') if row['category']=='physical')
        self.assertEqual(physical['attempts'],'3')
        self.assertEqual(physical['aggregation_role'],'independent')
        self.assertEqual(physical['included_in_current_owner_wall'],'false')
        self.assertEqual(physical['known_native_wall_subtotal_s'],'20.0')
        self.assertEqual(physical['known_cpu_subtotal_s'],'10.0')
        self.assertEqual(physical['native_unknown_count'],'1')
        self.assertEqual(physical['cpu_unknown_count'],'1')
        self.assertEqual(physical['native_wall_s'],'')
        self.assertEqual(physical['measured_cpu_s'],'')

    def test_pre_native_development_subtotal_is_not_a_final_total(self):
        put(self.root/'PROJECT_STATE.json',{'development_wall_before_native_s':1240.6})
        out=self.root/'results/analysis/development';build(self.root,out)
        row=next(row for row in read_csv(out/'cost_breakdown.csv') if row['category']=='development')
        self.assertEqual(row['status'],'pre_native_subtotal_only')
        self.assertEqual(row['complete_wall_s'],'')
        self.assertEqual(row['observed_partial_wall_s'],'1240.6')
        self.assertEqual(row['cost_final'],'false')

    def test_synthetic_receipt_cannot_become_accepted_result(self):
        receipt=example_receipt('synthetic')
        receipt['native']={'operation_id':'op_synthetic','phase':'baseline','started_at':100,'ended_at':110}
        put(self.root/'results/epoch2/trials/synthetic.json',receipt)
        out=self.root/'results/analysis/synthetic';build(self.root,out)
        row=read_csv(out/'trial_results.csv')[0]
        self.assertEqual(row['accepted_receipt'],'false');self.assertEqual(row['classification'],'invalid_receipt')
        self.assertTrue(row['validation_error'])

    def test_torn_lifecycle_tail_preserves_prior_operation_and_reports_warning(self):
        path=self.root/'results/epoch2/lifecycle.jsonl';path.parent.mkdir(parents=True)
        path.write_bytes(b'{"operation_id":"first","run_id":"r9_first","state":"planned"}\n{"operation_id":')
        out=self.root/'results/analysis/torn';build(self.root,out)
        self.assertEqual(len(read_csv(out/'trial_results.csv')),1)
        self.assertIn('uncommitted trailing',json.loads((out/'evidence_index.json').read_bytes())['warnings'][0])

    def test_mapping_preserves_strings_and_uses_actual_bound_artifacts(self):
        snap=Snapshot(self.root,self.owner,200)
        results=[]
        for number,comment in enumerate(('// banner one\n','/* banner two */\n')):
            folder=self.root/str(number);folder.mkdir()
            net=folder/'final.v';net.write_text(comment+'module t; initial $display("http://a/*b*/"); endmodule\n')
            leaves=folder/'leaves.json';put(leaves,[{'instance':'u1','cell_type':'A','area_library_area':2.5},
                                                  {'instance':'u2','cell_type':'A','area_library_area':2.5}])
            artifacts=[{'kind':kind,'path':p.relative_to(self.root).as_posix(),
                        'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for kind,p in [('final_netlist',net),('leaf_areas',leaves)]]
            files=completion.artifact_files(artifacts,self.root)
            row=snap.mapping({},files,{'run_id':'test','operation_id':'test','phase':'baseline'})
            results.append(row)
            self.assertEqual(row['cell_histogram_json'],{'A':2});self.assertEqual(row['cell_area_json'],{'A':5.0})
            net.write_text('changed')
            with self.assertRaises(ValueError):completion.artifact_files(artifacts,self.root)
        self.assertNotEqual(results[0]['raw_netlist_sha256'],results[1]['raw_netlist_sha256'])
        self.assertEqual(results[0]['comment_stripped_text_sha256'],results[1]['comment_stripped_text_sha256'])

    def test_snapshot_refuses_overwrite_and_does_not_modify_inputs(self):
        before=(self.root/'PROJECT_STATE.json').read_bytes();out=self.root/'results/analysis/immutable'
        build(self.root,out)
        with self.assertRaisesRegex(ValueError,'new snapshot'):build(self.root,out)
        self.assertEqual((self.root/'PROJECT_STATE.json').read_bytes(),before)

    def history(self):
        folder=self.root/'control/recovery_epoch2';folder.mkdir(parents=True)
        receipts=[];events=[];owner_events=[]
        for i in range(2):
            op='old_q_'+str(i);status='completed' if i==0 else 'tool_error'
            receipts.append({'synthetic':True,'run_id':op,'role':'diagnostic','execution_status':status,
                'proof':{'status':'pass' if i==0 else 'fail','normal_completion':i==0},
                'timing':{'complete_wall_s':10,'cost_final':True,'measured_cpu_s':3+i},
                'native':{'operation_id':op,'phase':'qualification','epoch_id':'epoch1','owner_id':'old',
                          'campaign_id':'old_campaign','started_at':100+i*10,'ended_at':110+i*10,
                          'terminal':True,'stages':[{'name':'precheck','exit_code':0 if i==0 else 16}]}})
            events.append({'operation_id':op,'run_id':op,'state':'classified',
                           'classification':'qualified' if i==0 else 'invalid_receipt'})
            owner_events.extend([{'event':'native_admitted','operation_id':'parent_'+op,'phase_id':'Q_proof',
                                  'bindings':{'operation_id':op,'run_id':op}},
                                 {'event':'native_terminal','operation_id':'parent_'+op,'terminal':True,
                                  'native_executed':True,'native_elapsed_s':5+i,'cpu_user_plus_system_s':3+i}])
        lines(folder/'old_receipts.jsonl',receipts);lines(folder/'old_lifecycle.jsonl',events)
        lines(folder/'old_ledger.jsonl',owner_events)
        put(folder/'old_owner.json',{'epoch_id':'epoch1','status':'closed','cost_final':True,'complete_wall_s':30,
            'provenance':{'budget_ledger':ref(self.root,folder/'old_ledger.jsonl')}})
        put(folder/'old_disposition.json',{'status':'blocked_qualification'})
        lineage={'schema':'r9_1_recovery_lineage_v1','original_epoch_id':'epoch1','new_epoch_id':'epoch2',
                 'prior_qualification_attempts':2,'original_started_at':100}
        for key,name in [('original_receipts','old_receipts.jsonl'),('original_lifecycle','old_lifecycle.jsonl'),
                         ('original_owner','old_owner.json'),('original_disposition','old_disposition.json')]:
            lineage[key]=ref(self.root,folder/name)
        put(folder/'recovery_lineage.json',lineage)
        return folder

    def test_old_q_retained_separately_and_owner_wall_not_double_added(self):
        self.history()
        put(self.owner/'keeper_identity.json',{'started_utc':100})
        put(self.owner/'keeper_return.json',{'ended_utc':200,'status':'closed'})
        self.attempt('new_denied',pending=False,terminal=True,cost_final=True,admitted=True,
                     classification='not_started',native_executed=False,
                     execution={'elapsed_seconds':0,'cpu_seconds':0})
        out=self.root/'results/epoch2/analysis/history';build(self.root,out)
        rows={r['run_id']:r for r in read_csv(out/'trial_results.csv')}
        self.assertEqual(len(rows),3)
        self.assertEqual(rows['old_q_1']['epoch_id'],'epoch1')
        self.assertEqual(rows['old_q_1']['execution_status'],'tool_error')
        self.assertEqual(rows['old_q_1']['classification'],'invalid_receipt')
        self.assertEqual(rows['old_q_1']['proof_normal_completion'],'false')
        self.assertEqual(rows['old_q_1']['native_exit_code'],'16')
        self.assertEqual(rows['old_q_0']['accepted_receipt'],'false')
        self.assertEqual(rows['old_q_0']['eligible_current_epoch'],'false')
        self.assertEqual(rows['old_q_0']['lineage_verified'],'true')
        costs=read_csv(out/'cost_breakdown.csv')
        old=next(r for r in costs if r['aggregation_role']=='nested_prior_epoch')
        total=next(r for r in costs if r['aggregation_role']=='total')
        self.assertEqual(old['complete_wall_s'],'30');self.assertEqual(old['attempts'],'2')
        self.assertEqual(total['complete_wall_s'],'100');self.assertEqual(total['native_wall_s'],'11.0')
        self.assertEqual(read_csv(out/'baseline_and_confirmations.csv'),[])
        index=json.loads((out/'evidence_index.json').read_bytes())
        self.assertEqual(index['historical_attempt_count'],2);self.assertEqual(index['current_attempt_count'],1)

    def test_current_routes_exclude_unlinked_old_results_and_capture_control_sources(self):
        put(self.root/'results/trials/stale.json',{'run_id':'must_not_appear','native':{'operation_id':'stale'}})
        put(self.root/'control/epoch2/selections/baseline.json',{'value':{'recipe_id':'MMM'}})
        put(self.root/'control/epoch2/campaign/attention.json',{'action':'wait','native_launches':0})
        pending={'operation_id':'pending_only','run_id':'pending_only','pending':True,'terminal':False,'admitted':True}
        put(self.root/'control/epoch2/pending_operation.json',pending)
        out=self.root/'results/epoch2/analysis/routing';build(self.root,out)
        rows=read_csv(out/'trial_results.csv');self.assertEqual([r['run_id'] for r in rows],['pending_only'])
        index=json.loads((out/'evidence_index.json').read_bytes())
        self.assertEqual(index['current_routes']['RESULTS'],'results/epoch2')
        self.assertEqual(len(index['selection_records']),1);self.assertEqual(len(index['campaign_records']),1)

    def test_changed_lineage_bytes_never_become_historical_data(self):
        folder=self.history()
        with (folder/'old_receipts.jsonl').open('a') as stream:stream.write('{}\n')
        out=self.root/'results/epoch2/analysis/bad_lineage';build(self.root,out)
        self.assertEqual(read_csv(out/'trial_results.csv'),[])
        index=json.loads((out/'evidence_index.json').read_bytes())
        self.assertTrue(any('reference bytes differ' in warning for warning in index['warnings']))


if __name__=='__main__':unittest.main()
