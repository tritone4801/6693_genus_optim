"""Consequential raw-parser failures. All strings below are SYNTHETIC TEST DATA.

These tests launch no tools and produce no native or scientific receipt.
Documented table/entry shapes come from retained Innovus 21.16 references.
"""
from __future__ import annotations
import copy
import hashlib
import tempfile
from pathlib import Path
import unittest

from physical_r9_2 import admission as a


class TimingEvidenceTests(unittest.TestCase):
    def coverage(self):
        return '''| TIMING CHECK COVERAGE SUMMARY |
| Check Type | No. of | Met | Violated | Untested |
|            | Checks |     |          |          |
| Setup | 10 | 10 (100%) | 0 (0%) | 0 (0%) |
| Hold | 10 | 10 (100%) | 0 (0%) | 0 (0%) |
| ExternalDelay (Early) | 32 | 32 (100%) | 0 (0%) | 0 (0%) |
| ExternalDelay (Late) | 32 | 32 (100%) | 0 (0%) | 0 (0%) |
| TIMING CHECK COVERAGE DETAILS |
| Pin | Reference Pin | Check Type | Slack | Reason |
'''

    def test_documented_summary_counts_not_assumed(self):
        self.assertEqual(a.parse_coverage(self.coverage())['totals'],dict(total=84,met=84,violated=0,untested=0))

    def test_blank_and_no_checks_are_not_coverage(self):
        for text in ('','No timing checks found.','SUMMARY\nsetup 0 0 0 0'):
            with self.subTest(text=text),self.assertRaises(a.EvidenceError): a.parse_coverage(text)

    def test_inconsistent_total_and_missing_hold_rejected(self):
        for text in (self.coverage().replace('Setup | 10 | 10','Setup | 11 | 10'),self.coverage().replace('| Hold | 10 | 10 (100%) | 0 (0%) | 0 (0%) |\n','')):
            with self.assertRaises(a.EvidenceError): a.parse_coverage(text)

    def test_untested_requires_exact_const_error_detail(self):
        base=self.coverage().replace('ExternalDelay (Late) | 32 | 32 (100%) | 0 (0%) | 0 (0%)','ExternalDelay (Late) | 33 | 32 (97%) | 0 (0%) | 1 (3%)')
        with self.assertRaises(a.EvidenceError): a.parse_coverage(base)
        with self.assertRaises(a.EvidenceError): a.parse_coverage(base+'u1/D clk setup UNTESTED no_endpoint_clock\n')
        value=a.parse_coverage(base+'| /error ^ | clk ^ | ExternalDelay (Late) | UNTESTED | const |\n')
        self.assertEqual(value['totals']['untested'],1)

    def test_coverage_requires_both_external_delay_directions(self):
        bad='\n'.join(line for line in self.coverage().splitlines() if 'ExternalDelay (Early)' not in line)
        with self.assertRaises(a.EvidenceError): a.parse_coverage(bad)

    def test_frozen_reset_exception_only_allows_named_async_checks(self):
        raw=self.coverage().replace('| TIMING CHECK COVERAGE DETAILS |','| Recovery | 1 | 0 (0%) | 0 (0%) | 1 (100%) |\n| TIMING CHECK COVERAGE DETAILS |')
        raw+='| core/r/RESETN ^ | core/r/CLK ^ | Recovery | UNTESTED | false_path |\n'
        with self.assertRaises(a.EvidenceError):a.parse_coverage(raw)
        self.assertEqual(a.parse_coverage(raw,{'core/r/RESETN'})['totals']['untested'],1)
        with self.assertRaises(a.EvidenceError):a.parse_coverage(raw.replace('| Recovery | UNTESTED','| Setup | UNTESTED'),{'core/r/RESETN'})

    def test_negative_setup_is_retained_not_clamped(self):
        value=a.parse_timing_paths('Path 1: VIOLATED Setup Check with Pin r/CK\n= Slack Time -0.125\n','setup')
        self.assertEqual(value['worst_reported_slack_ps'],-.125)

    def test_clock_requires_actual_propagation_period_and_unique_row(self):
        good='Clock Name Source Period Lead Trail Generated Propagated\nclk clk 1000.000 0.000 500.000 n y\n'
        self.assertTrue(a.parse_clocks(good,True)['propagated'])
        for bad in (good.replace('n y','n n'),good.replace('1000.000','1200.000'),good+good.splitlines()[-1]):
            with self.assertRaises(a.EvidenceError): a.parse_clocks(bad,True)

    def test_uncertainty_both_early_and_late(self):
        good='Clock To Clock Uncertainty (Late)\n* clk 50 50 50 50\nClock To Clock Uncertainty (Early)\n* clk 20 20 20 20\n'
        self.assertEqual(a.parse_uncertainty(good)['hold_uncertainty_ps'],20)
        for bad in (good.split('Clock To Clock Uncertainty (Early)')[0],good.replace('20 20 20 20','0 0 0 0')):
            with self.assertRaises(a.EvidenceError): a.parse_uncertainty(bad)

    def test_documented_units_allow_scaled_pf_return(self):
        # Installed get_time_unit/get_capacitance_unit examples include 6 decimals.
        value=a.parse_units('R9_UNITS time 1.000000ps capacitance 0.001000pf\n')
        self.assertEqual(value['time_SI'],1e-12)
        with self.assertRaises(a.EvidenceError): a.parse_units('R9_UNITS time 1.000000ns capacitance 0.001000pf\n')

    def test_propagation_consumes_documented_return(self):
        self.assertTrue(a.parse_propagation('R9_PROPAGATED_RETURN propagated\n','')['propagated'])
        for value,report in [('R9_PROPAGATED_RETURN ideal',''),('R9_PROPAGATED_RETURN propagated','clk ideal'),('R9_PROPAGATED_RETURN {}','')]:
            with self.assertRaises(a.EvidenceError): a.parse_propagation(value,report)

    def test_drc_zero_cannot_hide_violation_or_truncation(self):
        self.assertEqual(a.parse_zero_check('Verification Complete : 0 Viols.','geometry')['violations'],0)
        for bad in ('','Total Violations: 0\nVIOLATION M4 spacing', 'Total Violations: 0\nreport truncated', 'Total Violations: 0\nTotal Violations: 2'):
            with self.subTest(bad=bad),self.assertRaises(a.EvidenceError): a.parse_zero_check(bad,'geometry')

    def test_nonzero_connectivity_preserved(self):
        self.assertEqual(a.parse_zero_check('Total connectivity errors: 2','connectivity')['violations'],2)
        with self.assertRaises(a.EvidenceError): a.parse_zero_check('All checks finished.','connectivity')

    def test_documented_drv_worst_entry(self):
        raw='Check type : max_capacitance\nPin : buf133/Y\nmax_capacitance: 1.000\n-Capacitance : 0.423\nslack : 0.577 (MET)\n'
        self.assertEqual(a.parse_electrical(raw,'max_capacitance')['violations'],0)
        with self.assertRaises(a.EvidenceError): a.parse_electrical(raw.replace('0.577','1.577'),'max_capacitance')
        with self.assertRaises(a.EvidenceError): a.parse_electrical('Check type : max_capacitance\nNo paths found','max_capacitance')

    def test_drv_violation_is_not_a_parse_failure(self):
        raw='Check type : max_transition\nPin Name Required Actual Slack\nu1/D 4.5 5.0 -0.5 VIOLATED\n'
        self.assertEqual(a.parse_electrical(raw,'max_transition')['violations'],1)
        with self.assertRaises(a.EvidenceError): a.parse_electrical(raw.replace('VIOLATED','MET'),'max_transition')

    def test_source_and_native_joint_not_applicable_preserves_null(self):
        scope={'source_applicable':False,'liberty_declarations':0,'sdc_declarations':0}
        report='Check type : max_fanout\nNo paths found\n'
        value=a.parse_electrical_with_scope(report,report,'max_fanout',scope)
        self.assertFalse(value['applicable']);self.assertIsNone(value['violations'])
        for text,s in [('',scope),(report,dict(scope,liberty_declarations=1)),(report+'u1/D 4 5 -1 VIOLATED\n',scope)]:
            with self.assertRaises(a.EvidenceError):a.parse_electrical_with_scope(text,report,'max_fanout',s)

    def test_source_scope_masks_comment_and_string_literals(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
            root=Path(directory);libs=[]
            for index in range(5):
                path=root/f'lib{index}.lib';path.write_text('/* max_fanout : 7; */\ncomment : "default_max_fanout : 5;";\nmax_transition : 10;\n');libs.append(path)
            sdc=root/'input.sdc';sdc.write_text('# set_max_fanout 4\ncreate_clock -name "primary" -period 1000 [get_ports clk]\n')
            facts=a.derive_electrical_applicability(libs,sdc)
            self.assertFalse(facts['checks']['max_fanout']['source_applicable'])
            self.assertTrue(facts['checks']['max_transition']['source_applicable'])
            sdc.write_text(sdc.read_text()+'set_max_fanout 4 [current_design]\n')
            self.assertTrue(a.derive_electrical_applicability(libs,sdc)['checks']['max_fanout']['source_applicable'])

    def test_operating_condition_not_arbitrary_TT_name(self):
        raw='Design Name sha256\nProcess 1.000\nVoltage 0.700\nTemperature 25.000\n'
        self.assertEqual(a.parse_operating_conditions(raw)['voltage'],[.7])
        with self.assertRaises(a.EvidenceError): a.parse_operating_conditions(raw.replace('0.700','0.800'))

    def test_full_ports_and_loads_required(self):
        rows=['clk IN clock_root clk(C)(P)']
        rows += [f'{p} IN input clk(C)(P) 0 0 200 200' for p in sorted(a.INPUTS-{'clk'})]
        rows += [f'{p} OUT external clk(C)(P) 0 0 200 200\n{p} OUT port_cap ( 2.573 : 2.573 )' for p in sorted(a.OUTPUTS)]
        raw='\n'.join(rows)
        self.assertEqual(a.parse_ports(raw)['outputs'],33)
        self.assertEqual(a.parse_ports(raw,2.5727120000000004)['bound_output_load_ff'],2.5727120000000004)
        for bad in (raw.replace('error OUT port_cap ( 2.573 : 2.573 )',''),raw.replace('read_data[0] OUT external clk(C)(P) 0 0 200 200',''),raw.replace('2.573','0.0')):
            with self.assertRaises(a.EvidenceError): a.parse_ports(bad)


class PhysicalIdentityTests(unittest.TestCase):
    def test_source_area_join_counts_added_clock_cells(self):
        facts={'liberty_areas':{'DFF_L':10,'BUF_L':2},'lef_areas':{'DFF_L':160,'BUF_L':32,'FILL':4}}
        raw='instance\tbase_cell\tcoordinate_area\tis_physical\nu0\tDFF_L\t160\tfalse\ncts0\tBUF_L\t32\tfalse\nf0\tFILL\t4\ttrue\n'
        values=a.parse_instances(raw,facts)
        self.assertEqual(values['library_area'],12); self.assertEqual(values['coordinate_cell_area'],196)
        self.assertEqual(values['physical_only_count'],1)
        for bad in (raw.replace('BUF_L\t32','BUF_L\t16'),raw.replace('FILL\t4\ttrue','FILL\t4\tfalse'),raw+raw.splitlines()[1]+'\n'):
            with self.assertRaises(a.EvidenceError): a.parse_instances(bad,facts)

    def test_same_area_other_vt_is_not_allowed(self):
        facts={'liberty_areas':{'BUF_R':2},'lef_areas':{'BUF_R':32}}
        with self.assertRaises(a.EvidenceError): a.parse_instances('instance\tbase_cell\tcoordinate_area\tis_physical\nu0\tBUF_R\t32\tfalse\n',facts)

    def test_tcl_list_is_data_and_never_executes(self):
        self.assertEqual(a.split_tcl_list('{read_data[3]} {1 2} M2 fixed'),['read_data[3]','1 2','M2','fixed'])
        self.assertEqual(a.split_tcl_list('{[exec touch never]}'),['[exec touch never]'])
        with self.assertRaises(a.EvidenceError): a.split_tcl_list('{broken')

    def test_pin_omission_and_movement_rejected(self):
        plan={'geometry':{'die_box':[0,0,10,10],'core_box':[1,1,9,9]},'pins':[{'name':p,'x':0,'y':i/10,'layer':'M2'} for i,p in enumerate(sorted(a.INPUTS|a.OUTPUTS))]}
        raw='die_bbox {{0 0 10 10}} core_bbox {{1 1 9 9}}\n'+'\n'.join('{'+p['name']+'} {0 '+str(p['y'])+'} M2 fixed' for p in plan['pins'])
        self.assertEqual(a.parse_geometry(raw,plan)['public_pins'],77)
        for bad in ('\n'.join(raw.splitlines()[:-1]),raw.replace('M2 fixed','M3 fixed',1)):
            with self.assertRaises(a.EvidenceError): a.parse_geometry(bad,plan)

    def test_actual_route_layers_and_vias(self):
        raw='''DESIGN sha256 ;
UNITS DISTANCE MICRONS 4000 ;
NETS 2 ;
- n1 ( u0 Q ) ( u1 D ) + ROUTED M2 ( 0 0 ) ( 10 0 ) via2 ;
- n2 ( u1 Q ) ( PIN error ) + ROUTED M3 ( 10 0 ) ( 20 0 ) ;
END NETS
SPECIALNETS 2 ;
- DVDD + USE POWER + ROUTED M1 10 ( 0 0 ) ( 20 0 ) ;
- DVSS + USE GROUND + ROUTED M1 10 ( 0 10 ) ( 20 10 ) ;
END SPECIALNETS
END DESIGN
'''
        facts={'via_layers':{'via2':['M2','V2','M3']}}
        self.assertEqual(a.parse_def_layers(raw,facts)['sections']['NETS']['routed_nets'],2)
        for bad,f in ((raw.replace('ROUTED M3','ROUTED M8'),facts),(raw,{'via_layers':{'via2':['M7','V7','M8']}}),(raw,{'via_layers':{}})):
            with self.assertRaises(a.EvidenceError): a.parse_def_layers(bad,f)

    def test_sdc_new_exception_detected_without_evaluation(self):
        raw='create_clock -name clk -period 1000 [get_ports clk]\nset_output_delay -max 200 [get_ports {error}]\n'
        self.assertNotEqual(a.sdc_constraints(raw),a.sdc_constraints(raw+'set_false_path -to [get_ports error]\n'))
        self.assertEqual(a.sdc_constraints(raw),a.sdc_constraints(raw+'set_propagated_clock [all_clocks]\n'))
        with self.assertRaises(a.EvidenceError): a.sdc_constraints('create_clock -period 1000 [get_ports clk]; set_case_analysis 0 reset_n')

    def test_actual_B01_SDC_clock_and_transition_inventory(self):
        path=Path(__file__).resolve().parents[2]/'runs/remote/r9_8e264167d86f_B_01_trial/native/final.sdc'
        text=path.read_text();commands=a.sdc_constraints(text)
        self.assertEqual(a.sdc_clock_name(text),'primary')
        self.assertTrue(any(c.startswith('set_clock_transition ') for c in commands))
        self.assertTrue(any(c.startswith('set_clock_gating_check ') for c in commands))
        self.assertTrue(a.sdc_reset_exception_pins(text))

    def test_documented_route_statistics_and_wrong_sum(self):
        raw='''Wire Length Statistics :
| Layer Name | Wire Length |
| M1 | 100 um |
| M2 | 250 um |
| Total | 350 um |
Via Count Statistics :
| Via-cut Name | Count |
| V1 | 4 |
| Total | 4 |
*** Net length and connection length statistics ***
'''
        self.assertEqual(a.parse_route_summary(raw)['total_wirelength'],350)
        with self.assertRaises(a.EvidenceError): a.parse_route_summary(raw.replace('350 um','300 um'))

    def test_timeout_cleanup_and_changed_log_block_success(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
            log=Path(directory)/'native.log'; log.write_text('synthetic test log')
            row={'terminal':True,'execution_status':'completed','exit_code':0,'remaining_owned':[],
                 'committed_before_deadline':True,'started_at':10,'ended_at':20,'deadline':30,
                 'process':{'pid':10,'start_ticks':'123','boot_id':'test-boot'},'log_sha256':a.sha(log)}
            self.assertEqual(a.check_execution(row,log)['elapsed_s'],10)
            for mutation in ({'execution_status':'trial_timeout'},{'remaining_owned':[{'pid':99}]},{'ended_at':31},{'committed_before_deadline':False},{'process':{'pid':10}},{'log_sha256':'0'*64}):
                with self.subTest(mutation=mutation),self.assertRaises(a.EvidenceError): a.check_execution(dict(row,**mutation),log)

    def test_no_native_files_never_qualifies(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
            result=a.parse_physical(directory,{}, {})
            self.assertFalse(result['qualified']); self.assertFalse(result['postroute_claim'])
            self.assertIsNone(result['measurement']); self.assertTrue(result['diagnostics'])

    def test_technology_substitution_is_rejected(self):
        # Deliberately incomplete test object must fail the first immutable-view guard.
        plan={'schema':'r9_physical_prepared_plan_v1','top':'sha256','technology':[]}
        with self.assertRaises(a.EvidenceError): a.validate_model(plan,{'schema':'r9_physical_source_facts_v1'})

    def test_bound_original_technology_and_exact_budget(self):
        root=Path(__file__).resolve().parents[2]
        views=a.load(root/'config/native_inputs/selected_inputs.json')['inputs']
        plan={'schema':'r9_physical_prepared_plan_v1','top':'sha256','role':'baseline_pilot','technology':views,
              'settings':{'drc_rule_exclusions':[],'antenna_closure_claimed':False,'metal_fill_closure_claimed':False,
                          'threads':8,'cpu_affinity':list(range(8)),'signal_layers':[2,7],'numeric_random_seed':None},
              'limits':{'owner_seconds':21600,'attempts':3,'trial_seconds':7200,'owner_reserve_seconds':600,'automatic_retries':0}}
        facts={'schema':'r9_physical_source_facts_v1','technology':views}
        self.assertEqual(len(a.validate_model(plan,facts)),10)
        for field,value in [('attempts',4),('owner_reserve_seconds',0),('automatic_retries',1)]:
            bad=copy.deepcopy(plan); bad['limits'][field]=value
            with self.assertRaises(a.EvidenceError): a.validate_model(bad,facts)
        bad=copy.deepcopy(plan); bad['technology'][0]['sha256']='0'*64
        with self.assertRaises(a.EvidenceError): a.validate_model(bad,{'schema':facts['schema'],'technology':bad['technology']})


if __name__=='__main__': unittest.main()
