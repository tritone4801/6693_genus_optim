"""Independent immutable quarantine for the retained SHA preservation failure.

create_hold(root, trial_path=None, diagnosis_path=None) writes only the new hold.
assert_no_preservation_hold(root) fails closed; no automatic clear is provided.
effective_trial(root, raw, qualification=None) is the shared supplement seam.
It currently refuses supplements until a concrete corrected proof is validated.
No synthesis, proof, connection, phase or budget action is started here.
"""
from copy import deepcopy
import json
from pathlib import Path
import time

from .ledger import FileLock, PROTOCOL, atomic_json, digest

HOLD='runs/admission/preservation_hold.json'
DIAGNOSIS='runs/admission/sha_preservation_diagnosis_004.json'
RESOLUTION='runs/admission/preservation_resolution.json'
REPARSE='runs/admission/sha_state_mapping_reparse_004.json'
CAUSAL_DIAGNOSIS='runs/admission/sha_preservation_diagnosis_resolution_004.json'


def _mappings(root):
    from .remote import NATIVE_ROOT
    return {NATIVE_ROOT+'/operations':str(root/'runs/remote'),'/homes'+NATIVE_ROOT+'/operations':str(root/'runs/remote'),
            NATIVE_ROOT:str(root),'/homes'+NATIVE_ROOT:str(root),'/mnt/d/Cadence_projects/'+root.name:str(root),
            'D:/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1':str(root)}


def _supplement(root, receipt):
    from .contracts import _load, _ref, _proof
    hold=validate_hold(root); maps=_mappings(root)
    _ref(receipt['hold'],root,maps); source=_load(_ref(receipt['reparse'],root,maps))
    if (source.get('schema')!='sha256_state_mapping_diagnostic_reparse_v1'
            or source.get('committed_before_deadline') is not True or source.get('new_synthesis') is not False
            or source.get('original_failed_trial_unchanged') is not True
            or source['diagnosis_deadline_utc']!=hold['diagnosis_deadline_utc']
            or not hold['diagnosis_started_utc']<=source['parsed_utc']<=hold['diagnosis_deadline_utc']):
        raise ValueError('Supplemental actual proof was not durably parsed within original diagnosis')
    _ref(source['parser_implementation'],root,maps)
    original=_load(_ref(hold['evidence']['trial'],root,maps))
    preserved=source['preservation']; actual=_proof(root,preserved,preserved['execution'],maps)
    binding=actual['binding']; old=original['preservation']['binding']
    if (actual.get('qualified') is not True or actual.get('preservation_status')!='pass'
            or actual.get('artifact_sha256')!=hold['artifact_sha256'] or binding['netlist']['sha256']!=old['netlist']['sha256']
            or binding['top']!='sha256' or original['configuration']!=hold['configuration']
            or [r['sha256'] for r in binding['golden_sources']]!=[r['sha256'] for r in old['golden_sources']]
            or [r['sha256'] for r in binding['libraries']]!=[r['sha256'] for r in old['libraries']]
            or binding['semantics']!=old['semantics']):
        raise ValueError('Supplement is not a full-scope PASS for the same exact artifact/inputs/policy')
    if actual.get('merge_points')!=6 or actual.get('cross_compare_points')!=1839:
        raise ValueError('Original six merged-state correspondence obligations are not all proved')
    cause=_load(root/CAUSAL_DIAGNOSIS)
    if (cause.get('schema')!='sha256_bounded_preservation_diagnosis_resolution_v1'
            or cause.get('status')!='native_full_scope_cause_resolved'
            or not source['parsed_utc']<=cause['recorded_utc']<=hold['diagnosis_deadline_utc']
            or cause.get('original_deadline_utc')!=hold['diagnosis_deadline_utc']
            or cause.get('same_artifact_sha256')!=hold['artifact_sha256']
            or cause.get('merge_points')!=6 or cause.get('cross_compare_points')!=1839
            or cause.get('source_RTL_modified') is not False or cause.get('new_synthesis') is not False
            or cause.get('proof_scope_weakened') is not False or cause.get('old_failure_and_cost_retained') is not True
            or not cause.get('concrete_cause')):
        raise ValueError('Concrete causal diagnosis was not completed on the exact artifact within original deadline')
    return hold, original, source, actual


def write_resolution(root, reparse_path=None, *, clock=time.time):
    from .contracts import _bound
    root=Path(root).resolve()
    with FileLock(root/'runs/.preservation_hold.lock'):
        if (root/RESOLUTION).exists():return validate_resolution(root)
        hold=validate_hold(root)
        result={'schema':'sha256_preservation_resolution_v1','protocol':PROTOCOL,'run_id':hold['run_id'],
            'hold':_bound(root/HOLD,root),'reparse':_bound(reparse_path or root/REPARSE,root),
            'cause':'Original flat state matching missed six cross-hierarchy counter-state merges and phase/state correspondence; no DUT functional failure is inferred.',
            'correction':'Native phase-sensitive mapping and hier_seq_merge; all six Golden/Golden merge obligations are themselves proved, full Golden/Revised scope retained.',
            'original_trial_unchanged':True,'new_synthesis':False,'scope_weakened':False}
        _, original, source, actual=_supplement(root,result)
        result.update(status='resolved',qualified=True,resolved_utc=clock(),
            native_parsed_utc=source['parsed_utc'],diagnosis_deadline_utc=hold['diagnosis_deadline_utc'],
            artifact_sha256=hold['artifact_sha256'],original_elapsed_seconds=original['elapsed_seconds'],
            successful_proof_seconds=actual['execution']['elapsed_seconds'],
            preserved_failed_proof_seconds=original['proof_execution']['elapsed_seconds'])
        result['supplement_complete_elapsed_seconds']=max(0,result['resolved_utc']-hold['diagnosis_started_utc'])
        result['effective_complete_elapsed_seconds']=original['elapsed_seconds']+result['supplement_complete_elapsed_seconds']
        result['resolution_hash']=digest(result)
        atomic_json(root/RESOLUTION,result)
        return result


def validate_resolution(root):
    from .contracts import _load
    root=Path(root).resolve(); receipt=_load(root/RESOLUTION)
    if (receipt.get('schema')!='sha256_preservation_resolution_v1' or receipt.get('protocol')!=PROTOCOL
            or receipt.get('qualified') is not True or receipt.get('scope_weakened') is not False
            or receipt.get('resolution_hash')!=digest({k:v for k,v in receipt.items() if k!='resolution_hash'})):
        raise ValueError('Invalid preservation resolution; hold remains active')
    hold,original,source,actual=_supplement(root,receipt)
    if (receipt['run_id']!=hold['run_id'] or receipt['artifact_sha256']!=hold['artifact_sha256']
            or receipt['native_parsed_utc']!=source['parsed_utc'] or receipt['original_elapsed_seconds']!=original['elapsed_seconds']
            or receipt['successful_proof_seconds']!=actual['execution']['elapsed_seconds']
            or receipt['preserved_failed_proof_seconds']!=original['proof_execution']['elapsed_seconds']
            or receipt['supplement_complete_elapsed_seconds']!=receipt['resolved_utc']-hold['diagnosis_started_utc']
            or receipt['resolved_utc']<source['parsed_utc']
            or receipt['effective_complete_elapsed_seconds']!=original['elapsed_seconds']+receipt['supplement_complete_elapsed_seconds']):
        raise ValueError('Preservation resolution identity/costs changed')
    return receipt


def validate_hold(root):
    from .contracts import _load, _ref
    root=Path(root).resolve(); hold=_load(root/HOLD)
    if (hold.get('schema')!='sha256_preservation_hold_v1' or hold.get('protocol')!=PROTOCOL
            or hold.get('active') is not True or hold.get('promotion_allowed') is not False
            or hold.get('hold_hash')!=digest({k:v for k,v in hold.items() if k!='hold_hash'})):
        raise ValueError('Invalid preservation hold; promotion remains stopped')
    for value in hold['evidence'].values():_ref(value,root)
    return hold


def assert_no_preservation_hold(root):
    root=Path(root).resolve()
    if (root/HOLD).exists():
        hold=validate_hold(root)
        if (root/RESOLUTION).exists():
            validate_resolution(root)
            return
        raise ValueError('Preservation promotion hold: '+hold['run_id']+
            '; original mismatch remains immutable; corrected full-scope proof required ['+str(root/HOLD)+']')


def effective_trial(root, raw, qualification=None):
    """Future validated proof overlay belongs here, never in the original trial."""
    root=Path(root).resolve()
    if (root/HOLD).exists() and validate_hold(root)['run_id']==raw.get('run_id'):
        resolution=validate_resolution(root)
        hold,original,source,actual=_supplement(root,resolution)
        from .contracts import _bound
        if raw!=original:raise ValueError('Original calibration trial changed before supplemental assessment')
        result=deepcopy(original)
        result.update(preservation=source['preservation'],proof_execution=source['preservation']['execution'],
            preservation_status='pass',eligible=bool(original['ppa_feasible']),elapsed_seconds=resolution['effective_complete_elapsed_seconds'],
            proof_supplement={'resolution':_bound(root/RESOLUTION,root),'original_failed_trial':hold['evidence']['trial'],
                'causal_diagnosis':_bound(root/CAUSAL_DIAGNOSIS,root),
                'original_failed_proof_execution':original['proof_execution'],'calibration_reuse':True,
                'original_elapsed_seconds':original['elapsed_seconds'],
                'supplement_complete_elapsed_seconds':resolution['supplement_complete_elapsed_seconds']})
        return result
    if (qualification or {}).get('preservation_supplements',{}).get(raw.get('run_id')):
        raise ValueError('Supplemental proof is pending strict diagnosis/full-scope validation; no automatic promotion')
    return deepcopy(raw)


def create_hold(root, trial_path=None, diagnosis_path=None):
    from .contracts import _load, _path, _proof_command, _ref, _bound
    from .preservation import parse_receipt, _section, _points
    from .remote import NATIVE_ROOT
    root=Path(root).resolve()
    mappings={NATIVE_ROOT+'/operations':str(root/'runs/remote'),'/homes'+NATIVE_ROOT+'/operations':str(root/'runs/remote'),
              NATIVE_ROOT:str(root),'/homes'+NATIVE_ROOT:str(root),'/mnt/d/Cadence_projects/'+root.name:str(root)}
    diagnosis_path=Path(diagnosis_path) if diagnosis_path else root/DIAGNOSIS
    diagnosis=_load(diagnosis_path); run_id=diagnosis['retained_run_id']
    if (diagnosis.get('schema')!='sha256_bounded_preservation_diagnosis_v1' or diagnosis.get('protocol')!=PROTOCOL
            or diagnosis.get('new_synthesis_allowed') is not False or diagnosis.get('promotion_allowed') is not False
            or diagnosis.get('proof_scope_weakening_allowed') is not False):
        raise ValueError('Original bounded preservation diagnosis is not explicit')
    trial_path=Path(trial_path) if trial_path else root/'results/trials'/(run_id+'.json')
    trial=_load(trial_path); old=trial['preservation']; binding=old['binding']
    child,provenance=_proof_command(root,binding,trial['proof_execution'],mappings)
    log=_ref(old['log'],root,mappings)
    parsed=parse_receipt(log,binding,child,path_mappings=mappings)
    if (trial['run_id']!=run_id or parsed.get('credible_counterexample') is not True
            or parsed.get('preservation_status')!='mismatch' or parsed.get('evidence_status')!='valid'):
        raise ValueError('Actual retained native mismatch is not independently reproducible')
    points=_points(_section(log.read_text(),'comparison'))
    non_eq=[p for p in points if p['golden'][3]=='DFF' and not p['status'].lower().startswith('equivalent')]
    eq_outputs=[p for p in points if p['golden'][3]=='PO' and p['status'].lower().startswith('equivalent')]
    netlist=_ref(binding['netlist'],root,mappings)
    directory=_path(trial['proof_execution']['output_dir'],root,mappings)
    hold={'schema':'sha256_preservation_hold_v1','protocol':PROTOCOL,'active':True,'promotion_allowed':False,
        'run_id':run_id,'classification':'credible_native_preservation_mismatch_pending_bounded_diagnosis',
        'artifact_sha256':binding['netlist']['sha256'],'configuration':trial['configuration'],
        'diagnosis_started_utc':diagnosis['started_utc'],'diagnosis_deadline_utc':diagnosis['deadline_utc'],
        'native_observations':{'non_equivalent_DFFs':len(non_eq),'equivalent_public_output_points':len(eq_outputs),
            'compared_points':len(points),'qualified':False},
        'original_cost_seconds':trial['elapsed_seconds'],'original_trial_unchanged':True,
        'resolution_policy':'same exact artifact/source/library + concrete diagnosed correction + actual complete full-top PASS; independent supplement, never overwrite original',
        'evidence':{'trial':_bound(trial_path,root),'failed_receipt':_bound(directory/'preservation.json',root),
            'native_log':_bound(log,root),'binding':_bound(directory/'proof/binding.json',root),
            'netlist':_bound(netlist,root),'diagnosis':_bound(diagnosis_path,root)}}
    if provenance:hold['original_supervisor_lineage']=provenance
    hold['hold_hash']=digest(hold)
    with FileLock(root/'runs/.preservation_hold.lock'):
        if (root/HOLD).exists():
            if validate_hold(root)!=hold:raise ValueError('Existing immutable preservation hold differs')
        else:atomic_json(root/HOLD,hold)
    return hold
