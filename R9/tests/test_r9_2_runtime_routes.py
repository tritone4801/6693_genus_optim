"""New-profile state and budget checks must not reuse the closed R9.1 run."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'analysis'),str(ROOT/'tools'),str(ROOT/'runtime/src')]
import build_results
import r9_config


class R92RuntimeRoutes(unittest.TestCase):
    def test_new_analysis_reads_separate_state_and_never_old_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'PROJECT_STATE.json').write_text('{"development_wall_s":999,"old":true}')
            target=root/'PROJECT_STATE_R9_2.json'
            target.write_text('{"development_wall_s":123,"old":false}')
            routes={'OWNER':root/'control/owner_r9_2_epoch1',
                    'RESULTS':root/'results/r9_2_epoch1',
                    'TRIAL_CONTROL':root/'control/r9_2_epoch1/trials',
                    'SELECTIONS':root/'control/r9_2_epoch1/selections',
                    'CAMPAIGN':root/'control/r9_2_epoch1/campaign',
                    'RECOVERY_LINEAGE':root/'control/r9_2_development/recovery_lineage.json'}
            with patch.object(r9_config,'STATE_FILE',ROOT/'PROJECT_STATE_R9_2.json',create=True):
                snapshot=build_results.Snapshot(root,None,0,routes=routes).collect()
                self.assertEqual(snapshot.project['development_wall_s'],123)
                self.assertNotIn('PROJECT_STATE.json',snapshot.index)
                self.assertEqual(snapshot.project_state_path,target)
                target.unlink()
                missing=build_results.Snapshot(root,None,0,routes=routes).collect()
                self.assertEqual(missing.project,{})

    def test_new_protocol_has_exact_budget_in_all_fixed_dispatch_tables(self):
        from genus_random import native_admission,resource_gate,resource_sampler
        protocol='SHA256_ASAP7_R9_2_EPOCH1_20261029'
        import hashlib
        expected=hashlib.sha256((ROOT/'config/r9_2_budget.json').read_bytes()).hexdigest()
        self.assertEqual(native_admission.FIXED_OWNER_POLICIES[protocol],expected)
        self.assertIn(protocol,resource_gate.FIXED_PROTOCOLS)
        self.assertIn(protocol,resource_sampler.FIXED_PROTOCOLS)
        self.assertNotIn(protocol+'_foreign',native_admission.FIXED_OWNER_POLICIES)

    def test_budget_builder_for_new_profile_never_inherits_recovery_clock(self):
        code="import sys,json;sys.path.insert(0,'tools');from prepare_runtime import build_envelope;print(json.dumps(build_envelope()))"
        env=dict(os.environ,R9_EXECUTION_PROFILE='r9_2')
        result=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,env=env,
                              capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stderr)
        value=json.loads(result.stdout)
        self.assertEqual(value['protocol_id'],'SHA256_ASAP7_R9_2_EPOCH1_20261029')
        self.assertEqual(value['owner_id'],'R9_2_EPOCH1')
        self.assertNotIn('recovery_clock',value)
        self.assertEqual(value['total_wall_cap_s'],28800)
        self.assertEqual(value,json.loads((ROOT/'config/r9_2_budget.json').read_text(encoding='utf-8-sig')))


if __name__=='__main__':unittest.main()
