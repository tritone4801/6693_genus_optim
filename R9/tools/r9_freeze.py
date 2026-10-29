"""Freeze actual R9.1 inputs locally after current read-only environment checks.

This command never opens an owner or launches native EDA. --preview validates
and generates temporary candidates; --freeze creates an exclusive new bundle.
"""
from __future__ import annotations
import argparse
import ast
import json
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from native.identity import canonical, digest, file_ref, source_manifest
from native.adapter import producer_manifest, technology_manifest, recipe_configuration
from protocol.completion import validate_contract
from rtl_tools.generate import generate
from tools.build_catalog import build_r9_1_catalog
from tools import r9_config
from tools import r9_2_policy
from protocol.recovery_lineage import validate_recovery_lineage


def load(path):
    return json.loads(Path(path).read_bytes())


def logical_ref(path):
    path = Path(path).resolve()
    ref = file_ref(path)
    ref['path'] = path.relative_to(ROOT.parent).as_posix()
    return ref


def write_new(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(canonical(value))


def observe_environment(path, selected, preparation, now):
    observation = load(path)
    if (observation.get('schema') != 'r9_1_environment_observation_v1'
            or observation.get('synthetic') is not False
            or observation.get('host') != 'cadpc12.ee.columbia.edu'
            or observation.get('user') != 'sh4801'):
        raise ValueError('Actual fixed-host tool/input observation required')
    when = observation.get('observed_at')
    if type(when) not in (int, float) or not 0 <= now-when <= 3600:
        raise ValueError('Environment observation is missing, future-dated or older than one hour')
    expected_inputs = selected['inputs'] + [selected[k] for k in ('loading_script', 'layer_map')]
    for category, expected in (('inputs', expected_inputs), ('tools', preparation['tools'])):
        actual = observation.get(category, [])
        if len(actual) != len(expected):
            raise ValueError('Current environment inventory incomplete: ' + category)
        by_path = {r['path']: r for r in actual}
        if len(by_path) != len(actual):
            raise ValueError('Duplicate environment observation path')
        for ref in expected:
            if any(by_path.get(ref['path'], {}).get(k) != ref[k] for k in ('path', 'sha256', 'bytes')):
                raise ValueError('Current input/tool changed from fixed model: ' + ref['path'])
    for partial, build in (('/GENUS/', '21.16-s062_1'), ('/CONFRML/', '21.20-s200')):
        versions = [r.get('version') for r in observation['tools'] if partial in r['path']]
        if len(versions) != 1 or not isinstance(versions[0], str) or build not in versions[0]:
            raise ValueError('Actual native tool build is unverified: ' + partial)
    # This is provenance of a fresh observation, not a reusable admission ticket.
    return observation


def frozen_constraints():
    producer = ROOT.parent/'R8/flow/synthesize.tcl'
    raw = producer.read_bytes()
    blocks = {}
    for name in ('sm_constraints', 'sm_reset_exceptions'):
        marker = ('proc '+name+' ').encode()
        begin = raw.index(marker)
        end = raw.find(b'\nproc ', begin+len(marker))
        if end < 0:
            raise ValueError('Cannot delimit actual constraint producer')
        blocks[name] = raw[begin:end].decode('utf-8')
    required = ('set_clock_uncertainty -hold 0.020', 'set_max_transition 0.200',
                'set_input_transition 0.050', 'set_clock_transition 0.020')
    if not all(command in blocks['sm_constraints'] for command in required):
        raise ValueError('Constraint producer no longer matches frozen semantics')
    return {'schema': 'r9_generated_constraint_contract_v1',
            'source_mode': 'generated_by_original_R8_Tcl_not_preexisting_SDC',
            'producer': logical_ref(producer), 'source_blocks': blocks,
            'native_final_sdc_required_each_trial': True,
            'effective': {'top': 'sha256', 'clock': 'clk', 'period_ps': 1000,
                          'setup_uncertainty_ps': 50, 'hold_uncertainty_ps': 20,
                          'clock_transition_ps': 20, 'input_transition_ps': 50,
                          'io_max_delay_ps': 200, 'io_min_delay_ps': 0,
                          'max_transition_ps': 200, 'effective_output_load_F': 2.573e-15,
                          'nominal_output_load_F': 2.5727120000000004e-15,
                          'reset': 'asynchronous_active_low_reset_n',
                          'reset_exceptions': 'exact frozen sm_reset_exceptions procedure',
                          'other_effective_constraints': 'qualified native parser must check every trial'}}


def frozen_proof_policy():
    implementation = ROOT/'native/scientific/preservation_merge.py'
    tree = ast.parse(implementation.read_text(encoding='utf-8'))
    semantics = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value == 'semantics':
                    semantics.append(ast.literal_eval(value))
    if len(semantics) != 1:
        raise ValueError('Cannot unambiguously extract actual native proof semantics')
    return {'schema': 'r9_actual_proof_policy_v1', 'implementation': logical_ref(implementation),
            'template': logical_ref(ROOT.parent/'R8/flow/prove_sha_state_mapping.do'),
            'semantics': semantics[0], 'scope': 'original_full_top_to_candidate_then_fresh_mapped_netlist',
            'rtl_simulation_scope': 'finite_binary_inputs_after_reset_not_four_state_equivalence',
            'public_output_bits': 33, 'known_constant_output': {'error': 0},
            'cache': 'exact_full_identity_precheck_only_final_netlist_proof_always_fresh'}


def freeze_bundle(output, environment, *, campaign_id, epoch_id, owner_id,
                  selected_path, preparation_path, recovery_lineage_path=None, now=None):
    now = time.time() if now is None else now
    r9_2=r9_config.PROFILE=='r9_2'
    if r9_2:
        if recovery_lineage_path is not None:raise ValueError('R9.2 starts an independent owner; recovery lineage is forbidden')
        if (epoch_id,owner_id)!=('r9_2_epoch1','R9_2_EPOCH1'):
            raise ValueError('R9.2 fixed epoch/owner identity differs')
    elif 'r9_2' in epoch_id.lower() or 'r9_2' in owner_id.lower():
        raise ValueError('Set R9_EXECUTION_PROFILE=r9_2 before preparing R9.2')
    output = Path(output).resolve()
    if not output.is_relative_to(ROOT):
        raise ValueError('Freeze bundle must remain within R9 workspace')
    if output.exists():
        raise ValueError('Freeze output already exists; refusing overwrite')
    selected, preparation = load(selected_path), load(preparation_path)
    observation = observe_environment(environment, selected, preparation, now)
    catalog_path=r9_config.CATALOG_FILE
    qualification_path=r9_config.QUALIFICATION_FILE
    catalog = load(catalog_path)
    qualifications = load(qualification_path)
    if r9_2:
        from tools.build_r9_2_catalog import build_r9_2_catalog
        current_catalog=build_r9_2_catalog(ROOT,qualification_table=qualifications)
        r9_2_policy.validate_catalog(catalog)
        search_policy=load(r9_config.SEARCH_POLICY_FILE)
        if digest(search_policy)!=digest(r9_2_policy.POLICY):raise ValueError('R9.2 search policy differs from the supported frozen rules')
    else:
        current_catalog=build_r9_1_catalog(ROOT, qualifications)
    if current_catalog != catalog:
        raise ValueError('Catalog/qualification contents differ from current producer')
    if not all(v['qualification']['locally_checked'] for v in catalog['variants']):
        raise ValueError('Catalog contains a candidate without current local regression')
    pin = load(ROOT/'config/source_provenance.json')['golden_source_order']
    golden = source_manifest(ROOT/'golden', pinned=pin)
    if golden['sha256'] != catalog['golden_sources_sha256']:
        raise ValueError('Catalog golden identity drift')
    recipes = load(ROOT/'config/recipes.json')['recipes']
    for recipe in recipes:
        recipe_configuration(recipe)
    constraints, proof_policy = frozen_constraints(), frozen_proof_policy()
    producer, technology = producer_manifest(), technology_manifest(selected, preparation)
    toolchain = {'schema': 'r9_observed_toolchain_v1', 'tools': observation['tools'],
                 'effective_settings': {'host': observation['host'], 'cpu_affinity': list(range(8)),
                                        'genus_threads': 8, 'conformal_compare_threads': '1,8',
                                        'max_native_jobs': 1}}
    if recovery_lineage_path is not None:
        recovery_lineage = load(recovery_lineage_path)
        old_contract_path = ROOT/recovery_lineage['original_contract']['path']
        old_contract = load(old_contract_path)
        old_toolchain = load(old_contract_path.parent/'toolchain.json')
        identity_fields = ('path','sha256','bytes','version','version_exit_code')
        stable = lambda rows: [{key: row.get(key) for key in identity_fields} for row in rows]
        if (digest(old_toolchain) != old_contract['content']['toolchain_sha256']
                or stable(old_toolchain['tools']) != stable(toolchain['tools'])
                or old_toolchain['effective_settings'] != toolchain['effective_settings']):
            raise ValueError('Fresh recovery observation changed actual tool bytes, build, or settings')
        # Version stdout may contain timestamps or temporary initialization.
        # Retain the original descriptor after fresh semantic corroboration;
        # the new raw observation remains a separately bound input reference.
        toolchain = old_toolchain
    content = {'producer_sha256': producer['sha256'], 'technology_sha256': technology['sha256'],
               'sdc_sha256': digest(constraints), 'proof_policy_sha256': digest(proof_policy),
               'catalog_sha256': catalog['catalog_sha256'], 'toolchain_sha256': digest(toolchain)}
    if r9_2:content['search_policy_sha256']=digest(search_policy)
    output.mkdir(parents=True, exist_ok=False)
    candidates, manifests = {}, {}
    for variant in catalog['variants']:
        name = variant['candidate_id']
        manifest = generate(ROOT/'golden', output/'candidates'/name,
                            {'candidate_id': name, 'transforms': variant['transforms']})
        candidates[name] = manifest['candidate']['native_sources_sha256']
        if r9_2 and candidates[name]!=variant.get('sources_sha256'):
            raise ValueError('Frozen candidate differs from its locally qualified source identity: '+name)
        manifests[name] = logical_ref(output/'candidates'/name/'manifest.json')
    # Register a deliberately wrong public-output fixture before any owner opens.
    negative = output/'qualification/negative_control'
    negative.mkdir(parents=True, exist_ok=False)
    for row in golden['files']:
        data = (ROOT/'golden'/row['name']).read_bytes()
        if row['name'] == 'sha256.v':
            old = b'assign error     = tmp_error;'
            if data.count(old) != 1:
                raise ValueError('Negative fixture anchor is no longer unique')
            data = data.replace(old, b'assign error     = ~tmp_error;')
        (negative/row['name']).write_bytes(data)
    candidates['qualification_negative'] = source_manifest(negative)['sha256']
    base = {'schema': 'auto_vlsi_r9_evidence_contract_v1',
            'identity': {'golden_sources_sha256': golden['sha256'], 'constraints_sha256': content['sdc_sha256'],
                         'model_id': preparation['model_id'], 'toolchain_id': 'R9_TOOLCHAIN_'+content['toolchain_sha256']},
            'recipes': {r['recipe_id']: r['recipe_sha256'] for r in recipes}, 'variants': candidates,
            'original_variant_id': 'original', 'baseline_recipes': ['MMM', 'MME', 'HHE'],
            'expected_output_bits': 33, 'required_repeat_count': 3, 'target_gain_min': .01,
            'target_gain_stretch': .03, 'proof_assumptions_sha256': content['proof_policy_sha256']}
    contract = {'schema': 'auto_vlsi_r9_1_completion_contract_v1', 'native_started': False, 'synthetic': False,
                'campaign_id': campaign_id, 'epoch_id': epoch_id, 'owner_id': owner_id, 'frozen_at': now,
                'content': content, 'evidence_contract': base, 'baseline_lock': None, 'winner_lock': None,
                'repeat_set': 'all_comparable_fresh_in_epoch', 'failure_policy': 'strict_nonpassing_repeat',
                'qualification_fixtures': {
                    'positive_reference': {'expected_proof_status': 'pass', 'candidate_sources_sha256': golden['sha256']},
                    'negative_control': {'expected_proof_status': 'fail', 'candidate_sources_sha256': candidates['qualification_negative']}},
                'hme_diagnostic': None,
                'study_stop': {'registered_at': now, 'condition_id': 'bounded_pilot_plateau_or_capability_limit',
                               'kind': 'bounded_screen_closed', 'minimum_screen_attempts': 6,
                               'required_variants': catalog['screen_order'][:6] if r9_2 else catalog['screen_order']},
                'source_manifests': manifests, 'golden_manifest': golden,
                'inputs': {'environment_observation': logical_ref(environment),
                           'selected_technology': logical_ref(selected_path),
                           'trial_preparation': logical_ref(preparation_path),
                           'policy': logical_ref(getattr(r9_config, 'POLICY_FILE', ROOT/'config/r9_1_policy.json')),
                           'budget': logical_ref(getattr(r9_config, 'BUDGET_FILE', ROOT/'config/r9_budget.json')),
                           'catalog': logical_ref(catalog_path),
                           'local_qualification': logical_ref(qualification_path)},
                'prepared_not_admitted': True,
                'model_limit': 'qualified_revised; independent numerical RC calibration not established'}
    if r9_2:
        contract.update(execution_profile='r9_2',search_policy=search_policy)
        contract['study_stop']['condition_id']='bounded_r9_2_positive_gain_only_search'
        contract['inputs'].update(search_policy=logical_ref(r9_config.SEARCH_POLICY_FILE),
            candidate_generator=logical_ref(ROOT/'rtl_tools/generate.py'),
            r9_2_transform_helper=logical_ref(ROOT/'rtl_tools/r9_2_transforms.py'))
        r9_2_policy.validate_frozen_policy(contract)
        write_new(output/'search_policy.json',search_policy)
        contract['inputs']['frozen_search_policy']=logical_ref(output/'search_policy.json')
    if recovery_lineage_path is not None:
        contract['recovery_lineage'] = load(recovery_lineage_path)
        contract['inputs']['recovery_lineage'] = logical_ref(recovery_lineage_path)
        inherited = validate_recovery_lineage(contract, ROOT)
        if now >= inherited['qualification_deadline']:
            raise ValueError('Original absolute Q deadline expired; replacement qualification cannot be frozen')
        old_ref = contract['recovery_lineage']['original_contract']
        old_contract = load(ROOT/old_ref['path'])
        old_proof_policy = load((ROOT/old_ref['path']).parent/'proof_policy.json')
        if (digest(old_proof_policy) != old_contract['content']['proof_policy_sha256']
                or old_proof_policy['semantics'] != proof_policy['semantics']):
            raise ValueError('Recovery changed the frozen proof/reset/input semantics')
    validate_contract(contract)
    for name, value in [('producer_manifest', producer), ('technology_manifest', technology),
                        ('constraint_contract', constraints), ('proof_policy', proof_policy),
                        ('toolchain', toolchain), ('contract', contract)]:
        write_new(output/(name+'.json'), value)
    return contract


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preview', action='store_true')
    mode.add_argument('--freeze', type=Path, metavar='NEW_DIRECTORY')
    parser.add_argument('--environment', required=True, type=Path)
    parser.add_argument('--campaign-id', required=True)
    parser.add_argument('--epoch-id', required=True)
    parser.add_argument('--owner-id', required=True)
    parser.add_argument('--recovery-lineage', type=Path,
                        help='Actual authorized lineage; preserves original absolute clocks and old failed Q')
    parser.add_argument('--selected', type=Path, default=ROOT.parent/'baseline/R7/model_candidate/input_binding_r7/selected_inputs.json')
    parser.add_argument('--preparation', type=Path, default=ROOT.parent/'R8/control/trial_preparation/preparation.json')
    args = parser.parse_args()
    kwargs = dict(environment=args.environment, campaign_id=args.campaign_id, epoch_id=args.epoch_id,
                  owner_id=args.owner_id, selected_path=args.selected, preparation_path=args.preparation,
                  recovery_lineage_path=args.recovery_lineage)
    if args.preview:
        (ROOT/'work').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='freeze-preview-', dir=ROOT/'work') as temporary:
            contract = freeze_bundle(Path(temporary)/'bundle', **kwargs)
    else:
        contract = freeze_bundle(args.freeze, **kwargs)
    print(json.dumps({'mode': 'preview' if args.preview else 'frozen', 'native_started': False,
                      'owner_started': False, 'campaign_id': contract['campaign_id'],
                      'content': contract['content'], 'candidate_count': len(contract['evidence_contract']['variants'])}))


if __name__ == '__main__':
    main()
