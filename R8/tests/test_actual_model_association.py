"""Synthetic files, real content hashing and actual synthesis request checks."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from genus_random import science_validation as science, contracts
from genus_random.ledger import atomic_json
from genus_random.technology_identity import technology_input_identity, model_setup_identity, TECHNOLOGY_TARGETS


class ActualSynthesisAssociationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.order=list(TECHNOLOGY_TARGETS)
        self.inputs=[]
        for index,target in enumerate(self.order):
            path=self.root/f'input_{index}';path.write_text(f'SYNTHETIC_TECH_{index}\n')
            self.inputs.append(dict(contracts._bound(path),target=target))
        for index in range(4):
            path=self.root/f'rtl_{index}.v';path.write_text(f'// SYNTHETIC_RTL_{index}\n')
            self.inputs.append(dict(contracts._bound(path),target=f'vendor/tutorial_genus/sources/rtl_{index}.v'))
        loader=self.root/'loader.tcl';loader.write_text('# SYNTHETIC_MODEL_LOADER\n')
        self.setup={'schema':'asap7_model_setup_v1','tool_build':'fixture','interconnect_mode':'ple',
            'settings':{'rc_mode':'fixture'},'loading_script':contracts._bound(loader),'layer_map':None}
        script=self.root/'synthesize.tcl';script.write_text('# SYNTHETIC_SYNTHESIS\n')
        self.script=dict(contracts._bound(script),target='flow/synthesize.tcl')
        tech=technology_input_identity(self.inputs,resolve=lambda r:r['path'],load_order=self.order)
        setup=model_setup_identity(self.setup,resolve=lambda r:r['path'],technology_input_sha256=tech['technology_input_sha256'])
        self.qual={**tech,**setup}
        self.physical={'inputs':self.inputs+[self.script], 'technology_status':'qualified_revised',
            'tools':{'genus':{'executable':'/synthetic/genus'}}}
        self.job={'kind':'synthesis','input_bindings':self.inputs+[self.script,self.setup['loading_script']],
            'technology_load_order':self.order,'technology_input_sha256':tech['technology_input_sha256'],
            'native_script':self.script,'argv':['/synthetic/genus','-no_gui','-batch','-files',str(script)],
            'model_setup':deepcopy(self.setup),'model_setup_sha256':setup['model_setup_sha256']}
        self.request={'input_text_files':{'synthesize.tcl':script.read_text()},'environment':{
            'SHA_MODEL_SETUP_TCL':str(loader),'SHA_MODEL_LAYER_MAP':'',
            'SHA_MODEL_SETUP_SHA256':setup['model_setup_sha256'],'SHA_INTERCONNECT_MODE':'ple'}}
        self.save()
    def save(self):
        atomic_json(self.root/'job.json',self.job)
        self.request['input_text_files']['job.json']=json.dumps(self.job)
        atomic_json(self.root/'request.json',self.request)
        for name in ('input_before.json','input_after.json'):
            atomic_json(self.root/name,[dict(row,actual_sha256=row['sha256']) for row in self.job['input_bindings']])
        atomic_json(self.root/'actual_command.json',{'argv':self.job['argv']})
    def check(self):
        return science.validate_trial_model_association(self.root,{'output_dir':str(self.root)},
            self.physical,self.qual,{})
    def test_actual_fourteen_input_projection_and_setup_pass(self):
        self.assertEqual(self.check()['model_setup_sha256'],self.qual['model_setup_sha256'])
    def test_submitted_and_downloaded_job_must_match(self):
        self.request['input_text_files']['job.json']='{}';atomic_json(self.root/'request.json',self.request)
        with self.assertRaisesRegex(ValueError,'submitted request'):self.check()
    def test_engine_order_cannot_hide_behind_declared_order(self):
        refs=self.job['input_bindings'];refs[0],refs[1]=refs[1],refs[0];self.save()
        with self.assertRaisesRegex(ValueError,'order/content'):self.check()
    def test_actual_trial_B_with_unchanged_saved_A_digest_rejected(self):
        row=self.job['input_bindings'][0];path=Path(row['path']);path.write_text('SUBSTITUTED_B\n')
        row['sha256']=contracts._sha(path);row['bytes']=path.stat().st_size;self.save()
        with self.assertRaisesRegex(ValueError,'order/content'):self.check()
    def test_actual_setup_settings_substitution_rejected(self):
        self.job['model_setup']['settings']['rc_mode']='changed';self.save()
        with self.assertRaisesRegex(ValueError,'setup differs'):self.check()
    def test_setup_manifest_without_actual_environment_selection_rejected(self):
        self.request['environment'].pop('SHA_MODEL_SETUP_TCL');self.save()
        with self.assertRaisesRegex(ValueError,'environment'):self.check()
    def test_submitted_script_change_rejected(self):
        self.request['input_text_files']['synthesize.tcl']='# DIFFERENT\n';self.save()
        with self.assertRaisesRegex(ValueError,'script differs'):self.check()
    def test_before_after_substitution_rejected(self):
        atomic_json(self.root/'input_after.json',[])
        with self.assertRaisesRegex(ValueError,'before/after'):self.check()
    def test_extra_command_option_cannot_change_the_qualified_flow(self):
        self.job['argv'].insert(1,'-unfrozen-option');self.save()
        with self.assertRaisesRegex(ValueError,'bound script/tool'):self.check()


if __name__=='__main__':unittest.main()
