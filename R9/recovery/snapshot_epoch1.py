"""Preserve and check the actual frozen epoch1 producer before authorized repair."""
import hashlib
import json
from pathlib import Path
import shutil
import time

root=Path(__file__).resolve().parents[1]
frozen=root/'control/frozen/r9_1_epoch1'
target=frozen/'source_snapshot'
manifest=json.loads((frozen/'producer_manifest.json').read_bytes())
if target.exists(): raise ValueError('Epoch1 source snapshot already exists')
target.mkdir()
for row in manifest['files']:
    name=row['name']
    source=root.parent/name if name.startswith('R8/') else root/name
    data=source.read_bytes()
    if hashlib.sha256(data).hexdigest()!=row['sha256'] or len(data)!=row['bytes']:
        raise ValueError('Original producer already changed: '+name)
    output=target/name
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(data)
shutil.copytree(root/'config',target/'configuration')
for name in ('AUTHORIZATION_R9.md','PROJECT_STATE.json','AGENTS.md','CODEX_EXECUTION_GUIDE_ZH.md'):
    shutil.copyfile(root/name,target/name)
result={'schema':'r9_epoch1_source_snapshot_v1','created_at':time.time(),
        'producer_sha256':manifest['sha256'],'producer_files':len(manifest['files']),
        'original_files_unchanged':True,'native_launches':0}
(target/'snapshot.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
