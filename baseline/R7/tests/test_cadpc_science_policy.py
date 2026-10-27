"""Real policy-readback and 10-to-14 science-join regression boundaries."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from genus_random import science_validation as science, contracts, metrics, cadpc_protocol
from genus_random.ledger import atomic_json
from genus_random.technology_identity import technology_input_identity,model_setup_identity,TECHNOLOGY_TARGETS
from tests.science_fixture import ScienceFixture
from tests.fixture_paths import TASKPACK


class FixedPolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.rows=[{'library':'LIB','cell':'BUF','dont_use':False,'avoid':False,'usable':True,'is_usable':True}]
        self.write_native()
        facts=metrics.native_policy_facts
        patcher=patch.object(metrics,'liberty_cell_areas',return_value={('LIB','BUF'):1.0})
        patcher.start();self.addCleanup(patcher.stop)
        expected=metrics.native_policy_facts(self.root,[]) 
        self.source={'resolved_contract':{'technology':{'actual_dont_use_policy':{'values':{
            'cells':expected['cells'],'dont_use_cells':expected['dont_use_cells'],'scan_policy':expected['scan_policy']}}}}}
        atomic_json(self.root/'parent.json',self.source)
        bound=contracts._bound(self.root/'parent.json')
        self.ctx={'fixed_policy_contract':bound}
        self.base={'historical_source':{'experiment_lock_sha256':bound['sha256']},'transformations':{'auto_ungroup':'both'}}
    def write_native(self,ungroup='both',blocked=False):
        values={'dont_use':blocked,'avoid':False,'usable':not blocked,'is_usable':not blocked}
        (self.root/'dont_use_readbacks.tsv').write_text('cell\tattribute\tstatus\tvalue\n'+
            ''.join(f'lib_cell:x/LIB/BUF\t{k}\t0\t{str(v).lower()}\n' for k,v in values.items())+'END_NATIVE_TABLE\n')
        lines=['stage\tscope\tattribute\tstatus\tvalue']
        for stage in ('syn_generic','syn_map','syn_opt'):
            for scope,key,value in [('root','lp_insert_clock_gating','false'),('design','retime','false'),
                                    ('root','auto_ungroup',ungroup),('root','change_cap_precision','true')]:
                lines.append('\t'.join([stage,scope,key,'0',value]))
        (self.root/'effective_settings.tsv').write_text('\n'.join(lines)+'\nEND_NATIVE_TABLE\n')
    def check_policy(self):
        return science.validate_frozen_transformation_policy(self.root,{'native_evidence':{'directory':str(self.root)}},
            self.ctx,self.base,{'library_paths':[]},{})
    def test_matching_actual_parent_policy_passes(self):
        self.assertEqual(self.check_policy()['auto_ungroup'],'both')
    def test_consistent_but_wrong_auto_ungroup_rejected(self):
        self.write_native(ungroup='none')
        with self.assertRaisesRegex(ValueError,'frozen both'):self.check_policy()
    def test_changed_native_dont_use_rejected(self):
        self.write_native(blocked=True)
        with self.assertRaisesRegex(ValueError,'dont_use policy'):self.check_policy()
    def test_replacing_expected_parent_not_authorized(self):
        self.ctx['fixed_policy_contract']['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'immutable parent'):self.check_policy()


class TechnologyProjectionBoundaryTests(unittest.TestCase):
    """Mock only raw-model parser result; test the independent science join."""
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.f=ScienceFixture(self.root)
        (self.root/'baseline.json').write_bytes((TASKPACK/'config/baseline_contract.json').read_bytes())
        self.f.context['baseline_contract']=contracts._bound(self.root/'baseline.json')
        self.f.inputs=[row for row in self.f.inputs if row['target'].startswith('vendor/tutorial_genus/')]
        self.f.physical['inputs']=self.f.inputs
        self.f.context.update(protocol_id=cadpc_protocol.NATIVE,source_contract_bindings=deepcopy(cadpc_protocol.SOURCE_CONTRACTS))
        self.order=list(TECHNOLOGY_TARGETS)
        self.inputs=[row for row in self.f.inputs if row['target'] in self.order]
        self.script=self.root/'model_setup.tcl';self.script.write_text('# Synthetic identity unit fixture only\n')
        self.setup={'schema':'asap7_model_setup_v1','tool_build':'fixture-build','interconnect_mode':'ple',
            'settings':{'rc_mode':'fixture'},'loading_script':contracts._bound(self.script),'layer_map':None}
        self.identity=technology_input_identity(self.inputs,resolve=lambda r:r['path'],load_order=self.order)
        self.setup_id=model_setup_identity(self.setup,resolve=lambda r:r['path'],
            technology_input_sha256=self.identity['technology_input_sha256'])
        atomic_json(self.root/'plan.json',{'inputs':self.inputs,'tool_build':'fixture-build'})
        self.qualification={'schema':'sha256_model_qualification_v4','physical_status':'qualified_revised',
            'status':'qualified_revised','model_id':'synthetic_model','plan':contracts._bound(self.root/'plan.json')}
        self.f.physical.update(profile_load_order=self.order,model_setup=self.setup,
            technology_input_sha256=self.identity['technology_input_sha256'],model_setup_sha256=self.setup_id['model_setup_sha256'])
        self.save()
        result={'qualified':True,'model_id':'synthetic_model',**self.identity,**self.setup_id}
        parser=patch('genus_random.model_validation.validate_model_qualification',return_value=result)
        parser.start();self.addCleanup(parser.stop)
    def save(self):
        atomic_json(self.root/'qualification.json',self.qualification)
        self.f.physical['qualification']=contracts._bound(self.root/'qualification.json')
        atomic_json(self.root/'physical.json',self.f.physical)
        self.f.context['physical_contract']=contracts._bound(self.root/'physical.json')
    def test_ten_technology_probe_joins_fourteen_trial_inputs(self):
        self.assertEqual(len(self.inputs),10);self.assertEqual(len(self.f.inputs),14)
        value=science._context(self.root,self.f.context)
        self.assertEqual(value[4]['technology_input_sha256'],self.identity['technology_input_sha256'])
    def test_physical_B_cannot_match_qualified_A_by_relabelling_full_digest(self):
        row=next(row for row in self.f.physical['inputs'] if row['target']==TECHNOLOGY_TARGETS[0])
        path=Path(row['path']);path.write_text(path.read_text()+'B substitution\n')
        row['sha256']=contracts._sha(path)
        self.qualification['input_set_sha256']='forged_old_receipt_field'
        self.save()
        with self.assertRaisesRegex(ValueError,'actual-byte identity'):science._context(self.root,self.f.context)
    def test_setup_settings_substitution_rejected(self):
        self.f.physical['model_setup']['settings']['rc_mode']='different'
        self.save()
        with self.assertRaisesRegex(ValueError,'actual-byte identity'):science._context(self.root,self.f.context)

    def test_physical_build_must_match_qualified_setup_and_plan(self):
        self.f.physical['tools']['genus']['build']='different-build';self.save()
        with self.assertRaisesRegex(ValueError,'Genus build'):science._context(self.root,self.f.context)

if __name__=='__main__':unittest.main()
