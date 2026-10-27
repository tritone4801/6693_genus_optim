"""Read-only S0 collector transport; receipts stay on the persistent controller."""
from pathlib import Path
import json, sys, time, shlex

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.remote import SSHTransport, NATIVE_PYTHON
from genus_random.ledger import atomic_json

def main():
    repair = ROOT / 'repair/storage_mapping_20261024_r2'
    out = repair / 'assessments'
    started = time.time()
    source = (ROOT / 'tools/recovery_inventory_remote.py').read_bytes()
    command = shlex.join(['env', 'PYTHONDONTWRITEBYTECODE=1', 'LC_ALL=C', NATIVE_PYTHON,
                          '-', '--deadline-utc', str(min(started+150, 1792862766-30)), '--seconds', '120'])
    raw = SSHTransport()._exec(command, data=source, timeout=160)
    value = json.loads(raw)
    atomic_json(out / 'fresh_remote_inventory.json', value)
    atomic_json(out / 'fresh_remote_inventory_transport.json', {
        'controller_started_utc': started, 'controller_completed_utc': time.time(),
        'remote_writes': 0, 'EDA_launches': 0,
        'source_path': 'tools/recovery_inventory_remote.py',
        'transport': 'existing WSL OpenSSH strict known-host profile',
        'receipt': 'assessments/fresh_remote_inventory.json'})
    print(json.dumps({'status': 'received', 'bytes': len(raw),
        'host': value.get('host'), 'observed_utc': value.get('observed_utc'),
        'keys': sorted(value)}))

if __name__ == '__main__':
    main()
