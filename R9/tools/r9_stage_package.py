"""Freeze the small explicit B1 text package; no remote calls or native launch."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from r9_config import OWNER, NATIVE_ROOT, PROTOCOL
sys.path.insert(0, str(ROOT / 'runtime/src'))
from genus_random.bounded_workspace import bundle_sha256

NATIVE = NATIVE_ROOT
CORE = ['tools/remote_operation.py'] + [f'src/genus_random/{name}.py' for name in
    ('__init__', 'ledger', 'technology_identity', 'resource_gate', 'resource_sampler', 'native_admission', 'bounded_workspace')]


def write_new(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')


def main():
    mappings = json.loads(Path(sys.argv[1]).read_bytes())
    if isinstance(mappings, dict):
        mappings = mappings['files']
    selected = {p: 'runtime/'+p for p in CORE}
    for row in mappings:
        target, source = row['path'], row['source_path']
        if target in selected and selected[target] != source:
            raise ValueError('Conflicting deployment destination')
        selected[target] = source
    files = []
    directories = {'operations', 'tmp'}
    for target, source in sorted(selected.items()):
        p = (ROOT / source).resolve(strict=True)
        if not p.is_relative_to(ROOT) or Path(target).is_absolute() or '..' in Path(target).parts:
            raise ValueError('Deployment escaped explicit project')
        raw = p.read_bytes()
        if len(raw) > 8 * 1024 * 1024:
            raise ValueError('Text payload exceeds bounded deployment')
        raw.decode('utf-8')
        files.append({'path': target, 'source_path': source, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
        parent = Path(target).parent
        while parent.as_posix() != '.':
            directories.add(parent.as_posix())
            parent = parent.parent
    directories = sorted(directories, key=lambda x: (x.count('/'), x))
    operation_prefix = OWNER.name.removeprefix('owner_')
    deployment = {'operation_id': operation_prefix+'_deploy_001', 'canonical_root': NATIVE,
        'directories': [], 'files': files,
        'max_bytes': sum(r['bytes'] for r in files) + 4096 * (len(files) + 3) + 65536,
        'max_inodes': len(files) + 1}
    deployment['bundle_sha256'] = bundle_sha256(deployment)
    facts = json.loads((OWNER / 'prestart_facts.json').read_bytes())
    bootstrap = {'operation_id': operation_prefix+'_bootstrap_001', 'canonical_root': NATIVE,
        'parent': str(Path(NATIVE).parent), 'parent_identity': facts['parent_identity'],
        'basename': Path(NATIVE).name, 'directories': directories, 'files': [],
        'bundle_sha256': deployment['bundle_sha256'],
        'max_bytes': 4096 * (len(directories) + 3) + 65536,
        'max_inodes': len(directories) + 4}
    preparation = json.loads((ROOT / 'config/native_inputs/preparation.json').read_bytes())
    decoded_bytes = sum(row['decoded']['bytes'] for row in preparation['gzip_derivations'])
    # All ten technology inputs already reside in the course read-only tree.
    # This is exact new text/control allocation, with documented future growth.
    allocation = {'model_id': 'ASAP7_28_LVT_TT_CCL_IDENTITY_NONE_R7_C1',
        'experiment_id': PROTOCOL,
        'resource_policy_path': (OWNER/'taskpack/config/resource_policy.json').relative_to(ROOT).as_posix(),
        'prediction': {'bytes': bootstrap['max_bytes'] + deployment['max_bytes'] + 1073741824,
            'inodes': bootstrap['max_inodes'] + deployment['max_inodes'] + 2000,
            'basis': 'Exact declared new text/control staging plus plan first-native 1GiB/2000-inode conservative allowance; not a measured peak'},
        'staging': {'bytes': bootstrap['max_bytes'] + deployment['max_bytes'],
            'inodes': bootstrap['max_inodes'] + deployment['max_inodes'], 'complete': True,
            'basis': 'Exact bootstrap/deployment manifests; ten course technology files already resident and read-only; no decoded libraries staged'},
        'retained_growth': {'bytes': 29 * (decoded_bytes + 64 * 1024 * 1024) + 2 * 1024 * 1024 * 1024, 'inodes': 60000,
            'basis': 'At most 27 complete trials and two proof fixtures, each retaining the declared decoded Liberty bytes plus 64MiB outputs, and 2GiB control/failure margin; checked before every admission'}}
    write_new(OWNER / 'bootstrap_manifest.json', bootstrap)
    write_new(OWNER / 'deployment_manifest.json', deployment)
    write_new(OWNER / 'allocation.json', allocation)
    print(json.dumps({'files': len(files), 'directories': len(directories),
        'deployment_bytes': deployment['max_bytes'], 'bootstrap_bytes': bootstrap['max_bytes'],
        'native_EDA_launches': 0, 'remote_writes': 0}))


if __name__ == '__main__':
    main()
