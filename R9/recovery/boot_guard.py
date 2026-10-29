"""Keep the original local WSL clock domain alive during the authorized handoff."""
import json
import os
from pathlib import Path
import time
root=Path(__file__).resolve().parents[1]
folder=root/'control/recovery_epoch2'
folder.mkdir(parents=True,exist_ok=True)
record={'pid':os.getpid(),'birth':Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
        'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'started_at':time.time(),
        'purpose':'local clock-domain handoff only; no remote or native workload'}
(folder/'boot_guard.json').write_text(json.dumps(record,indent=2)+'\n')
while time.time()<1793219261.6265488:
    if (root/'control/owner_r9_1_epoch2/keeper_identity.json').exists(): break
    time.sleep(1)
(folder/'boot_guard_return.json').write_text(json.dumps({**record,'ended_at':time.time()})+'\n')
