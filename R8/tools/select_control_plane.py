"""Preserve the initial native prefix and continue the same ledger in WSL."""
from pathlib import Path
import hashlib,json,os,socket,time

root=Path(__file__).resolve().parents[1]
path=root/'runs/ledger.jsonl'
incoming=(root/'runs/admission/native_initial_ledger.jsonl').read_bytes()
current=path.read_bytes()
if not incoming.startswith(current):raise ValueError('Native bootstrap is not an append-only extension of the local activation')
events=[json.loads(line) for line in incoming.splitlines()]
if any(e.get('event')=='control_plane_selected' for e in events):raise ValueError('Control plane already selected; reconcile rather than reset')
record={'event':'control_plane_selected','protocol':'GENUS_ASAP7_SHA256_RANDOM_V1',
 'selected_utc':time.time(),'controller':'local_WSL','hostname':socket.gethostname(),
 'ledger':'runs/ledger.jsonl','native_initial_prefix_bytes':len(incoming),
 'native_initial_prefix_sha256':hashlib.sha256(incoming).hexdigest(),
 'reason':'One WSL CLI controls local RTL verification and serialized remote Genus/Conformal operations',
 'native_job_supervisor':'tools/remote_operation.py','start_or_deadline_reset':False,
 'future_native_bootstrap_ledger':'retained historical prefix, not a second independent balance'}
with path.open('ab') as stream:
    stream.write(incoming[len(current):]);stream.write((json.dumps(record,sort_keys=True)+'\n').encode())
    stream.flush();os.fsync(stream.fileno())
output=root/'runs/control_plane.json'
with output.open('x',encoding='utf-8') as stream:json.dump(record,stream,indent=2);stream.write('\n')
print(json.dumps({'status':'same_admission_ledger_attached_to_WSL','events_preserved':len(events),
 'initial_start':events[0]['started_utc'],'initial_deadline':events[0]['deadline_utc']}))
