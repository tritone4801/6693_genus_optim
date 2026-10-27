"""Initialize the isolated SHA256 experiment without reopening historical work."""
from pathlib import Path
import datetime as dt
import json
import os
import shutil
import time

ROOT = Path(__file__).resolve().parents[1]
PACK = Path(r'D:\Cadence_projects\6693_PROJECT\GENUS_ASAP7_SHA256_RANDOM_V1')
START = 1792772787.0
SESSION = 'sha256_admission_20261023_001'

def publish(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n'); stream.flush(); os.fsync(stream.fileno())

def main():
    marker=ROOT/'runs/bootstrap.json'
    if marker.exists():
        print(json.dumps({'status':'already_initialized','bootstrap':str(marker)}))
        return
    for directory in ('config','docs','sources'):
        shutil.copytree(PACK/directory,ROOT/directory,dirs_exist_ok=True)
    for name in ('CODEX_TASK.md','README_ZH.md','PACK_PREPARATION.json'):
        shutil.copy2(PACK/name,ROOT/name)
    shutil.copy2(PACK/'tools/fetch_locked_sources.py',ROOT/'tools/fetch_locked_sources.py')
    for directory in ('src/genus_random','flow','verification','tests','runs/admission','runs/deployment','results','deliverables'):
        (ROOT/directory).mkdir(parents=True,exist_ok=True)
    ledger=ROOT/'runs/ledger.jsonl'
    event={'event':'phase_started','phase':'admission','session_id':SESSION,
           'started_utc':START,'deadline_utc':START+21600,'allowance_s':21600,
           'activation_source':'Current goal.updatedAt after objective changed to the supplied SHA256 task',
           'recorded_utc':time.time(),'protocol':'GENUS_ASAP7_SHA256_RANDOM_V1'}
    with ledger.open('x',encoding='utf-8') as stream:
        stream.write(json.dumps(event,sort_keys=True)+'\n'); stream.flush(); os.fsync(stream.fileno())
    publish(marker,{'protocol':'GENUS_ASAP7_SHA256_RANDOM_V1','session_id':SESSION,
        'goal_objective':'Execute the supplied isolated SHA256/ASAP7 random-search task',
        'source_task_package':str(PACK),'local_root':str(ROOT),'activation_utc':START,
        'activation_iso':dt.datetime.fromtimestamp(START,dt.timezone.utc).isoformat(),
        'admission_deadline_utc':START+21600,'created_utc':time.time(),
        'historical_ledger_changed':False,'historical_cost_transferred_s':0,
        'total_project_allowance_s':54000,'admission_allowance_s':21600})
    (ROOT/'MIGRATION.md').write_text(
        '# Isolated SHA256/ASAP7 experiment\n\n'
        'The retained earlier FPU/Ibex runs used slow.lib / gsclib045. This is a new\n'
        'SHA256/ASAP7 experiment under GENUS_ASAP7_SHA256_RANDOM_V1. Earlier source,\n'
        'results, states and ledgers remain unchanged; no old cost or acceptance is\n'
        'used as a native measurement or proof for this DUT.\n',encoding='utf-8')
    print(json.dumps({'status':'initialized','root':str(ROOT),'session':SESSION,
        'started_utc':START,'deadline_utc':START+21600,'elapsed_charged_s':time.time()-START}))

if __name__=='__main__':main()
