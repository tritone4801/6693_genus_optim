"""Read bounded native proof reports without changing a completed context."""
import json
import html
import os
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
if root.parent != Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2') or not root.name.startswith('AUTO_VLSI_NATIVE_'):
    raise RuntimeError('Unexpected native proof context')
os.sched_setaffinity(0, {10, 11, 12, 13})
os.nice(max(0, 10-os.getpriority(os.PRIO_PROCESS, 0)))
context = root/'qualification'
if (root/'observation_context.json').is_file():
    context = Path(json.loads((root/'observation_context.json').read_text())['campaign_root']).resolve()
if not context.is_relative_to(root):
    raise RuntimeError('Proof context escaped its dispatched root')
proofs = []
sys.path.insert(0, str(root))
from R9.native.scientific import preservation_merge as flat
for binding_path in sorted((context/'jobs').glob('*/binding.json')):
    binding = json.loads(binding_path.read_text())
    if binding.get('schema_version') != 'auto_vlsi.native_proof_binding.v1':
        continue
    case = binding_path.parent.name
    stage = context/'stages'/case
    if not (stage/'receipt.json').is_file():
        proofs.append({'case':case,'status':'RUNNING_OR_UNRESOLVED'})
        continue
    raw = (stage/'stdout.log').read_text()
    sections = {}
    for name in ('environment', 'flatten_options', 'unmapped_golden', 'unmapped_revised',
                 'notmapped_golden', 'notmapped_revised', 'unreachable_golden', 'unreachable_revised', 'verification'):
        pattern = r'(?ms)^SHA_LEC_REPORT_BEGIN '+name+r'\n(.*?)^SHA_LEC_REPORT_END '+name+r'\s*$'
        match = re.search(pattern, raw)
        sections[name] = match[1][:16000] if match else None
    result_path = binding_path.parent/'independent_proof.json'
    result = json.loads(result_path.read_text()) if result_path.is_file() else {}
    receipt = json.loads((stage/'receipt.json').read_text())
    specification = json.loads(Path(receipt['specification']['path']).read_text())
    native = flat.parse_receipt(stage/'stdout.log', binding['legacy_binding'],
        {'argv': binding['argv'], 'execution_status': 'completed' if receipt['exit_code']==0 else 'tool_error',
         'exit_code': receipt['exit_code'], 'terminal': True, 'remaining_owned': receipt['remaining_owned'],
         'committed_before_deadline': receipt['ended_utc'] <= specification['deadline_utc']})
    proofs.append({'case': case, 'kind': binding['kind'], 'profile': binding['profile']['flatten_model'],
                   'status': result.get('status'), 'reasons': result.get('reasons'), 'sections': sections,
                   'full_parser': {k:native.get(k) for k in ('qualified','credible_counterexample','diagnostics')},
                   'errors': re.findall(r'(?mi)^.*(?:\*\*\s*Error|\*F,|\*E,|Error:).*$' ,raw)[:10]})
doc = Path('/tools/cadence/CONFRML/21.20/doc/Conformal_Ref/LEC_Ref_commands.html')
text = re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',doc.read_text(errors='replace'))))
head = re.search(r'REPort UNmapped Points \[', text)
reference = text[head.start():head.start()+11000] if head else None
print(json.dumps({'root': str(root), 'context': str(context), 'proofs': proofs,
                  'installed_unmapped_reference': {'path':str(doc),'excerpt':reference}}, sort_keys=True))
