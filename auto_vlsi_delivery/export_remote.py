"""Stream completed task evidence, preserving source paths in a manifest.

No native tools run, source history changes, or protected technology contents
are exported. Compression uses one selected CPU at nice 10 after the finite
workflow, all native controllers and all three scientific contexts are closed.
"""
import hashlib
import gzip
import io
import json
import os
from pathlib import Path
import resource
import sqlite3
import stat
import sys
import tarfile
import time


PARENT = Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2')
NATIVE = PARENT/'AUTO_VLSI_NATIVE_20261104_15'
POST = PARENT/'AUTO_VLSI_POSTLOCK_20261104_01'
WORKFLOW = NATIVE/'scoped_workflow_resident_20261104_01'
MAIN = NATIVE/'AUTO_VLSI_MAIN_20261104_01'
SKIP_DIRS = {'technology_store', '__pycache__', '.pytest_cache', 'runtime_tmp',
             'runtime_home', 'native_environment', 'venv', 'test_tmp', 'tmp'}
PROTECTED_SUFFIXES = ('.lib', '.lib.gz', '.lef', '.lef.gz', '.qrc', '.ict', '.tch', '.tcz', '.techdata.gz')
EMPTY_MODEL = PARENT/'AUTO_VLSI_NATIVE_20261104_13/qualification_checks/mutations/missing_models/empty.lib'
EMPTY_MODEL_BYTES = b'library (empty_qualification_model) { }\n'


def read(path):
    return json.loads(Path(path).read_bytes())


def process_live(identity):
    if identity['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip():
        return False
    root = Path('/proc')/str(identity['pid'])
    try:
        fields = (root/'stat').read_text().rsplit(')', 1)[1].split()
        return (fields[0] != 'Z' and int(fields[19]) == identity['start_ticks']
                and root.stat().st_uid == identity['uid'])
    except FileNotFoundError:
        return False


def require_closed():
    completion = read(WORKFLOW/'completion.json')
    if completion['phase'] != 'NATIVE_PHASES_AND_REPORT_DATA_COMPLETE':
        raise RuntimeError('The finite native workflow has not completed')
    recovery_dispatches=sorted(POST.glob('physical_recovery_[0-9]*/dispatch.json'))
    for path in [NATIVE/'main_resident_dispatch_8h.json', NATIVE/'scoped_workflow_dispatch.json',
                 POST/'confirmation_dispatch.json', POST/'physical_dispatch.json']+recovery_dispatches:
        if process_live(read(path)['controller']):
            raise RuntimeError('Evidence owner is still live: '+str(path))
    contexts=[MAIN, POST/'confirmation', POST/'physical']
    for path in recovery_dispatches:
        context=Path(read(path)['output_root']).resolve()
        if context.parent!=POST or not context.name.startswith('physical_recovery_'):
            raise RuntimeError('Unexpected physical recovery context')
        contexts.append(context)
    for context in contexts:
        wal = context/'campaign.sqlite3-wal'
        if wal.exists() and wal.stat().st_size:
            raise RuntimeError('A nonempty SQLite WAL must be reconciled by its owner before collection')
        db = sqlite3.connect((context/'campaign.sqlite3').as_uri()+'?mode=ro&immutable=1', uri=True)
        try:
            meta = {key: json.loads(value) for key, value in db.execute('SELECT key,value FROM metadata')}
        finally:
            db.close()
        if meta.get('sealed') is not True:
            raise RuntimeError('Scientific context is not sealed: '+str(context))
    return completion


def plan(roots):
    files, omissions = [], []
    for root in roots:
        if root.is_symlink() or root.parent != PARENT or not root.is_dir():
            raise RuntimeError('Unexpected owned evidence root: '+str(root))
        for directory, folders, names in os.walk(root, followlinks=False):
            here = Path(directory)
            keep = []
            for name in sorted(folders):
                path = here/name
                if path.is_symlink() or name in SKIP_DIRS or name.endswith(('.db','.db.dat')):
                    omissions.append({'path': str(path), 'reason': 'symlink_not_followed' if path.is_symlink()
                        else 'native_binary_database_subtree_omitted' if name.endswith(('.db','.db.dat'))
                        else 'protected_technology_or_rebuildable_runtime_directory'})
                else:
                    keep.append(name)
            folders[:] = keep
            for name in sorted(names):
                path = here/name
                info = path.lstat()
                reason = None
                if not stat.S_ISREG(info.st_mode):
                    reason = 'non_regular_file_not_followed'
                elif path == EMPTY_MODEL:
                    if path.read_bytes() != EMPTY_MODEL_BYTES:
                        raise RuntimeError('The deliberate empty model fixture changed')
                elif name.lower().endswith(PROTECTED_SUFFIXES):
                    reason = 'protected_technology_contents_external'
                elif path.suffix == '.db':
                    reason = 'native_binary_database_omitted_text_netlists_and_reports_retained'
                elif name in ('received_bundle.tar.gz',):
                    reason = 'duplicate_source_archive_provided_in_source_capsule'
                if reason:
                    omissions.append({'path': str(path), 'reason': reason})
                else:
                    files.append((path, info))
    if len(files) > 100000 or sum(info.st_size for _, info in files) > 12*1024**3:
        raise RuntimeError('Declared evidence export bound exceeded')
    return files, omissions


class DigestReader:
    def __init__(self, stream):
        self.stream, self.digest = stream, hashlib.sha256()

    def read(self, size):
        raw = self.stream.read(size)
        self.digest.update(raw)
        return raw


def export():
    started = time.perf_counter()
    os.sched_setaffinity(0, {10})
    os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
    completion = require_closed()
    roots = [PARENT/'AUTO_VLSI_NATIVE_20261104_13', NATIVE, POST]
    files, omissions = plan(roots)
    records = []
    # Python 3.11 streaming TarFile does not accept a compresslevel argument.
    # Keep compression explicit so the native interpreter uses the same bound.
    with gzip.GzipFile(fileobj=sys.stdout.buffer, mode='wb', compresslevel=3, mtime=0) as compressed, \
            tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as archive:
        for path, before in files:
            logical = 'remote/'+str(path.relative_to(PARENT))
            with path.open('rb') as source:
                current = os.fstat(source.fileno())
                if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
                        current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns):
                    raise RuntimeError('Owned evidence changed before collection: '+str(path))
                reader = DigestReader(source)
                entry = tarfile.TarInfo(logical)
                entry.size, entry.mtime, entry.mode = current.st_size, current.st_mtime, 0o644
                archive.addfile(entry, reader)
                after = os.fstat(source.fileno())
                if (current.st_size, current.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                    raise RuntimeError('Owned evidence changed during collection: '+str(path))
            records.append({'path': logical, 'original_path': str(path), 'bytes': entry.size,
                            'sha256': reader.digest.hexdigest()})
        require_closed()
        usage = resource.getrusage(resource.RUSAGE_SELF)
        manifest = {'schema_version': 'auto_vlsi.evidence_export.v1', 'scope': 'Completed native evidence export; no new EDA',
            'source_parent': str(PARENT), 'roots': [str(root) for root in roots],
            'workflow_completion': completion, 'files': records, 'omissions': omissions,
            'export_accounting': {'wall_s_through_manifest': time.perf_counter()-started,
                'process_cpu_s_through_manifest': usage.ru_utime+usage.ru_stime,
                'peak_process_rusage_rss_bytes': usage.ru_maxrss*1024,
                'affinity': sorted(os.sched_getaffinity(0)), 'nice': os.getpriority(os.PRIO_PROCESS, 0),
                'scope': 'Post-workflow single-process evidence collection through manifest creation; archive footer excluded'}}
        raw = (json.dumps(manifest, sort_keys=True, separators=(',', ':'))+'\n').encode()
        entry = tarfile.TarInfo('export_manifest.json')
        entry.size, entry.mode = len(raw), 0o644
        archive.addfile(entry, io.BytesIO(raw))


if __name__ == '__main__':
    export()
