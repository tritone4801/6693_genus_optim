"""Build a source-only, hash-bound budget amendment deployment."""
import argparse
import io
from pathlib import Path
import tarfile
from auto_vlsi.common import canonical, file_ref, write_json

checkout = Path(__file__).parents[1]
package = Path(__file__).parent


def build(destination):
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    names = ('runtime_patch.py', 'sitecustomize.py', 'test_budget.py', 'resident_worker.py')
    base_names = ('state.py', 'resources.py', 'acceptance.py', 'commit.py', 'controller.py',
        'entry.py', 'c0_job.py', 'search.py', 'native.py', 'proof.py', 'runtime.py', 'configuration.py', 'report.py')
    manifest = {'schema_version': 'auto_vlsi.budget_runtime_source_bundle.v1',
        'sources': [file_ref(package/n, logical_path=n) for n in names],
        'base_sources': [file_ref(checkout/'auto_vlsi'/n, logical_path='auto_vlsi/'+n) for n in base_names]}
    target = destination/'budget_amendment_source.tar.gz'
    with tarfile.open(target, 'w:gz') as archive:
        for name in names:
            raw = (package/name).read_bytes()
            info = tarfile.TarInfo(name); info.size = len(raw); info.mode = 0o444; info.mtime = 0
            archive.addfile(info, io.BytesIO(raw))
        raw = canonical(manifest)
        info = tarfile.TarInfo('source_manifest.json'); info.size = len(raw); info.mode = 0o444; info.mtime = 0
        archive.addfile(info, io.BytesIO(raw))
    result = file_ref(target)
    write_json(destination/'bundle.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', required=True)
    print(build(parser.parse_args().out))
