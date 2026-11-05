"""Exercise report export on already sealed qualification evidence, no EDA."""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import resource
import sys
import tarfile
import time

checkout=Path('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_NATIVE_20261104_15')
os.sched_setaffinity(0,{10,11,12,13})
os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
sys.path.insert(0,str(checkout))
from auto_vlsi.common import file_ref,read_json,write_json
root=checkout/'report_export_software_20261104_01'
if root.exists():
    raise RuntimeError('Report software check already exists; inspect its retained result')
raw=sys.stdin.buffer.read(2*1024**2+1)
if len(raw)>2*1024**2 or hashlib.sha256(raw).hexdigest()!=sys.argv[1]:
    raise RuntimeError('Source-only post-lock bundle changed')
root.mkdir()
selected={'auto_vlsi_postlock/__init__.py','auto_vlsi_postlock/analysis_ledger.py','auto_vlsi_postlock/make_report_data.py'}
with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as archive:
    manifest=json.load(archive.extractfile('postlock_manifest.json'))
    for name in sorted(selected):
        member=archive.getmember(name)
        if not member.isfile() or member.size>512*1024:
            raise RuntimeError('Unexpected report source bundle member')
        data=archive.extractfile(member).read()
        reference=next(ref for ref in manifest['files'] if ref['path']==name)
        if hashlib.sha256(data).hexdigest()!=reference['sha256'] or len(data)!=reference['bytes']:
            raise RuntimeError('Report source identity differs')
        path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data);path.chmod(0o444)
sys.path.insert(0,str(root))
from auto_vlsi_postlock.make_report_data import export
started=time.time();cpu=resource.getrusage(resource.RUSAGE_SELF)
export(checkout/'qualification',root/'data')
metadata=read_json(root/'data/metadata.json')
if metadata['context_kind']!='QUALIFICATION':
    raise RuntimeError('Software report check must not use a live formal campaign')
with (root/'data/trials.csv').open(newline='') as stream:
    rows=list(csv.DictReader(stream))
if len(rows)!=2 or any('owned_stage_cpu_seconds' not in row for row in rows):
    raise RuntimeError('The two actual sealed qualification trials did not export with scoped costs')
ended=resource.getrusage(resource.RUSAGE_SELF)
result={'schema_version':'auto_vlsi.report_export_software_check.v1','status':'PASS',
    'scope':'Report export on already sealed QUALIFICATION evidence only; not a main result or physical qualification',
    'source_bundle_sha256':sys.argv[1],'source_files':[file_ref(root/name) for name in sorted(selected)],
    'metadata':file_ref(root/'data/metadata.json'),'data_manifest':file_ref(root/'data/data_manifest.json'),
    'trial_rows':len(rows),'eda_processes_started':0,'main_history_modified':False,
    'wall_s':time.time()-started,'cpu_seconds':ended.ru_utime+ended.ru_stime-cpu.ru_utime-cpu.ru_stime,
    'process_peak_rusage_rss_bytes':ended.ru_maxrss*1024,'cpu_pool':sorted(os.sched_getaffinity(0))}
write_json(root/'result.json',result)
print(json.dumps(result,sort_keys=True))
