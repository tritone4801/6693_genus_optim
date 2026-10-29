"""Copy actual physical reporting projections into an immutable analysis snapshot.

This checks source associations for reporting. Native physical admission and the
campaign disposition remain the scientific authorities; this module starts none.
"""
import hashlib
import json
from pathlib import Path
import re


def physical_root_from_bound_contract(snapshot, contract_path):
    """Resolve only an already byte-bound physical contract's namespace.

    Contract references may be relocated by Snapshot.bound_input, but this
    routine never guesses a root from receipt paths or an unbound projection.
    The two explicit layouts retain the older fixture/contract convention.
    """
    project=Path(snapshot.root).resolve();path=Path(contract_path).resolve()
    if not path.is_relative_to(project):
        raise ValueError('Physical contract path is outside the current R9 project')
    entry=snapshot.index.get(snapshot.relative(path),{})
    if entry.get('kind')!='physical_contract' or entry.get('binding_verified') is not True:
        raise ValueError('Physical contract path lacks a verified byte binding')
    if path.name=='frozen_contract.json' and path.parent.name=='control':
        root=path.parent.parent
    elif path.name=='contract.json' and path.parent.name=='frozen' and path.parent.parent.name=='control':
        root=path.parent.parent.parent
    else:
        raise ValueError('Physical contract path has an ambiguous namespace layout')
    if root==project or not root.is_relative_to(project):
        raise ValueError('Physical namespace must be strictly inside the current R9 project')
    return root


def native_failure(snapshot, receipt, *, physical_contract_path=None):
    """Retain a native fatal diagnostic without changing its qualification."""
    if (receipt.get('qualified') is True or receipt.get('terminal') is not True
        or receipt.get('cost_final') is not True or receipt.get('raw_replay_validated') is not True):
        return None
    operation=receipt.get('operation_id')
    if not isinstance(operation,str) or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*',operation):
        return None
    refs=[r for r in (receipt.get('admission') or {}).get('native_evidence',[])
          if r.get('path')=='innovus.stdout.log']
    if len(refs)!=1:return None
    project=Path(snapshot.root).resolve()
    # Direct legacy callers retain the old namespace. capture() always supplies
    # the successfully bound contract path and never falls back on failure.
    physical=(physical_root_from_bound_contract(snapshot,physical_contract_path)
              if physical_contract_path is not None else (project/'physical').resolve())
    if physical==project or not physical.is_relative_to(project):
        raise ValueError('Physical failure namespace escapes the current R9 project')
    directory=(physical/'runs/remote'/operation).resolve()
    if not directory.is_relative_to(physical):
        raise ValueError('Physical failure operation escapes its bound namespace')
    def bound(name,expected,kind):
        path=(directory/name).resolve()
        if path.parent!=directory:
            raise ValueError('Physical failure evidence escapes its bound operation')
        raw=path.read_bytes();key=snapshot.relative(path)
        item={'path':key,'kind':kind,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
              'native_reference':expected}
        item['binding_verified']=all(item[k]==expected.get(k) for k in ('sha256','bytes'))
        snapshot.index[key]=item
        if not item['binding_verified']:raise ValueError('Physical failure source differs: '+key)
        return raw,item
    raw,source=bound('innovus.stdout.log',refs[0],'physical_failure_stdout')
    worker_raw,_=bound('worker_result.json',receipt['worker_result'],'physical_failure_worker')
    worker=json.loads(worker_raw);text=raw.decode('utf-8',errors='replace')
    errors=re.findall(r'^\*\*ERROR:\s*\(([^)]+)\):\s*([^\n]+)',text,re.M)
    stages=re.findall(r'^R9_STAGE_BEGIN\s+(\w+)\s+\d+\s*$',text,re.M)
    if not errors:return None
    code,message=errors[0]
    command=re.search(r"in command '([^']+)'",message)
    return {'run_id':receipt['run_id'],'operation_id':operation,'role':receipt['role'],
            'stage':stages[-1] if stages else None,'observed_stages':stages,
            'diagnostic_code':code,'message':message.strip(),'fatal_diagnostic_count':len(errors),
            'command':command.group(1) if command else None,
            'native_exit_code':next((s.get('exit_code') for s in worker.get('stages',[]) if s.get('name')=='innovus'),None),
            'final_proof_started':any(s.get('name')=='final_proof' for s in worker.get('stages',[])),
            'stdout_source':source,'qualification_changed':False}


def capture(snapshot, output, trials=None):
    path = snapshot.routes['RESULTS'] / 'physical/postroute.json'
    projection = snapshot.read(path, 'physical_result_projection')
    if projection is None:
        return None
    problems, receipts, synthesis_sources, failures = [], [], {}, []
    disposition, keeper = None, None
    if projection.get('schema') != 'r9_physical_result_projection_v1':
        problems.append('unsupported physical projection schema')
    if projection.get('uses_synthesis_area_as_postroute') is not False:
        problems.append('physical projection does not establish a separate routed measurement')
    if projection.get('signoff_claim') is not False:
        problems.append('physical projection has an unsupported signoff claim')
    refs = projection.get('source_refs') or {}
    contract, contract_path = snapshot.bound_input(refs.get('physical_contract') or {}, 'physical_contract')
    diagnostic_contract_path=None
    if not contract or contract.get('schema') != 'r9_physical_contract_v1' or contract.get('synthetic') is not False:
        problems.append('physical projection lacks its bound nonsynthetic frozen contract')
    else:
        try:
            physical_root_from_bound_contract(snapshot,contract_path)
            diagnostic_contract_path=contract_path
        except (ValueError,TypeError,OSError) as error:
            problems.append(str(error))
    if trials is not None and contract:
        current_contracts=[value for value in snapshot.index.values() if value.get('kind')=='frozen_contract']
        main=contract.get('main_contract') or {}
        if not any(all(value.get(key)==main.get(key) for key in ('bytes','sha256')) for value in current_contracts):
            problems.append('physical contract does not bind this analysis main contract')
    for ref in refs.get('attempts', []):
        value, _ = snapshot.bound_input(ref, 'physical_attempt')
        if value is None:
            problems.append('physical attempt source could not be bound')
        else:
            receipts.append(value)
    by_id = {row.get('run_id'): row for row in receipts}
    if len(by_id) != len(receipts):
        problems.append('duplicate physical attempt identities')
    rows = projection.get('attempts') or []
    if len(rows) != len(receipts):
        problems.append('physical projection omits or adds an attempt')
    for row in rows:
        receipt = by_id.get(row.get('run_id'))
        if receipt is None:
            problems.append('physical projection has an unbound run: ' + str(row.get('run_id')))
            continue
        admission = receipt.get('admission') or {}
        try:
            failure=(native_failure(snapshot,receipt,physical_contract_path=diagnostic_contract_path)
                     if diagnostic_contract_path is not None else None)
            if failure:failures.append(failure)
        except (ValueError,KeyError,TypeError,OSError) as error:
            problems.append(str(error))
        if receipt.get('synthetic') is True or receipt.get('synthetic_test_only') is True:
            problems.append('synthetic physical receipt is not native evidence')
        if receipt.get('qualified') is True and receipt.get('raw_replay_validated') is not True:
            problems.append('qualified physical receipt lacks independent raw replay')
        expected = {'role': receipt.get('role'), 'qualified': receipt.get('qualified') is True,
                    'execution_status': receipt.get('execution_status'),
                    'measurement': admission.get('measurement'), 'final_proof': admission.get('final_proof'),
                    'raw_evidence': admission.get('native_evidence'), 'main': receipt.get('main')}
        if any(row.get(key) != value for key, value in expected.items()):
            problems.append('physical projection differs from saved receipt: ' + str(row.get('run_id')))
        main_ref=(receipt.get('main') or {}).get('receipt')
        if main_ref:
            source, _ = snapshot.bound_input(main_ref, 'physical_input_main_receipt')
            if source is None:
                problems.append('physical input synthesis receipt could not be bound')
            elif source.get('synthetic') is not False:
                problems.append('physical input synthesis receipt is not nonsynthetic')
            else:
                if trials is not None and not any(item.get('run_id')==source.get('run_id') and item.get('accepted_receipt') is True
                    and item.get('eligible_current_epoch') is True and item.get('classification')=='valid_feasible' for item in trials):
                    problems.append('physical input is not an accepted feasible current-epoch main receipt')
                synthesis_sources[row['run_id']]={'run_id':source.get('run_id'),'candidate':source.get('candidate'),
                    'measurement':source.get('measurement'),'source_ref':main_ref}
        elif receipt.get('qualified') is True:
            problems.append('qualified physical row lacks its exact input synthesis receipt')
    final = projection.get('cost_final') is True
    for name in ('keeper_return', 'final_disposition'):
        if refs.get(name):
            value, _ = snapshot.bound_input(refs[name], 'physical_' + name)
            if value is None:
                problems.append('physical ' + name + ' source could not be bound')
            if name == 'keeper_return':
                keeper = value
            else:
                disposition = value
        elif final:
            problems.append('final physical projection lacks ' + name)
    if final:
        if not keeper or keeper.get('ended_utc') is None or keeper.get('status') not in {'closed', 'complete', 'partial', 'budget_exhausted'}:
            problems.append('physical keeper closure is unresolved')
        if not disposition or disposition.get('terminal') is not True or disposition.get('unresolved_operations') != []:
            problems.append('physical disposition is unresolved')
        elif disposition.get('status') != projection.get('status'):
            problems.append('physical disposition and projection statuses differ')
        if any(row.get('terminal') is not True or row.get('cost_final') is not True for row in receipts):
            problems.append('physical attempt remains pending in a final projection')
    comparison = bool(final and not problems and disposition
                      and disposition.get('postroute_comparison_qualified') is True
                      and disposition.get('status') == 'comparison_complete')
    if comparison and (not any(row.get('role', '').startswith('baseline') for row in rows)
                       or not any(row.get('role') == 'confirmed_winner' for row in rows)
                       or any(row.get('qualified') is not True for row in rows)):
        problems.append('qualified physical comparison lacks a complete baseline/winner cohort')
        comparison = False
    value = {'schema': 'r9_1_physical_analysis_snapshot_v1', 'projection': projection,
             'source_ref': snapshot.index[snapshot.relative(path)], 'final_disposition': disposition,
             'physical_contract': contract, 'synthesis_sources': synthesis_sources,
             'source_bindings_valid': not problems, 'comparison_qualified': comparison,
             'report_is_completion_authority': False, 'diagnostics': problems,
             'native_failures':failures}
    raw = (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False) + '\n').encode()
    target = output / 'physical_results.json'
    target.write_bytes(raw)
    snapshot.warnings.extend('physical reporting: ' + item for item in problems)
    return {'path': target.name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'source_bindings_valid': not problems, 'comparison_qualified': comparison,
            'status': projection.get('status'), 'attempts': len(rows)}
