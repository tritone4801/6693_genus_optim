"""Package post-lock source only; no proprietary technology or old history."""
import argparse
import io
from pathlib import Path
import tarfile
from auto_vlsi.common import canonical,file_ref,write_json


def build(out):
    checkout=Path(__file__).parents[1]
    package=checkout/'auto_vlsi_postlock'
    files={}
    for p in package.glob('*.py'):
        files['auto_vlsi_postlock/'+p.name]=p
    for name in ('capability.tcl','confirmation_derivation.json'):
        files['auto_vlsi_postlock/'+name]=package/name
    for p in (package/'prepared/templates_04').iterdir():
        if p.is_file(): files['auto_vlsi_postlock/prepared/templates_04/'+p.name]=p
    for name in ('admission.py','settings_readback.py'):
        files['R9/physical/'+name]=checkout/'R9/physical'/name
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    refs=[file_ref(p,logical_path=name) for name,p in sorted(files.items())]
    manifest={'schema_version':'auto_vlsi.postlock_deployment.v1','files':refs,
              'scope':'source-only post-lock orchestration and physical templates; no search history or protected PDK copies'}
    target=out/'postlock_source.tar.gz'
    with tarfile.open(target,'w:gz') as archive:
        for name,p in sorted(files.items()):
            raw=p.read_bytes();info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o444;info.mtime=0
            archive.addfile(info,io.BytesIO(raw))
        raw=canonical(manifest);info=tarfile.TarInfo('postlock_manifest.json');info.size=len(raw);info.mode=0o444;info.mtime=0
        archive.addfile(info,io.BytesIO(raw))
    result=file_ref(target)
    write_json(out/'bundle.json',result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True)
    print(build(parser.parse_args().out))
