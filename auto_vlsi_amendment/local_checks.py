"""Run budget-continuity software checks with an explicitly synthetic record."""
import os
from pathlib import Path
import subprocess
import sys
from auto_vlsi.common import file_ref, identity, write_json

checkout = Path(__file__).parents[1]
package = Path(__file__).parent
destination = Path(sys.argv[1]).resolve()
destination.mkdir(parents=True, exist_ok=False)
old = {'started_utc': 100., 'started_boottime': 50., 'boot_id': 'software-fixture',
    'budget_s': 18000, 'deadline_utc': 18100., 'last_elapsed_s': 900.}
for name, value in [('protocol.json', {'synthetic_software_fixture': True}), ('context.json', {'clock': old}),
        ('request.json', {'synthetic_software_fixture': True})]:
    write_json(destination/name, value)
record = {'campaign_id': 'auto_vlsi_main_20261104_01', 'original_clock': old,
    'effective_clock': dict(old, budget_s=28800, deadline_utc=28900., last_elapsed_s=1100.),
    'clock_restarted': False, 'original_protocol': file_ref(destination/'protocol.json'),
    'original_context': file_ref(destination/'context.json'), 'request': file_ref(destination/'request.json'),
    'protocol_identity': identity('auto_vlsi.protocol.v1', {'synthetic_software_fixture': True}),
    'preexisting_stage_specifications': [], 'preexisting_acceptance_observations': []}
write_json(destination/'record.json', record)
source_names = ('runtime_patch.py', 'sitecustomize.py', 'test_budget.py', 'resident_worker.py')
manifest = {'record': file_ref(destination/'record.json'), 'base_files': [file_ref(checkout/'auto_vlsi'/n)
    for n in ('state.py', 'resources.py', 'acceptance.py', 'commit.py', 'controller.py', 'entry.py', 'c0_job.py', 'search.py')],
    'supplemental_files': [file_ref(package/n) for n in source_names]}
write_json(destination/'manifest.json', manifest)
environment = dict(os.environ, PYTHONPATH=str(package)+os.pathsep+str(checkout),
    AUTO_VLSI_BUDGET_AMENDMENT_MANIFEST=str(destination/'manifest.json'),
    AUTO_VLSI_BUDGET_AMENDMENT_SHA256=file_ref(destination/'manifest.json')['sha256'],
    OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
result = subprocess.run([sys.executable, '-m', 'pytest', str(package/'test_budget.py'), '-q',
    '--basetemp=/tmp/auto_vlsi_budget_local_01', '--junitxml='+str(destination/'software_tests.xml')],
    cwd=checkout, env=environment, capture_output=True, text=True)
(destination/'software_tests.log').write_text(result.stdout+result.stderr)
print(result.stdout+result.stderr)
raise SystemExit(result.returncode)
