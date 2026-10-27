"""Read-only reparse of retained comb native evidence; never launches a tool."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from genus_random import contracts as c
from genus_random.remote import NATIVE_ROOT

ROOT=Path(__file__).resolve().parents[1]
TRIAL=ROOT/'results/trials/asap7_qualify_smoke_combinational_001.json'


@unittest.skipUnless(TRIAL.is_file(),'Retained actual comb001 native evidence unavailable')
class ProofLineageTests(unittest.TestCase):
    def setUp(self):
        self.trial=json.loads(TRIAL.read_text())
        self.mappings={NATIVE_ROOT+'/operations':str(ROOT/'runs/remote'),
            '/homes'+NATIVE_ROOT+'/operations':str(ROOT/'runs/remote'),NATIVE_ROOT:str(ROOT),
            '/homes'+NATIVE_ROOT:str(ROOT),'/mnt/d/Cadence_projects/'+ROOT.name:str(ROOT)}

    def test_actual_supervisor_and_recorded_child_reparse_without_mutation(self):
        original=deepcopy(self.trial['proof_execution'])
        actual=c._proof(ROOT,self.trial['preservation'],self.trial['proof_execution'],self.mappings)
        self.assertTrue(actual['qualified'])
        self.assertEqual(8,actual['public_output_bits'])
        self.assertEqual(actual['binding']['argv'],actual['execution']['argv'])
        self.assertEqual(original['argv'],actual['execution_provenance']['supervisor_execution']['argv'])
        self.assertEqual(original,self.trial['proof_execution'])

    def test_self_reported_child_does_not_bypass_command_inputs_or_startup_checks(self):
        load=c._load
        for filename in ('actual_command.json','input_after.json','native_environment.json'):
            with self.subTest(filename=filename):
                def changed(path,*args,**kwargs):
                    value=load(path,*args,**kwargs)
                    if isinstance(path,(str,Path)) and Path(path).name==filename:
                        value=deepcopy(value)
                        if filename=='actual_command.json':value['argv']=[*value['argv'],'-foreign']
                        elif filename=='input_after.json':value[0]['actual_sha256']='0'*64
                        else:value['startup_fingerprints']={}
                    return value
                claimed=deepcopy(self.trial['proof_execution'])
                claimed['argv']=self.trial['preservation']['binding']['argv']
                with patch.object(c,'_load',side_effect=changed), self.assertRaises(c.ContractError):
                    c._proof(ROOT,self.trial['preservation'],claimed,self.mappings)


if __name__=='__main__':unittest.main()
