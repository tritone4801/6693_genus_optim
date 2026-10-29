#!/usr/bin/env python3
"""Build the finite R9 same-state action domain. Does not launch native tools."""
import argparse
import hashlib
import itertools
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()

def build_catalog(root=ROOT):
    recipes = json.loads((root / 'config/recipes.json').read_text())['recipes']
    if {row.get('recipe_id') for row in recipes} != {'MMM', 'MME', 'HHE'} or len(recipes) != 3:
        raise ValueError('R9 requires exactly MMM, MME and HHE recipes')
    for row in recipes:
        body = {key: value for key, value in row.items() if key != 'recipe_sha256'}
        if hashlib.sha256(canonical(body)).hexdigest() != row.get('recipe_sha256'):
            raise ValueError('Recipe bytes changed without a matching identity')
    defaults = dict(t1_add='native', w_add='native', boolean='native', w_read='indexed', w_schedule='original')
    names = {}
    for path in sorted((root / 'config/candidates').glob('*.json')):
        spec = json.loads(path.read_text())
        full = {**defaults, **spec['transforms']}
        if full['w_schedule'] == 'original':
            names[canonical(full)] = spec['candidate_id']
    variants = []
    for t, w, b, d in itertools.product((0, 1), repeat=4):
        full = dict(t1_add=('native', 'balanced')[t], w_add=('native', 'balanced')[w],
                    boolean=('native', 'factored')[b], w_read=('indexed', 'decoded')[d], w_schedule='original')
        name = names.get(canonical(full), f'combo_t{t}_w{w}_b{b}_d{d}')
        variants.append({'candidate_id': name, 'transforms': full, 'features': [t, w, b, d]})
    actions = []
    for variant in variants:
        for recipe in recipes:
            actions.append({'action_id': variant['candidate_id'] + '__' + recipe['recipe_id'],
                            'variant_id': variant['candidate_id'], 'recipe_id': recipe['recipe_id'],
                            'recipe_sha256': recipe['recipe_sha256'], 'features': variant['features']})
    payload = {'schema': 'r9_offline_action_catalog_v1', 'native_authorization': False,
               'variants': variants, 'actions': actions,
               'excluded_queue_candidates': ['queue', 'queue_balanced'],
               'shared_initial_actions': ['original__MMM', 'original__MME', 'original__HHE'],
               'screen_order': json.loads((root / 'config/campaign_plan.json').read_text())['screening']['ordered_candidates']}
    payload['catalog_sha256'] = hashlib.sha256(canonical(payload)).hexdigest()
    return payload


def build_r9_1_catalog(root=ROOT, qualification_table=None):
    """Describe separate state-changing actions without granting native admission."""
    legacy = build_catalog(root)
    spec = importlib.util.spec_from_file_location('r9_catalog_generator', root / 'rtl_tools/generate.py')
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    variants = []
    for row in legacy['variants']:
        variants.append(dict(row, features=row['features'] + [0], proof_scope='same_state'))
    for name in ('rotate16', 'queue', 'queue_balanced'):
        normalized = gen.normalize_spec(json.loads((root / 'config/candidates' / (name + '.json')).read_text()))
        opts = normalized['transforms']
        variants.append({'candidate_id': name, 'transforms': opts,
                         'features': [int(opts['t1_add'] == 'balanced'), int(opts['w_add'] == 'balanced'),
                                      int(opts['boolean'] == 'factored'), 0,
                                      1 if opts['w_schedule'] == 'rotate16' else 2],
                         'proof_scope': 'full_top_sequential'})
    generator_hash = hashlib.sha256((root / 'rtl_tools/generate.py').read_bytes()).hexdigest()
    qualifications = {}
    if qualification_table is not None:
        if qualification_table.get('schema') != 'r9_1_local_qualification_table_v1':
            raise ValueError('Unknown local qualification schema')
        if qualification_table.get('generator_sha256') != generator_hash:
            raise ValueError('Local qualification invalidated by generator change')
        qualifications = {row['candidate_id']: row for row in qualification_table['candidates']}
        for reference in qualification_table['reports']:
            path = root / reference['path']
            if hashlib.sha256(path.read_bytes()).hexdigest() != reference['sha256']:
                raise ValueError('Local qualification report changed')
        refs = {r['role']: root / r['path'] for r in qualification_table['reports']}
        if set(refs) != {'full_regression', 'rotate16_regression'} or len(qualification_table['reports']) != 2:
            raise ValueError('Qualification needs two distinct regression roles')
        recomputed = build_local_qualification_table(root, refs['full_regression'], refs['rotate16_regression'])
        if recomputed != qualification_table:
            raise ValueError('Qualification table differs from actual regression evidence')
    for row in variants:
        normalized = gen.normalize_spec({'candidate_id': row['candidate_id'], 'transforms': row['transforms']})
        row['spec_sha256'] = gen.sha256(gen.canonical(normalized))
        row['qualification'] = {'described': True, 'locally_checked': False,
                                'native_proof_qualified': False, 'admitted': False}
        local = qualifications.get(row['candidate_id'])
        if local is not None:
            if local['spec_sha256'] != row['spec_sha256']:
                raise ValueError('Qualification candidate specification mismatch')
            row['qualification']['locally_checked'] = local['locally_checked'] is True
    recipes = json.loads((root / 'config/recipes.json').read_text())['recipes']
    actions = [{'action_id': v['candidate_id'] + '__' + r['recipe_id'],
                'variant_id': v['candidate_id'], 'recipe_id': r['recipe_id'],
                'recipe_sha256': r['recipe_sha256'], 'features': v['features'],
                'proof_scope': v['proof_scope']} for v in variants for r in recipes]
    payload = {'schema': 'r9_1_action_catalog_v2', 'native_authorization': False,
               'generator_sha256': generator_hash,
               'source_identity_producer_sha256': gen.sha256(gen.IDENTITY_PATH.read_bytes()),
               'golden_sources_sha256': gen._identity.source_manifest(root / 'golden')['sha256'],
               'variants': variants, 'actions': actions,
               'feature_semantics': ['t1_balanced', 'w_balanced', 'boolean_factored', 'w_decoded',
                                     'schedule_original_0_rotate16_1_queue_2'],
               'shared_initial_actions': legacy['shared_initial_actions'],
               'screen_order': ['bool_factored', 't1_balanced', 'w_balanced', 'w_decoded', 'rotate16', 'all_same_state'],
               'structural_extension_order': ['queue', 'queue_balanced'],
               'nominal_same_state_actions': 48, 'nominal_total_actions': len(actions),
               'qualification_table_sha256': None if qualification_table is None else hashlib.sha256(canonical(qualification_table)).hexdigest()}
    payload['catalog_sha256'] = hashlib.sha256(canonical(payload)).hexdigest()
    return payload


def build_local_qualification_table(root, full_report_path, rotate_report_path):
    """Consume actual simulation reports; this never qualifies native formal proof."""
    root = root.resolve()
    catalog = build_r9_1_catalog(root)
    spec = importlib.util.spec_from_file_location('r9_qualification_generator', root / 'rtl_tools/generate.py')
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    full = json.loads(full_report_path.read_text())
    rotate = json.loads(rotate_report_path.read_text())
    for report in (full, rotate):
        if report['status'] != 'pass' or report['generator_sha256'] != catalog['generator_sha256']:
            raise ValueError('Qualification requires passing current production generator regression')
        if report.get('identity_producer_sha256') != catalog['source_identity_producer_sha256']:
            raise ValueError('Source identity producer changed after simulation')
    if full.get('schema') != 'auto_vlsi.r9_1.rtl_simulation.v2' or not full.get('negative_control', {}).get('detected'):
        raise ValueError('Invalid full RTL regression evidence')
    if rotate.get('schema') != 'auto_vlsi_r9_1_rotate16_production_simulation_v1':
        raise ValueError('Prototype evidence cannot qualify production integration')
    if (not rotate.get('boundary_negative_detected') or
            rotate.get('relation_regression', {}).get('status') != 'pass' or
            rotate.get('standard_regression', {}).get('status') != 'pass'):
        raise ValueError('Missing rotate16 relational/boundary checks')
    if full.get('source_sha256') != gen.SOURCE_HASHES or rotate.get('golden_sources_sha256') != gen.SOURCE_HASHES:
        raise ValueError('Regression golden identity mismatch')
    original = gen.load_golden(root / 'golden')
    rows = []
    for variant in catalog['variants']:
        expected = gen.transform(original, variant['transforms'])
        expected_hashes = {f'sources/{name}': gen.sha256(text.encode()) for name, text in expected.items()}
        matching = [r for r in full['results'] if r['spec']['transforms'] == variant['transforms']]
        checked = any(r['status'] == 'pass' and r['candidate_sha256'] == expected_hashes for r in matching)
        if variant['candidate_id'] == 'rotate16':
            checked = checked and rotate['candidate_sha256'] == expected_hashes and rotate['spec_sha256'] == variant['spec_sha256']
        rows.append({'candidate_id': variant['candidate_id'], 'spec_sha256': variant['spec_sha256'],
                     'described': True, 'locally_checked': checked,
                     'native_proof_qualified': False, 'admitted': False})
    refs = [{'role': role, 'path': path.resolve().relative_to(root).as_posix(),
             'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            for role, path in [('full_regression', full_report_path), ('rotate16_regression', rotate_report_path)]]
    return {'schema': 'r9_1_local_qualification_table_v1',
            'generator_sha256': catalog['generator_sha256'],
            'identity_producer_sha256': catalog['source_identity_producer_sha256'],
            'reports': refs, 'candidates': rows}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--schema', choices=['legacy', 'r9_1'], default='r9_1')
    parser.add_argument('--qualifications', type=Path)
    parser.add_argument('--local-regression', type=Path)
    parser.add_argument('--rotate16-regression', type=Path)
    parser.add_argument('--qualification-output', type=Path)
    args = parser.parse_args()
    if args.schema == 'legacy' and args.qualifications:
        parser.error('legacy catalog does not consume R9.1 qualifications')
    qualifications = json.loads(args.qualifications.read_text()) if args.qualifications else None
    if any((args.local_regression, args.rotate16_regression, args.qualification_output)):
        if args.schema != 'r9_1' or qualifications is not None or not all((args.local_regression, args.rotate16_regression, args.qualification_output)):
            parser.error('supply all three regression/qualification output options for R9.1 only')
        qualifications = build_local_qualification_table(ROOT, args.local_regression, args.rotate16_regression)
        with args.qualification_output.open('x') as stream:
            json.dump(qualifications, stream, indent=2); stream.write('\n')
    payload = build_catalog() if args.schema == 'legacy' else build_r9_1_catalog(
        qualification_table=qualifications)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream:
        json.dump(payload, stream, indent=2); stream.write('\n')
    print(json.dumps({'catalog': str(args.output), 'variants': len(payload['variants']),
                      'actions': len(payload['actions']), 'native_launches': 0}))

if __name__ == '__main__':
    main()
