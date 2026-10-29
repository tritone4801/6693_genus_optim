#!/usr/bin/env python3
"""Run the same helper behaviors in actual Linux Tcl plus real symlink cases."""
import argparse
import ast
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def binding(path):
    path=Path(path);raw=path.read_bytes()
    return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tclsh',type=Path,required=True)
    p.add_argument('--library',type=Path)
    p.add_argument('--lib-dir',type=Path)
    p.add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args()
    if os.name!='posix':p.error('Actual Linux execution is required')
    out=args.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    source=HERE/'test_sdc_export.py';tree=ast.parse(source.read_text(encoding='utf-8-sig'))
    constants={}
    for node in tree.body:
        if isinstance(node,ast.Assign):
            for target in node.targets:
                if isinstance(target,ast.Name) and target.id in {'MOCK','SDC'}:constants[target.id]=ast.literal_eval(node.value)
    assert set(constants)=={'MOCK','SDC'}
    expected={node.name for cls in tree.body if isinstance(cls,ast.ClassDef) and cls.name=='ExportHelperTests' for node in cls.body if isinstance(node,ast.FunctionDef) and node.name.startswith('test_')}
    assert len(expected)==20
    mock=out/'current_write_sdc_mock.tcl';mock.write_text(constants['MOCK'],encoding='utf-8')
    fixture=out/'current_sdc_fixture.sdc';fixture.write_bytes(constants['SDC'].encode())
    temporary=Path(tempfile.mkdtemp(prefix='r9_2_sdc_linux_')).resolve()
    assert temporary.parent==Path(tempfile.gettempdir()).resolve() and temporary.name.startswith('r9_2_sdc_linux_')
    env=dict(os.environ)
    if args.library:env['TCL_LIBRARY']=str(args.library.resolve())
    if args.lib_dir:env['LD_LIBRARY_PATH']=str(args.lib_dir.resolve())
    argv=[str(args.tclsh.resolve()),str(HERE/'linux_sdc_export_mock.tcl'),str(HERE.parent/'sdc_export.tcl'),str(mock),str(fixture),str(temporary)]
    result=subprocess.run(argv,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',timeout=45)
    log=out/'linux_sdc_export_mocks.log';log.write_text(result.stdout,encoding='utf-8')
    passed=re.findall(r'^LINUX_TEST_PASS (\S+)$',result.stdout,re.M)
    failed=re.findall(r'^LINUX_TEST_FAIL (\S+)',result.stdout,re.M)
    summary=re.findall(r'^LINUX_MOCK_SUMMARY passed=(\d+) failed=(\d+) total=(\d+) tcl=(\S+) platform=(\S+) native_tools_launched=0$',result.stdout,re.M)
    all_windows_covered=expected.issubset(set(passed))
    actual_linux_links={'linux_real_output_symlink_is_rejected','linux_real_destination_symlink_is_rejected','linux_real_parent_symlink_is_rejected','linux_real_owned_root_symlink_is_rejected'}
    success=result.returncode==0 and not failed and len(passed)==26 and len(set(passed))==26 and all_windows_covered and actual_linux_links.issubset(passed) and len(summary)==1 and summary[0][:3]==('26','0','26') and summary[0][4]=='unix'
    record={'schema':'r9_2_actual_linux_tcl_mock_validation_v1','status':'pass' if success else 'failed','observed_at_utc':datetime.now(timezone.utc).isoformat(),'exit_code':result.returncode,'argv':argv,'tests_passed':len(passed),'failed_cases':failed,'test_names':passed,'same_twenty_windows_behaviors_covered':all_windows_covered,'actual_linux_symlink_cases':sorted(actual_linux_links & set(passed)),'additional_linux_cases':sorted(set(passed)-expected),'tcl_patchlevel':summary[0][3] if summary else None,'platform':summary[0][4] if summary else None,'retained_temporary_workspace':str(temporary),'helper':binding(HERE.parent/'sdc_export.tcl'),'python_windows_test_source':binding(source),'linux_test_source':binding(HERE/'linux_sdc_export_mock.tcl'),'runner':binding(Path(__file__)),'interpreter':binding(args.tclsh.resolve()),'log':str(log),'environment_overrides':{k:env[k] for k in ('TCL_LIBRARY','LD_LIBRARY_PATH') if k in env},'new_native_tools_launched':0,'innovus_qualification_status':'not_run','claim_boundary':'Actual local Linux Tcl and POSIX filesystem helper behavior with mocked write_sdc only. It does not establish installed Innovus API compatibility, complete SDC constraint preservation, baseline qualification or physical sign-off.'}
    (out/'validation.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:record[k] for k in ['status','exit_code','tests_passed','failed_cases','same_twenty_windows_behaviors_covered','actual_linux_symlink_cases','tcl_patchlevel','platform','new_native_tools_launched']}))
    if not success:print(result.stdout[-7000:])
    return 0 if success else 1


if __name__=='__main__':raise SystemExit(main())
