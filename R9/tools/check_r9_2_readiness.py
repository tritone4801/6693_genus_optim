#!/usr/bin/env python3
"""Check saved R9.2 local readiness without contacting a host or granting admission."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import os
import sys

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools'),str(ROOT/'runtime/src')]
PROTOCOL='SHA256_ASAP7_R9_2_EPOCH1_20261029'
CANDIDATES=('original','combo_t1_w0_b1_d1','round_csa_t1','round_csa_fused',
            'wrapper_flat','wrapper_banked','wrapper_onehot',
            'round_fused_wrapper_banked','round_fused_wrapper_onehot')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def check(root=ROOT):
    root=Path(root).resolve()
    checks={};errors={}
    def run(name,action):
        try:
            action();checks[name]=True
        except (ValueError,KeyError,TypeError,OSError,ImportError,AssertionError) as error:
            checks[name]=False;errors[name]=str(error) or type(error).__name__
    def specs():
        from rtl_tools.generate import normalize_spec,load_golden,transform
        paths=sorted((root/'config/r9_2_candidates').glob('*.json'))
        values=[normalize_spec(load(p)) for p in paths]
        if len(values)!=9 or {v['candidate_id'] for v in values}!=set(CANDIDATES):
            raise ValueError('Exactly the nine declared production candidates are required')
        for value in values:
            if value['transforms']['w_schedule']!='original':
                raise ValueError('Structural schedules are outside the production lane')
        golden=load_golden(root/'golden')
        original=next(v for v in values if v['candidate_id']=='original')
        if transform(golden,original['transforms'])!=golden:
            raise ValueError('Original default transforms must preserve source bytes')
    run('pinned_golden_and_nine_specs',specs)
    def qualification():
        from build_r9_2_catalog import build_r9_2_catalog
        q=load(root/'config/candidate_qualifications_r9_2.json')
        actual=build_r9_2_catalog(root,qualification_table=q)
        saved=load(root/'config/action_catalog_r9_2.json')
        if actual!=saved:raise ValueError('Saved catalog differs from replayed local evidence')
        if len(saved['variants'])!=9 or len(saved['actions'])!=27:
            raise ValueError('The declared production domain is 9 RTL by 3 recipes')
        for value in saved['variants']:
            flags=value['qualification']
            if flags.get('locally_checked') is not True or flags.get('native_proof_qualified') is not False:
                raise ValueError('Local qualification missing or mislabeled as native proof')
    run('actual_local_qualification_and_catalog',qualification)
    def software():
        value=load(root/'evidence/r9_2_local/software_validation_final.json')
        if (value.get('status')!='pass' or value.get('returncode')!=0
            or value.get('failures')!=0 or value.get('errors')!=0 or value.get('skipped')!=0
            or not isinstance(value.get('tests_run'),int) or value['tests_run']<=0):
            raise ValueError('Actual complete focused software suite must pass without skips')
        expected=sorted([*root.glob('tests/test_*.py'),*root.glob('analysis/tests/test_*.py')])
        refs=value['test_sources']
        if [row['path'] for row in refs]!=[p.relative_to(root).as_posix() for p in expected]:
            raise ValueError('Software validation source scope differs from current suites')
        for row in refs+[value['log']]:
            path=(root/row['path']).resolve()
            if not path.is_relative_to(root):raise ValueError('Software evidence escapes project')
            raw=path.read_bytes()
            if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:
                raise ValueError('Software evidence changed: '+row['path'])
    run('actual_current_software_validation',software)
    def budget():
        from genus_random.closure_budget import phase_specs,recovery_clock
        from genus_random.native_admission import FIXED_OWNER_POLICIES
        raw=(root/'config/r9_2_budget.json').read_bytes();value=json.loads(raw)
        if value['protocol_id']!=PROTOCOL or value['owner_id']!='R9_2_EPOCH1':
            raise ValueError('Wrong new independent owner/protocol')
        if recovery_clock(value) is not None or value['total_wall_cap_s']!=28800:
            raise ValueError('R9.2 needs a fresh bounded clock without recovery inheritance')
        phase_specs(value)
        if FIXED_OWNER_POLICIES.get(PROTOCOL)!=hashlib.sha256(raw).hexdigest():
            raise ValueError('Runtime does not bind the exact new budget bytes')
        policy=hashlib.sha256((root/'config/r9_2_policy_epoch1.json').read_bytes()).hexdigest()
        if value['source_contract_bindings']['execution_policy_sha256']!=policy:
            raise ValueError('Budget execution-policy binding changed')
    run('independent_budget_and_exact_registration',budget)
    def historical_roots():
        declared=set(load(root/'control/r9_2_development/managed_roots.json'))
        historical=set(load(root/'control/development/managed_roots_epoch2.json'))
        historical.update(load(root/'physical/control/managed_roots.json'))
        required='/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PROJECT_R9_2_EPOCH1_20261029'
        if not historical.issubset(declared) or required not in declared:
            raise ValueError('All historical main and physical roots plus the new root are required')
    run('all_historical_managed_roots_preserved',historical_roots)
    run('authorization_present',lambda:(root/'AUTHORIZATION_R9_2.md').read_text(encoding='utf-8'))
    return {'schema':'r9_2_local_readiness_v1','local_code_ready':all(checks.values()),
            'checks':checks,'errors':errors,'native_execution_ready':False,
            'native_readiness_authority':'Fresh matching owner phase and locked native resource admission; this local checker grants neither.',
            'active_execution_profile':os.environ.get('R9_EXECUTION_PROFILE','r9_1'),
            'required_native_profile':'r9_2','native_launches':0,'remote_calls':0,
            'claim_boundary':'Local source and saved simulation readiness only; no Conformal, Genus, Innovus or PPA qualification.'}


if __name__=='__main__':
    result=check();print(json.dumps(result,ensure_ascii=False,sort_keys=True))
    raise SystemExit(0 if result['local_code_ready'] else 1)
