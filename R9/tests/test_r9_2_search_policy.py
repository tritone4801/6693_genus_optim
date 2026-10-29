"""Synthetic deterministic scheduling boundaries; never launch native tools."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools import r9_campaign as campaign,r9_2_policy as policy
from native.identity import digest

def h(text):return hashlib.sha256(text.encode()).hexdigest()

class Fixture:
    def __init__(self):
        recipes=json.loads((ROOT/'config/recipes.json').read_bytes())['recipes']
        self.catalog={'schema':'r9_2_action_catalog_v1','native_authorization':False,
            'screen_order':policy.PILOT[:],
            'shared_initial_actions':['original__MMM','original__MME','original__HHE'],
            'variants':[{'candidate_id':v,'sources_sha256':h(v),'transforms':{},'proof_scope':'same_state',
                'qualification':{'described':True,'locally_checked':True,'native_proof_qualified':False,'admitted':False}}
                for v in ['original',*policy.PILOT]],
            'actions':[{'action_id':v+'__'+r['recipe_id'],'variant_id':v,'recipe_id':r['recipe_id'],
                        'recipe_sha256':r['recipe_sha256'],'proof_scope':'same_state'}
                       for v in ['original',*policy.PILOT] for r in recipes]}
        self.refresh_catalog()
        self.contract={'owner_id':'o','campaign_id':'c','epoch_id':'r9_2_epoch1','execution_profile':'r9_2','frozen_at':900,
            'content':{'producer_sha256':h('producer'),'catalog_sha256':self.catalog['catalog_sha256'],
                       'search_policy_sha256':digest(policy.POLICY)},'search_policy':copy.deepcopy(policy.POLICY),
            'qualification_fixtures':{},'evidence_contract':{'variants':{v['candidate_id']:h(v['candidate_id']) for v in self.catalog['variants']}},
            'study_stop':{'registered_at':900,'condition_id':'r9_2_bounded','kind':'bounded_screen_closed',
                          'minimum_screen_attempts':6,'required_variants':policy.PILOT[:6]}}
        self.owner={'owner_id':'o','campaign_id':'c','epoch_id':'r9_2_epoch1','started_at':1000,'deadline':29800,'status':'active',
            'phase_windows':{'baseline':{'started_at':1000,'deadline':6400},'screen_and_refine':{'started_at':2000,'deadline':16400},
                            'confirmation':{'started_at':3000,'deadline':8400}}}
        self.rows=[];self.now=1000
    def refresh_catalog(self):
        body={k:v for k,v in self.catalog.items() if k!='catalog_sha256'}
        self.catalog['catalog_sha256']=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    def plan(self):return campaign.plan_rows(self.contract,self.catalog,self.rows,self.owner,self.now)
    def add(self,v='original',r='MME',phase='baseline',role='baseline',area=100,status='valid_feasible',wall=10):
        start=max(self.now,self.owner['phase_windows'][phase]['started_at'])
        action=next(a for a in self.catalog['actions'] if (a['variant_id'],a['recipe_id'])==(v,r))
        self.rows.append({'run_id':'r'+str(len(self.rows)),'phase':phase,'role':role,'status':status,
            'candidate':{'variant_id':v,'recipe_id':r,'sources_sha256':h(v),'recipe_sha256':action['recipe_sha256']},
            'area_library_area':area if status=='valid_feasible' else None,'complete_wall_s':wall,
            'native':{'started_at':start,'ended_at':start+wall},'mapping':None})
        self.now=start+wall+1
    def baseline(self):
        for r,a in [('MMM',101),('MME',100),('HHE',102)]:self.add(r=r,area=a)
        self.contract['baseline_lock']=self.plan()['baseline_lock']
        self.add();self.add();self.now=max(self.now,2000)
    def pilots(self,areas=None,count=8,statuses=None):
        areas=areas or {};statuses=statuses or {}
        for v in policy.PILOT[:count]:self.add(v,phase='screen_and_refine',role='search',area=areas.get(v,100),status=statuses.get(v,'valid_feasible'))
    def screen(self):return [r for r in self.rows if r['phase']=='screen_and_refine']

class R92SearchTests(unittest.TestCase):
    def test_exact_eight_registered_pilot_order(self):
        f=Fixture();f.baseline()
        for v in policy.PILOT:
            intent=f.plan();self.assertEqual(intent['candidate']['variant_id'],v)
            self.assertEqual(intent['schema'],'r9_2_offline_campaign_intent_v1')
            f.add(v,phase='screen_and_refine',role='search')
        self.assertEqual(f.plan()['action'],'close_no_gain')
    def test_baseline_is_strongest_recipe_with_two_fresh_repeats(self):
        f=Fixture()
        for r,a in [('MMM',101),('MME',100),('HHE',102)]:
            self.assertEqual(f.plan()['candidate']['recipe_id'],r);f.add(r=r,area=a)
        self.assertEqual(f.plan()['baseline_lock']['recipe_id'],'MME')
        f.contract['baseline_lock']=f.plan()['baseline_lock']
        f.add();self.assertEqual(f.plan()['phase'],'baseline');f.add();f.now=max(f.now,2000)
        self.assertEqual(f.plan()['candidate']['variant_id'],policy.PILOT[0])
    def test_failed_pilot_is_charged_and_not_retried(self):
        f=Fixture();f.baseline();f.add(policy.PILOT[0],phase='screen_and_refine',role='search',status='proof_failed')
        self.assertEqual(f.plan()['candidate']['variant_id'],policy.PILOT[1])
    def test_mapping_change_or_equal_area_cannot_trigger_recipe_cross(self):
        f=Fixture();f.baseline();f.pilots();f.screen()[0]['mapping']={'raw_netlist_sha256':h('changed')}
        self.assertEqual(f.plan()['action'],'close_no_gain')
    def test_only_feasible_positive_gain_can_trigger_extension(self):
        for status in ['valid_infeasible','proof_failed','proof_unknown','tool_error','timeout']:
            f=Fixture();f.baseline();f.pilots(areas={policy.PILOT[0]:90},statuses={policy.PILOT[0]:status})
            self.assertNotEqual(f.plan()['action'],'run')
    def test_rank_uses_observed_gain_per_full_wall(self):
        f=Fixture();f.baseline()
        for v in policy.PILOT:
            f.add(v,phase='screen_and_refine',role='search',area=99 if v==policy.PILOT[0] else 99.5 if v==policy.PILOT[1] else 100,wall=100 if v==policy.PILOT[0] else 10)
        self.assertEqual(f.plan()['candidate']['variant_id'],'round_csa_t1')
        self.assertEqual(f.plan()['candidate']['recipe_id'],'HHE')
    def test_wrong_prefix_order_is_rejected(self):
        f=Fixture();f.baseline();f.add(policy.PILOT[1],phase='screen_and_refine',role='search')
        with self.assertRaisesRegex(ValueError,'prefix'):f.plan()
    def test_future_result_cannot_retroactively_justify_prior_cross(self):
        f=Fixture();f.baseline();f.pilots(areas={policy.PILOT[1]:99})
        f.add('wrapper_flat','MMM','screen_and_refine','search',area=80)
        with self.assertRaisesRegex(ValueError,'prefix'):f.plan()
    def test_duplicate_action_is_rejected(self):
        f=Fixture();f.baseline();f.pilots();f.add(policy.PILOT[0],phase='screen_and_refine',role='search')
        with self.assertRaisesRegex(ValueError,'duplicate'):f.plan()
    def test_mechanism_extension_cap_counts_failed_crosses(self):
        f=Fixture();f.baseline();f.pilots(areas={'wrapper_flat':97,'wrapper_banked':98,'wrapper_onehot':99})
        for i in range(4):
            intent=f.plan();self.assertEqual(policy.MECHANISMS[intent['candidate']['variant_id']],'wrapper')
            f.add(intent['candidate']['variant_id'],intent['candidate']['recipe_id'],'screen_and_refine','search',status='proof_failed' if i==0 else 'valid_feasible',area=100)
        self.assertEqual(f.plan()['action'],'persist_winner_lock');self.assertEqual(len(f.screen()),12)
    def test_total_E_cap_eighteen_and_no_repeat(self):
        f=Fixture();f.baseline();f.pilots(areas={v:99 for v in policy.PILOT})
        while f.plan()['action']=='run':
            c=f.plan()['candidate'];f.add(c['variant_id'],c['recipe_id'],'screen_and_refine','search',area=99)
        self.assertEqual(len(f.screen()),18)
        self.assertEqual(len({(r['candidate']['variant_id'],r['candidate']['recipe_id']) for r in f.screen()}),18)
    def test_first_five_budget_stop_remains_partial(self):
        f=Fixture();f.baseline();f.pilots(count=5,areas={policy.PILOT[0]:99});f.now=15200
        value=f.plan();self.assertEqual(value['action'],'stop');self.assertNotIn('winner_lock',value);self.assertNotIn('study_closure',value)
    def test_first_six_budget_stop_can_lock_observed_winner(self):
        f=Fixture();f.baseline();f.pilots(count=6,areas={policy.PILOT[0]:99});f.now=15200
        self.assertEqual(f.plan()['action'],'persist_winner_lock')
    def test_first_six_budget_stop_no_gain_keeps_unrun_interactions_explicit(self):
        f=Fixture();f.baseline();f.pilots(count=6);f.now=15200
        value=f.plan();self.assertEqual(value['action'],'close_no_gain');self.assertEqual(len(value['study_closure']['evidence_run_ids']),6)
    def test_missing_local_qualification_never_turns_into_no_gain(self):
        f=Fixture();f.baseline();f.pilots(count=6)
        next(v for v in f.catalog['variants'] if v['candidate_id']==policy.PILOT[6])['qualification']['locally_checked']=False
        f.refresh_catalog();f.contract['content']['catalog_sha256']=f.catalog['catalog_sha256']
        self.assertEqual(f.plan()['reason'],'candidate_local_qualification_missing')
    def test_unresolved_capability_is_not_successful_no_gain(self):
        f=Fixture();f.baseline();f.pilots(statuses={policy.PILOT[0]:'proof_unknown'})
        self.assertEqual(f.plan()['reason'],'screening_capability_unresolved_cannot_claim_no_gain')
    def test_final_three_plus_one_and_failed_repeat_is_not_replaced(self):
        f=Fixture();f.baseline();f.pilots(count=6,areas={policy.PILOT[0]:99});f.now=15200
        f.contract['winner_lock']=f.plan()['winner_lock'];f.now=15201
        f.owner['phase_windows']['confirmation']={'started_at':15201,'deadline':20601}
        for _ in range(3):
            self.assertEqual(f.plan()['role'],'confirmation');f.add(policy.PILOT[0],phase='confirmation',role='confirmation',area=99)
        self.assertEqual(f.plan()['role'],'baseline');f.add(phase='confirmation',role='baseline')
        self.assertEqual(f.plan()['action'],'complete_gate')
        f.rows[-2]['status']='timeout';f.rows[-2]['area_library_area']=None
        self.assertEqual(f.plan()['reason'],'strict_nonpassing_comparable_confirmation_no_automatic_retry')
    def test_winner_lock_cannot_cherry_pick_or_select_weaker_observation(self):
        f=Fixture();f.baseline();f.pilots(count=6,areas={policy.PILOT[0]:98,policy.PILOT[1]:99});f.now=15200
        f.contract['winner_lock']=f.plan()['winner_lock'];f.contract['winner_lock']['selection_run_ids'].pop()
        with self.assertRaisesRegex(ValueError,'omitted prior evidence'):f.plan()
    def test_frozen_policy_cannot_relax_caps_or_enable_structural_lane(self):
        f=Fixture();f.contract['search_policy']['max_extensions_per_mechanism']=5
        f.contract['content']['search_policy_sha256']=digest(f.contract['search_policy'])
        with self.assertRaisesRegex(ValueError,'relaxed'):f.plan()
    def test_policy_boolean_cannot_be_replaced_by_equal_python_integer(self):
        f=Fixture();f.contract['search_policy']['repeat_action']=0
        f.contract['content']['search_policy_sha256']=digest(f.contract['search_policy'])
        with self.assertRaisesRegex(ValueError,'relaxed'):f.plan()

if __name__=='__main__':unittest.main()
