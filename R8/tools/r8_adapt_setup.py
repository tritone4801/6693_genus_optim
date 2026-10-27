"""One-time explicit adaptation of proven context/bootstrap helpers into R8."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=(ROOT/'tools/r7_prepare_context.py').read_text()
    p=p.replace("from genus_random.cadpc_protocol import NATIVE, repair_cost_binding", "from genus_random.cadpc_protocol import repair_cost_binding\nfrom r8_protocol import PROTOCOL as NATIVE")
    p=p.replace('SHA256_ASAP7_MODEL_R7','SHA256_ASAP7_PROJECT_R8')
    p=p.replace('SHA256_ASAP7_QUALIFY_FIXED_CADPC_R5','SHA256_ASAP7_THREE_METHOD_PILOT_R8')
    p=p.replace('AUTHORIZATION_R7.md','AUTHORIZATION_R8.md').replace('B1_resources','R8_resources')
    (ROOT/'tools/r8_prepare_context.py').write_text(p)
    p=(ROOT/'tools/r7_stage_package.py').read_text()
    p=p.replace("OWNER = ROOT / 'repair/native_20261026_r7'","OWNER = ROOT / 'control/owner_r8'")
    p=p.replace('SHA256_ASAP7_MODEL_R7','SHA256_ASAP7_PROJECT_R8')
    p=p.replace('r7_deploy_001','r8_deploy_001').replace('r7_bootstrap_001','r8_bootstrap_001')
    p=p.replace('SHA256_ASAP7_QUALIFY_FIXED_CADPC_R5_R7','SHA256_ASAP7_THREE_METHOD_PILOT_R8')
    p=p.replace('repair/native_20261026_r7/taskpack','control/owner_r8/taskpack')
    (ROOT/'tools/r8_stage_package.py').write_text(p)
    p=(ROOT/'tools/r7_model_native_v4.py').read_text().split('\ndef candidate_plan(')[0]
    p=p.replace('from r7_prepare_context import','from r8_prepare_context import')
    p=p.replace("ROOT/'repair/native_20261026_r7'","ROOT/'control/owner_r8'")
    p=p.replace('B1_resources','R8_resources')
    (ROOT/'tools/r8_mutation.py').write_text(p)
    p=(ROOT/'tools/r7_owner.py').read_text()
    p=p.replace("ROOT / 'repair/native_20261026_r7'","ROOT / 'control/owner_r8'")
    p=p.replace('from genus_random.cadpc_protocol import repair_cost_binding, validate_envelope','from genus_random.cadpc_protocol import repair_cost_binding\nfrom r8_protocol import envelope_bytes')
    p=p.replace('validate_envelope(budget.envelope)',"if budget.envelope_path.read_bytes()!=envelope_bytes():raise ValueError('R8 envelope changed')")
    p=p.replace('B1_resources','R8_resources').replace('r7_B_keeper_identity_v1','r8_keeper_identity_v1')
    (ROOT/'tools/r8_owner.py').write_text(p)
    print('R8 setup helpers written; no owner or native operation started')

if __name__=='__main__':main()
