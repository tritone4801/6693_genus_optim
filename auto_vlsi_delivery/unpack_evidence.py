"""Extract the explicit regular-file evidence archive into a new local folder."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import tarfile


ROOTS = {'AUTO_VLSI_NATIVE_20261104_13', 'AUTO_VLSI_NATIVE_20261104_15',
         'AUTO_VLSI_POSTLOCK_20261104_01'}


def safe_name(value):
    path = PurePosixPath(value)
    if (path.is_absolute() or '\\' in value or ':' in value or str(path) != value
            or any(part in ('', '.', '..') or part.rstrip(' .') != part for part in path.parts)):
        raise ValueError('Unsupported archive member path: '+value)
    if value != 'export_manifest.json' and not (
            len(path.parts) >= 3 and path.parts[0] == 'remote' and path.parts[1] in ROOTS):
        raise ValueError('Unexpected archive member root: '+value)
    return path


def unpack(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    with tarfile.open(source, 'r:gz') as archive:
        members = archive.getmembers()
        if len(members) > 100001 or sum(member.size for member in members) > 12*1024**3:
            raise ValueError('Declared archive size/file bound exceeded')
        seen = set()
        for member in members:
            safe_name(member.name)
            key = member.name.casefold()
            if not member.isfile() or key in seen:
                raise ValueError('Non-regular or duplicate archive member: '+member.name)
            seen.add(key)
        manifest_member = archive.getmember('export_manifest.json')
        if manifest_member.size > 64*1024**2:
            raise ValueError('Export manifest bound exceeded')
        with archive.extractfile(manifest_member) as stream:
            manifest = json.load(stream)
        if manifest['schema_version'] != 'auto_vlsi.evidence_export.v1':
            raise ValueError('Unsupported evidence export version')
        records = {record['path']: record for record in manifest['files']}
        if len(records) != len(manifest['files']) or set(records) != {
                member.name for member in members if member.name != 'export_manifest.json'}:
            raise ValueError('The exported file inventory differs from archive members')
        destination.mkdir(parents=True, exist_ok=False)
        # Extended-length IO avoids MAX_PATH failures in the preserved native
        # hierarchy without changing Windows settings or archive logical paths.
        io_root = Path('\\\\?\\'+str(destination)) if os.name == 'nt' else destination
        for member in members:
            target = io_root.joinpath(*PurePosixPath(member.name).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            with archive.extractfile(member) as incoming, target.open('xb') as outgoing:
                while block := incoming.read(1024**2):
                    digest.update(block)
                    outgoing.write(block)
            if member.name in records:
                record = records[member.name]
                if record['bytes'] != member.size or record['sha256'] != digest.hexdigest():
                    raise ValueError('Transferred evidence differs from export: '+member.name)
        result = {'schema_version': 'auto_vlsi.local_evidence_receipt.v1',
            'source_archive': str(source), 'destination': str(destination),
            'regular_files': len(records), 'logical_bytes': sum(record['bytes'] for record in records.values()),
            'raw_artifacts_modified': False, 'native_tools_run': 0,
            'path_mapping': {'source_parent': manifest['source_parent'], 'local_parent': str(destination/'remote')},
            'scope': 'Archive transfer/extraction; no scientific result reacceptance'}
        (destination/'local_receipt.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
        return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(unpack(args.archive, args.out), sort_keys=True))
