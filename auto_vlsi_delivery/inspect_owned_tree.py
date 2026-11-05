"""Describe retained task files without reading protected technology contents.

This is a storage/export inventory, not a qualification or scientific result.
Only the two explicitly owned native qualification trees and the current main
and post-lock roots are considered. Symlinks are recorded without following.
"""
from collections import Counter
import json
import os
from pathlib import Path
import stat
import time


PARENT = Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2')
NATIVE = PARENT/'AUTO_VLSI_NATIVE_20261104_15'
ROOTS = {
    'main': NATIVE/'AUTO_VLSI_MAIN_20261104_01',
    'native_qualification': NATIVE/'qualification',
    'entry_matrix_recheck': NATIVE/'qualification_checks',
    'prior_native_matrix': PARENT/'AUTO_VLSI_NATIVE_20261104_13/qualification_checks',
    'postlock': PARENT/'AUTO_VLSI_POSTLOCK_20261104_01',
}
SKIP_DIRECTORIES = {'technology_store', '__pycache__', '.pytest_cache',
                    'runtime_tmp', 'runtime_home', 'native_environment', 'venv'}


def describe(root):
    if not root.is_dir() or root.is_symlink():
        return {'exists': False, 'path': str(root)}
    by_suffix = Counter()
    by_subtree = Counter()
    largest, skipped, links = [], [], []
    for directory, folders, names in os.walk(root, followlinks=False):
        here = Path(directory)
        retained = []
        for name in folders:
            path = here/name
            relative = str(path.relative_to(root))
            if path.is_symlink():
                links.append(relative)
            elif name in SKIP_DIRECTORIES:
                skipped.append(relative)
            else:
                retained.append(name)
        folders[:] = retained
        for name in names:
            path = here/name
            info = path.lstat()
            relative = path.relative_to(root)
            if stat.S_ISLNK(info.st_mode):
                links.append(str(relative))
            elif stat.S_ISREG(info.st_mode):
                by_suffix[''.join(path.suffixes) or '<none>'] += info.st_size
                by_subtree[relative.parts[0]] += info.st_size
                largest.append((info.st_size, str(relative)))
    return {'exists': True, 'path': str(root), 'regular_files': len(largest),
        'logical_bytes_excluding_skipped': sum(by_subtree.values()),
        'bytes_by_suffix': dict(by_suffix), 'bytes_by_top_level': dict(by_subtree),
        'largest_files': sorted(largest, reverse=True)[:12],
        'omitted_directory_roots': sorted(skipped), 'symlinks_not_followed': links}


if __name__ == '__main__':
    os.sched_setaffinity(0, {10, 11, 12, 13})
    os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
    print(json.dumps({'observed_utc': time.time(),
        'scope': 'Task-owned export inventory only; no qualification or acceptance',
        'native_top_level_names': sorted(p.name for p in NATIVE.iterdir()),
        'roots': {name: describe(root) for name, root in ROOTS.items()}}, sort_keys=True))
