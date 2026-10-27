#!/usr/bin/env python3
"""S0 read-only Linux inventory. Execute from stdin; one JSON stdout record.

Does not create files, acquire/write locks, hash file contents, or launch EDA.
All process observations are instantaneous evidence, never stop authorization.
"""
import argparse
import collections
import grp
import json
import os
import pwd
import re
import signal
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOTS = (
    '/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1',
    '/user/stud/fall25/sh4801/codex-runs/SHA256_ASAP7_CLOSURE_20261024_R1',
)


class Deadline(Exception):
    pass


def read_text(path, limit=2097152):
    try:
        with open(path, 'rb') as stream:
            data = stream.read(limit + 1)
        return {'path': str(path), 'text': data[:limit].decode('utf-8', 'replace'),
                'truncated': len(data) > limit}
    except (OSError, ValueError) as exc:
        return {'path': str(path), 'error': str(exc)}


def run(argv, deadline, cap=10):
    started = time.time()
    try:
        left = min(cap, deadline - started)
        if left <= 0:
            raise Deadline('collector deadline')
        result = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, errors='replace', timeout=left, check=False)
        return {'argv': argv, 'started_utc': started, 'elapsed_s': time.time()-started,
                'returncode': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr}
    except subprocess.TimeoutExpired as exc:
        return {'argv': argv, 'started_utc': started, 'elapsed_s': time.time()-started,
                'timeout': True, 'stdout': str(exc.stdout or ''), 'stderr': str(exc.stderr or '')}
    except OSError as exc:
        return {'argv': argv, 'error': str(exc)}


def metadata(path, parent=None):
    st = os.lstat(path)
    kind = ('file' if stat.S_ISREG(st.st_mode) else 'directory' if stat.S_ISDIR(st.st_mode)
            else 'symlink' if stat.S_ISLNK(st.st_mode) else 'other')
    row = {'path': str(path), 'type': kind, 'mode': st.st_mode, 'size': st.st_size,
           'blocks_512': getattr(st, 'st_blocks', None), 'nlink': st.st_nlink,
           'uid': st.st_uid, 'gid': st.st_gid, 'dev': st.st_dev, 'ino': st.st_ino,
           'mtime_ns': st.st_mtime_ns, 'ctime_ns': st.st_ctime_ns,
           'parent_identity': parent}
    if kind == 'symlink':
        row['target'] = os.readlink(path)
    return row


def proc_table():
    table = {}
    for item in os.scandir('/proc'):
        if not item.name.isdigit():
            continue
        try:
            raw = Path(item.path, 'stat').read_text()
            fields = raw[raw.rfind(')') + 2:].split()
            table[int(item.name)] = {'pid': int(item.name), 'state': fields[0],
                'ppid': int(fields[1]), 'pgid': int(fields[2]), 'birth': fields[19],
                'stat_raw': raw}
        except (OSError, ValueError, IndexError):
            continue
    return table


def operation_state(directory, processes, boot):
    documents = {}
    parsed = {}
    for name in ('state.json', 'owned_processes.json'):
        doc = read_text(directory / name)
        documents[name] = doc
        if 'text' in doc and not doc.get('truncated'):
            try:
                parsed[name] = json.loads(doc['text'])
            except ValueError as exc:
                doc['parse_error'] = str(exc)
    state = parsed.get('state.json', {})
    owned = parsed.get('owned_processes.json', {})
    if not isinstance(state, dict):
        state = {}
    if not isinstance(owned, dict):
        owned = {}
    identities = []
    if state.get('manager_pid') is not None:
        identities.append({'pid': state['manager_pid'], 'birth': state.get('manager_birth'), 'role': 'manager'})
    if isinstance(state.get('native_process'), dict):
        identities.append(dict(state['native_process'], role='native_leader'))
    for key, source in [('owned_processes', state), ('members', owned)]:
        for item in source.get(key, []) or []:
            if isinstance(item, dict):
                identities.append(dict(item, role='owned'))
    checks = []
    live_roots = set()
    expected_boot = state.get('boot_id') or owned.get('boot_id')
    for ident in identities:
        try:
            pid = int(ident.get('pid'))
        except (ValueError, TypeError):
            checks.append({'expected': ident, 'status': 'invalid_identity'})
            continue
        actual = processes.get(pid)
        birth_matches = bool(actual and ident.get('birth') is not None and str(ident['birth']) == actual['birth'])
        boot_matches = expected_boot == boot if expected_boot is not None else None
        matching = birth_matches and boot_matches is True
        if matching:
            live_roots.add(pid)
        checks.append({'expected': ident, 'expected_boot_id': expected_boot,
                       'birth_matches': birth_matches, 'boot_matches': boot_matches,
                       'identity_alive_now': matching, 'actual': actual,
                       'status_raw': read_text('/proc/%s/status' % pid, 65536) if actual else None})
    descendants = set(live_roots)
    while True:
        additions = {pid for pid, row in processes.items() if row['ppid'] in descendants} - descendants
        if not additions:
            break
        descendants.update(additions)
    return {'operation_id': directory.name, 'directory': str(directory), 'raw_documents': documents,
            'recorded_status': state.get('status'), 'identity_checks': checks,
            'live_birth_boot_matched_pids': sorted(live_roots),
            'current_descendants': [dict(processes[pid], status_raw=read_text('/proc/%s/status' % pid, 65536))
                                    for pid in sorted(descendants-live_roots)],
            'terminal_marker_does_not_override_live_identity': True,
            'observed_utc': time.time()}


def collect(root, mount_paths, processes, boot, deadline):
    canonical = os.path.realpath(root)
    result = {'requested_root': root, 'canonical_root': canonical, 'entries': [],
              'skipped': [], 'errors': [], 'operations': [], 'lock_metadata': []}
    try:
        top = metadata(canonical)
        result['root_metadata'] = top
        result['statvfs'] = {key: getattr(os.statvfs(canonical), key) for key in
            ('f_bsize', 'f_frsize', 'f_blocks', 'f_bfree', 'f_bavail', 'f_files', 'f_ffree', 'f_favail', 'f_flag', 'f_namemax')}
    except OSError as exc:
        result['errors'].append({'path': root, 'error': str(exc)})
        return result
    result['findmnt'] = run(['findmnt', '--json', '--target', canonical, '--output',
                            'TARGET,SOURCE,FSTYPE,OPTIONS,ID,MAJ:MIN'], deadline)
    result['nested_mount_paths'] = sorted(p for p in mount_paths if p.startswith(canonical.rstrip('/') + '/'))
    unique = set()
    totals = {'entry_count': 0, 'apparent_bytes': 0, 'allocated_unique_inode_bytes': 0,
              'unique_inode_count': 0, 'regular_file_apparent_bytes': 0}
    operation_totals = collections.defaultdict(lambda: {'entry_count': 0, 'apparent_bytes': 0,
                                                       'allocated_unique_inode_bytes': 0})
    per_operation_inodes = collections.defaultdict(set)
    def add(row):
        row['relative_path'] = os.path.relpath(row['path'], canonical).replace(os.sep, '/')
        result['entries'].append(row)
        totals['entry_count'] += 1
        totals['apparent_bytes'] += row['size']
        if row['type'] == 'file':
            totals['regular_file_apparent_bytes'] += row['size']
        key = (row['dev'], row['ino'])
        if key not in unique:
            unique.add(key)
            totals['allocated_unique_inode_bytes'] += (row['blocks_512'] or 0) * 512
        parts = row['relative_path'].split('/')
        if len(parts) >= 2 and parts[0] == 'operations':
            op = parts[1]; subtotal = operation_totals[op]
            subtotal['entry_count'] += 1; subtotal['apparent_bytes'] += row['size']
            if key not in per_operation_inodes[op]:
                per_operation_inodes[op].add(key)
                subtotal['allocated_unique_inode_bytes'] += (row['blocks_512'] or 0) * 512
        if 'lock' in os.path.basename(row['path']).lower():
            result['lock_metadata'].append(row)
    add(top)
    for parent, dirs, files in os.walk(canonical, topdown=True, followlinks=False,
                                     onerror=lambda exc: result['errors'].append({'error': str(exc)})):
        if time.time() >= deadline:
            raise Deadline('collector deadline during metadata walk')
        try:
            parent_st = os.lstat(parent)
            parent_id = {'dev': parent_st.st_dev, 'ino': parent_st.st_ino}
        except OSError as exc:
            result['errors'].append({'path': parent, 'error': str(exc)});dirs[:] = [];continue
        keep = []
        for name in dirs + files:
            path = os.path.join(parent, name)
            try:
                row = metadata(path, parent_id);add(row)
                if name in dirs:
                    reason = ('symlink_no_follow' if row['type'] == 'symlink' else
                              'different_device' if row['dev'] != top['dev'] else
                              'nested_mount' if path in mount_paths else None)
                    if reason:
                        result['skipped'].append({'path': path, 'reason': reason})
                    else:
                        keep.append(name)
            except OSError as exc:
                result['errors'].append({'path': path, 'error': str(exc)})
        dirs[:] = keep
    totals['unique_inode_count'] = len(unique)
    result['totals'] = totals
    result['operation_storage_totals'] = dict(operation_totals)
    operations = Path(canonical) / 'operations'
    if operations.is_dir() and not operations.is_symlink() and str(operations) not in mount_paths:
        for child in sorted(operations.iterdir()):
            if child.is_dir() and not child.is_symlink() and str(child) not in mount_paths and child.stat().st_dev == top['dev']:
                result['operations'].append(operation_state(child, processes, boot))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', action='append', choices=ROOTS)
    parser.add_argument('--deadline-utc', type=float)
    parser.add_argument('--seconds', type=float, default=120)
    args = parser.parse_args()
    started = time.time()
    deadline = min(started + min(120, max(1, args.seconds)), args.deadline_utc or float('inf'))
    record = {'schema': 'recovery_S0_remote_inventory_v1', 'started_utc': started,
              'deadline_utc': deadline, 'remote_writes': False, 'native_EDA_launches': 0,
              'content_hashing': False, 'complete': False, 'roots': []}
    def alarm(signum, frame):
        raise Deadline('120-second/owner deadline reached')
    signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, max(0.001, deadline-started))
    try:
        host = socket.getfqdn(); uid = os.getuid(); user = pwd.getpwuid(uid).pw_name
        boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        allowed = sorted(os.sched_getaffinity(0))
        record['identity'] = {'hostname': socket.gethostname(), 'fqdn': host, 'uid': uid,
                              'user': user, 'gid': os.getgid(), 'groups': os.getgroups(), 'boot_id': boot}
        record['allowed_cpus_before'] = allowed
        record['collector_status_before'] = read_text('/proc/self/status', 65536)
        if host.split('.')[0] != 'cadpc12' or user != 'sh4801':
            raise RuntimeError('unexpected host/user; read-only inventory stopped')
        if not {0, 1}.issubset(allowed):
            raise RuntimeError('required collector CPU affinity {0,1} unavailable')
        os.sched_setaffinity(0, {0, 1});record['collector_affinity'] = sorted(os.sched_getaffinity(0))
        record['meminfo_raw'] = read_text('/proc/meminfo', 65536)
        record['loadavg_raw'] = read_text('/proc/loadavg', 65536)
        record['cpu_topology_0_7'] = {str(cpu): {field: read_text('/sys/devices/system/cpu/cpu%d/topology/%s' % (cpu, field), 65536)
                for field in ('core_id', 'physical_package_id', 'thread_siblings_list')} for cpu in range(8)}
        mountinfo = read_text('/proc/self/mountinfo');record['mountinfo_raw'] = mountinfo
        def unescape(value):
            return re.sub(r'\\([0-7]{3})', lambda m: chr(int(m.group(1), 8)), value)
        mount_paths = {unescape(line.split()[4]) for line in mountinfo.get('text', '').splitlines() if len(line.split()) >= 6}
        help_result = run(['quota', '--help'], deadline, 10);record['quota_help'] = help_result
        help_text = help_result.get('stdout', '') + help_result.get('stderr', '')
        supported = all(re.search(r'(^|[\s,])-' + flag + r'([\s,]|$)', help_text, re.M) for flag in ('v', 'w', 'p'))
        record['exact_quota_flags_supported'] = supported
        record['quota_queries'] = []
        if supported:
            record['quota_queries'].append(run(['quota', '-v', '-w', '-p', '-u', user], deadline))
            for gid in sorted(set(os.getgroups()) | {os.getgid()}):
                try:
                    group = grp.getgrgid(gid).gr_name
                except KeyError:
                    group = str(gid)
                record['quota_queries'].append(run(['quota', '-v', '-w', '-p', '-g', group], deadline))
        else:
            record['exact_quota_status'] = 'unsupported_or_unestablished_no_human_units_inferred'
        record['project_quota_status'] = 'unknown; inspect recorded mount options; absence of query is not unlimited'
        record['proc_locks_raw'] = read_text('/proc/locks')
        processes = proc_table()
        record['process_snapshot_count'] = len(processes)
        for root in args.root or ROOTS:
            record['roots'].append(collect(root, mount_paths, processes, boot, deadline))
        record['complete'] = True
    except Exception as exc:
        record['error'] = {'type': type(exc).__name__, 'message': str(exc)}
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        record['ended_utc'] = time.time();record['elapsed_s'] = record['ended_utc'] - started
        print(json.dumps(record, separators=(',', ':'), ensure_ascii=True), flush=True)
    return 0 if record['complete'] else 2


if __name__ == '__main__':
    sys.exit(main())
