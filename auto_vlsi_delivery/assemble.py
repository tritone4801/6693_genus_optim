"""Assemble the completed experiment handoff from verified local evidence."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile
from auto_vlsi.common import file_ref


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def io_path(path):
    path=Path(path).resolve()
    return Path('\\\\?\\'+str(path)) if os.name=='nt' else path


def copy(source,target):
    source,target=Path(source),Path(target)
    if source.is_symlink():
        raise ValueError('Delivery cannot follow source symlinks')
    if source.is_dir():
        shutil.copytree(io_path(source),io_path(target))
    else:
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(io_path(source),io_path(target))


def write(path,value):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')


def assemble(workspace,evidence,archive,report,physical,qualification,bridge_runs,out):
    workspace,evidence,archive,report,physical,qualification,bridge_runs,out=map(
        lambda p:Path(p).resolve(),(workspace,evidence,archive,report,physical,qualification,bridge_runs,out))
    post=evidence/'remote/AUTO_VLSI_POSTLOCK_20261104_01'
    native=evidence/'remote/AUTO_VLSI_NATIVE_20261104_15'
    main=native/'AUTO_VLSI_MAIN_20261104_01'
    summary=read(report/'summary.json')
    if (summary['campaign']!='SEALED' or summary['budget_s']!=28800
            or summary['sealed_policy_replay']!='PASS_SEALED_HISTORY'
            or summary['fresh_confirmation'] not in ('SUPPORTED','DISCREPANT','UNAVAILABLE')
            or summary['physical_confirmation'] not in ('COMPLETE','FAILED_CONSTRAINTS','UNAVAILABLE')):
        raise ValueError('The final report is not an explicit completed outcome')
    receipt=read(evidence/'local_receipt.json')
    if Path(receipt['source_archive'])!=archive or receipt['native_tools_run']!=0:
        raise ValueError('The evidence receipt does not match the delivered archive')
    routed=read(physical/'physical_outcome.json')
    if routed['status']!=summary['physical_confirmation']:
        raise ValueError('Physical report and collected outcome differ')
    out.mkdir(parents=True,exist_ok=False)
    copy(report,out/'report')
    copy(post/'main_report_data',out/'data/main')
    copy(post/'confirmation_report_data',out/'data/confirmation')
    copy(post/'confirmation/confirmation_report.json',out/'data/confirmation_report.json')
    copy(physical,out/'data/physical')
    copy(native/'scoped_workflow_resident_20261104_01/sealed_policy_replay.json',out/'data/sealed_policy_replay.json')
    copy(qualification,out/'qualification/entry')
    for name in ('physical_recovery_01','physical_recovery_02','physical_failure_diagnostic_01','cts_readback_repair_01'):
        copy(workspace/'auto_vlsi/evidence'/name,out/'qualification'/name)
    copy(workspace/'auto_vlsi/implementation_mapping.md',out/'implementation_mapping.md')
    copy(workspace/'auto_vlsi/COMMANDS_AND_EVIDENCE.md',out/'COMMANDS_AND_EVIDENCE.md')
    copy(main/'protocol.json',out/'configuration/original_frozen_protocol.json')
    copy(post/'main_report_data/metadata.json',out/'configuration/effective_main_metadata.json')
    for name in ('amendment.json','runtime_manifest.json','invocation.json','qualification_receipt.json'):
        copy(native/'budget_amendment_8h_R1'/name,out/'configuration/eight_hour_amendment'/name)
    copy(bridge_runs/'auto_vlsi_main_20261104_01/contract_description01.json',out/'configuration/contract_description.json')
    copy(archive,out/'raw/native_evidence.tar.gz')
    copy(evidence/'export_manifest.json',out/'raw/export_manifest.json')
    copy(evidence/'local_receipt.json',out/'raw/local_receipt.json')
    preparation=workspace/'auto_vlsi/work/delivery_preparation_01'
    copy(preparation/'catalog_03',out/'catalog')
    capsule=out/'source_capsule'
    for name in ('qualified_native_base_15.tar.gz','applied_eight_hour_runtime.tar.gz',
                 'queued_postlock_source_03.tar.gz','native_dependencies_02','model_loading_inputs'):
        copy(preparation/'source_capsule'/name,capsule/name)
    for number in (4,5):
        copy(workspace/f'auto_vlsi/work/postlock_pack_{number:02d}/postlock_source.tar.gz',
             capsule/f'physical_recovery_source_{number:02d}.tar.gz')
    copy(workspace/'auto_vlsi/work/postlock_pack_06/postlock_source.tar.gz',
         capsule/'prepared_cts_readback_repair_06_NOT_NATIVE_EXECUTED.tar.gz')
    roots=['auto_vlsi','auto_vlsi_tests','auto_vlsi_amendment','auto_vlsi_postlock','auto_vlsi_delivery']
    names=subprocess.check_output(['git','ls-files','-z','--',*roots],cwd=workspace).decode().split('\0')
    names=[name for name in names if name and name!='auto_vlsi/IMPLEMENTATION_STATE.json'
        and not any(part in ('work','evidence','__pycache__') for part in Path(name).parts)]
    names+=['R9/native/scientific/'+name for name in ('__init__.py','metrics.py','preservation_merge.py','technology.py')]
    names+=['R9/physical/'+name for name in ('admission.py','settings_readback.py')]
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=workspace,text=True).strip()
    source_rows=[]
    for name in sorted(set(names)):
        copy(workspace/name,out/'implementation'/name)
        source_rows.append(file_ref(workspace/name,logical_path=name))
    write(capsule/'current_implementation_manifest.json',{'schema_version':'auto_vlsi.delivered_implementation.v1',
        'git_revision':revision,'files':source_rows,'native_base_revision':'57d238d',
        'eight_hour_runtime_revision':'828d228','queued_postlock_bundle_sha256':'289646495769e851fe7fe272de2ab6b15d7ba054ed186e65743465a72a1e524e',
        'omitted_volatile_checkpoint':'auto_vlsi/IMPLEMENTATION_STATE.json; final states are in RESULT_SUMMARY.json and the delivery receipt',
        'scope':'Current implementation/reporting/recovery source; the exact native base and supplements are separately retained'})
    sealed=read(post/'main_report_data/sealed_result.json')
    for role,trial_id in (('baseline',sealed['baseline_trial_id']),('winner',sealed['winner_trial_id'])):
        trial=next(row for row in sealed['trials'] if row['trial_id']==trial_id)
        request=trial['request']
        copy(main/request['candidate_root'],out/role/'rtl')
        output=main/request['genus_directory']/'native'
        for source,target in (('final.v','mapped_netlist.v'),('final.sdc','effective.sdc'),
                              ('effective_settings.tsv','effective_settings.tsv'),('area.rpt','area.rpt'),
                              ('setup_worst.rpt','setup_worst.rpt'),('units.rpt','units.rpt')):
            copy(output/source,out/role/target)
        write(out/role/'accepted_trial.json',trial)
        for kind in ('c1','c2','measurement'):
            source=main/f'consumption/{trial_id}/0001/{kind}.json'
            if source.is_file():
                copy(source,out/role/'consumption'/(kind+'.json'))
    copy(post/'main_report_data/core/winner_manifest.json',out/'winner/winner_manifest.json')
    task=Path('D:/Cadence_projects/6693_PROJECT/AUTO_VLSI_CODEX_TASK_PACK')
    copy(task,out/'task_pack_original')
    copy(workspace/'auto_vlsi_delivery/unpack_evidence.py',out/'tools/unpack_evidence.py')
    from .handoff_text import create_text
    create_text(out,summary,routed,revision,receipt)
    write(out/'RESULT_SUMMARY.json',dict(summary,delivery_status='COMPLETE_WITH_EXPLICIT_SCIENTIFIC_LIMITS',
        physical_cause=routed.get('cause'),code_revision=revision,main_clock_restarted=False,
        raw_regular_files=receipt['regular_files'],raw_logical_bytes=receipt['logical_bytes']))
    rows=[file_ref(path,logical_path=str(path.relative_to(out)).replace('\\','/'))
        for path in sorted(out.rglob('*')) if path.is_file()]
    write(out/'DELIVERY_MANIFEST.json',{'schema_version':'auto_vlsi.delivery.v1','created_utc':datetime.now(timezone.utc).isoformat(),
        'files':rows,'manifest_self_excluded':True,'new_eda_started':False,'raw_scientific_evidence_modified':False,
        'source_archive':file_ref(archive),'scope':'Local assembly of already sealed outcomes and supplied implementation'})
    target=out.with_suffix('.zip')
    if target.exists():
        raise ValueError('Delivery archive already exists')
    with zipfile.ZipFile(target,'x',allowZip64=True) as zipped:
        for path in sorted(out.rglob('*')):
            if path.is_file():
                method=zipfile.ZIP_STORED if path.suffix.lower() in ('.gz','.zip','.png','.whl') else zipfile.ZIP_DEFLATED
                zipped.write(path,arcname=out.name+'/'+str(path.relative_to(out)).replace('\\','/'),compress_type=method,compresslevel=6)
    expected={out.name+'/'+row['path']:row for row in rows}
    with zipfile.ZipFile(target) as zipped:
        if set(zipped.namelist())!=set(expected)|{out.name+'/DELIVERY_MANIFEST.json'}:
            raise ValueError('Delivery archive inventory differs from its manifest')
        for name,row in expected.items():
            digest=hashlib.sha256()
            with zipped.open(name) as incoming:
                while block:=incoming.read(1024**2):
                    digest.update(block)
            if digest.hexdigest()!=row['sha256'] or zipped.getinfo(name).file_size!=row['bytes']:
                raise ValueError('A packaged file differs from the supplied delivery manifest')
    result={'schema_version':'auto_vlsi.delivery_receipt.v1','status':'COMPLETE',
        'folder':str(out),'archive':file_ref(target),'regular_files_in_archive':len(rows)+1,
        'archive_inventory_and_all_file_hashes_verified':True,'native_tools_run':0,'code_revision':revision}
    write(out.parent/(out.name+'_RECEIPT.json'),result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('workspace','evidence','archive','report','physical','qualification','bridge-runs','out'):
        parser.add_argument('--'+name,required=True)
    args=vars(parser.parse_args())
    print(json.dumps(assemble(args['workspace'],args['evidence'],args['archive'],args['report'],args['physical'],
        args['qualification'],args['bridge_runs'],args['out']),sort_keys=True))
