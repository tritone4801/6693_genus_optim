"""R9.1 content identities. Paths are provenance, never source identity."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import re

SOURCE_ORDER = ('sha256_k_constants.v', 'sha256_w_mem.v', 'sha256_core.v', 'sha256.v')
CONTENT_KEYS = ('technology_sha256', 'producer_sha256', 'sdc_sha256',
                'proof_policy_sha256', 'catalog_sha256', 'toolchain_sha256')

def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                       allow_nan=False) + '\n').encode('utf-8')

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def file_ref(path):
    path = Path(path).resolve()
    raw = path.read_bytes()
    return {'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}

def finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('Finite numeric value required: ' + name)
    return value

def require_digest(value, name):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
        raise ValueError('Actual SHA256 required: ' + name)
    return value

def source_manifest(directory, *, pinned=None):
    directory = Path(directory).resolve()
    rows = []
    for name in SOURCE_ORDER:
        ref = file_ref(directory/name)
        rows.append({'name': name, 'sha256': ref['sha256'], 'bytes': ref['bytes']})
    if pinned is not None and rows != pinned:
        raise ValueError('Golden bytes differ from the independently pinned original')
    identity = {'schema': 'r9_ordered_sources_v1', 'files': rows}
    return dict(identity, sha256=digest(identity), provenance_directory=str(directory))

def verify_manifest(manifest, directory):
    current = source_manifest(directory)
    if any(current[key] != manifest[key] for key in ('schema', 'files', 'sha256')):
        raise ValueError('Bound source manifest changed')
    return current

def check_references(rows):
    observed = []
    seen = set()
    for row in rows:
        if row['path'] in seen:
            raise ValueError('Duplicate input reference: ' + row['path'])
        seen.add(row['path'])
        current = file_ref(row['path'])
        if any(current[k] != row[k] for k in ('sha256', 'bytes')):
            raise ValueError('Bound input content changed: ' + row['path'])
        observed.append(dict(row, actual_sha256=current['sha256'], actual_bytes=current['bytes']))
    return observed

def precheck_key(golden, candidate, content):
    for name in CONTENT_KEYS:
        require_digest(content[name], name)
    return digest({'golden_manifest': golden['sha256'], 'candidate_manifest': candidate['sha256'],
                   'proof_policy': content['proof_policy_sha256'],
                   'toolchain': content['toolchain_sha256'], 'producer': content['producer_sha256']})

def content_manifest(rows):
    """Logical names bind full bytes while absolute locations remain separate."""
    ordered = []
    if len({r['name'] for r in rows}) != len(rows):
        raise ValueError('Duplicate content role')
    for row in sorted(rows, key=lambda r:r['name']):
        require_digest(row['sha256'], row['name'])
        if type(row['bytes']) is not int or row['bytes'] < 0:
            raise ValueError('Invalid byte length')
        ordered.append({k:row[k] for k in ('name', 'sha256', 'bytes')})
    return {'schema': 'r9_named_content_v1', 'files': ordered, 'sha256': digest(ordered)}
