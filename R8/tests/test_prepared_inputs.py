"""Readonly full-worker manifest boundaries; ordinary local fixture files only."""
from pathlib import Path
import json,tempfile,unittest
from genus_random import contracts as c
from genus_random.prepared_inputs import inspect_inputs,validate_prepared_inputs
from genus_random.ledger import atomic_json


class PreparedInputTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='r3_readonly_input_software_');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.inputs=[];self.external={}
        for i in range(14):
            p=self.root/('input%d'%i);p.write_text('explicit readonly software input %d\n'%i)
            target='vendor/fixture/input%d'%i;ref=c._bound(p)
            self.inputs.append(dict(target=target,**ref));self.external[target]=dict(ref)
        self.tools={}
        for role in ('genus','conformal','python'):
            p=self.root/role;p.write_text('not executable; software fixture '+role)
            self.tools[role]={'executable':str(p),'sha256':c._sha(p)}
        spec={'inputs':[{'target':r['target'],'path':r['path'],'sha256':r['sha256']} for r in self.inputs],
              'tools':[{'role':k,'path':v['executable'],'sha256':v['sha256']} for k,v in self.tools.items()]}
        self.snapshot=inspect_inputs(spec)
        atomic_json(self.root/'stdout.json',self.snapshot)
        atomic_json(self.root/'execution.json',{'execution_status':'completed','exit_code':0,'terminal':True,
            'remaining_owned':[],'accepted_before_deadline':True,'stdout_sha256':c._sha(self.root/'stdout.json')})
        atomic_json(self.root/'verification.json',{'schema':'sha256_readonly_input_verification_v3',
            'raw_stdout':c._bound(self.root/'stdout.json'),'execution':c._bound(self.root/'execution.json')})
        atomic_json(self.root/'prepared.json',{'native_input_verification':c._bound(self.root/'verification.json')})
        self.env={'external_inputs':self.external,'prepared_environment':c._bound(self.root/'prepared.json'),
            'resource_admission_context':{k:self.snapshot[k] for k in ('host','user','uid','boot_id')}}

    def test_exact_fourteen_inputs_and_three_tool_hashes_verified_without_execution(self):
        result=validate_prepared_inputs(self.root,self.env,self.inputs,self.tools)
        self.assertEqual(len(result['native_rows']),14)
        self.assertEqual(self.snapshot['writes'],0);self.assertFalse(self.snapshot['EDA_started'])

    def test_missing_changed_input_or_tool_is_refused(self):
        for change in ('missing','wrong_hash','wrong_tool'):
            env=json.loads(json.dumps(self.env));tools=json.loads(json.dumps(self.tools))
            if change=='missing':env['external_inputs'].pop(self.inputs[0]['target'])
            elif change=='wrong_hash':env['external_inputs'][self.inputs[0]['target']]['sha256']='a'*64
            else:tools['genus']['sha256']='b'*64
            with self.subTest(change=change),self.assertRaises(ValueError):
                validate_prepared_inputs(self.root,env,self.inputs,tools)

    def test_minimal_deployment_or_foreign_unknown_source_never_full_worker_ready(self):
        atomic_json(self.root/'minimal.json',{'full_worker_inputs_prepared':False})
        env=dict(self.env,prepared_environment=c._bound(self.root/'minimal.json'))
        with self.assertRaisesRegex(ValueError,'Resource-only'):validate_prepared_inputs(self.root,env,self.inputs,self.tools)
        env=dict(self.env,resource_admission_context=dict(self.env['resource_admission_context'],boot_id='foreign'))
        with self.assertRaisesRegex(ValueError,'authority differs'):validate_prepared_inputs(self.root,env,self.inputs,self.tools)


if __name__=='__main__':unittest.main()
