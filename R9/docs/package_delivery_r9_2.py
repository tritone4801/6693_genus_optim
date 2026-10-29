#!/usr/bin/env python3
"""Create a new private R9.2 sibling only after its actual owners settle.

Uses the existing byte-preserving copy/exclusion implementation. It never runs
EDA, changes scientific status, opens an owner, or uploads anything.
"""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL='SHA256_ASAP7_R9_2_EPOCH1_20261029'


def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def require_main(state,exec_returns,root=ROOT):
    root=Path(root).resolve()
    if state.get('execution_profile')!='r9_2' or state.get('contract_path')!='control/frozen/r9_2_epoch1/contract.json':
        raise ValueError('Actual R9.2 state and exact new frozen contract are required')
    contract=load(root/state['contract_path'])
    if contract.get('execution_profile')!='r9_2' or contract.get('owner_id')!='R9_2_EPOCH1' or contract.get('epoch_id')!='r9_2_epoch1':
        raise ValueError('Historical/foreign contract cannot authorize R9.2 delivery')
    owner=root/'control/owner_r9_2_epoch1'
    returned=load(owner/'keeper_return.json')
    if returned.get('status')!='closed' or returned.get('ended_utc') is None:
        raise ValueError('R9.2 keeper is not actually closed')
    if any(v.get('status')=='active' for v in returned.get('phases',{}).values()):
        raise ValueError('R9.2 still has an active phase')
    finalized_path=root/'results/r9_2_epoch1/completion_owner.json'
    try:
        # A present but unreadable/invalid completion must fail its own guard;
        # even a dangling symlink is present and cannot select partial instead.
        finalized_path.lstat()
    except FileNotFoundError:
        finalized_path=finalized_path.with_name('partial_owner.json')
    finalized=load(finalized_path)
    if (finalized.get('owner_id')!='R9_2_EPOCH1' or finalized.get('epoch_id')!='r9_2_epoch1'
        or finalized.get('status')!='closed' or finalized.get('cost_final') is not True
        or finalized.get('unresolved_rejections')!=[]):
        raise ValueError('R9.2 owner costs/operations remain unresolved')
    ledger=(owner/'ledger.jsonl').read_bytes()
    if ledger and not ledger.endswith(b'\n'):raise ValueError('Uncommitted main ledger tail')
    events=[json.loads(line) for line in ledger.splitlines() if line.strip()]
    for admitted,terminal in (('native_admitted','native_terminal'),('mutation_admitted','mutation_terminal')):
        started={e['operation_id'] for e in events if e.get('event')==admitted}
        ended={e['operation_id'] for e in events if e.get('event')==terminal}
        if started-ended:raise ValueError('An admitted main operation has no terminal ledger event')
    if finalized.get('unresolved_operations',[])!=[]:
        raise ValueError('R9.2 owner explicitly retains unresolved operations')
    path=Path(exec_returns).resolve()
    if not path.is_relative_to(root/'control/r9_2_development'):
        raise ValueError('Exec returns must be saved under R9.2 control')
    value=load(path)
    if (value.get('schema')!='r9_2_main_exec_returns_v1' or value.get('owner_id')!='R9_2_EPOCH1'
        or value.get('epoch_id')!='r9_2_epoch1' or value.get('protocol_id')!=PROTOCOL):
        raise ValueError('Actual matching main exec return receipt is required')
    for role in ('keeper','controller'):
        item=value.get(role,{})
        if (item.get('terminal') is not True or type(item.get('exit_code')) is not int
            or type(item.get('exec_session_id')) is not int):
            raise ValueError('Actual terminal exec return missing: '+role)
    if (root/'control/r9_2_epoch1/pending_operation.json').exists():
        raise ValueError('A pending native operation still needs reconciliation')
    return {'keeper_return':'R9/control/owner_r9_2_epoch1/keeper_return.json',
            'finalized_owner':'R9/'+finalized_path.relative_to(root).as_posix(),
            'exec_returns':str(path.relative_to(root)),
            'keeper_exit_code':value['keeper']['exit_code'],
            'controller_exit_code':value['controller']['exit_code']}


def require_physical(path,root=ROOT):
    root=Path(root).resolve();path=Path(path).resolve()
    if not path.is_relative_to(root/'physical_r9_2'):
        raise ValueError('Only the independent R9.2 physical disposition is accepted')
    value=load(path)
    if (value.get('terminal') is not True or value.get('unresolved_operations')!=[]
        or not value.get('status') or not value.get('basis')):
        raise ValueError('Actual terminal R9.2 physical disposition/basis is required')
    return {'path':'R9/'+path.relative_to(root).as_posix(),
            'status':value['status'],'basis':value['basis']}


def base_module():
    spec=importlib.util.spec_from_file_location('_r9_2_delivery_base',ROOT/'docs/package_delivery.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.EXCLUDED_ROOTS.update({
        'R9/physical_r9_2/course_flow_source':'restricted upstream checkout; pinned references retained',
        'R9/physical_r9_2/course_design_source':'restricted upstream checkout; pinned references retained',
        'R9/docs/r9_2_report_package/tmp':'rebuildable PDF renders',
        'R9/docs/r9_2_proposal_package/tmp':'rebuildable proposal PDF renders',
        'R9/docs/r9_2_presentation_package/.build':'rebuildable slide drafts and renders'})
    original_exclusion=module.exclusion
    def r9_2_exclusion(relative,is_dir):
        if any(part.startswith('.chart-data-') for part in relative.parts):
            return 'rebuildable presentation chart-workbook staging; editable workbook is embedded in the final PPTX'
        return original_exclusion(relative,is_dir)
    module.exclusion=r9_2_exclusion
    return module


def plan(module):
    # The old state is read only to retain the pinned base guidance directory.
    # Creation authority is then replaced with the actual R9.2 state and guards.
    value=module.build_plan();state=load(ROOT/'PROJECT_STATE_R9_2.json')
    value.update(schema='r9_2_private_delivery_plan_v1',project_status_observed=state,
                 scientific_completion_claim=False,execution_profile='r9_2',
                 current_guidance='project/R9/CODEX_R9_2_EXECUTION_GUIDE_ZH.md',
                 saved_evidence_replay=state.get('offline_replay'),
                 scope='Private R9.2 implementation, all saved outcomes and evidence; no new EDA or scientific validation.')
    git=shutil.which('git')
    value['source_git']={'available':False}
    if git:
        try:
            def read_git(*args):
                return subprocess.check_output([git,*args],cwd=ROOT.parent,text=True,
                    stderr=subprocess.DEVNULL,timeout=10).strip()
            if Path(read_git('rev-parse','--show-toplevel')).resolve()==ROOT.parent.resolve():
                value['source_git']={'available':True,'head':read_git('rev-parse','HEAD'),
                    'branch':read_git('branch','--show-current'),
                    'tracked_worktree_clean':not bool(read_git('status','--porcelain','--untracked-files=no'))}
        except (OSError,subprocess.SubprocessError,ValueError):
            pass
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--create',type=Path)
    parser.add_argument('--physical-disposition',type=Path,default=ROOT/'physical_r9_2/final_disposition.json')
    parser.add_argument('--main-exec-returns',type=Path,default=ROOT/'control/r9_2_development/main_exec_returns.json')
    parser.add_argument('--plan-output',type=Path)
    parser.add_argument('--zip',action='store_true')
    args=parser.parse_args()
    if args.zip and not args.create:parser.error('--zip requires --create')
    module=base_module();value=plan(module)
    if args.plan_output:module.write_new_json(args.plan_output.resolve(),value)
    if args.create:
        archive_target=args.create.resolve().with_suffix(args.create.suffix+'.zip')
        if args.zip and archive_target.exists():
            raise FileExistsError('Preserve existing archive; choose a new sibling version before copying')
        main_ref=require_main(value['project_status_observed'],args.main_exec_returns)
        physical_ref=require_physical(args.physical_disposition)
        # The shared creator calls these guards again and preserves its exclusive
        # destination/source-stability rules; no historical owner gate is used.
        module.require_closed_main=lambda state:require_main(state,args.main_exec_returns)
        module.require_physical_disposition=require_physical
        value['main_exec_returns']=main_ref
        value=module.create(value,args.create,args.physical_disposition,False)
        destination=Path(value['package_path'])
        (destination/'README.md').write_text(
            '# R9.2 private project and saved evidence\n\n'
            'Start with project/R9/README_R9_2.md and PROJECT_STATE_R9_2.json. '
            'The guide is project/R9/CODEX_R9_2_EXECUTION_GUIDE_ZH.md. '
            'Keep project/R9, project/R8 and project/baseline/R7 in their supplied positions.\n\n'
            'Scientific outcomes come from actual R9.2 completion/owner/physical receipts. '
            'The historical PROJECT_STATE.json and R9.1 results remain historical; neither copying nor ZIP creation promotes a result. '
            'Failed/unknown/partial evidence is retained. No course submission or public release is performed.\n\n'
            'PACKAGE_CONTENTS.json records the copied scope, intentional exclusions and external licensed/tool dependencies. '
            'Original receipt identities are never rewritten for relocation.\n',encoding='utf-8')
        if args.zip:
            archive=destination.with_suffix(destination.suffix+'.zip')
            if archive.exists():raise FileExistsError('Preserve existing archive; choose a new sibling version')
            with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as bundle:
                for path in sorted(destination.rglob('*')):
                    if path.is_file():bundle.write(path,(Path(destination.name)/path.relative_to(destination)).as_posix())
            value.update(archive_path=str(archive),archive_bytes=archive.stat().st_size)
    print(json.dumps({k:v for k,v in value.items() if k not in {'files','excluded','project_status_observed'}},ensure_ascii=False,indent=2))


if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,TypeError) as error:
        print(json.dumps({'status':'not_created_or_incomplete','error':str(error)}),file=sys.stderr)
        raise SystemExit(2)
