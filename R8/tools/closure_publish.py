"""Three ordered C4 steps; the sealed payload and ledgers are never rewritten."""
from pathlib import Path
import argparse
import json
import re
import shutil
import time
import zipfile
from genus_random.closure_budget import ClosureBudget
from genus_random.closure_export import prepare_export, audit_export, sha, MANIFEST, load
from genus_random.packaging import build_payload, write_publication
from genus_random.ledger import atomic_json

COMMIT_CONTEXT = None
LIVE_VALIDATION = None
R2_MODE = False


def failed_commit(error):
    """Terminal failure reporting never rewrites the payload or sealed ledger."""
    if COMMIT_CONTEXT is None: return
    root, bundle, deadline = COMMIT_CONTEXT
    failure = {'status': 'publication_failed', 'observed_utc': time.time(),
               'reserved_tail_deadline_utc': deadline, 'reason': str(error),
               'error_type': type(error).__name__, 'sealed_ledger_and_payload_unchanged': True}
    atomic_json(bundle / 'publication_failure.json', failure)
    sidecar_path = bundle / 'publication.json'
    if sidecar_path.is_file():
        previous = bundle / 'publication_candidate_before_failure.json'
        if not previous.exists(): shutil.copy2(sidecar_path, previous)
        sidecar = load(sidecar_path)
        sidecar['delivery_status'] = 'publication_failed'
        sidecar['statuses']['delivery_status'] = 'publication_failed'
        if sidecar['statuses'].get('overall_status') == 'complete':
            sidecar['statuses']['overall_status'] = 'evidence_incomplete'
        sidecar['failure'] = failure
        atomic_json(sidecar_path, sidecar)
    atomic_json(bundle / 'publication_complete.json', failure)
    atomic_json(root.parent / '6693_PROJECT/CLOSURE_CURRENT.json', {
        'schema': 'sha256_closure_current_v1', 'work_root': str(root),
        'delivery_status': 'publication_failed', 'failure': str(bundle / 'publication_failure.json'),
        'candidate_transport_is_not_a_published_delivery': True})


def main(argv=None):
    global COMMIT_CONTEXT, LIVE_VALIDATION, R2_MODE
    parser = argparse.ArgumentParser()
    parser.add_argument('step', choices=['stage', 'build', 'commit', 'publish','r2-publish','publish-v3'])
    parser.add_argument('--root', default='.')
    parser.add_argument('--tag', default='001')
    parser.add_argument('--repair',type=Path)
    parser.add_argument('--parent-bundle',type=Path)
    parser.add_argument('--technology-root',type=Path)
    parser.add_argument('--output-dir',type=Path)
    parser.add_argument('--current-pointer',type=Path)
    parser.add_argument('--status-paths',type=Path,help='JSON mapping storage/software/technology/fixed to actual repair-relative receipts')
    for name in ('science-context','readiness-claims','parent-commit','parent-promotion'):
        parser.add_argument('--'+name,type=Path)
    parser.add_argument('--child-spec',type=Path)
    args = parser.parse_args(argv)
    if args.step=='publish-v3':
        R2_MODE=True;COMMIT_CONTEXT=None
        if any(getattr(args,key) is None for key in ('repair','parent_bundle','technology_root','output_dir','current_pointer','status_paths')):
            raise ValueError('v3 requires explicit owner, parent, technology, status evidence, new output and pointer')
        from genus_random.advance_handoff import publish_and_continue
        kwargs=dict(root=args.root,repair_root=args.repair,parent_bundle=args.parent_bundle,
            technology_root=args.technology_root,output_dir=args.output_dir,current_pointer=args.current_pointer,
            status_paths=load(args.status_paths),science_context=args.science_context,readiness_claims=args.readiness_claims,
            parent_commit=args.parent_commit,parent_promotion=args.parent_promotion)
        result=publish_and_continue(kwargs,load(args.child_spec) if args.child_spec else None,authorized=True)
        print(json.dumps(result,ensure_ascii=False));return 0
    raise ValueError('Legacy publication execution is read-only; use the explicit v3 active publication owner')
    if args.step=='r2-publish':
        R2_MODE=True;COMMIT_CONTEXT=None
        if any(getattr(args,key) is None for key in ('repair','parent_bundle','technology_root','output_dir','current_pointer')):
            raise ValueError('R2 requires explicit repair, parent, technology, new output and authoritative pointer')
        from genus_random.recovery_publication import publish_recovery
        result=publish_recovery(args.root,repair_root=args.repair,parent_bundle=args.parent_bundle,
            technology_root=args.technology_root,output_dir=args.output_dir,current_pointer=args.current_pointer,
            status_paths=load(args.status_paths) if args.status_paths else None)
        print(json.dumps(result,ensure_ascii=False));return 0 if result['status']=='published' else 2
    if not args.tag.isalnum(): raise ValueError('Simple unique staging tag required')
    if args.step == 'publish':
        for step in ('stage', 'build', 'commit'):
            code = main([step, '--root', args.root, '--tag', args.tag])
            if code: return code
        return 0
    root = Path(args.root).resolve(); repair = root / 'repair/closure_20261024_r1'
    budget = ClosureBudget(repair); phase = budget.active('C4')
    work = root / 'publication_work' / args.tag
    stage = work / 'payload'; tech = work / 'technology'
    bundle = root / 'delivery'
    precommit_deadline = phase['original_deadline_utc'] - 60
    if budget.remaining('C4') < 60: raise ValueError('Publication reserve is not available')
    if args.step == 'stage':
        from closure_delivery_notes import generate
        notes = generate(root)
        prepared = prepare_export(root, stage)
        manifest = load(stage / MANIFEST)
        tech.mkdir(parents=True, exist_ok=False)
        for row in manifest['entries']:
            if row['status'] != 'external_dependency': continue
            source = root / row['path']
            if not source.is_file() or sha(source) != row['sha256']:
                raise ValueError('Explicit technology input missing or changed: ' + row['path'])
            target = tech / row['external_relative_path']
            target.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(source, target)
        started = time.time()
        result = audit_export(bundle=stage, technology_root=tech, scope='payload', offline=True, out=work / 'preflight')
        LIVE_VALIDATION = result if result.get('artifact_closure_valid') else None
        atomic_json(work / 'stage.json', {'prepared': prepared, 'notes': notes,
                    'artifact_closure_valid': result['artifact_closure_valid'], 'validation_exit_code': result['exit_code'],
                    'elapsed_s': time.time() - started})
        print(json.dumps({'step': 'stage', 'artifact_closure_valid': result['artifact_closure_valid'],
                          'exit_code': result['exit_code'], 'missing': result['missing'], 'contradictions': result['contradictions']}, ensure_ascii=False))
        return 0 if result['artifact_closure_valid'] else 2
    if args.step == 'build':
        preflight = load(work / 'preflight/audit.json')
        if not preflight.get('artifact_closure_valid'): raise ValueError('Dependency preflight is incomplete')
        payload = build_payload(stage, bundle / 'evidence_payload.zip', deadline_utc=precommit_deadline)
        atomic_json(work / 'payload.json', payload)
        started = time.time()
        result = audit_export(bundle=bundle / 'evidence_payload.zip', technology_root=tech,
                              scope='payload', offline=True, out=work / 'archive_validation',
                              validated_payload=LIVE_VALIDATION)
        LIVE_VALIDATION = result if result.get('artifact_closure_valid') else None
        elapsed = time.time() - started
        atomic_json(work / 'archive_check.json', {'elapsed_s': elapsed, 'artifact_closure_valid': result['artifact_closure_valid'],
                    'audit_sha256': sha(work / 'archive_validation/audit.json'), 'payload_sha256': payload['sha256']})
        print(json.dumps({'step': 'build', 'payload': payload, 'validation_elapsed_s': elapsed,
                          'artifact_closure_valid': result['artifact_closure_valid'], 'exit_code': result['exit_code']}))
        return 0 if result['artifact_closure_valid'] else 2
    payload = load(work / 'payload.json'); validation = load(work / 'archive_validation/audit.json')
    check = load(work / 'archive_check.json')
    if (not validation.get('artifact_closure_valid') or validation.get('contradictions')
            or check['audit_sha256'] != sha(work / 'archive_validation/audit.json')
            or payload['sha256'] != sha(bundle / 'evidence_payload.zip')):
        raise ValueError('Validated immutable payload is not ready for commit')
    # Never trust a JSON token from another process. The single-process publish
    # path retains the verified object; a separate commit re-establishes it.
    if LIVE_VALIDATION and LIVE_VALIDATION.get('payload_sha256') == payload['sha256']:
        validation = LIVE_VALIDATION
        (work / 'commit_preseal_validation').mkdir()
        atomic_json(work / 'commit_preseal_validation/audit.json', validation)
    else:
        validation = audit_export(bundle=bundle / 'evidence_payload.zip', technology_root=tech,
                                  scope='payload', offline=True, out=work / 'commit_preseal_validation')
    if not validation.get('artifact_closure_valid') or validation.get('contradictions'):
        raise ValueError('Current-process preseal dependency verification is incomplete')
    commit_validation_sha = sha(work / 'commit_preseal_validation/audit.json')
    probe_started = time.time()
    probe = audit_export(bundle=bundle / 'evidence_payload.zip', technology_root=tech,
                         scope='payload', offline=True, out=work / 'cached_tail_probe', validated_payload=validation)
    probe_elapsed = time.time() - probe_started
    atomic_json(work / 'cached_tail_probe_timing.json', {'elapsed_s': probe_elapsed,
                'maximum_admitted_probe_s': 45, 'separate_publication_tail_charge_s': 60})
    if not probe.get('artifact_closure_valid') or probe_elapsed >= 45:
        raise ValueError('Measured cached validation leaves insufficient final-commit margin; C4 remains open')
    budget.record('C4', {'event': 'payload_validated', 'payload_sha256': payload['sha256'],
                          'manifest_sha256': payload['manifest_sha256'],
                          'scientific_ledger_sha256': sha(repair / 'ledger.jsonl'),
                          'validation_report_sha256': commit_validation_sha,
                          'cached_validation_probe_elapsed_s': probe_elapsed})
    terminal = budget.finish('C4', 'sealed_for_final_commit', {'payload_sha256': payload['sha256'],
                            'scientific_ledger_sha256': sha(repair / 'ledger.jsonl')}, publication_commit=True)
    tail_deadline = min(terminal['ended_utc'] + 60, terminal['original_deadline_utc'])
    COMMIT_CONTEXT = (root, bundle, tail_deadline)
    sidecar = write_publication(bundle, payload, work_ledger=repair / 'ledger.jsonl',
                                publication_ledger=repair / 'publication_ledger.jsonl',
                                validation=validation, deadline_utc=tail_deadline)
    relocated = work / 'relocated_delivery'; relocated.mkdir()
    for name in ('evidence_payload.zip', 'publication_ledger.jsonl', 'publication.json'):
        shutil.copy2(bundle / name, relocated / name)
    final = audit_export(bundle=relocated, technology_root=tech, scope='delivery', offline=True,
                         out=work / 'delivery_validation', validated_payload=validation)
    if (not final.get('artifact_closure_valid') or final.get('delivery_status') != 'published'
            or time.time() >= tail_deadline):
        atomic_json(bundle / 'publication_failure.json', {'status': 'publication_failed', 'observed_utc': time.time(),
                    'tail_deadline_utc': tail_deadline, 'validation': final})
        raise ValueError('Readonly final delivery validation failed or exceeded the reserved tail')
    shutil.copy2(work / 'delivery_validation/audit.json', bundle / 'delivery_validation.json')
    report_text = (repair / 'docs/CLOSURE_REPORT.md').read_text(encoding='utf-8')
    report_text = re.sub(r'\[([^\]]+)\]\(\.\./([^)]+)\)',
                         lambda m: m[1] + '（`evidence_payload.zip:repair/closure_20261024_r1/' + m[2] + '`）', report_text)
    (bundle / 'DECISION_REPORT_ZH.md').write_text(report_text, encoding='utf-8')
    phases = budget.phases()
    closure_charged = sum(p['charged_s'] for name, p in phases.items() if name.startswith('C'))
    readme = ('# SHA256 / ASAP7 精简决策包\n\n'
              '软件修复及完整阻塞证据已发布；PLE 模型仍 unresolved，历史研究为 evidence_incomplete。\n\n'
              '先读 DECISION_REPORT_ZH.md。规范交付是 evidence_payload.zip + publication_ledger.jsonl + publication.json。'
              'delivery_validation.json 是完整集合在新目录的只读验证结果。退出码 2 准确表示未完成物理资格，'
              '并非把科学研究宣称为全部通过。\n\n'
              f'旧 V1 最终成本：30976.919621 s。本轮 closure 计入成本：{closure_charged:.6f} s，'
              f'其中 C4 实测至验证：{terminal["measured_elapsed_s"]:.6f} s，另计60 s保守尾部；子任务不重复相加。\n\n'
              '两次新 load/tiny probes 合计原生 wall 63.687220 s；无新完整综合/LEC/功能仿真/随机campaign。'
              '历史最优相对 MMM 改善约0.03469%，仍受未确认物理模型限制。\n\n'
              '离线入口与十个外部technology输入的准备说明见 payload/CLOSURE_README.md 和 evidence_manifest.json。\n')
    (bundle / 'README_ZH.md').write_text(readme, encoding='utf-8')
    transport = root / 'SHA256_ASAP7_CLOSURE_DECISION_20261024_R1.zip'
    if transport.exists(): raise ValueError('Transport archive already exists')
    with zipfile.ZipFile(transport, 'x', compression=zipfile.ZIP_STORED) as stream:
        for name in ('README_ZH.md', 'DECISION_REPORT_ZH.md', 'evidence_payload.zip',
                     'publication_ledger.jsonl', 'publication.json', 'delivery_validation.json'):
            if time.time() >= tail_deadline: raise ValueError('Final transport assembly exhausted reserved tail')
            stream.write(bundle / name, name)
    brief = root / 'SHA256_ASAP7_CLOSURE_BRIEF_20261024_R1.zip'
    brief_note = ('# 决策精简包\n\n本包提供报告、关键表格、图、资格与发布记录，供下一步决策。'
                  '它是完整交付的摘录，不是可独立验证全部原始结论的替代品。\n\n'
                  f'完整交付：{transport.name}\n\n规范 payload SHA-256：{payload["sha256"]}\n\n'
                  '当前结论：软件修复交付完成，PLE unresolved；先解决Genus层映射语法/配套技术文件，再决定是否需要新模型和新搜索。\n')
    with zipfile.ZipFile(brief, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as stream:
        stream.writestr('README_ZH.md', brief_note)
        for name in ('DECISION_REPORT_ZH.md', 'publication.json', 'publication_ledger.jsonl', 'delivery_validation.json'):
            stream.write(bundle / name, name)
        for name in ('cost_summary.json', 'research_summary.json', 'seed_results.csv', 'historical_v1_trials.csv',
                     'diversity.json', 'winner_minus_MMM_cell_inventory.csv', 'best.json',
                     'historical_search_model_unqualified.png', 'historical_search_model_unqualified.svg'):
            stream.write(repair / 'results' / name, 'results/' + name)
        for name in ('technology_qualification.json', 'effective_layer_map.tsv', 'PLE_QUALIFICATION.md'):
            stream.write(repair / 'qualification' / name, 'qualification/' + name)
    if time.time() >= tail_deadline: raise ValueError('Decision brief assembly exceeded the reserved tail')
    pointer = {'schema': 'sha256_closure_current_v1', 'work_root': str(root), 'decision_bundle': str(transport),
               'decision_brief': str(brief),
               'report': str(bundle / 'DECISION_REPORT_ZH.md'), 'publication': str(bundle / 'publication.json'),
               'delivery_status': 'published', 'historical_study_status': final['statuses']['historical_study_status'],
               'overall_status': final['statuses']['overall_status'], 'closure_charged_s': closure_charged}
    atomic_json(root.parent / '6693_PROJECT/CLOSURE_CURRENT.json', pointer)
    ended = time.time()
    completion = {'status': 'published' if ended <= tail_deadline else 'publication_failed',
                  'final_commit_ended_utc': ended, 'reserved_tail_deadline_utc': tail_deadline,
                  'actual_tail_elapsed_s': ended - terminal['ended_utc'], 'reserved_tail_charge_s': 60,
                  'transport_path': str(transport), 'transport_bytes': transport.stat().st_size,
                  'brief_path': str(brief), 'brief_bytes': brief.stat().st_size,
                  'delivery_validation_exit_code': final['exit_code'], 'closure_charged_s': closure_charged,
                  'publication_ledger_not_modified_after_seal': True, 'payload_not_repacked_after_seal': True}
    atomic_json(bundle / 'publication_complete.json', completion)
    if time.time() >= tail_deadline:
        raise ValueError('Final output writes exceeded the conservative tail; delivery is failed')
    print(json.dumps(completion, ensure_ascii=False))
    return 0 if completion['status'] == 'published' else 2


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        if not R2_MODE:failed_commit(error)
        raise
