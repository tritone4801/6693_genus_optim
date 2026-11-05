"""Capture real local software/fault qualification with portable source identities."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time
from auto_vlsi.common import check_ref, file_ref, write_json
from auto_vlsi.configuration import implementation_files


def run(out):
    checkout, out = Path(__file__).parents[2].resolve(), Path(out).resolve()
    out.mkdir(parents=True,exist_ok=False)
    inputs = [file_ref(r['path'],logical_path=Path(r['path']).relative_to(checkout).as_posix()) for r in implementation_files(checkout)]
    temporary=Path(tempfile.gettempdir())/('auto_vlsi_qualification_'+str(time.time_ns()))
    argv = [sys.executable,'-m','pytest','auto_vlsi_tests','-q','--basetemp='+str(temporary),'--junitxml='+str(out/'local_software_tests.xml')]
    started = time.time()
    with (out/'pytest.log').open('xb') as stream:
        done = subprocess.run(argv,cwd=checkout,stdout=stream,stderr=subprocess.STDOUT,check=False)
    for ref in inputs:
        check_ref(checkout,ref)
    result = {'schema_version':'auto_vlsi.software_qualification.v1','argv':argv,'exit_code':done.returncode,
        'started_utc':started,'ended_utc':time.time(),'inputs':inputs,'source_environment':{'platform':platform.platform(),'python':sys.version,
        'affinity':sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None},
        'xml':file_ref(out/'local_software_tests.xml',logical_path='local_software_tests.xml'),
        'stdout':file_ref(out/'pytest.log',logical_path='pytest.log'),
        'scope':'software/harmless local subprocess faults; native hardware, full proof and synthesis are separately qualified'}
    write_json(out/'execution.json',result)
    print({'exit_code':done.returncode,'execution':file_ref(out/'execution.json')})
    return done.returncode


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',required=True)
    args=parser.parse_args()
    raise SystemExit(run(args.out))
