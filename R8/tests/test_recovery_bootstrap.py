"""Isolated bootstrap fixtures: no SSH, EDA or real-owner phase mutation."""
from pathlib import Path
import copy
import importlib.util
import json
import os
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('recovery_bootstrap', ROOT/'tools/recovery_bootstrap.py')
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)


class RecoveryBootstrapTests(unittest.TestCase):
    def setUp(self):
        directory=ROOT/'repair/storage_mapping_20261024_r2/tests';directory.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix='.bootstrap_fixture_',dir=directory)
        self.root=Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def budget(self, start, clock):
        policy=json.loads((ROOT/'repair/storage_mapping_20261024_r2/taskpack/config/budget_policy.json').read_text())
        envelope=copy.deepcopy(policy);envelope.update(initial_charge_owner='S0_inventory',
            initial_contract_read_measured_s=10,task_goal_observed_start_utc=start-10)
        (self.root/'taskpack/config').mkdir(parents=True)
        module.atomic_json(self.root/'taskpack/config/budget_policy.json',policy)
        module.atomic_json(self.root/'envelope.json',envelope)
        module.Ledger(self.root/'ledger.jsonl').append(dict(event='phase_started',phase_id='S0_inventory',
            started_utc=start,original_deadline_utc=start+890,allowance_s=900,
            prestart_measured_charge_s=10,role='inventory',budget_group='maintenance',native_operations={}))
        return module.BootstrapBudget(self.root,clock=clock)

    def test_initial_charge_is_once_and_closed_or_nonbootstrap_owner_cannot_reopen(self):
        now=[121.0];budget=self.budget(110.0,lambda:now[0])
        self.assertEqual(budget.remaining('S0_inventory'),879)
        now[0]=130;terminal=budget.finish('S0_inventory','fixture_complete')
        self.assertEqual(terminal['measured_elapsed_s'],20)
        self.assertEqual(terminal['prestart_measured_charge_s'],10)
        self.assertEqual(terminal['charged_s'],30)
        with self.assertRaises(ValueError):budget.start('S0_inventory')
        with self.assertRaises(ValueError):budget.remaining('S0_inventory')
        with self.assertRaises(ValueError):budget.start('S2_software')
        now[0]=131;self.assertEqual(budget.start('S1_storage')['original_deadline_utc'],2831)
        with self.assertRaises(ValueError):budget.start('S1_storage')

    @unittest.skipIf(os.name=='nt','POSIX process-group runner is invoked with WSL')
    def test_real_nonzero_quota_style_child_is_preserved_without_claiming_task_failure(self):
        budget=self.budget(time.time(),time.time)
        result=budget.run('S0_inventory',[sys.executable,'-c','import sys;print("fixture quota output");sys.exit(1)'],self.root/'quota',2)
        self.assertEqual(result['status'],'complete');self.assertEqual(result['returncode'],1)
        self.assertIn('fixture quota output',Path(result['stdout']).read_text())
        self.assertFalse(result['EDA_permission'])
        with self.assertRaises(ValueError):budget.run('S0_inventory',['genus'],self.root/'denied',2)
        self.assertFalse((self.root/'denied').exists())

    @unittest.skipIf(os.name=='nt','POSIX process-group runner is invoked with WSL')
    def test_actual_timeout_kills_and_reaps_the_owned_child(self):
        budget=self.budget(time.time(),time.time)
        result=budget.run('S0_inventory',[sys.executable,'-c','import time;time.sleep(5)'],self.root/'timeout',0.1)
        self.assertEqual(result['status'],'budget_cutoff');self.assertLess(result['elapsed_s'],2)
        started=next(row for row in budget.ledger.events() if row.get('event')=='bootstrap_command_started')
        with self.assertRaises(ProcessLookupError):os.kill(started['pid'],0)


if __name__=='__main__':unittest.main()
