"""Read selected original LEF geometry facts, never copy technology contents."""
import json
import base64
from decimal import Decimal
import os
from pathlib import Path
import re
import sys
checkout = Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_15')
sys.path.insert(0, str(checkout))
from auto_vlsi.common import ContractError, file_ref, read_json
os.sched_setaffinity(0, {10, 11, 12, 13})
os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
protocol = read_json(checkout/'frozen_protocol/protocol.json')
source = Path(protocol['platform']['lefs'][0]['path'])
text = source.read_text()
facts = {}
for match in re.finditer(r'(?ms)^LAYER\s+(M[1-7])\s+(.*?)^END\s+\1\s*$', text):
    attributes = {}
    for name in ('TYPE', 'DIRECTION', 'PITCH', 'OFFSET', 'WIDTH'):
        value = re.findall(r'(?m)^\s*'+name+r'\s+([^;]+);', match[2])
        attributes[name] = [item.strip() for item in value]
    facts[match[1]] = attributes
selected=None
if len(sys.argv)>1:
    exec(compile(base64.b64decode(sys.argv[1]),'<source_bound_uniform_pin_track_derivation>','exec'),globals())
    selected=uniform_pin_tracks(source)
print(json.dumps({'schema_version': 'auto_vlsi.physical_lef_metadata.v1', 'source': file_ref(source),
    'manufacturing_grid': re.findall(r'\bMANUFACTURINGGRID\s+([0-9.]+)\s*;', text),
    'routing_layers': facts, 'selected_uniform_pin_tracks':selected,'full_technology_contents_copied': False}, sort_keys=True))
