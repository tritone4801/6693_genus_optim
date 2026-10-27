"""Focused software-only selector/scheduler tests; no native or real owner."""
import importlib.util
import itertools
import math
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'tools'))
import r8_campaign as campaign
from genus_random import r8_bo
from genus_random.science_validation import MMM, HHH, next_random_action_from_state

DOMAIN=[dict(zip(r8_bo.FIELDS,values)) for values in itertools.product(
    ('low','medium','high'),('low','medium','high'),('low','medium','high','extreme'))]
PROPOSAL={'legal_configurations':DOMAIN,'full_orders':{'11':[x for x in DOMAIN if x not in (MMM,HHH)]}}
CONFIG={'history':{'synthetic_fixture_only':True},'budget':{
    'minimum_search_remaining_s':1560,'minimum_confirmation_remaining_s':1920}}


def observation(action, method='random', *, area=100.0, feasible=True, wall=200.0):
    return dict(run_id='fixture_'+method+'_'+action['slot'],configuration=action['configuration'],
        role=action['role'],seed=action['seed'],index=action['index'],slot=action['slot'],method=method,
        terminal=True,execution_status='completed',evidence_status='valid',preservation_status='pass',
        ppa_feasible=feasible,eligible=feasible,area_library_area=area,area_unit='library_area',
        worst_setup_slack_s=1e-11 if feasible else -1e-11,complete_wall_s=wall,
        native_wall_s=wall-1,native_cpu_s=None,source_result='fixture_only',
        classification='valid_feasible' if feasible else 'valid_infeasible')


def controls(method='random'):
    out=[]
    for i,cfg in enumerate((MMM,HHH)):
        action={'role':'fresh_control','slot':'MMM' if i==0 else 'HHH','index':i,'seed':11,'configuration':cfg}
        out.append(observation(action,method,area=100+i*10))
    return out


class GPTests(unittest.TestCase):
    def test_ei_zero_variance_and_at_incumbent(self):
        self.assertEqual(r8_bo.expected_improvement(5,4,0),1)
        self.assertEqual(r8_bo.expected_improvement(5,6,0),0)
        self.assertAlmostEqual(r8_bo.expected_improvement(5,5,4),2/math.sqrt(2*math.pi))

    def test_posterior_interpolates_actual_training_data(self):
        predictions=r8_bo.predict([MMM,HHH],[100.0,120.0],[MMM,HHH,DOMAIN[0]],minimum_scale=.1)
        self.assertAlmostEqual(predictions[0][0],100,places=3)
        self.assertAlmostEqual(predictions[1][0],120,places=3)
        self.assertGreater(predictions[2][1],predictions[0][1])

    def test_two_variants_share_objective_and_constraint_but_use_expected_cost(self):
        rows=controls();rows[1]['complete_wall_s']=1200
        ordinary=r8_bo.select('bo',DOMAIN,rows)
        aware=r8_bo.select('cost_aware',DOMAIN,rows)
        self.assertNotIn(ordinary['configuration'],[MMM,HHH])
        for left,right in zip(ordinary['candidates'],aware['candidates']):
            self.assertEqual(left['area_mean'],right['area_mean'])
            self.assertEqual(left['feasibility_probability'],right['feasibility_probability'])
            self.assertAlmostEqual(right['score']*right['expected_full_trial_s'],left['score'])
            self.assertTrue(math.isfinite(right['score']))

    def test_consumed_failure_not_imputed_as_zero_area_or_retried(self):
        rows=controls();failed=observation({'role':'random','slot':'random_00','index':0,'seed':11,
            'configuration':PROPOSAL['full_orders']['11'][0]},area=0,feasible=False)
        failed.update(classification='terminal_configuration_failure',area_library_area=None)
        picked=r8_bo.select('bo',DOMAIN,rows+[failed])
        self.assertNotEqual(picked['configuration'],failed['configuration'])
        self.assertEqual(picked['best_feasible_area'],100)
        self.assertNotIn(failed['run_id'],picked['runtime_observed_run_ids'])

    def test_zero_reported_slack_is_not_treated_as_positive_margin(self):
        rows=controls()
        for row in rows:row['worst_setup_slack_s']=0.0
        picked=r8_bo.select('bo',DOMAIN,rows)
        self.assertTrue(all(row['feasibility_probability']==.5 for row in picked['candidates']))


class SchedulerTests(unittest.TestCase):
    def test_fresh_controls_and_frozen_random_prefix(self):
        action,_=campaign.next_selection('random',[],PROPOSAL,'search')
        self.assertEqual(action['configuration'],MMM)
        rows=controls()
        for index in range(12):
            action,_=campaign.next_selection('random',rows,PROPOSAL,'search')
            self.assertEqual(action['configuration'],PROPOSAL['full_orders']['11'][index])
            rows.append(observation(action,area=90+index))
        self.assertEqual(campaign.next_selection('random',rows,PROPOSAL,'search')[0]['action'],'complete')

    def test_failed_single_confirmation_stops_without_reranking(self):
        rows=controls();action,_=campaign.next_selection('random',rows,PROPOSAL,'search')
        rows.append(observation(action,area=80))
        confirm,_=campaign.next_selection('random',rows,PROPOSAL,'confirmation')
        self.assertEqual(confirm['configuration'],action['configuration'])
        rows.append(observation(confirm,area=90))
        state=campaign.method_state(rows)
        self.assertIsNone(state['confirmed_selection'])
        self.assertEqual(state['stop_reason'],'winner_unconfirmed')
        self.assertEqual(campaign.next_selection('random',rows,PROPOSAL,'confirmation')[0]['action'],'stop')

    def test_two_terminal_configuration_failures_consume_two_distinct_points(self):
        rows=controls()
        for index in range(2):
            action,_=campaign.next_selection('random',rows,PROPOSAL,'search')
            row=observation(action,feasible=False)
            row['classification']='terminal_configuration_failure';rows.append(row)
        state=campaign.method_state(rows)
        self.assertEqual(state['random_attempts'],2)
        self.assertEqual(state['stop_reason'],'two_consecutive_configuration_failures')

    def test_lost_adapter_return_keeps_consumed_intent(self):
        action,detail=campaign.next_selection('random',[],PROPOSAL,'search')
        _,_,pending=campaign.history([{'event':'trial_intent','method':'random','run_id':'lost',
            'action':action,'selection':detail}],PROPOSAL)
        self.assertEqual(pending,['lost'])

    def test_history_rejects_changed_random_selection(self):
        action,detail=campaign.next_selection('random',[],PROPOSAL,'search')
        action['configuration']=HHH
        with self.assertRaisesRegex(ValueError,'selection differs'):
            campaign.history([{'event':'trial_intent','method':'random','run_id':'changed',
                'action':action,'selection':detail}],PROPOSAL)

    def test_helper_preserves_previous_seed_gate(self):
        state={'seeds':{'11':campaign.method_state([]),'29':campaign.method_state([])}}
        with self.assertRaisesRegex(ValueError,'Previous seed'):
            next_random_action_from_state(state,None,seed=29,phase_role='search')

    def test_full_three_method_pilot_uses_45_distinct_actual_calls(self):
        calls=[]
        class FakeBudget:
            def __init__(self,unused):self.envelope={'protocol_id':campaign.PROTOCOL};self._phases={}
            def phases(self):return self._phases
            def start(self,phase):self._phases[phase]={'status':'active'}
            def active(self,phase):self.assert_active(phase);return {'phase_id':phase}
            def _charge(self,phase):return 7+211*sum(x['phase_id']==phase['phase_id'] for x in calls)
            def assert_active(self,phase):
                if self._phases[phase]['status']!='active':raise ValueError('closed')
            def remaining(self,phase):return 5700
            def finish(self,phase,status,details):self._phases[phase]['status']=status
        def trial(**kwargs):
            calls.append(kwargs)
            action={key:kwargs[key] for key in ('configuration','role','seed','index')}
            action['slot']=kwargs['run_id'].split('_s11_',1)[1]
            cfg=kwargs['configuration'];area=80+sum(('low','medium','high','extreme').index(cfg[k]) for k in r8_bo.FIELDS)
            row=observation(action,kwargs['method'],area=area);row['run_id']=kwargs['run_id'];return row
        module=types.SimpleNamespace(run_trial=trial)
        with tempfile.TemporaryDirectory(dir=ROOT/'tests',prefix='r8_scheduler_fixture_') as directory, patch.object(campaign,'RESULTS',Path(directory)), \
             patch.object(campaign,'settings',return_value=(CONFIG,PROPOSAL)), \
             patch('genus_random.closure_budget.ClosureBudget',FakeBudget),patch.dict(sys.modules,{'r8_trial':module}):
            self.assertTrue(Path(directory).resolve().is_relative_to(ROOT/'tests'))
            result=campaign.run('fixture','fixture','fixture','fixture')
            self.assertEqual(result['status'],'complete')
            self.assertEqual(len(calls),45)
            self.assertEqual(len({x['run_id'] for x in calls}),45)
            for method in campaign.METHODS:
                current=[x for x in calls if x['method']==method]
                self.assertEqual([x['configuration'] for x in current[:2]],[MMM,HHH])
                self.assertEqual(sum(x['role']=='confirmation' for x in current),1)
                state=result['methods'][method]
                self.assertEqual(state['random_trials'][-1]['cumulative_search_elapsed_s'],7+211*14)
                self.assertEqual(state['confirmed_selection']['confirmation_elapsed_s'],218)
                self.assertIsNone(state['confirmed_selection']['cumulative_search_elapsed_s'])
            # Completed history resumes without launching or reopening anything.
            again=campaign.run('fixture','fixture','fixture','fixture')
            self.assertEqual(again['status'],'complete');self.assertEqual(len(calls),45)


if __name__=='__main__':unittest.main()
