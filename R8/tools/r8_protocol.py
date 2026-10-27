"""Explicit new pilot envelope; historical envelopes and owners remain unchanged."""
from pathlib import Path
import copy
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from genus_random.cadpc_protocol import _phase, TRIAL, RESERVES, SOURCE_CONTRACTS

PROTOCOL = 'SHA256_ASAP7_THREE_METHOD_PILOT_R8'
NATIVE_ROOT = '/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PROJECT_R8'
OWNER = ROOT/'control/owner_r8'
R7 = ROOT.parent/'SHA256_ASAP7_UNBLOCK_20261026_R7'
METHODS = ('random', 'bo', 'cost_aware')

def envelope():
    phases = [_phase('R8_resources','resource_deployment',1200,'setup',
                     mutations=('workspace_bootstrap','bounded_deployment')),
              _phase('R8_HME','fixed_validation',3900,'hme',('R8_resources',),
                     (('fixed_sha_trial',1,3000),),('fixed_final_checks','fixed_cleanup'))]
    groups = [dict(group_id='setup',phase_ids=['R8_resources'],wall_cap_s=1200),
              dict(group_id='hme',phase_ids=['R8_HME'],wall_cap_s=3900)]
    previous = 'R8_HME'
    for method in METHODS:
        search, confirm = f'R8_{method}_search', f'R8_{method}_confirm'
        phases += [_phase(search,'search',5700,method,(previous,),
                         (('fresh_control_sha_trial',2,3000),('random_sha_trial',12,3000)),
                         ('search_final_and_cleanup',)),
                   _phase(confirm,'confirmation',3900,method,(search,),
                         (('confirmation_sha_trial',1,3000),),
                         ('confirmation_final_checks','confirmation_cleanup'))]
        groups.append(dict(group_id=method,phase_ids=[search,confirm],wall_cap_s=9600))
        previous = confirm
    phases.append(_phase('R8_publish','publication',2400,'publication',
                         tuple(p['phase_id'] for p in phases),reserves=('publication_conservative_tail',)))
    groups.append(dict(group_id='publication',phase_ids=['R8_publish'],wall_cap_s=2400))
    return dict(schema='sha256_execution_budget_v3',protocol_id=PROTOCOL,owner_id='R8',
        search_enabled=True,total_wall_cap_s=36300,phases=phases,groups=groups,
        clock='monotonic_owner_elapsed_including_active_edit_test_wait_transport_parse_cleanup',
        native_trial=copy.deepcopy(TRIAL),reserve_by_role_s=copy.deepcopy(RESERVES),
        source_contract_bindings=copy.deepcopy(SOURCE_CONTRACTS),resource_profile='cadpc12_fixed_user',
        active_phase_concurrency=1,closed_phase_reopen=False,cross_phase_borrowing=False,
        automatic_retry_or_new_id_reset=False,native_attempts_include_failure_and_uncertain_admission=True,
        bootstrap_cap_s=120,deployment_code_cap_s=120,
        maximum_publication_preseal_s=2100,publication_reserve_is_inside_phase=True,
        pilot_scope={'seed':11,'methods':list(METHODS),'benchmark':'sha256',
          'initialization':['MMM','HHH'],'adaptive_operation_class':'random_sha_trial',
          'operation_class_note':'R8 uses this existing budget class for all adaptive proposal methods',
          'historical_owners_reopened':False,'original_conditional_C_completed':False,
          'single_seed_exploratory':True})

def envelope_bytes():
    return (json.dumps(envelope(),indent=2,sort_keys=True)+'\n').encode()

if __name__ == '__main__':
    path=ROOT/'config/r8_budget.json'
    raw=envelope_bytes()
    if path.exists() and path.read_bytes()!=raw:
        raise ValueError('Existing R8 budget differs; no replacement')
    if not path.exists(): path.write_bytes(raw)
    print(json.dumps({'path':str(path),'sha256':hashlib.sha256(raw).hexdigest(),
                      'total_wall_cap_s':envelope()['total_wall_cap_s']}))
