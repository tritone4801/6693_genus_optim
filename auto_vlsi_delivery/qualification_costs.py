"""Read retained qualification-stage costs, including unsuccessful attempts.

These are development/entry costs outside the cold main, not optimization
observations or imported proof-cache entries. Missing counters stay missing.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import time


PARENT = Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2')
FIELDS = ('service_wall_s', 'native_process_wall_s', 'cpu_seconds',
          'supervisor_cpu_seconds', 'reserved_core_seconds')


def collect():
    os.sched_setaffinity(0, {10, 11, 12, 13})
    os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
    rows, receipts = [], []
    contexts = []
    seen = set()
    for root in sorted(PARENT.glob('AUTO_VLSI_NATIVE_20261104_*')):
        if not re.fullmatch(r'AUTO_VLSI_NATIVE_20261104_\d{2}', root.name):
            continue
        if root.is_symlink() or root.stat().st_uid != os.getuid():
            raise RuntimeError('Unexpected native qualification ownership: '+str(root))
        for name in ('qualification_checks', 'qualification'):
            context = root/name
            if not context.is_dir():
                continue
            contexts.append(str(context))
            for path in sorted((context/'stages').glob('*/receipt.json')):
                if path.is_symlink():
                    raise RuntimeError('Qualification receipt redirected through a symlink')
                info = path.stat()
                key = info.st_dev, info.st_ino
                if key in seen:
                    continue
                seen.add(key)
                raw = path.read_bytes()
                receipt = json.loads(raw)
                reference = {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
                row = {'context': str(context), 'stage_id': receipt['stage_id'], 'kind': receipt['kind'],
                    'state': receipt['state'], 'actual_native_started': receipt.get('native_started_utc') is not None,
                    'receipt': reference}
                row.update({field: receipt.get(field) for field in FIELDS})
                row['peak_sampled_rss_sum_bytes'] = receipt.get('memory_peak_sampled_rss_sum_bytes')
                rows.append(row)
                receipts.append({'reference': reference, 'record': receipt})
    totals = {field: {'measured_sum': sum(row[field] for row in rows if row[field] is not None),
                     'missing_counter_rows': sum(row[field] is None for row in rows)} for field in FIELDS}
    return {'schema_version': 'auto_vlsi.qualification_cost_ledger.v1', 'observed_utc': time.time(),
        'scope': 'Retained terminal native qualification-stage receipts from task-owned deployments 01-15; no formal-main rows',
        'contexts': contexts, 'stages': rows, 'raw_receipts': receipts, 'totals': totals,
        'terminal_state_counts': dict(Counter(row['state'] for row in rows)),
        'actual_native_starts_by_kind': dict(Counter(row['kind'] for row in rows if row['actual_native_started'])),
        'limitations': ['Stage service sums are not project elapsed time.',
            'Software development, dependency installation, setup, SSH/transport, administrative helpers and advisory-query CPU are not a complete measured total.',
            'Earlier logs remain in their original retained remote contexts; current native qualification 13/15 raw evidence is separately exported.',
            'No qualification measurements, source proofs or model rows are imported into the formal optimization history.']}


if __name__ == '__main__':
    print(json.dumps(collect(), sort_keys=True, separators=(',', ':')))
