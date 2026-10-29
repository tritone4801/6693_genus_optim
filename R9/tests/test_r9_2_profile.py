"""Profile/clock and JSON finalization boundaries; no remote admission."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from tools.r9_run_campaign import json_roundtrip_equal

class R92ProfileTests(unittest.TestCase):
    def config(self,profile=None):
        env=dict(os.environ);env.pop('R9_EXECUTION_PROFILE',None)
        if profile is not None:env['R9_EXECUTION_PROFILE']=profile
        p=subprocess.run([sys.executable,'-c','import json;from tools import r9_config as c;print(json.dumps({k:str(getattr(c,k)) for k in ["PROFILE","OWNER","PROTOCOL","NATIVE_ROOT","RESULTS","STATE_FILE","CATALOG_FILE","QUALIFICATION_FILE","RECOVERY_LINEAGE"]}))'],cwd=ROOT,env=env,text=True,capture_output=True)
        return p
    def test_default_is_historical_r9_1_and_closed_paths(self):
        p=self.config();self.assertEqual(p.returncode,0,p.stderr);c=json.loads(p.stdout)
        self.assertEqual(c['PROFILE'],'r9_1');self.assertTrue(c['OWNER'].endswith('owner_r9_1_epoch2'))
        self.assertTrue(c['STATE_FILE'].endswith('PROJECT_STATE.json'))
    def test_explicit_new_profile_is_independent(self):
        p=self.config('r9_2');self.assertEqual(p.returncode,0,p.stderr);c=json.loads(p.stdout)
        self.assertEqual(c['PROTOCOL'],'SHA256_ASAP7_R9_2_EPOCH1_20261029');self.assertTrue(c['OWNER'].endswith('owner_r9_2_epoch1'))
        self.assertTrue(c['RESULTS'].endswith('r9_2_epoch1'));self.assertTrue(c['STATE_FILE'].endswith('PROJECT_STATE_R9_2.json'))
        self.assertFalse(Path(c['RECOVERY_LINEAGE']).exists());self.assertIn('R9_2_EPOCH1_20261029',c['NATIVE_ROOT'])
    def test_unknown_profile_fails_instead_of_falling_back(self):
        p=self.config('r9_22');self.assertNotEqual(p.returncode,0);self.assertIn('Unknown R9_EXECUTION_PROFILE',p.stderr)
    def test_new_budget_has_fresh_clock_and_exact_subcaps(self):
        b=json.loads((ROOT/'config/r9_2_budget.json').read_bytes())
        self.assertNotIn('recovery_clock',b);self.assertEqual(b['total_wall_cap_s'],28800)
        self.assertEqual(b['owner_id'],'R9_2_EPOCH1');self.assertEqual(b['owner_final_reserve_s'],600)
        self.assertEqual([p['native_operations'][0]['max_attempts'] for p in b['phases'][1:]],[2,5,18,4])
        self.assertEqual([g['wall_cap_s'] for g in b['groups']],[3600,5400,14400,5400])
        self.assertEqual(b['native_trial']['synthesis_cap_s'],1800);self.assertEqual(b['native_trial']['proof_cap_s'],900)
        self.assertEqual(b['native_trial']['complete_child_cap_s'],3000);self.assertFalse(b['automatic_retry_or_new_id_reset'])
        for key,file in [('execution_policy_sha256','r9_2_policy_epoch1.json'),('search_policy_sha256','r9_2_search_policy.json')]:
            self.assertEqual(b['source_contract_bindings'][key],hashlib.sha256((ROOT/'config'/file).read_bytes()).hexdigest())
    def test_tuple_list_roundtrip_only_is_accepted(self):
        value={'candidate':('v','r'),'detail':[('nested',[1,2])],'area':1.0}
        self.assertTrue(json_roundtrip_equal(json.loads(json.dumps(value)),value))
        self.assertFalse(json_roundtrip_equal(dict(value,area=1.0001),value))
        self.assertFalse(json_roundtrip_equal(dict(value,area=1),value))
        self.assertFalse(json_roundtrip_equal({'pid':True},{'pid':1}))
        self.assertFalse(json_roundtrip_equal({'birth':'2'},{'birth':'1'}))

if __name__=='__main__':unittest.main()
