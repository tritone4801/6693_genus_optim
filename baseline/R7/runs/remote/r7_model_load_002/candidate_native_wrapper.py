"""Verify an admitted candidate's actual bytes before/after one native command.

This is not an owner/admission mechanism. The existing bounded worker must bind
this wrapper and manifest, enforce resource/deadline limits, and account for all
descendants. No process session is detached and no second native run is made.
"""
import argparse
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time


def bootstrap_reference(reference):
    path = Path(reference['path']).resolve(strict=True)
    before = path.stat()
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    after = path.stat()
    if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) !=
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
            or digest.hexdigest() != reference['sha256'] or after.st_size != reference['bytes']):
        raise ValueError('Bootstrap module differs from its bound bytes: ' + str(path))
    return path


def load_identity(manifest):
    root = Path(manifest['identity_module_root']).resolve(strict=True)
    required = {root / 'genus_random' / name for name in
                ('__init__.py', 'ledger.py', 'technology_identity.py')}
    refs = manifest['identity_modules']
    if len(refs) != 3 or {bootstrap_reference(ref) for ref in refs} != required:
        raise ValueError('Exact three deployed identity module bindings required')
    if any(ref not in manifest['input_refs'] for ref in refs):
        raise ValueError('Identity dependency omitted from actual input_refs')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root))
    module = importlib.import_module('genus_random.technology_identity')
    if Path(module.__file__).resolve() != root / 'genus_random' / 'technology_identity.py':
        raise ValueError('Unexpected imported identity implementation')
    return module


def identities(manifest, module, *, deadline):
    refs = manifest['input_refs']
    if len({ref['path'] for ref in refs}) != len(refs):
        raise ValueError('Duplicate actual input path')
    resolve = lambda ref: Path(ref['path'])
    verified = []
    for ref in refs:
        verified.append({'path': ref['path'], **module.verified_content(ref, resolve=resolve, deadline=deadline)})
    technology = module.technology_input_identity(refs, resolve=resolve,
        load_order=manifest['technology_load_order'], deadline=deadline)
    setup = module.model_setup_identity(manifest['model_setup'], resolve=resolve,
        technology_input_sha256=technology['technology_input_sha256'], deadline=deadline)
    for key, result in (('technology_input_sha256', technology['technology_input_sha256']),
                        ('model_setup_sha256', setup['model_setup_sha256'])):
        if result != manifest[key]:
            raise ValueError('Recomputed actual identity differs: ' + key)
    for ref in (manifest['model_setup']['loading_script'], manifest['model_setup']['layer_map'],
                manifest['native_script'], manifest['runtime_binding'], manifest['fixture']['source']):
        if ref is None or ref not in refs:
            raise ValueError('Required setup/script/runtime dependency is not bound')
    return {'technology_input_sha256': technology['technology_input_sha256'],
            'model_setup_sha256': setup['model_setup_sha256'], 'verified_inputs': verified}


def process_birth(pid):
    try:
        return Path('/proc/' + str(pid) + '/stat').read_text().rsplit(')', 1)[1].split()[19]
    except OSError:
        return None


def run(manifest_path, receipt_path, argv):
    if receipt_path.exists():
        raise FileExistsError('Fresh receipt path required')
    raw = manifest_path.read_bytes()
    manifest = json.loads(raw)
    deadline = manifest.get('deadline_utc')
    if (manifest.get('schema') != 'asap7_candidate_native_manifest_v2'
            or isinstance(deadline, bool) or not isinstance(deadline, (float, int))
            or not math.isfinite(deadline) or time.time() >= deadline
            or not manifest.get('operation_id') or argv != manifest.get('native_argv')
            or not argv or any(not isinstance(x, str) or not x for x in argv)):
        raise ValueError('Invalid bound native manifest/argv/deadline')
    required = {'schema', 'operation_id', 'deadline_utc', 'native_argv', 'input_refs',
                'technology_load_order', 'model_setup', 'technology_input_sha256', 'model_setup_sha256',
                'native_script', 'runtime_binding', 'identity_module_root', 'identity_modules', 'fixture'}
    if set(manifest) != required:
        raise ValueError('Missing or unknown native manifest fields')
    fixture = manifest['fixture']
    if (not isinstance(fixture, dict) or set(fixture) != {'source', 'top', 'role'}
            or fixture['top'] != 'closure_ple_tiny' or fixture['role'] != 'bounded_model_probe_only'):
        raise ValueError('Explicit bounded model-probe fixture required')
    receipt = {'schema': 'asap7_candidate_native_execution_v1',
        'operation_id': manifest['operation_id'], 'started_utc': time.time(),
        'manifest': {'path': str(manifest_path), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)},
        'argv': argv, 'wrapper_pid': os.getpid(), 'wrapper_birth': process_birth(os.getpid()),
        'native_process': None, 'before': None, 'after': None, 'native_returncode': None,
        'status': 'verification_failed', 'native_launches': 0,
        'qualification': 'not_established_by_wrapper'}
    boot_path = Path('/proc/sys/kernel/random/boot_id')
    receipt['boot_id'] = boot_path.read_text().strip() if boot_path.is_file() else None
    process = None
    code = 2
    module = None
    try:
        if manifest['native_script']['path'] not in argv:
            raise ValueError('Actual argv does not name the bound native script')
        binding = os.environ.get('SHA_MODEL_CANDIDATE_BINDING')
        if binding != manifest['runtime_binding']['path']:
            raise ValueError('Actual runtime binding environment differs')
        module = load_identity(manifest)
        receipt['before'] = identities(manifest, module, deadline=deadline)
        if time.time() >= deadline:
            raise TimeoutError('Deadline expired before native launch')
        # Deliberately inherit the admitted worker's affinity/group/session.
        process = subprocess.Popen(argv)
        receipt['native_launches'] = 1
        receipt['native_process'] = {'pid': process.pid, 'birth': process_birth(process.pid),
                                     'argv': argv, 'started_utc': time.time()}
        receipt['native_returncode'] = process.wait(timeout=max(0.001, deadline - time.time()))
        receipt['native_process']['ended_utc'] = time.time()
        receipt['after'] = identities(manifest, module, deadline=deadline)
        if manifest_path.read_bytes() != raw:
            raise ValueError('Bound native manifest changed during execution')
        if receipt['after'] != receipt['before']:
            raise ValueError('Actual byte identities changed during native execution')
        code = receipt['native_returncode']
        receipt['status'] = 'native_completed_bytes_unchanged' if code == 0 else 'native_failed_bytes_unchanged'
    except Exception as error:
        receipt['error'] = {'type': type(error).__name__, 'message': str(error)}
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=1)
            receipt['native_returncode'] = process.returncode
        if process is not None and module is not None and receipt['after'] is None:
            try:
                receipt['after'] = identities(manifest, module, deadline=deadline)
            except Exception as after_error:
                receipt['after_error'] = {'type': type(after_error).__name__, 'message': str(after_error)}
        code = 124 if isinstance(error, (TimeoutError, subprocess.TimeoutExpired)) else 2
    finally:
        receipt['ended_utc'] = time.time()
        receipt['wrapper_returncode'] = code
        receipt['direct_child_terminal'] = process is None or process.poll() is not None
        receipt['descendant_cleanup_authority'] = 'outer admitted owner; wrapper receipt does not assert no remaining descendants'
        with receipt_path.open('x', encoding='utf-8') as stream:
            json.dump(receipt, stream, indent=2, sort_keys=True)
            stream.write('\n')
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--receipt', required=True, type=Path)
    parser.add_argument('native_argv', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    argv = args.native_argv[1:] if args.native_argv[:1] == ['--'] else args.native_argv
    return run(args.manifest, args.receipt, argv)


if __name__ == '__main__':
    raise SystemExit(main())
