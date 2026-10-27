"""Freeze source constraints before any R7 native invocation; no RC calibration."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
def ref(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')

expected = json.loads((HERE / 'source_expectations.json').read_text())
expected.update(schema='r7_source_semantic_expectations_v1', expectation_mode='source_semantics_native_rc_v2',
    status='frozen_source_constraints_before_R7_native', candidate_id='ASAP7_28_LVT_TT_CCL_IDENTITY_NONE_R7_C1')
expected['source_warning_facts'] = ref(HERE / 'sources/r7_warning_source_facts.json')
expected['site_attribute_documentation'] = ref(ROOT / 'model_candidate/input_binding_r7/site_message_sections.json')
expected['site'] = {'name':'asap7sc7p5t', 'class':'CORE', 'width_um':'0.216', 'height_um':'1.08', 'symmetry':['Y']}
expected['participation_semantics'] = {
    'metals':'M1-M9: used=true, same-name cap_table_name, native PLE row not dropped, positive finite R/C. Utilization is retained independently and may be zero.',
    'Pad':'Retain all source geometry; cap_table_name absent/none and used=false; no PLE RC row; utilization is not used as participation evidence. Never fabricate numeric RC.',
    'LISD':'No LEF alias. Absent from full PLE or retained with explicit native dropped marker. Zero utilization alone is insufficient for exclusion.',
    'unknown':'Any additional participating conductor, routing layer, missing row, wrong association or incomplete native table fails.'}
expected['warning_dispositions'] = {
    'PHYS-106':'Only duplicate asap7sc7p5t SITE in selected cell LEFs whose declarations are identical and actual native site matches source.',
    'PHYS-15':'Only missing EDGECAPACITANCE/CPERSQDIST/RPERSQ in exact source LEF/layer, with all participating native RC positive and explicitly sourced from qrc_tech_file.',
    'PHYS-12':'Only actual source OFFSET range for M4/Pad or MINSPACING range for M1/Pad; preserve raw geometry and retain diagnostic.',
    'PHYS-14':'Only source OFFSET 0.012 on M4; no conversion or correction inferred.',
    'PHYS-13':'Only source MINSPACING 8 on excluded Pad.',
    'PHYS-279':'Only exact LEF macro names absent from selected Liberty cell set; every selected Liberty cell must have a LEF macro.',
    'PHYS-24':'Only 10 LEF routing versus 9 QRC mapped conductors, exact M1-M9 identity and Pad none with full source geometry/native RC inventory.',
    'otherwise':'Errors, unknown warnings, missing context or clipped PHYS diagnostics reject; these are conditional source dispositions, not ignored warning codes.'}
expected['native_validation_criteria'] = [x.replace('Independent fresh-process repeat and tiny must preserve', 'Successful fresh-process loads and tiny must preserve') for x in expected['native_validation_criteria']]
expected['inventory']['LISD_disposition'] = expected['participation_semantics']['LISD']
save(HERE / 'source_expectations.json', expected)
plan = json.loads((HERE / 'native_plan.json').read_text())
plan.update(schema='r7_model_native_plan_v1', candidate_id=expected['candidate_id'], expectation_mode=expected['expectation_mode'])
plan['source_expectations'] = ref(HERE / 'source_expectations.json')
for name, path in {'layer_map':'asap7_identity_none.ccl','loading_script':'loader.tcl','raw_probe':'probe_load_raw.tcl', 'context':'context.json', 'tiny_source':'fixture.v','native_wrapper':'candidate_native_wrapper.py'}.items():
    plan['candidate_files'][name] = ref(ROOT / 'model_candidate' / path)
plan['selected_manifest'] = ref(ROOT / 'model_candidate/input_binding_r7/selected_inputs.json')
plan['runtime_binding'] = ref(ROOT / 'model_candidate/input_binding_r7/runtime_binding.tcl')
plan['probes'] = [
    {'operation_id':'r7_model_load_001','kind':'model_load_probe','stage_cap_s':300,'purpose':'first_raw_falsification'},
    {'operation_id':'r7_model_load_002','kind':'model_load_probe','stage_cap_s':300,'purpose':'repeat_stability_or_documented_invocation_repair'},
    {'operation_id':'r7_model_tiny_001','kind':'model_tiny_probe','stage_cap_s':600,'purpose':'tiny_qualification_after_valid_loads'}]
plan['continuation'] = {'repeat_requires':'same source mapping, technology and setup identities; first terminal evidence retained; repeat or documented invocation repair within original counted load cap',
    'tiny_requires':'at least one successful fully parsed load and the bound tiny fixture; successful loads must agree',
    'tiny_executable_status':'bound_fixture_and_rendered_native_synthesis_stage', 'raw_complete_is_qualification':False,
    'failed_or_unresolved_probe':'Unresolved native ownership forbids continuation. A terminal invocation-only failure may consume the remaining predeclared load under AUTHORIZATION_R7.md.',
    'maximum_candidates':1,'maximum_load_attempts':2,'maximum_tiny_attempts':1,'cleanup_reserve_s':60,'B2_total_cap_s':1800}
plan['qualification_plan'] = {'schema_if_completed':'sha256_raw_model_qualification_v1','status':'source_frozen_actual_loads_and_tiny_required',
    'minimum_successful_loads':1,'successful_loads_must_agree':True,'tiny_required':True,
    'qualified_equivalent_allowed':False,'native_numeric_calibration_claim':False,
    'proof':'Executed bound wrapper before/after verified remote inputs, outer native process association, complete native getters, independent PLE parser, full source geometry/site and source-conditional diagnostics.'}
plan['authorization'] = ref(ROOT / 'AUTHORIZATION_R7.md')
plan['created_utc'] = datetime.now(timezone.utc).isoformat()
save(HERE / 'native_plan.json', plan)
print(json.dumps({'plan':ref(HERE / 'native_plan.json'),'expectations':plan['source_expectations']}))
