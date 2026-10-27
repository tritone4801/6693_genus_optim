from pathlib import Path
import json
import tarfile

root=Path(__file__).resolve().parents[1]
output=root/'runs/deployment/bootstrap_payload.tar.gz'
entries=['CODEX_TASK.md','README_ZH.md','MIGRATION.md','PACK_PREPARATION.json',
 'config','docs','sources','vendor','references','source_fetch_receipts',
 'tools/remote_operation.py','tools/native_context.py','flow/discover.tcl',
 'runs/bootstrap.json','runs/ledger.jsonl']
with tarfile.open(output,'w:gz',compresslevel=3) as archive:
    for relative in entries:
        archive.add(root/relative,arcname=relative,recursive=True)
    for relative in ('runs/admission','runs/deployment','transfer','operations','results','src/genus_random','verification','tests'):
        info=tarfile.TarInfo(relative);info.type=tarfile.DIRTYPE;info.mode=0o755
        archive.addfile(info)
print(json.dumps({'payload':str(output),'bytes':output.stat().st_size,'source':'Locked public task inputs and local admission activation only'}))
