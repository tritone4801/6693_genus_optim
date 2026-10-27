"""Operation-local R7 synthesis/proof worker; invoked only by RemoteRunner.

Course technology stays remote. Gzip derivations are explicitly bound to both
compressed and decoded identities and never included in the report transfer.
The outer existing supervisor owns process termination, CPU and peak resources.
"""
from pathlib import Path
import gzip
import hashlib
import json
import os
import subprocess
import sys
import time


def dump(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n')


def ref(path):
    path = Path(path).resolve()
    raw = path.read_bytes()
    return {'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def check(rows):
    observed = []
    for row in rows:
        actual = ref(row['path'])
        if any(actual[k] != row[k] for k in ('sha256', 'bytes')):
            raise ValueError('Bound input bytes changed: '+row['path'])
        observed.append(dict(row, actual_sha256=actual['sha256'], actual_bytes=actual['bytes']))
    return observed


def main():
    operation = Path(sys.argv[1]).resolve()
    job = json.loads((operation/'job.json').read_text())
    if job['schema'] != 'r7_fixed_native_job_v1' or job['kind'] not in ('synthesis', 'proof'):
        raise ValueError('Explicit R7 fixed job required')
    os.chdir(operation)
    sys.path.insert(0, str(operation/'pylib'))
    from genus_random import metrics, preservation_merge, technology
    before = check(job['input_bindings'])
    dump(operation/'input_before.json', before)
    derived = []
    libraries = []
    if job['kind'] == 'synthesis':
        directory = operation/'decoded_libraries'
        directory.mkdir(exist_ok=False)
        for row in job['gzip_derivations']:
            source = row['source']
            check([source])
            target = directory/Path(source['path']).name.removesuffix('.gz')
            with gzip.open(source['path'], 'rb') as stream:
                raw = stream.read()
            if len(raw) != row['decoded']['bytes'] or hashlib.sha256(raw).hexdigest() != row['decoded']['sha256']:
                raise ValueError('Lossless gzip derivation differs from source-bound content identity')
            with target.open('xb') as stream:
                stream.write(raw)
            derived.append({'source': source, 'decoded': ref(target), 'transform': 'gzip_decompress'})
            libraries.append(str(target))
        dump(operation/'gzip_derivations.json', derived)
        areas = technology.liberty_cell_areas(libraries)
        lefs = technology.lef_cell_areas(job['lef_paths'])
        facts = {'schema': 'r7_remote_technology_facts_v1', 'gzip_derivations': derived,
                 'technology_input_sha256': job['technology_input_sha256'],
                 'model_setup_sha256': job['model_setup_sha256'],
                 'liberty_areas': [dict(value, library=key[0], cell=key[1]) for key,value in sorted(areas.items())],
                 'lef_areas': [dict(value, cell=key) for key,value in sorted(lefs.items())]}
        dump(operation/'technology_facts.json', facts)
        argv = job['argv']
    else:
        libraries = [r['path'] for r in job['decoded_libraries']]
        check(job['decoded_libraries'])
        binding = preservation_merge.prepare_proof(operation, operation/'proof', 'sha256',
            job['golden_sources'], job['netlist'], libraries, 'production')
        argv = binding['argv']
    dump(operation/'actual_command.json', {'argv': argv, 'started_utc': time.time()})
    result = subprocess.run(argv, check=False)
    after = check(job['input_bindings'])
    dump(operation/'input_after.json', after)
    if before != after:
        raise ValueError('Actual input identity changed during native operation')
    report = {'schema': 'r7_fixed_worker_result_v1', 'kind': job['kind'],
              'native_exit_code': result.returncode, 'identity_before_after_equal': True,
              'technology_input_sha256': job['technology_input_sha256'],
              'model_setup_sha256': job['model_setup_sha256'], 'diagnostics': []}
    if result.returncode == 0 and job['kind'] == 'synthesis':
        # Parsing failure must not conceal an existing completed netlist: the
        # controller still runs full-top proof when the completion marker exists.
        try:
            report['measurement'] = metrics.parse_native_run(operation/'native',
                expected_identity=job['expected_identity'], library_paths=libraries, lef_paths=job['lef_paths'])
            report['policy'] = metrics.native_policy_facts(operation/'native', libraries)
            frozen = job['frozen_policy']
            if any(report['policy'][k] != frozen[k] for k in ('cells', 'dont_use_cells', 'scan_policy')):
                raise ValueError('Actual dont_use/avoid/usable policy differs from immutable parent')
        except (ValueError, OSError, KeyError) as error:
            report['diagnostics'].append(str(error))
    elif result.returncode == 0:
        # The local consumer independently replays the raw Conformal report
        # after the supervisor has confirmed all native descendants terminal.
        report['proof_binding'] = binding
    dump(operation/'worker_result.json', report)
    return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
