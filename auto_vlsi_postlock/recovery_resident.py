"""Recover a parser-blocked physical attempt under its original deadline."""
import os
from pathlib import Path
import sys
import traceback
from auto_vlsi.common import ContractError,file_ref,read_json,write_json


def run(job_path,fd):
    job_path=Path(job_path).resolve()
    job=read_json(job_path)
    for ref in job['package_files']+[job['protocol'],job['recovery']['prior_result']]:
        if file_ref(ref['path']) != ref:
            raise ContractError('Physical recovery input changed')
    prior=read_json(job['recovery']['prior_result']['path'])
    if prior['clock'] != job['original_physical_clock']:
        raise ContractError('Physical recovery clock differs from the historical attempt')
    try:
        from .physical_workflow import run as physical
        result=physical(job['main_root'],job['confirmation_root'],job['output_root'],fd,
            clock_anchor=job['original_physical_clock'],recovery=job['recovery'])
        write_json(job_path.parent/'completion.json',{'status':result['status'],
            'result':file_ref(Path(job['output_root'])/'physical_result.json'),
            'source_invocation':file_ref(job_path),'main_history_modified':False,
            'original_physical_clock_preserved':True})
    except BaseException as error:
        write_json(job_path.parent/'failure.json',{'error':type(error).__name__+': '+str(error),
            'traceback':traceback.format_exc(),'main_clock_renewed':False,'physical_clock_renewed':False})
        raise
    finally:
        try: os.close(fd)
        except OSError: pass


if __name__=='__main__':
    run(sys.argv[1],int(sys.argv[2]))
