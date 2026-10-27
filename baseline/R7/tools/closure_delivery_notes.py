"""Generate C4 human notes and source diff from the sealed scientific phases."""
from pathlib import Path
import argparse
import difflib
import hashlib
import json
import platform
import re
import sys
import time

from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json

REPAIR = Path('repair/closure_20261024_r1')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def generate(root):
    root = Path(root).resolve(); repair = root / REPAIR
    budget = ClosureBudget(repair); budget.active('C4')
    phases = budget.phases()
    if any(phases[p]['status'] == 'active' for p in ('C0', 'C1', 'C2', 'C3')):
        raise ValueError('Scientific phases must already be terminal')
    outputs = repair / 'diff'; outputs.mkdir(exist_ok=True)
    history = repair / 'history/source'
    names = set()
    for directory in ('src', 'tools', 'tests', 'docs', 'flow', 'verification', 'config'):
        for base in (root, history):
            names.update(p.relative_to(base).as_posix() for p in (base / directory).rglob('*')
                         if p.is_file() and '__pycache__' not in p.parts and not any(x.startswith('.tmp') for x in p.parts))
    changes, patch = [], []
    for name in sorted(names):
        old, new = history / name, root / name
        before = sha(old) if old.is_file() else None
        after = sha(new) if new.is_file() else None
        if before == after: continue
        row = {'path': name, 'historical_sha256': before, 'current_sha256': after,
               'change': 'modified' if before and after else 'added' if after else 'deleted'}
        changes.append(row)
        try:
            old_text = old.read_text(encoding='utf-8').splitlines(keepends=True) if before else []
            new_text = new.read_text(encoding='utf-8').splitlines(keepends=True) if after else []
            patch.extend(difflib.unified_diff(old_text, new_text, fromfile='historical/' + name, tofile='closure/' + name))
        except UnicodeError:
            row['diff'] = 'binary; exact hashes listed'
    (outputs / 'implementation.patch').write_text(''.join(patch), encoding='utf-8')
    atomic_json(outputs / 'implementation_changes.json', {
        'schema': 'closure_implementation_changes_v1', 'observed_utc': time.time(),
        'historical_source': (REPAIR / 'history/source').as_posix(), 'changes': changes,
        'original_parent_modified': False, 'patch_sha256': sha(outputs / 'implementation.patch')})
    costs = {p: {key: row[key] for key in ('started_utc', 'ended_utc', 'status', 'measured_elapsed_s',
                                         'charged_s', 'conservative_tail_charge_s')}
             for p, row in phases.items() if p != 'C4'}
    native = [r for r in budget.events() if r.get('event') == 'native_terminal']
    accounting = {'schema': 'closure_scientific_costs_v1', 'historical_v1_closed_s': 30976.91962146759,
                  'scientific_phases': costs, 'scientific_phase_charged_s': sum(x['charged_s'] for x in costs.values()),
                  'new_conditional_campaign_charged_s': 0, 'C4_status': 'active_at_payload_composition',
                  'final_C4_cost_authority': 'delivery/publication.json and delivery/publication_ledger.jsonl outside payload',
                  'C4_tail_charge_s': 60, 'native_events': native, 'native_cost_is_nested_not_added': True}
    atomic_json(repair / 'results/cost_summary.json', accounting)
    atomic_json(repair / 'results/delivery_environment.json', {
        'python': sys.version, 'platform': platform.platform(), 'python_utf8_mode': sys.flags.utf8_mode,
        'required_text_encoding': 'UTF-8; Windows uses PYTHONUTF8=1', 'standard_library_only_offline_entry': True,
        'native_tools_executed_in_C4': False, 'technology_preparation': '10 exact-hash files, supplied by --technology-root',
        'historical_open_source_runtime': 'exact receipt-referenced Verilator bytes included, not executed by offline validation',
        'commercial_binaries_and_license_files_in_payload': False})
    draft = (repair / 'docs/CLOSURE_DECISION_REPORT_DRAFT.md').read_text(encoding='utf-8')
    acceptance = (repair / 'docs/C2_VALIDATION_SUMMARY.md').read_text(encoding='utf-8')
    draft = draft.split('## 9. Taskpack')[0]
    draft = draft.replace('（草稿）', '').replace('{{C2_VALIDATION_SUMMARY}}', acceptance)
    draft = draft.replace('../tests/reproduce_fixed_F/receipt.json',
                          '../tests/reproduce_fixed_F_budget_revision_001/receipt.json')
    draft = re.sub(r'^草稿事实截点：.*$', '历史事实与本轮测量均以所链接回执为依据；最终发布状态由包外 sidecar 确定。', draft, flags=re.M)
    draft = draft.replace('本草稿阶段的整体结论为“历史结果可解释、软件问题已部分修复、物理模型仍阻塞；最终闭包/发布待实际完成”。',
        '软件修复已通过实际离线验收；历史研究仍因物理模型资格未确认而为 evidence_incomplete。发布和证据集合的结果由包外 sidecar 分别记录。')
    draft = draft.replace('## 7. 当前软件验证与尚待验收', '## 7. 软件验证与六类验收')
    draft = re.sub(r'三组分别保留实际命令、日志与声明范围.*?\n\n',
        '各组分别保留实际命令、日志与声明范围，下面给出其余验收结果。\n\n', draft, flags=re.S)
    draft = draft.replace('| 新C2 | 待实际终值 | 上限3600 s；软件/解析成本归此 |',
        f"| 新C2 | {costs['C2']['charged_s']:.6f} | 软件修复与离线验收；已关闭 |")
    draft = draft.replace('| 新C3 | 待决策/实际终值 | 上限7200 s；不得预填已通过 |',
        f"| 新C3 | {costs['C3']['charged_s']:.6f} | 不需新增原生验证；物理模型仍 unresolved |")
    draft = draft.replace('优先完成独立状态/闭包/复现入口与C4可复查交付；', '本轮完成独立状态/闭包/复现入口，并在C4形成可复查交付；')
    rows = ['| 阶段 | 状态 | 实测/计入秒数 |', '|---|---|---:|']
    rows += [f"| {p} | {r['status']} | {r['measured_elapsed_s']:.3f} / {r['charged_s']:.3f} |" for p, r in costs.items()]
    rows += ['| C4 | payload 组成时进行中 | 最终实测值与另计 60 秒保守尾部成本见包外 publication.json |']
    note = ('\n\n## 封存阶段与最终发布口径\n\n' + '\n'.join(rows) +
            '\n\n本报告属于 immutable payload。最终发布结果以包外 `publication.json`、已关闭的 '
            '`publication_ledger.jsonl` 和只读 delivery 检查结果为准；不将未发生的尾部工作写成实测。'
            '\n\n可直接运行的离线入口（先将 payload 解压至任意新目录，并准备精确匹配的 technology root）：\n\n'
            '```bash\nPYTHONPATH=/new/unpacked/src python -m genus_random audit-export '
            '--bundle /new/delivery --technology-root /prepared/tutorial_genus '
            '--scope delivery --offline --out /new/validation\n```\n\n'
            '退出码 2 表示研究必需门槛未完成（本轮为 PLE），不能被包装为全面通过；'
            '`artifact_closure_valid=true` 和 `delivery_status=published` 可与该研究阻塞并存。'
            '固定配置复现的准备 schema 与真实入口见 `docs/REPRODUCE_FIXED.md`；当前 unresolved 模型会被该入口拒绝。\n')
    (repair / 'docs/CLOSURE_REPORT.md').write_text(draft + note, encoding='utf-8')
    return {'changes': len(changes), 'report': (REPAIR / 'docs/CLOSURE_REPORT.md').as_posix(),
            'scientific_charged_s': accounting['scientific_phase_charged_s']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--root', default='.')
    args = parser.parse_args(); print(json.dumps(generate(args.root), ensure_ascii=False))
