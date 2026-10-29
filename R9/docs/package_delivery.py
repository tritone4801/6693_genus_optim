#!/usr/bin/env python3
"""Plan or create a private R9 delivery; never run EDA or infer scientific success."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import zipfile

R9 = Path(__file__).resolve().parents[1]
REPOSITORY = R9.parent
CACHE_DIRS = {'.git', '__pycache__', '.pytest_cache', '.venv', 'node_modules'}
EXCLUDED_ROOTS = {
    'R9/work/tooling': 'rebuildable local tool installation',
    'R9/work/test_tmp': 'temporary software-test workspace',
    'R9/docs/presentation_package/.build': 'rebuildable presentation drafts and previews',
    'R9/docs/proposal_package/tmp': 'rebuildable proposal page renders',
    'R9/docs/report_package/tmp': 'rebuildable report page renders',
    'R9/physical/course_flow_source': 'restricted reference checkout; exact source commit retained in physical/source_references.json',
    'R9/physical/course_design_source': 'restricted reference checkout; exact source commit retained in physical/source_references.json',
}
PROTECTED_SUFFIXES = {'.lib', '.lef', '.tch', '.oa', '.gds', '.oas', '.qrc'}
TOOL_SUFFIXES = {'.exe', '.dll', '.so', '.a', '.o', '.pyd'}
EXTERNAL_REQUIREMENTS = [
    'Authorized Columbia access using the current connection authority and this project host authorization',
    'Cadence tools and licenses, with actual builds bound by the saved experiment',
    'Authorized remote ASAP7 technology inputs; protected PDK files are not bundled',
    'Pinned restricted course reference checkouts when reviewing source provenance; the adapted physical implementation is included',
    'Saved-evidence replay uses a new derived snapshot and the owner-bound original-root lookup; native receipt paths are never rewritten. Native reexecution requires new admission and licensed inputs.',
    'Reinstallation of excluded development tools and Python/Node dependencies from documented entrypoints',
]


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def reparse(path):
    value = path.lstat()
    return path.is_symlink() or bool(getattr(value, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def exclusion(relative, is_dir):
    parts = relative.parts
    name = relative.name
    if any(part in CACHE_DIRS for part in parts):
        return 'version-control metadata or rebuildable cache'
    if any(part in {'.ssh', '.aws', '.gnupg'} for part in parts):
        return 'private authentication/configuration directory'
    text = relative.as_posix()
    for root, reason in EXCLUDED_ROOTS.items():
        if text == root or text.startswith(root + '/'):
            return reason
    if not is_dir:
        if name in {'Thumbs.db', '.DS_Store'} or name.endswith(('.pyc', '.pyo')):
            return 'rebuildable operating-system/Python cache'
        suffixes = [suffix.lower() for suffix in relative.suffixes]
        if any(suffix in PROTECTED_SUFFIXES for suffix in suffixes):
            return 'protected technology/library binary or source; keep external binding'
        if relative.suffix.lower() in TOOL_SUFFIXES:
            return 'compiled tool or rebuildable object'
        if name in {'id_rsa', 'id_ed25519', 'id_ecdsa', 'credentials', 'credentials.json'}:
            return 'private credential material'
    return None


def enumerate_tree(source, destination_prefix):
    included, omitted = [], []
    for current, directories, names in os.walk(source, followlinks=False):
        base = Path(current)
        for name in list(directories):
            path = base / name
            relative = path.relative_to(source)
            reason = 'reparse point; target is not followed' if reparse(path) else exclusion(relative, True)
            if reason:
                directories.remove(name)
                omitted.append({'path': (destination_prefix / relative).as_posix(), 'kind': 'directory', 'reason': reason})
        for name in names:
            path = base / name
            relative = path.relative_to(source)
            reason = 'reparse point; target is not followed' if reparse(path) else exclusion(relative, False)
            if reason:
                omitted.append({'path': (destination_prefix / relative).as_posix(), 'kind': 'file', 'reason': reason})
                continue
            info = path.stat()
            included.append({'source': str(path), 'path': (destination_prefix / relative).as_posix(),
                             'bytes': info.st_size, 'mtime_ns': info.st_mtime_ns})
    return included, omitted


def require_closed_main(state):
    contract = load(R9 / state['contract_path'])
    owner_id = contract['owner_id']
    owner = R9 / 'control' / ('owner_' + owner_id.lower())
    terminal_path = owner / 'keeper_return.json'
    if not terminal_path.is_file():
        raise ValueError('Main owner is not closed; only dry planning is allowed now.')
    terminal = load(terminal_path)
    if terminal.get('status') != 'closed' or not terminal.get('ended_utc'):
        raise ValueError('Main owner terminal record is unresolved.')
    if any(phase.get('status') == 'active' for phase in terminal.get('phases', {}).values()):
        raise ValueError('Main owner still records an active phase.')
    return {'path': str(terminal_path.relative_to(REPOSITORY)), 'status': terminal['status'],
            'ended_utc': terminal['ended_utc']}


def require_physical_disposition(path):
    if path is None:
        raise ValueError('Provide the actual final physical disposition with --physical-disposition.')
    path = path.resolve()
    if not path.is_relative_to(R9 / 'physical'):
        raise ValueError('Physical disposition must be an actual saved record under R9/physical.')
    value = load(path)
    # This is an artifact-packaging guard, not a physical-science validator.
    if value.get('terminal') is not True or value.get('unresolved_operations') != []:
        raise ValueError('Physical disposition must record terminal=true and unresolved_operations=[].')
    if not value.get('status') or not value.get('basis'):
        raise ValueError('Physical disposition must explain its actual status and evidence basis.')
    return {'path': str(path.relative_to(REPOSITORY)), 'status': value['status'], 'basis': value['basis']}


def build_plan():
    state = load(R9 / 'PROJECT_STATE.json')
    guidance = Path(state['guidance_root']).resolve()
    if not guidance.is_dir():
        raise ValueError('Pinned guidance directory is unavailable: ' + str(guidance))
    files, excluded = enumerate_tree(REPOSITORY, Path('project'))
    guidance_files, guidance_excluded = enumerate_tree(guidance, Path('guidance'))
    files += guidance_files
    excluded += guidance_excluded
    counts = Counter()
    sizes = Counter()
    for entry in files:
        parts = Path(entry['path']).parts
        group = '/'.join(parts[:2])
        counts[group] += 1
        sizes[group] += entry['bytes']
    return {'schema': 'r9_1_private_delivery_plan_v1',
            'planned_at_utc': datetime.now(timezone.utc).isoformat(),
            'mode': 'dry_plan', 'source_root': str(REPOSITORY), 'guidance_root': str(guidance),
            'project_status_observed': state, 'scientific_completion_claim': False,
            'native_launches': 0, 'uploads': 0, 'file_count': len(files),
            'total_bytes': sum(row['bytes'] for row in files),
            'groups': [{'path': key, 'files': counts[key], 'bytes': sizes[key]} for key in sorted(counts)],
            'files': sorted(files, key=lambda row: row['path']), 'excluded': excluded,
            'external_requirements': EXTERNAL_REQUIREMENTS,
            'fully_standalone_replay': False, 'scope': 'Private local source and saved-evidence delivery; no checksum audit or new scientific validation.'}


def write_new_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def create(plan, destination, physical_disposition, archive):
    destination = destination.resolve()
    if destination == REPOSITORY or destination.is_relative_to(REPOSITORY):
        raise ValueError('Destination must be a new sibling directory outside the source repository.')
    if destination.parent != REPOSITORY.parent:
        raise ValueError('Destination must be a sibling of the source repository in the authorized workspace.')
    archive_path = destination.with_suffix(destination.suffix + '.zip')
    if destination.exists() or (archive and archive_path.exists()):
        raise FileExistsError('Previous package/archive exists; choose a new versioned name.')
    main = require_closed_main(plan['project_status_observed'])
    physical = require_physical_disposition(physical_disposition)
    destination.mkdir()
    write_new_json(destination / 'PACKAGE_IN_PROGRESS.json', {'started_at_utc': datetime.now(timezone.utc).isoformat(),
                   'planned_files': plan['file_count'], 'main': main, 'physical': physical})
    for entry in plan['files']:
        source = Path(entry['source'])
        current = source.stat()
        if current.st_size != entry['bytes'] or current.st_mtime_ns != entry['mtime_ns']:
            raise RuntimeError('Source changed after plan; preserve this incomplete destination and use a new version: ' + str(source))
        target = destination / entry['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        after = source.stat()
        if target.stat().st_size != entry['bytes'] or after.st_mtime_ns != entry['mtime_ns']:
            raise RuntimeError('Source changed during copy or copied size differs: ' + str(source))
    plan.update(mode='created', created_at_utc=datetime.now(timezone.utc).isoformat(),
                package_path=str(destination), main_owner=main, physical_disposition=physical,
                copied_file_count=plan['file_count'])
    write_new_json(destination / 'PACKAGE_CONTENTS.json', plan)
    readme = ('# Private R9.1 source and evidence package\n\n'
              'Read project/R9/docs/README.md, then project/R9/PROJECT_STATE.json, '
              'project/R9/docs/PRIVATE_PACKAGE_INDEX.md and the actual final report. The supplied instructions are in guidance/.\n\n'
              'This package preserves the original repository layout under project/, including R8 and R7 dependencies. '
              'The historical qualification failure, recovery authorization, actual native evidence and costs are retained. '
              'Package creation is not proof of scientific success; the actual completion result and limitations control all claims.\n\n'
              'This is private course material. It is not a course submission or public release. '
              'PACKAGE_CONTENTS.json lists copied inputs, intentional exclusions and external replay requirements. '
              'Original absolute-path bindings are preserved, not rewritten.\n')
    (destination / 'README.md').write_text(readme, encoding='utf-8')
    (destination / 'PACKAGE_IN_PROGRESS.json').unlink()
    if archive:
        with zipfile.ZipFile(archive_path, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as bundle:
            for path in sorted(destination.rglob('*')):
                if path.is_file():
                    bundle.write(path, (Path(destination.name) / path.relative_to(destination)).as_posix())
        plan['archive_path'] = str(archive_path)
        plan['archive_bytes'] = archive_path.stat().st_size
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan-output', type=Path, help='Save a new dry-plan JSON; never overwrite an earlier plan.')
    parser.add_argument('--create', type=Path, metavar='NEW_SIBLING', help='Copy after actual main/physical closure.')
    parser.add_argument('--physical-disposition', type=Path, help='Actual terminal physical status/basis record.')
    parser.add_argument('--zip', action='store_true', help='Finish a ZIP synchronously after successful copy.')
    args = parser.parse_args()
    if args.zip and not args.create:
        parser.error('--zip requires --create')
    plan = build_plan()
    if args.plan_output:
        write_new_json(args.plan_output.resolve(), plan)
    if args.create:
        plan = create(plan, args.create, args.physical_disposition, args.zip)
    print(json.dumps({key: value for key, value in plan.items()
                      if key not in {'files', 'excluded', 'project_status_observed'}}, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError, RuntimeError) as error:
        print(json.dumps({'status': 'not_created_or_incomplete', 'error': str(error)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)
