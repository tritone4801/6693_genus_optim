#!/usr/bin/env python3
"""Fetch immutable public inputs only. Never execute upstream code or EDA tools."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import urllib.request


def check_bytes(body, item):
    if len(body) != item['size_bytes']:
        raise ValueError('byte-count mismatch: ' + item['local_path'])
    blob = hashlib.sha1(b'blob ' + str(len(body)).encode('ascii') + b'\0' + body).hexdigest()
    sha = hashlib.sha256(body).hexdigest()
    if blob != item['git_blob']:
        raise ValueError('Git-blob mismatch: ' + item['local_path'])
    if item.get('sha256') and sha != item['sha256']:
        raise ValueError('SHA256 mismatch: ' + item['local_path'])
    return sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dest', required=True, help='Absolute destination project directory')
    parser.add_argument('--include-technology', action='store_true', help='Also obtain the optional tutorial 4x ASAP7 profile (about 115 MB)')
    parser.add_argument('--verify-only', action='store_true', help='Verify already present bytes without network access')
    args = parser.parse_args()
    destination = Path(args.dest).expanduser()
    if not destination.is_absolute():
        parser.error('--dest must be absolute')
    destination = destination.resolve()
    lock_path = Path(__file__).resolve().parents[1] / 'sources' / 'SOURCE_LOCK.json'
    lock_bytes = lock_path.read_bytes()
    manifest = json.loads(lock_bytes)
    selected = set(manifest['default_groups'])
    if args.include_technology:
        selected.add('technology')
    start = time.monotonic()
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    receipt = []
    for item in manifest['files']:
        if item['group'] not in selected:
            continue
        target = (destination / item['local_path']).resolve()
        if os.path.commonpath([str(destination), str(target)]) != str(destination):
            raise ValueError('destination escape refused')
        if target.exists():
            sha = check_bytes(target.read_bytes(), item)
            action = 'verified_existing'
        else:
            if args.verify_only:
                raise FileNotFoundError('required input missing: ' + str(target))
            url = 'https://raw.githubusercontent.com/{}/{}/{}'.format(item['repository'], item['commit'], item['path'])
            request = urllib.request.Request(url, headers={'User-Agent': 'Genus-SHA256-source-lock/1'})
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read(item['size_bytes'] + 1)
            sha = check_bytes(body, item)
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.source-', delete=False) as stream:
                    temporary = Path(stream.name)
                    stream.write(body)
                    stream.flush()
                    os.fsync(stream.fileno())
                # An exclusive hard-link publication does not overwrite a concurrent file.
                os.link(temporary, target)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
            action = 'downloaded_and_verified'
        receipt.append({'path': str(target), 'group': item['group'], 'sha256': sha, 'git_blob': item['git_blob'], 'bytes': item['size_bytes'], 'action': action})
        print(action + ' ' + item['local_path'], flush=True)
    record = {
        'started_utc': started,
        'finished_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'elapsed_seconds': time.monotonic() - start,
        'source_lock_sha256': hashlib.sha256(lock_bytes).hexdigest(),
        'native_EDA_qualification': 'not_performed_by_this_tool',
        'files': receipt
    }
    receipts = destination / 'source_fetch_receipts'
    receipts.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    out = receipts / (stamp + '.json')
    with out.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
    print('Receipt: ' + str(out))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as error:
        print('SOURCE FETCH FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
