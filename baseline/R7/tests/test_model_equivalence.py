"""SCI-06 effective RC witness boundaries; all rows below are software fixtures."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from genus_random.advance_evidence import ref
from genus_random.ledger import atomic_json
from genus_random.model_validation import validate_effective_model_equivalence,LAYER_COLUMNS
from tests.model_equivalence_fixture import model_probe

ROOT=Path(__file__).resolve().parents[1]

class EffectiveModelWitnessTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'repair/advance_20261025_r3/tests',prefix='.equiv_fixture_')
        self.root=Path(self.temp.name)
        inputs=[]
        for i in range(10):
            path=self.root/('vendor/tutorial_genus/part%d'%i);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(str(i))
            inputs.append(dict(target=path.relative_to(self.root).as_posix(),**ref(path,self.root)))
        script=self.root/'probe.tcl';script.write_text('# SOFTWARE ONLY\n')
        self.plan={'inputs':inputs,'native_script':ref(script,self.root),'tool_build':'21.16-s062_1',
            'scalars':{'tool_build':'21.16-s062_1','model_id':'fixture','time_unit_s':'1e-12','capacitance_unit_F':'1e-15','length_unit_um':'1','rc_model':'ple'},
            'layers':[dict(zip(LAYER_COLUMNS,('M1','M1','routing','horizontal','.1','.2','1','1','1e-16','true',''))),
                      dict(zip(LAYER_COLUMNS,('LISD','LISD','local_interconnect','none','.1','.2','1','2','2e-16','false','supported source-bound exclusion')))]}
        atomic_json(self.root/'plan.json',self.plan);self.planref=ref(self.root/'plan.json',self.root)
        self.current=[model_probe(self.root,'current'+str(i),'current'+str(i),self.plan,index=i) for i in range(2)]
        self.history=[model_probe(self.root,'old'+str(i),'old'+str(i),self.plan,index=10+i) for i in range(5)]
        self.value={'schema':'sha256_effective_model_equivalence_v1','current_plan':self.planref,'current_exports':self.current,'historical_exports':self.history}

    def tearDown(self):self.temp.cleanup()

    def check(self):
        atomic_json(self.root/'witness.json',self.value)
        return validate_effective_model_equivalence(self.root,ref(self.root/'witness.json',self.root),current_plan=self.planref,current_probes=self.current)

    def change(self,table,old,new):
        row=self.value['historical_exports'][0];p=self.root/row[table]['path']
        p.write_text(p.read_text().replace(old,new));row[table]=ref(p,self.root)

    def test_same_effective_model_recomputes_five_native_export_bindings(self):
        result=self.check();self.assertTrue(result['equivalent']);self.assertEqual(len(result['historical_operation_ids']),5)

    def test_same_PDK_but_changed_native_RC_rejects(self):
        self.change('layers','1e-16','3e-16')
        with self.assertRaisesRegex(ValueError,'layer/RC/units'):self.check()

    def test_same_PDK_but_changed_native_units_rejects(self):
        self.change('scalars','1e-12','1e-9')
        with self.assertRaisesRegex(ValueError,'layer/RC/units'):self.check()

    def test_same_PDK_but_missing_special_layer_rejects(self):
        row=self.value['historical_exports'][0];p=self.root/row['layers']['path']
        p.write_text('\n'.join(p.read_text().splitlines()[:2])+'\n');row['layers']=ref(p,self.root)
        with self.assertRaisesRegex(ValueError,'layer/RC/units'):self.check()

    def test_missing_old_native_exports_and_unresolved_label_reject(self):
        self.value['historical_exports'].pop()
        with self.assertRaisesRegex(ValueError,'five'):self.check()
        self.value['historical_exports']=self.history;self.value['software_fixture_only']=True
        with self.assertRaisesRegex(ValueError,'production'):self.check()

if __name__=='__main__':unittest.main()
