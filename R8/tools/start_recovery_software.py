"""Single bootstrap-to-v2 handoff; starts S2 before production code is edited."""
import hashlib, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.ledger import FileLock
from recovery_bootstrap import BootstrapBudget

repair=ROOT/'repair/storage_mapping_20261024_r2'
budget=BootstrapBudget(repair)
with FileLock(repair/'.phase.lock'):
    phases=budget.phases(); spec=budget.envelope['phase_specs']['S2_software']
    if set(phases)!={'S0_inventory','S1_storage'} or any(p['status']=='active' for p in phases.values()):
        raise ValueError('Only one handoff after both bootstrap phases are terminal is allowed')
    if spec['role']!='software_repair' or spec['native_operations'] or spec['depends_on']!=['S1_storage']:
        raise ValueError('Frozen S2 role/capability/dependency mismatch')
    now=time.time()
    if budget._balances('S2_software',now)<=0:raise ValueError('No group/global software allowance')
    row={'event':'phase_started','phase_id':'S2_software','started_utc':now,
      'original_deadline_utc':now+spec['allowance_s'],'allowance_s':spec['allowance_s'],
      'role':spec['role'],'budget_group':spec['budget_group'],'native_operations':spec['native_operations'],
      'prestart_measured_charge_s':0,'envelope_sha256':budget.envelope_sha256,
      'handoff':'observed bootstrap S1 to production v2 implementation; no EDA capability'}
    budget.ledger.append(row)
    import json
    print(json.dumps(row))
