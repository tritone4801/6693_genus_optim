"""Synthetic fixtures test report boundaries; they are not native evidence."""
from pathlib import Path
import csv
import importlib.util
import json
import tempfile
import unittest

HERE=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('r9_2_report_test_subject',HERE/'build_report.py')
report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)
TRIAL_FIELDS=('run_id','operation_id','phase','role','variant_id','recipe_id','epoch_id','historical',
 'eligible_current_epoch','accepted_receipt','classification','pending','terminal','proof_status',
 'area_library_area','setup_wns_s','complete_wall_s','cost_final','owner_elapsed_end_s')
COST_FIELDS=('category','scope','aggregation_role','status','cost_final','attempts','complete_wall_s',
 'observed_partial_wall_s','native_wall_s','known_native_wall_subtotal_s','measured_cpu_s','known_cpu_subtotal_s')


class Fixture:
    """No process is executed. All identities refer to these test-only bytes."""
    def __init__(self,base,rows=(),completion=None):
        self.root=base/'project/R9';self.root.mkdir(parents=True)
        self.snapshot=self.root/'results/r9_2_epoch1/analysis/FIXTURE'
        self.snapshot.mkdir(parents=True)
        self.contract_path=self.root/'control/frozen/r9_2_epoch1/contract.json'
        self.rows=list(rows);self.completion=completion
        self.catalog={'schema':'r9_2_action_catalog_v1','native_authorization':False,
          'variants':[{'candidate_id':v} for v in report.CANDIDATES],
          'actions':[{'variant_id':v,'recipe_id':r} for v in report.CANDIDATES for r in report.RECIPES]}
        self.catalog['catalog_sha256']=report.hashlib.sha256(report.canonical(self.catalog)).hexdigest()
        self.catalog_path=self.root/'config/catalog.json';self.write(self.catalog_path,self.catalog)
        self.local={'status':'pass','native_proof_qualified':False,'results':[
          {'candidate_id':v,'top':{'coverage':{'cycles':9358,'known_answers':23,'directed_wrapper':528}},
           'arithmetic':{'coverage':{'samples':6678}} if v.startswith('round_') else None} for v in report.CANDIDATES]}
        local_path=self.root/'evidence/local.json';self.write(local_path,self.local)
        q_path=self.root/'config/local_qualification.json';self.write(q_path,{'reports':[dict(self.reference(local_path),role='full_regression')]})
        self.contract={'schema':'synthetic_test_fixture_not_a_native_contract','epoch_id':'r9_2_epoch1','synthetic':False,
          'golden_manifest':{'provenance_directory':str(self.root/'golden')},
          'content':{'catalog_sha256':self.catalog['catalog_sha256']},
          'inputs':{'catalog':self.reference(self.catalog_path),'local_qualification':self.reference(q_path)},
          'evidence_contract':{'target_gain_min':.01,'target_gain_stretch':.03}}
        self.index={'current_epoch_id':'r9_2_epoch1','attempt_count':len(self.rows),'published_completion':completion,
          'owner_ledger_valid':bool(completion),'owner_ended_at':100 if completion else None,'warnings':[],
          'inputs':[],'physical_results':None}
        self.costs=[{'category':'owner','scope':'owner_wall','aggregation_role':'total','status':'running',
          'cost_final':False,'attempts':len(self.rows),'complete_wall_s':'','observed_partial_wall_s':7.25,
          'native_wall_s':'','known_native_wall_subtotal_s':1.5,'measured_cpu_s':'','known_cpu_subtotal_s':.5}]
        self.refresh()

    def write(self,path,value):
        path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
    def reference(self,path):return dict(report.ref(path),path=path.relative_to(self.root).as_posix())
    def csv(self,name,rows,fields):
        with (self.snapshot/name).open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    def refresh(self):
        self.write(self.contract_path,self.contract)
        self.index['attempt_count']=len(self.rows)
        self.index['inputs']=[dict(self.reference(self.contract_path),kind='frozen_contract')]
        if self.completion is not None:
            path=self.root/'results/r9_2_epoch1/completion.json';self.write(path,self.completion)
            self.index['inputs'].append(dict(self.reference(path),kind='published_completion'))
        self.index['published_completion']=self.completion
        self.write(self.snapshot/'evidence_index.json',self.index)
        self.csv('trial_results.csv',self.rows,TRIAL_FIELDS)
        self.csv('baseline_and_confirmations.csv',[r for r in self.rows if r.get('phase') in {'baseline','confirmation'}],TRIAL_FIELDS)
        self.csv('mapping_classes.csv',[],('run_id','cell_area_json'))
        self.csv('cost_breakdown.csv',self.costs,COST_FIELDS)
    def data(self):return report.read_snapshot(self.snapshot,self.contract_path,root=self.root)


def row(run,variant='original',recipe='MMM',area=100,phase='baseline',**overrides):
    value={'run_id':run,'operation_id':run+'_op','phase':phase,'role':'baseline' if variant=='original' else 'search',
      'variant_id':variant,'recipe_id':recipe,'epoch_id':'r9_2_epoch1','historical':False,
      'eligible_current_epoch':True,'accepted_receipt':True,'classification':'valid_feasible',
      'pending':False,'terminal':True,'proof_status':'pass','area_library_area':area,'setup_wns_s':0,
      'complete_wall_s':5,'cost_final':True,'owner_elapsed_end_s':10}
    return dict(value,**overrides)


def confirmed_fixture():
    variant='round_csa_fused'
    rows=[row('B1'),row('B2',recipe='MME',area=102),row('B3',recipe='HHE',area=103),row('B4'),row('B5'),
      row('E1',variant,area=95,phase='candidate'),
      *[row('C'+str(i),variant,area=95,phase='confirmation',role='confirmation') for i in range(1,4)],
      row('C4',phase='confirmation')]
    c={'status':'complete_target_met','winner_confirmed':True,'all_costs_final':True,'checked_artifact_bytes':True,
      'confirmed_gain_fraction':.05,'target_met':True,'stretch_met':True,'reasons':[],
      'baseline':{'recipe_id':'MMM','minimum_area':100,'run_ids':['B1','B4','B5','C4']},
      'winner':{'candidate':{'variant_id':variant,'recipe_id':'MMM'},'maximum_area':95,'run_ids':['E1','C1','C2','C3']}}
    return rows,c


class R9_2ReportTests(unittest.TestCase):
    def setUp(self):
        base=(HERE/'tests/.tmp').resolve();base.mkdir(parents=True,exist_ok=True)
        assert base.is_relative_to(HERE)
        self.temp=tempfile.TemporaryDirectory(prefix='report_fixture_',dir=base)
        self.addCleanup(self.temp.cleanup);self.base=Path(self.temp.name)

    def test_empty_native_snapshot_reads_actual_local_counts_without_promoting_them(self):
        f=Fixture(self.base);m=report.make_model(f.data())
        self.assertEqual(m['qualified_feasible_PPA_observations'],0)
        self.assertEqual(len(m['coverage']),9)
        self.assertTrue(all(m['coverage'][v][r]['minimum'] is None for v in report.CANDIDATES for r in report.RECIPES))
        self.assertFalse(m['confirmation']['winner_confirmed'])
        for count in ('9358','23','528','6678'):self.assertIn(count,m['local_evidence_text'])
        self.assertEqual(report.figures(m,self.base),[])

    def test_discovery_minimum_cannot_become_confirmed_gain_without_publication(self):
        f=Fixture(self.base,[row('B1'),row('E1','round_csa_fused',area=80,phase='candidate')])
        m=report.make_model(f.data());self.assertIsNone(m['confirmation']['confirmed_gain_fraction'])
        text=report.render_markdown(m,(HERE/'narrative_source.md').read_text(encoding='utf-8'))
        self.assertIn('No confirmed winner/gain',text)
        self.assertNotIn('Confirmed area reduction **',text)

    def test_pending_failed_and_unknown_costs_are_retained_and_not_zero_filled(self):
        f=Fixture(self.base,[row('B1',area='',pending=True,terminal=False,accepted_receipt=False,
          classification='pending',proof_status='',complete_wall_s='',cost_final=False),
          row('Efail','wrapper_onehot',area='',phase='candidate',accepted_receipt=False,
              eligible_current_epoch=False,classification='invalid_receipt',proof_status='fail')])
        m=report.make_model(f.data());self.assertEqual(m['attempt_count'],2);self.assertEqual(m['pending_attempts'],1)
        self.assertEqual(m['coverage']['wrapper_onehot']['MMM']['counts']['X'],1)
        self.assertEqual(m['coverage']['original']['MMM']['counts']['P'],1)
        self.assertEqual(m['costs'][0]['complete_wall_s'],'')
        text=report.render_markdown(m,(HERE/'narrative_source.md').read_text(encoding='utf-8'))
        self.assertIn('Efail',text);self.assertIn('invalid_receipt',text);self.assertIn('unknown',text)
        self.assertIn('1.500',text);self.assertIn('not summed together',text)

    def test_published_gain_uses_all_comparable_fresh_repeats(self):
        rows,c=confirmed_fixture();f=Fixture(self.base,rows,c);m=report.make_model(f.data())
        self.assertEqual(m['confirmation']['confirmed_gain_fraction'],.05)
        self.assertEqual(m['confirmation']['baseline_minimum'],100)
        self.assertEqual(m['confirmation']['winner_maximum'],95)
        self.assertEqual(len(m['confirmation']['winner_runs']),4)

    def test_earlier_comparable_failure_remains_blocking_even_when_ineligible(self):
        rows,c=confirmed_fixture();rows.append(row('Efail','round_csa_fused',area='',phase='candidate',
          eligible_current_epoch=False,accepted_receipt=False,classification='rejected_evidence',proof_status='fail'))
        f=Fixture(self.base,rows,c)
        with self.assertRaisesRegex(ValueError,'retained failures'):report.make_model(f.data())

    def test_missing_fresh_confirmation_is_rejected(self):
        rows,c=confirmed_fixture()
        for r in rows:
            if r['run_id']=='C3':r['phase']='candidate'
        f=Fixture(self.base,rows,c)
        with self.assertRaisesRegex(ValueError,'three fresh winner'):report.make_model(f.data())

    def test_weaker_original_denominator_is_rejected(self):
        rows,c=confirmed_fixture();rows[1]['area_library_area']=99
        f=Fixture(self.base,rows,c)
        with self.assertRaisesRegex(ValueError,'strongest qualified fresh original'):report.make_model(f.data())

    def test_three_original_recipe_controls_and_selected_repeats_are_required(self):
        rows,c=confirmed_fixture();rows[2]['recipe_id']='MMM'
        f=Fixture(self.base,rows,c)
        with self.assertRaisesRegex(ValueError,'all three recipes'):report.make_model(f.data())

    def test_unpublished_or_partial_target_cannot_be_promoted(self):
        rows,c=confirmed_fixture();c.update(status='partial_budget_exhausted',winner_confirmed=False,target_met=False,stretch_met=False)
        f=Fixture(self.base,rows,c);m=report.make_model(f.data())
        self.assertFalse(m['confirmation']['winner_confirmed']);self.assertIsNone(m['confirmation']['confirmed_gain_fraction'])
        f.completion['target_met']=True;f.refresh()
        with self.assertRaisesRegex(ValueError,'Target attainment'):report.make_model(f.data())

    def test_historical_epoch_cannot_be_used_as_r9_2(self):
        f=Fixture(self.base);f.contract['epoch_id']='r9_1_epoch2';f.index['current_epoch_id']='r9_1_epoch2';f.refresh()
        with self.assertRaisesRegex(ValueError,'matching R9.2 epoch'):f.data()

    def test_closed_no_gain_retains_its_distinct_no_winner_outcome(self):
        rows,_=confirmed_fixture();rows=[r for r in rows if r['phase']=='baseline']
        rows += [row('E'+str(i),v,area=101,phase='candidate') for i,v in enumerate(report.CANDIDATES[1:7],1)]
        c={'status':'complete_no_gain','winner_confirmed':False,'target_met':False,'stretch_met':False,
           'all_costs_final':True,'checked_artifact_bytes':True,'reasons':['bounded domain produced no confirmed gain']}
        f=Fixture(self.base,rows,c);m=report.make_model(f.data())
        self.assertEqual(m['status'],'complete_no_gain');self.assertFalse(m['confirmation']['winner_confirmed'])
        self.assertIsNone(m['confirmation']['confirmed_gain_fraction'])
        f.completion['status']='complete_below_target';f.refresh()
        with self.assertRaisesRegex(ValueError,'gain status requires a confirmed winner'):report.make_model(f.data())

    def test_no_gain_cannot_hide_pending_or_unclosed_work(self):
        c={'status':'complete_no_gain','winner_confirmed':False,'target_met':False,'stretch_met':False,
           'all_costs_final':True,'checked_artifact_bytes':True,'reasons':[]}
        f=Fixture(self.base,[row('B1',pending=True,terminal=False,accepted_receipt=False,classification='pending')],c)
        f.index['owner_ended_at']=None;f.refresh()
        with self.assertRaisesRegex(ValueError,'complete decision lacks closed'):report.make_model(f.data())

    def test_catalog_and_snapshot_contract_identity_must_match(self):
        f=Fixture(self.base);f.catalog['actions'].pop();f.write(f.catalog_path,f.catalog)
        with self.assertRaisesRegex(ValueError,'Bound input changed'):f.data()
        f.contract['inputs']['catalog']=f.reference(f.catalog_path);f.refresh()
        with self.assertRaisesRegex(ValueError,'27-action'):f.data()

    def test_completion_must_be_the_exact_bound_snapshot_value(self):
        rows,c=confirmed_fixture();f=Fixture(self.base,rows,c)
        f.index['published_completion']=dict(c,status='unpublished_edit')
        f.write(f.snapshot/'evidence_index.json',f.index)
        with self.assertRaisesRegex(ValueError,'Published completion differs'):f.data()

    def test_foreign_root_prefix_collision_and_traversal_are_rejected(self):
        f=Fixture(self.base)
        for p in ('../outside.json','/mnt/d/old/R9_extra/a.json','/mnt/d/other/R9/a.json','/mnt/d/old/R9/../outside.json'):
            with self.subTest(path=p),self.assertRaises(ValueError):report.resolve(f.root,p,aliases=['/mnt/d/old/R9'])

    def test_build_creates_only_new_scoped_draft_outputs_and_refuses_overwrite(self):
        f=Fixture(self.base);out=self.base/'draft'
        r=report.build(f.snapshot,f.contract_path,out,root=f.root,plots=False)
        self.assertEqual(r['native_launches'],0);self.assertFalse(r['final_pdf_generated'])
        self.assertTrue((out/'report.md').is_file());self.assertFalse((out/'figures').exists())
        self.assertFalse(list(out.glob('*.pdf')))
        with self.assertRaisesRegex(ValueError,'new output directory'):report.build(f.snapshot,f.contract_path,out,root=f.root,plots=False)
        with self.assertRaisesRegex(ValueError,'below this report package'):
            report.build(f.snapshot,f.contract_path,HERE.parent/'forbidden_output',root=f.root,plots=False)


if __name__=='__main__':unittest.main()
