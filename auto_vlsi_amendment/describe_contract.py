"""Read only the existing resolved contracts; no EDA or technology contents."""
import json
import os
from pathlib import Path
import sqlite3
import sys
checkout = Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_15')
root = checkout/'AUTO_VLSI_MAIN_20261104_01'
sys.path.insert(0, str(checkout))
from auto_vlsi.common import file_ref, read_json
os.sched_setaffinity(0, {10, 11, 12, 13})
os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
protocol = read_json(root/'protocol.json')
catalog = read_json(protocol['catalog']['manifest']['path'])
db = sqlite3.connect((root/'campaign.sqlite3').as_uri()+'?mode=ro', uri=True)
meta = {key: json.loads(value) for key, value in db.execute('SELECT key,value FROM metadata')}
db.close()
selected = ('project_id', 'design_spec', 'original_sources', 'platform', 'resource_profile', 'timing',
    'catalog', 'qualified_recipes', 'recipes', 'equivalence_contract', 'proof_profile', 'genus_profile',
    'cell_policy', 'python', 'icarus', 'search', 'main_budget_s', 'confirmation_budget_s', 'cache_policy')
result = {'schema_version': 'auto_vlsi.active_contract_description.v1', 'protocol_reference': file_ref(root/'protocol.json'),
    'protocol': {key: protocol[key] for key in selected}, 'effective_metadata': meta,
    'catalog_entries': catalog['entries'], 'native_data_contents_included': False}
print(json.dumps(result, sort_keys=True))
