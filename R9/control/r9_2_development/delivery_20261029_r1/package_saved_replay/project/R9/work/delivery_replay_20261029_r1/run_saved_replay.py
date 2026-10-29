"""Delivery-only invocation guard and source-path record; no copied source edits.

Runs the unchanged copied CLI via runpy. Only the two new derived output roots
may be written. This is not an OS sandbox or fresh scientific validation.
"""
from pathlib import Path
from datetime import datetime, timezone
import contextlib
import io
import json
import os
import runpy
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PACKAGE = ROOT.parents[1]
ANALYSIS = ROOT/'results/r9_2_epoch1/analysis/package_replay_20261029_r1'
ORIGINALS = (Path('D:/Cadence_projects/6693_genus_optim_R9_2').resolve(),
             Path('D:/Cadence_projects/6693_genus_optim').resolve())
MODE = sys.argv[1] if len(sys.argv) == 2 else ''
if MODE not in {'qualification', 'analysis', 'qualification_r2', 'analysis_r2'}:
    raise SystemExit('Specify qualification or analysis, with optional _r2 record suffix')
TASK = MODE.removesuffix('_r2')
os.environ['R9_EXECUTION_PROFILE'] = 'r9_2'
sys.dont_write_bytecode = True
os.chdir(ROOT)
if TASK == 'qualification':
    argv = [str(ROOT/'tools/build_r9_2_catalog.py'), '--report',
            'evidence/r9_2_local/rtl_regression_final.json', '--qualification-output',
            str(HERE/('local_qualification_r2.json' if MODE.endswith('_r2') else 'local_qualification.json')),
            '--output', str(HERE/('action_catalog_r2.json' if MODE.endswith('_r2') else 'action_catalog.json'))]
else:
    argv = [str(ROOT/'analysis/build_results.py'), '--root', str(ROOT), '--owner',
            str(ROOT/'control/owner_r9_2_epoch1'), '--contract',
            str(ROOT/'control/frozen/r9_2_epoch1/contract.json'), '--output', str(ANALYSIS)]
for name in (MODE+'.stdout.log', MODE+'.stderr.log', MODE+'.execution.json'):
    if (HERE/name).exists():
        raise FileExistsError('Preserve the previous invocation: '+name)
if TASK == 'analysis' and ANALYSIS.exists():
    raise FileExistsError('Preserve the previous derived snapshot')

read_paths = set()
write_paths = set()
blocked = []
subprocess_requests = []
network_requests = []
def within(path, parent):
    return path == parent or path.is_relative_to(parent)
def guard(event, args):
    if event in {'subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn'}:
        subprocess_requests.append({'event':event,'target':str(args[0]) if args else ''})
        raise RuntimeError('Offline replay cannot start subprocesses')
    if event in {'socket.connect', 'socket.connect_ex'}:
        network_requests.append({'event':event})
        raise RuntimeError('Offline replay cannot make network connections')
    if event == 'open':
        raw, mode, flags = args
        if isinstance(raw, int):
            return
        path = Path(raw).resolve()
        if any(within(path, original) for original in ORIGINALS):
            blocked.append({'event':event,'path':str(path),'reason':'original repository access'})
            raise RuntimeError('Replay must read the delivery copy, not the original repo: '+str(path))
        writing = (isinstance(mode,str) and any(c in mode for c in 'wax+')) or bool(
            isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if writing:
            if not (within(path,HERE) or within(path,ANALYSIS)):
                blocked.append({'event':event,'path':str(path),'reason':'write outside new derived roots'})
                raise RuntimeError('Copied source/receipt writes are forbidden: '+str(path))
            write_paths.add(str(path))
        else:
            read_paths.add(str(path))
    elif event in {'os.mkdir','os.remove','os.rmdir','os.rename'}:
        paths = args[:2] if event == 'os.rename' else args[:1]
        for raw in paths:
            path = Path(raw).resolve()
            if not (within(path,HERE) or within(path,ANALYSIS)):
                blocked.append({'event':event,'path':str(path),'reason':'mutation outside new derived roots'})
                raise RuntimeError('Mutation outside derived replay outputs is forbidden')

sys.addaudithook(guard)
started = datetime.now(timezone.utc).isoformat()
stdout, stderr = io.StringIO(), io.StringIO()
exit_code = 0
try:
    sys.argv = argv
    # Python's direct script CLI puts its directory at sys.path[0]. runpy does
    # not do this itself; preserve that entrypoint behavior without source edits.
    sys.path.insert(0,str(Path(argv[0]).parent))
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        runpy.run_path(argv[0], run_name='__main__')
except SystemExit as error:
    exit_code = error.code if isinstance(error.code,int) else 0 if error.code is None else 1
    if error.code not in (None,0):
        stderr.write(str(error)+'\n')
except BaseException:
    exit_code = 1
    stderr.write(traceback.format_exc())
out, err = stdout.getvalue(), stderr.getvalue()
for name, value in ((MODE+'.stdout.log',out),(MODE+'.stderr.log',err)):
    with (HERE/name).open('x',encoding='utf-8') as stream:
        stream.write(value)
copied_reads = sorted(p for p in read_paths if within(Path(p),ROOT.parent))
external_reads = sorted(p for p in read_paths if not within(Path(p),ROOT.parent))
result = {'schema':'r9_2_delivery_offline_invocation_v1','mode':MODE,'started_at_utc':started,
          'ended_at_utc':datetime.now(timezone.utc).isoformat(),'cwd':str(ROOT),
          'interpreter':sys.executable,'python_version':sys.version,
          'platform':{'sys_platform':sys.platform,'os_name':os.name,
                      'windows_version':str(sys.getwindowsversion()) if hasattr(sys,'getwindowsversion') else None},
          'execution_profile':os.environ['R9_EXECUTION_PROFILE'],'unchanged_CLI_argv':argv,'exit_code':exit_code,
          'copied_project_reads':copied_reads,'external_runtime_reads':external_reads,
          'derived_writes':sorted(write_paths),'blocked_attempts':blocked,
          'subprocess_requests':subprocess_requests,'network_requests':network_requests,
          'stdout_log':str(HERE/(MODE+'.stdout.log')),'stderr_log':str(HERE/(MODE+'.stderr.log')),
          'scope':'Copied saved-evidence parsing/replay only; no native/simulator/owner/admission launch',
          'limitations':'Python-level hooks cover the unchanged CLI invocation after this wrapper imports its standard library. The original repositories remain globally visible; no OS isolation is claimed.',
          'copied_source_and_receipt_writes_permitted':False,'new_scientific_validation_claimed':False}
with (HERE/(MODE+'.execution.json')).open('x',encoding='utf-8') as stream:
    json.dump(result,stream,indent=2);stream.write('\n')
print(json.dumps({'mode':MODE,'exit_code':exit_code,'copied_project_reads':len(copied_reads),
                  'external_runtime_reads':len(external_reads),'blocked_attempts':len(blocked),
                  'subprocess_requests':len(subprocess_requests),'network_requests':len(network_requests)}))
if out:
    print(out.strip())
if err:
    print(err.strip(),file=sys.stderr)
raise SystemExit(exit_code)
