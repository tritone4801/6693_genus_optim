"""One-shot post-lock invocation; no parent selection or deadline is renewed."""
import os
from pathlib import Path
import sys
import traceback
from auto_vlsi.common import ContractError,file_ref,read_json,write_json


def run(job_path,fd):
    job_path=Path(job_path).resolve()
    job=read_json(job_path)
    root=job_path.parent
    if file_ref(job['protocol']['path'])!=job['protocol']:
        raise ContractError('Post-lock frozen protocol changed')
    for ref in job['package_files']:
        if file_ref(ref['path'])!=ref: raise ContractError('Post-lock source package changed')
    try:
        if job['phase']=='confirmation':
            from .confirmation_adapter import confirm
            result=confirm(job['main_root'],root/'confirmation',inherited_lock_fd=fd)
        elif job['phase']=='physical':
            from .physical_workflow import run as physical
            result=physical(job['main_root'],root/'confirmation',root/'physical',fd)
        else:
            raise ContractError('Unknown post-lock phase')
        write_json(root/(job['phase']+'_completion.json'),{'status':result['status'],'phase':job['phase'],
            'parent_history_modified':False,'source_invocation':file_ref(job_path)})
        return result
    except BaseException as error:
        write_json(root/(job['phase']+'_failure.json'),{'error':type(error).__name__+': '+str(error),
            'traceback':traceback.format_exc(),'parent_clock_renewed':False})
        raise
    finally:
        try: os.close(fd)
        except OSError: pass


if __name__=='__main__': run(sys.argv[1],int(sys.argv[2]))
