"""Read identities of a closed qualification matrix; no tool starts or writes."""
import json
import os
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
if root.parent!=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2') or not root.name.startswith('AUTO_VLSI_NATIVE_'):
    raise RuntimeError('Unexpected retained native qualification root')
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
sys.path.insert(0,str(root))
from auto_vlsi.common import file_ref,read_json
report=read_json(root/'qualification_checks/result.json')
if report['status']!='NATIVE_CASES_COMPLETE_PENDING_INDEPENDENT_ENTRY':
    raise RuntimeError('Retained native qualification matrix is not closed')
result={'schema_version':'auto_vlsi.retained_native_cases.v1','source_root':str(root),
        'report':file_ref(root/'qualification_checks/result.json'),'resolved_protocol':file_ref(root/'resolved_protocol.json'),
        'original_inventory':file_ref(root/'qualification_checks/original_inventory.json'),
        'measurement':file_ref(root/'qualification_checks/jobs/g0_original/independent_measurement.json'),
        'synthesis_binding':file_ref(root/'qualification_checks/jobs/g0_original/binding.json'),
        'case_count':len(report['native_proofs']),'scope':'qualification evidence only; no formal target history import'}
result['case_source_orders']=[{'case':case['case_id'],
    'revised_sources':[r['path'] for r in read_json(case['binding']['path'])['revised_sources']]}
    for case in report['native_proofs']]
print(json.dumps(result,sort_keys=True))
