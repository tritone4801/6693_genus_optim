"""Reporting-only fixtures. No test creates a PDF or runs a native process."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import tempfile
import unittest

HERE=Path(__file__).resolve().parents[1]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result
course=module('r92_course_subject',HERE/'course_report.py')
fixtures=module('r92_course_fixtures',HERE/'tests/test_report.py')


class CourseReportTests(unittest.TestCase):
    def setUp(self):
        base=HERE/'tests/.tmp';base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix='course_',dir=base)
        self.addCleanup(self.temp.cleanup);self.base=Path(self.temp.name)

    def fixture(self,rows=(),completion=None):
        return fixtures.Fixture(self.base,rows,completion)

    def text(self,f):
        data=f.data();data['contract_path']=f.contract_path
        model=course.saved.make_model(data)
        return course.compose(data,model,(HERE/'course_narrative_source.md').read_text(encoding='utf-8')),model

    def prepare(self,f):
        output=self.base/'prepared'
        result=course.prepare(f.snapshot,f.contract_path,output,root=f.root)
        return output,result

    def test_draft_has_actual_finite_counts_and_no_gain_or_native_qualification_claim(self):
        text,_=self.text(self.fixture())
        for value in ('9358','23','528','6678','No confirmed winner','not Conformal equivalence',
                      'qualified_revised','instructor approval','saved draft remains incomplete'):
            self.assertIn(value,text)
        self.assertNotIn('{{',text)

    def test_complete_confirmed_cohort_uses_strict_minimum_and_maximum(self):
        rows,c=fixtures.confirmed_fixture();text,_=self.text(self.fixture(rows,c))
        for value in ('5.000000%','min B=100.00000','max W=95.00000','over 4 comparable runs',
                      'complete_target_met','strongest qualified original denominator'):
            self.assertIn(value,text)
        self.assertNotIn('saved draft remains incomplete',text)

    def test_no_gain_and_partial_outcomes_remain_distinct(self):
        c={'status':'complete_no_qualified_gain','winner_confirmed':False,'all_costs_final':True,
           'checked_artifact_bytes':True,'target_met':False,'stretch_met':False,'reasons':['bounded study']}
        f=self.fixture([],c);text,_=self.text(f)
        self.assertIn('complete_no_qualified_gain',text);self.assertIn('No confirmed winner',text)
        c.update(status='partial_budget_exhausted',all_costs_final=False,reasons=['budget expired'])
        f.refresh();text,_=self.text(f)
        self.assertIn('partial_budget_exhausted',text);self.assertIn('budget expired',text)
        self.assertIn('saved draft remains incomplete',text)

    def test_nine_by_three_coverage_retains_failed_and_pending_cells(self):
        f=self.fixture([fixtures.row('pending',area='',pending=True,terminal=False,accepted_receipt=False,
             classification='observation_pending'),fixtures.row('failed','wrapper_onehot',phase='candidate',
             area='',accepted_receipt=False,eligible_current_epoch=False,classification='rejected_evidence')])
        text,model=self.text(f)
        table=next(v for k,v in course.blocks(text) if k=='table')
        self.assertEqual(len(table),10);self.assertTrue(all(len(row)==4 for row in table))
        self.assertEqual(table[0][0],'ID')
        self.assertEqual(sum(sum(v['counts'].values()) for recipes in model['coverage'].values() for v in recipes.values()),2)
        self.assertIn('-; 0/0/0/1',text);self.assertIn('-; 0/0/1/0',text)
        self.assertIn('rejected_evidence (1)',text)

    def test_full_original_ledgers_and_unknown_costs_remain_byte_identical(self):
        f=self.fixture([fixtures.row('failed','wrapper_flat',phase='candidate',accepted_receipt=False,
              eligible_current_epoch=False,classification='invalid_receipt',complete_wall_s='')])
        output,result=self.prepare(f)
        for name in course.saved.CSV_FILES+('evidence_index.json',):
            self.assertEqual((output/name).read_bytes(),(f.snapshot/name).read_bytes())
        text=(output/'course.md').read_text(encoding='utf-8')
        self.assertIn('partial 7.250',text);self.assertIn('known 1.500 / known 0.500',text)
        self.assertFalse(result['pdf_generated']);self.assertEqual(list(output.glob('*.pdf')),[])

    def test_cost_table_labels_only_finite_known_subtotals_and_keeps_partial_wall(self):
        costs=[{'category':'unknown','complete_wall_s':'','observed_partial_wall_s':'7.25',
                'native_wall_s':'','known_native_wall_subtotal_s':'',
                'measured_cpu_s':None,'known_cpu_subtotal_s':'nan'},
               {'category':'subtotal','native_wall_s':'','known_native_wall_subtotal_s':0,
                'measured_cpu_s':'','known_cpu_subtotal_s':1.5},
               {'category':'complete','complete_wall_s':0,'observed_partial_wall_s':12,
                'native_wall_s':0,'known_native_wall_subtotal_s':8,
                'measured_cpu_s':2,'known_cpu_subtotal_s':9}]
        text=course.cost_table({'costs':costs})
        self.assertNotIn('known unknown',text)
        self.assertIn('| partial 7.250 | unknown / unknown |',text)
        self.assertIn('known 0.000 / known 1.500',text)
        self.assertIn('| 0.000 | 0.000 / 2.000 |',text)
        self.assertNotIn('partial 12.000',text)

    def test_q_summary_distinguishes_positive_equivalence_from_negative_detection(self):
        rows=[fixtures.row('Qpositive',phase='qualification',classification='diagnostic_expected_result'),
              fixtures.row('Qnegative','qualification_negative',phase='qualification',
                  classification='diagnostic_expected_result',proof_status='fail')]
        f=self.fixture(rows);text,model=self.text(f)
        self.assertIn('positive EQ (1); deliberate negative NON-EQ detection (1)',text)
        self.assertNotIn('diagnostic_expected_result (2)',text)
        model['trials'].extend([
            fixtures.row('historical','qualification_negative',phase='qualification',historical=True,
                classification='diagnostic_expected_result',proof_status='fail'),
            fixtures.row('foreign',phase='qualification',epoch_id='r9_1_epoch2',
                classification='diagnostic_expected_result'),
            fixtures.row('unaccepted','qualification_negative',phase='qualification',accepted_receipt=False,
                classification='diagnostic_expected_result',proof_status='fail'),
            fixtures.row('unexpected_positive','qualification_negative',phase='qualification',
                classification='diagnostic_expected_result',proof_status='pass')])
        summary=course.qualification_text(model)
        self.assertIn('positive EQ (1); deliberate negative NON-EQ detection (1)',summary)
        self.assertIn('Other/unresolved fixture records: diagnostic_expected_result (2)',summary)

    def test_prepare_refuses_overwrite_or_escape(self):
        f=self.fixture();output,_=self.prepare(f)
        with self.assertRaisesRegex(ValueError,'new course preparation'):
            course.prepare(f.snapshot,f.contract_path,output,root=f.root)
        with self.assertRaisesRegex(ValueError,'below docs'):
            course.prepare(f.snapshot,f.contract_path,HERE.parent/'forbidden_course',root=f.root)

    def test_final_render_blocks_running_snapshot_without_creating_pdf(self):
        f=self.fixture();output,_=self.prepare(f)
        with self.assertRaisesRegex(ValueError,'closed published'):
            course.validate_prepared(output,root=f.root)
        _,_,ready=course.validate_prepared(output,root=f.root,allow_draft=True)
        self.assertFalse(ready['final_render_ready']);self.assertFalse(list(output.rglob('*.pdf')))

    def test_replayed_complete_snapshot_can_be_prepared_for_later_render(self):
        rows,c=fixtures.confirmed_fixture();f=self.fixture(rows,c);output,_=self.prepare(f)
        _,model,ready=course.validate_prepared(output,root=f.root)
        self.assertTrue(ready['final_render_ready']);self.assertTrue(model['confirmation']['winner_confirmed'])
        self.assertFalse(list(output.rglob('*.pdf')))

    def test_tampered_companion_and_changed_source_are_rejected(self):
        f=self.fixture();output,_=self.prepare(f)
        target=output/'trial_results.csv';original=target.read_bytes();target.write_bytes(original+b'changed\n')
        with self.assertRaisesRegex(ValueError,'companion asset changed'):
            course.validate_prepared(output,root=f.root,allow_draft=True)
        target.write_bytes(original)
        f.catalog_path.write_bytes(f.catalog_path.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'source input changed'):
            course.validate_prepared(output,root=f.root,allow_draft=True)

    def test_readiness_requires_closed_physical_or_absent_scope_and_ignores_historical_pending(self):
        rows,c=fixtures.confirmed_fixture();f=self.fixture(rows,c);data=f.data();model=course.saved.make_model(data)
        self.assertTrue(course.snapshot_readiness(data,model)['final_render_ready'])
        model['trials'].append(fixtures.row('oldpending',historical=True,pending=True,terminal=False))
        self.assertTrue(course.snapshot_readiness(data,model)['final_render_ready'])
        data['physical']={'source_bindings_valid':True,'projection':{'cost_final':False}}
        self.assertFalse(course.snapshot_readiness(data,model)['final_render_ready'])
        data['physical']['projection']['cost_final']=True
        self.assertTrue(course.snapshot_readiness(data,model)['final_render_ready'])

    def mapping_model(self):
        f=self.fixture([fixtures.row('B1')]);_,model=self.text(f)
        model['mapping_classes']=[{'run_id':'B1','epoch_id':'r9_2_epoch1','historical':False,
            'variant_id':'original','recipe_id':'MMM','raw_netlist_sha256':'fixture_raw',
            'text_class':'fixture_text','histogram_class':'fixture_histogram','leaf_count':2,
            'cell_histogram_json':'{"DFF_fixture":1,"FAx_fixture":1}',
            'cell_area_json':'{"DFF_fixture":70,"FAx_fixture":30}',
            'critical_path_excerpt':'Startpoint: input_fixture\nEndpoint: a_reg[31]\n'}]
        return model

    def test_mapping_summary_reports_actual_cell_names_and_not_csa_topology(self):
        text=course.mapping_notes(self.mapping_model())
        for value in ('1 feasible mapped artifacts','2 leaves','1 DFF-named','1 FAx-named','a_reg[31]',
                      'do not reconstruct CSA connectivity'):
            self.assertIn(value,text)

    def mapped_rows(self,model):
        result=[]
        for i,trial in enumerate(model['trials']):
            area=course.saved.number(trial.get('area_library_area'))
            if area is None:continue
            histogram={'DFF_fixture':i+1,'FAx_fixture':2}
            result.append({k:trial[k] for k in ('run_id','epoch_id','historical','variant_id','recipe_id')} |
                {'raw_netlist_sha256':'fixture_'+trial['run_id'],'text_class':'fixture_text',
                 'histogram_class':'fixture_histogram','leaf_count':sum(histogram.values()),
                 'cell_histogram_json':fixtures.json.dumps(histogram),
                 'cell_area_json':fixtures.json.dumps({'DFF_fixture':area*.7,'FAx_fixture':area*.3}),
                 'critical_path_excerpt':'Startpoint: '+trial['run_id']+'_start\nEndpoint: '+trial['run_id']+'_end\n'})
        return result

    def published_mapping_model(self):
        rows,c=fixtures.confirmed_fixture()
        for trial in rows:
            if trial['variant_id']=='round_csa_fused':
                trial['recipe_id']='HHE'
                trial['area_library_area']={'E1':93,'C1':94,'C2':95,'C3':94.5}[trial['run_id']]
            elif trial['run_id']=='C4':trial['area_library_area']=99.5
        rows += [fixtures.row('outside_smaller_E','wrapper_flat',recipe='MME',area=70,phase='candidate'),
                 fixtures.row('fresh_incumbent','combo_t1_w0_b1_d1',area=80,phase='candidate')]
        c['baseline']['minimum_area']=99.5;c['winner']['candidate']['recipe_id']='HHE'
        c['confirmed_gain_fraction']=(99.5-95)/99.5
        f=self.fixture(rows,c);model=course.saved.make_model(f.data())
        model['mapping_classes']=self.mapped_rows(model)
        return model

    def test_mapping_comparison_uses_published_min_B_max_W_not_smaller_outside_E(self):
        model=self.published_mapping_model();before=deepcopy(model)
        text=course.mapping_notes(model)
        for value in ('Published cohort minimum baseline','V0/original/MMM (`C4`), area 99.50000',
                      'Published cohort maximum comparable winner','V3/round_csa_fused/HHE (`C2`), area 95.00000',
                      'strict published min-B/max-W cohort','joint RTL/recipe observation',
                      'Fresh incumbent reference only','(`fresh_incumbent`)'):
            self.assertIn(value,text)
        for value in ('(`E1`)','(`C1`)','(`C3`)','(`outside_smaller_E`)'):
            self.assertNotIn(value,text)
        self.assertEqual(model,before)
        self.assertIn(f'All {len(model["mapping_classes"])} mapped-diagnostic rows remain',text)

    def test_published_missing_selected_mapping_is_unassessed_without_pretty_substitute(self):
        original=self.published_mapping_model()
        for mode in ('missing_winner','incomplete_winner','missing_baseline'):
            with self.subTest(mode=mode):
                model=deepcopy(original);run='C4' if mode=='missing_baseline' else 'C2'
                if mode=='incomplete_winner':
                    row=next(r for r in model['mapping_classes'] if r['run_id']==run)
                    row.update(cell_histogram_json='',cell_area_json='')
                else:model['mapping_classes']=[r for r in model['mapping_classes'] if r['run_id']!=run]
                text=course.mapping_notes(model)
                self.assertIn('(`'+run+'`): mapped-cell analysis is unassessed',text)
                self.assertIn('No alternative run substitutes for it',text)
                for alternative in ('B1','E1','C1','C3','outside_smaller_E'):
                    self.assertNotIn('(`'+alternative+'`)',text)

    def test_unpublished_mapping_example_is_E_screening_not_C_minimum(self):
        rows=[fixtures.row('base',recipe='MME',area=100),
              fixtures.row('screen_E','round_csa_t1',recipe='MMM',area=99,phase='candidate'),
              fixtures.row('smaller_C','round_csa_t1',recipe='MMM',area=90,phase='confirmation'),
              fixtures.row('fresh_incumbent','combo_t1_w0_b1_d1',recipe='MME',area=80,phase='candidate'),
              fixtures.row('historical_E','wrapper_flat',area=1,phase='candidate',historical=True)]
        f=self.fixture(rows);model=course.saved.make_model(f.data());model['mapping_classes']=self.mapped_rows(model)
        text=course.mapping_notes(model)
        self.assertIn('Screening-only minimum new-mechanism E observation',text)
        self.assertIn('V2/round_csa_t1/MMM (`screen_E`), area 99.00000',text)
        self.assertIn('joint RTL/recipe observation',text)
        self.assertIn('Fresh incumbent reference only',text)
        self.assertNotIn('(`smaller_C`)',text);self.assertNotIn('(`historical_E`)',text)
        self.assertNotIn('Published cohort maximum comparable winner',text)

    def test_pilot_composition_selects_current_strong_recipe_and_first_qualified_E_only(self):
        rows=[fixtures.row('base_high',recipe='MMM',area=110),fixtures.row('base_reference',recipe='MME',area=100),
              fixtures.row('base_third',recipe='HHE',area=120),
              fixtures.row('failed','round_csa_t1',recipe='MME',phase='candidate',area=70,
                  accepted_receipt=False,eligible_current_epoch=False,classification='invalid_receipt'),
              fixtures.row('other_recipe','round_csa_t1',recipe='MMM',phase='candidate',area=80),
              fixtures.row('first_pilot','round_csa_t1',recipe='MME',phase='screen_and_refine',area=99),
              fixtures.row('later_better','round_csa_t1',recipe='MME',phase='candidate',area=90),
              fixtures.row('old','wrapper_flat',recipe='MME',phase='candidate',historical=True,area=60),
              fixtures.row('confirmation','wrapper_flat',recipe='MME',phase='confirmation',area=85),
              fixtures.row('first_flat','wrapper_flat',recipe='MME',phase='candidate',area=101)]
        f=self.fixture(rows);data=f.data();model=course.saved.make_model(data)
        def mapped(run,variant,area,dff,fa):
            return {'run_id':run,'epoch_id':model['epoch_id'],'historical':False,'variant_id':variant,
                'recipe_id':'MME','raw_netlist_sha256':'fixture','leaf_count':dff+fa,
                'cell_histogram_json':fixtures.json.dumps({'DFF_fixture':dff,'FAx_fixture':fa}),
                'cell_area_json':fixtures.json.dumps({'DFF_fixture':area/2,'FAx_fixture':area/2})}
        model['mapping_classes']=[mapped('base_reference','original',100,4,2),
            mapped('first_pilot','round_csa_t1',99,4,3),mapped('first_flat','wrapper_flat',101,4,2)]
        text=course.pilot_cell_composition(model)
        self.assertIn('base_reference',text);self.assertIn('original/MME',text)
        self.assertIn('Same-recipe screening panel: **MME**',text)
        self.assertIn('| V0 | +0.00000 | 6 | 4 | 2 |',text)
        self.assertIn('| V2 | -1.00000 | 7 | 4 | 3 |',text)
        self.assertIn('| V4 | +1.00000 | 6 | 4 | 2 |',text)
        self.assertNotIn('-10.00000',text);self.assertNotIn('V1 |',text)
        self.assertIn('screening comparison, not min-B/max-W confirmation',text)
        self.assertTrue(any(r['run_id']=='failed' for r in model['trials']))
        data['contract_path']=f.contract_path
        narrative=course.compose(data,model,(HERE/'course_narrative_source.md').read_text(encoding='utf-8'))
        self.assertIn('Pilot cell composition',narrative);self.assertIn('cannot prove CSA connections',narrative)
        self.assertIn('same-recipe panel (MME)',narrative)
        self.assertNotIn('{{PILOT_CELL_COMPOSITION}}',narrative)

    def test_pilot_composition_preserves_unknowns_and_rejects_inconsistent_complete_inventory(self):
        model=self.mapping_model()
        model['trials'].append(fixtures.row('pilot','round_csa_t1',phase='candidate',area=99))
        model['mapping_classes'].append({'run_id':'pilot','epoch_id':model['epoch_id'],'historical':False,
            'variant_id':'round_csa_t1','recipe_id':'MMM','raw_netlist_sha256':'fixture',
            'leaf_count':'','cell_histogram_json':'','cell_area_json':''})
        self.assertIn('| V2 | -1.00000 | unknown | unknown | unknown |',course.pilot_cell_composition(model))
        complete=deepcopy(model)
        complete['mapping_classes'][-1].update(leaf_count=3,cell_histogram_json='{"DFF_fixture":2,"FAx_fixture":1}',
            cell_area_json='{"DFF_fixture":70,"FAx_fixture":29}')
        self.assertIn('| V2 | -1.00000 | 3 | 2 | 1 |',course.pilot_cell_composition(complete))
        for change in ({'leaf_count':4},{'cell_area_json':'{"DFF_fixture":70,"FAx_fixture":30}'},
                       {'epoch_id':'r9_1_epoch2'},{'recipe_id':'MME'}):
            bad=deepcopy(complete);bad['mapping_classes'][-1].update(change)
            with self.assertRaises(ValueError):course.pilot_cell_composition(bad)
        model['trials'][0]['area_library_area']=''
        self.assertIn('unassessed',course.pilot_cell_composition(model))

    def test_bad_mapping_counts_area_identity_and_foreign_epoch_fail_closed(self):
        original=self.mapping_model()
        for key,value in (('leaf_count',3),('cell_area_json','{"DFF_fixture":80,"FAx_fixture":30}'),
                          ('cell_histogram_json','{"DFF_fixture":0.5,"FAx_fixture":1}'),
                          ('variant_id','round_csa_fused'),('epoch_id','r9_1_epoch1')):
            model=deepcopy(original);model['mapping_classes'][0][key]=value
            with self.assertRaises(ValueError):course.mapping_notes(model)

    def test_unqualified_mapping_and_physical_metrics_never_become_results(self):
        model=self.mapping_model();model['trials'][0]['accepted_receipt']=False
        self.assertIn('unassessed',course.mapping_notes(model))
        model.update(physical_status='unresolved',physical_comparison_qualified=False,
            physical_evidence={'source_bindings_valid':False,'diagnostics':['fixture source changed'],
                'projection':{'attempts':[{'role':'baseline','qualified':True,'measurement':{'area_library_area':1234}}]}})
        text=course.physical_text(model)
        self.assertNotIn('1234',text);self.assertIn('prohibit reporting physical metrics',text)

    def test_layout_and_markdown_guards_do_not_invoke_renderer(self):
        self.assertEqual(course.LAYOUT['columns'],2)
        self.assertEqual(course.LAYOUT['body_font_size'],10)
        self.assertEqual(course.LAYOUT['table_font_size'],10)
        self.assertEqual(course.LAYOUT['caption_font_size'],10)
        self.assertEqual(course.LAYOUT['max_pages'],6)
        for text in ('![bad](broken','| A | B |\n| --- | --- |\n| wrong |'):
            with self.assertRaises(ValueError):course.blocks(text)
        self.assertEqual(course.inline('<unsafe> **bold** `x`'), '&lt;unsafe&gt; <b>bold</b> <i>x</i>')


if __name__=='__main__':unittest.main()
