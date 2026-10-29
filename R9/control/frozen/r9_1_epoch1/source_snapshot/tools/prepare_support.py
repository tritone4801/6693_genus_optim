"""Version the proven R8 setup helpers for R9; local development only."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
R8=ROOT.parent/'R8'
PROTOCOL='SHA256_ASAP7_R9_1_20261028'


def replace(s, old, new):
    if old not in s: raise ValueError('Source template changed: '+old[:100])
    return s.replace(old,new)


def common(s):
    for old,new in [('r8_prepare_context','r9_prepare_context'),('r8_protocol','r9_config'),
                    ('r8_mutation','r9_mutation'),('R8_resources','Q_resources'),
                    ('control/owner_r8','control/owner_r9_1'),
                    ('SHA256_ASAP7_PROJECT_R8','SHA256_ASAP7_PROJECT_R9_1_20261028'),
                    ('SHA256_ASAP7_THREE_METHOD_PILOT_R8',PROTOCOL),
                    ('AUTHORIZATION_R8.md','AUTHORIZATION_R9.md'),
                    ("ROOT / 'src'","ROOT / 'runtime/src'"),("ROOT/'src'","ROOT/'runtime/src'"),
                    ("ROOT/'src/genus_random/","ROOT/'runtime/src/genus_random/")]:
        s=s.replace(old,new)
    return s


def write(name,source):
    p=ROOT/'tools'/name
    if p.exists(): raise ValueError('Refusing overwrite '+str(p))
    p.write_text(source,newline='\n')


def main():
    s=common((R8/'tools/r8_prepare_context.py').read_text())
    s=replace(s,'from genus_random.cadpc_protocol import repair_cost_binding\n','')
    begin=s.index('def owner_binding('); end=s.index('\ndef _allocation',begin)
    s=s[:begin]+'''def owner_binding(budget):
    if budget.envelope.get('protocol_id') != NATIVE:
        raise AdmissionDenied('Exact R9 protocol required')
    binding=json.loads(budget.binding_path.read_bytes())
    if binding['execution_policy'] != reference(ROOT/'config/r9_1_policy.json'):
        raise AdmissionDenied('R9 execution policy changed')
    return reference(budget.binding_path), None

'''+s[end:]
    s=replace(s,"'B2_model': {'model_load_probe', 'model_tiny_probe'}", "'Q_proof': {'r9_proof_fixture'}")
    s=replace(s,"repair_owner_return=parent_return, parent_A_cost=parent_cost,", "owner_binding_reference=parent_return,")
    s=replace(s,"choices=('Q_resources', 'B2_model')", "choices=('Q_resources', 'Q_proof')")
    write('r9_prepare_context.py',s)
    s=common((R8/'tools/r8_mutation.py').read_text())
    s=replace(s,"ctx.get('repair_owner_return')", "ctx.get('owner_binding_reference')")
    s=replace(s,"'parent_A_return': ctx['repair_owner_return']", "'owner_binding': ctx['owner_binding_reference']")
    write('r9_mutation.py',s)
    s=common((R8/'tools/r8_stage_package.py').read_text())
    s=replace(s,'selected = {p: p for p in CORE}',"selected = {p: 'runtime/'+p for p in CORE}")
    s=s.replace('r8_deploy_001','r9_1_deploy_001').replace('r8_bootstrap_001','r9_1_bootstrap_001')
    s=replace(s,"'ASAP7_21_16_identity_none_source_semantics_R7'", "'ASAP7_28_LVT_TT_CCL_IDENTITY_NONE_R7_C1'")
    s=replace(s,"3 * 17928192 + 134217728", "27 * (64 * 1024 * 1024) + 2 * 1024 * 1024 * 1024")
    s=replace(s,"3 * 79 + 1000", "60000")
    s=replace(s,'At most three B2 probes; historical pair size used only as retention planning plus 128MiB/1000 controls and failure margin, not peak',
              'At most 27 complete trials, two proof fixtures, 64MiB/trial and 2GiB control/failure margin; bound checked against actual payload before every admission')
    write('r9_stage_package.py',s)
    write('r9_do_setup.py',common((R8/'tools/r8_do_setup.py').read_text()))
    print('Prepared R9 context, mutation and staging helpers; no owner or remote job started.')


if __name__=='__main__':main()
