"""Negative tests of source exclusions; synthetic RC is never native evidence."""
import copy
import json
from pathlib import Path
import unittest

from genus_random.model_validation import (validate_source_native_layers,
    validate_source_native_site, disposition_source_warnings)

ROOT = Path(__file__).resolve().parents[1]

class SourceExclusionTests(unittest.TestCase):
    def setUp(self):
        self.expected = json.loads((ROOT/'model_candidate/predeclared_plan/source_expectations.json').read_bytes())
        self.layers = {}
        self.rc = {}
        for source in self.expected['routing_layers']:
            name = source['lef_layer']
            self.layers[name] = {'name':name,'type':'routing','direction':source['direction'],
                'width':source['width_um'],'pitch':source['pitch_x_um'],
                'pitch_x':source['pitch_x_um'],'pitch_y':source['pitch_y_um'],
                'used':'false' if name=='Pad' else 'true', 'utilization':'0.0' if name=='M1' else '1.0',
                'cap_table_name':'no_value' if name=='Pad' else name}
            if name != 'Pad':
                self.rc[name] = {'native_dropped':False,'native_utilization':self.layers[name]['utilization'],
                    'native_direction':{'vertical':'V','horizontal':'H'}[source['direction']],
                    'resistance_ohm_per_um':'1', 'capacitance_F_per_um':'1e-15',
                    'resistance_raw_unit':'ohm/micron','capacitance_raw_unit':'pF/micron'}

    def test_used_and_utilization_are_distinct(self):
        result = validate_source_native_layers(self.layers,self.rc,self.expected)
        self.assertEqual(result['excluded_geometry'],['Pad'])
        self.assertEqual(result['routing_geometry']['Pad']['utilization'],'1.0')
        self.assertNotIn('Pad',result['numeric_rc'])
        self.assertIn('M1',result['numeric_rc'])

    def test_unknown_missing_incorrect_mapping_and_extra_participation_rejected(self):
        edits = [('missing',lambda layers,rc: layers.pop('Pad')),
                 ('unknown',lambda layers,rc: layers['Pad'].update(used='unknown')),
                 ('wrong',lambda layers,rc: layers['M1'].update(cap_table_name='LISD')),
                 ('missing_rc',lambda layers,rc: rc.pop('M9')),
                 ('extra_rc',lambda layers,rc: rc.update(M10=copy.deepcopy(rc['M9']))),
                 ('pad_rc',lambda layers,rc: rc.update(Pad=copy.deepcopy(rc['M9']))),
                 ('lisd_active',lambda layers,rc: rc.update(LISD={**rc['M1'],'native_utilization':'0'})),
                 ('zero_rc',lambda layers,rc: rc['M1'].update(resistance_ohm_per_um='0'))]
        for name,edit in edits:
            with self.subTest(name=name):
                layers,rc=copy.deepcopy(self.layers),copy.deepcopy(self.rc)
                edit(layers,rc)
                with self.assertRaises(ValueError): validate_source_native_layers(layers,rc,self.expected)

    def test_explicit_native_dropped_lisd_is_retained(self):
        self.rc['LISD']={**self.rc['M1'],'native_dropped':True}
        result=validate_source_native_layers(self.layers,self.rc,self.expected)
        self.assertIn('LISD',result['numeric_rc'])
        self.assertEqual(result['technology_only_rows'],['LISD'])

    def test_source_site_wrong_geometry_rejected(self):
        row={'sites':'site:asap7sc7p5t'}
        for key,value in {'name':'asap7sc7p5t','class':'core','width':'0.216','height':'1.08','size':'{0.216 1.08}','symmetry':'Y'}.items():
            row['site/site:asap7sc7p5t/'+key]=value
        validate_source_native_site(row,self.expected['site'])
        row['site/site:asap7sc7p5t/height']='1.224'
        with self.assertRaises(ValueError): validate_source_native_site(row,self.expected['site'])

    def test_warning_requires_exact_source_cell_and_known_code(self):
        facts=json.loads((ROOT/'model_candidate/predeclared_plan/sources/r7_warning_source_facts.json').read_bytes())
        prefix='Warning : Physical cell not defined in library. [PHYS-279]\n        : The physical (LEF) cell '
        suffix=' cannot be found in library.\n'
        result=disposition_source_warnings(prefix+'DECAPx10_ASAP7_75t_L'+suffix,facts,self.layers,self.rc)
        self.assertEqual(len(result['warnings']),1)
        for cell in ('INVENTED_ASAP7_75t_L','INVx1_ASAP7_75t_L'):
            with self.assertRaises(ValueError): disposition_source_warnings(prefix+cell+suffix,facts,self.layers,self.rc)
        with self.assertRaises(ValueError): disposition_source_warnings('Warning : Unknown. [PHYS-9999]\n',facts,self.layers,self.rc)
        with self.assertRaises(ValueError): disposition_source_warnings('Warning : Maximum message print count reached. [MESG-11]\n',facts,self.layers,self.rc)

    def test_pad_source_table_and_absent_offset_need_documented_semantics(self):
        facts=json.loads((ROOT/'model_candidate/predeclared_plan/sources/r7_warning_source_facts.json').read_bytes())
        warning="Warning : Variant range. [PHYS-12]\n        : The variant range (0.012, 0.16) of 'OFFSET' for layers 'M4' and 'Pad' is too large.\n"
        with self.assertRaises(ValueError): disposition_source_warnings(warning,facts,self.layers,self.rc)
        facts['semantic_interpretation']=json.loads((ROOT/'model_candidate/predeclared_plan/sources/r7_pad_semantics.json').read_bytes())
        disposition_source_warnings(warning,facts,self.layers,self.rc)
        facts['semantic_interpretation']['offset_rule']='The default is pitch/2.'
        with self.assertRaises(ValueError): disposition_source_warnings(warning,facts,self.layers,self.rc)

    def test_pad_spacing_warning_cannot_match_different_source_table(self):
        facts=json.loads((ROOT/'model_candidate/predeclared_plan/sources/r7_warning_source_facts.json').read_bytes())
        facts['semantic_interpretation']=json.loads((ROOT/'model_candidate/predeclared_plan/sources/r7_pad_semantics.json').read_bytes())
        warning="Warning : Large spacing. [PHYS-13]\n        : The 'MINSPACING: 8' of layer 'Pad' is much bigger than others.\n"
        disposition_source_warnings(warning,facts,self.layers,self.rc)
        source=facts['semantic_interpretation']['technology_source']
        source['Pad_block']=source['Pad_block'].replace('WIDTH 0 8 8','WIDTH 0 12 12').replace('WIDTH 47.999 8 12','WIDTH 47.999 12 12')
        with self.assertRaises(ValueError): disposition_source_warnings(warning,facts,self.layers,self.rc)

    def test_cpi506_is_specific_to_documented_no_intent_mapped_tiny(self):
        facts=json.loads((ROOT/'model_candidate/predeclared_plan/sources/r7_warning_source_facts.json').read_bytes())
        warning="Warning : Command 'commit_power_intent' cannot proceed as there is no power intent loaded. [CPI-506]\n        : Command 'commit_power_intent' requires a valid power_intent to be loaded.\n"
        with self.assertRaises(ValueError): disposition_source_warnings(warning,facts,self.layers,self.rc)
        context={'stage':'tiny_qualification','power_intent_inputs':[], 'explicit_power_intent_commands':False,
            'mapped_output_present':True,'installed_message_confirmed':True,'installed_command_confirmed':True}
        facts['tiny_power_intent_context']=context
        disposition_source_warnings(warning,facts,self.layers,self.rc)
        for field,value in [('stage','first_load'),('power_intent_inputs',['design.upf']),
                            ('explicit_power_intent_commands',True),('mapped_output_present',False),
                            ('installed_message_confirmed',False),('installed_command_confirmed',False)]:
            with self.subTest(field=field):
                changed=copy.deepcopy(facts);changed['tiny_power_intent_context'][field]=value
                with self.assertRaises(ValueError): disposition_source_warnings(warning,changed,self.layers,self.rc)

if __name__ == '__main__': unittest.main()
