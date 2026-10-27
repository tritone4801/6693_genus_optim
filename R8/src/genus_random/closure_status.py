"""Independent study, evidence and publication states; no phase mutations."""
from copy import deepcopy
import json
from pathlib import Path


def _status(value, default='unknown'):
    return value.get('status', default) if isinstance(value, dict) else value if isinstance(value, str) else default


def derive_status(gate_results, *, study_id, physical_model_id=None,
                  repair_status='in_progress', publication_result=None):
    gates = gate_results or {}
    technology = _status(gates.get('technology_qualification'))
    values = {
        'campaign_execution_status': _status(gates.get('campaign_execution')),
        'technology_qualification_status': technology,
        'original_rtl_validation_status': _status(gates.get('original_rtl_validation')),
        'selected_artifact_preservation_status': _status(gates.get('selected_artifact_preservation')),
        'required_final_checks_status': _status(gates.get('required_final_checks')),
        'evidence_closure_status': _status(gates.get('evidence_closure')),
        'budget_terminal_status': _status(gates.get('budget_terminal')),
        'archive_validation_status': _status(gates.get('archive_validation')),
        'delivery_status': _status(publication_result, 'pending_publication'),
    }
    acceptable = {
        'campaign_execution_status': {'completed', 'complete'},
        'technology_qualification_status': {'qualified_equivalent', 'qualified_revised'},
        'original_rtl_validation_status': {'passed'},
        'selected_artifact_preservation_status': {'passed'},
        'required_final_checks_status': {'passed'},
        'evidence_closure_status': {'complete', 'valid'},
        'budget_terminal_status': {'closed_verified', 'complete'},
        'archive_validation_status': {'passed', 'valid'},
        'delivery_status': {'published'},
    }
    unmet = [key for key, wanted in acceptable.items() if values[key] not in wanted]
    scientific_unmet = [key for key in unmet if key not in {'archive_validation_status', 'delivery_status'}]
    overall = 'complete' if not unmet else ('evidence_incomplete' if scientific_unmet else 'pending_publication')
    return {'schema': 'closure_study_status_v1', 'study_id': study_id, 'physical_model_id': physical_model_id,
        'repair_task_status': repair_status, 'historical_study_status': 'complete' if not scientific_unmet else 'evidence_incomplete',
        'seed_winner_confirmed': deepcopy(gates.get('seed_winner_confirmed', {})), **values,
        'overall_status': overall, 'unmet_required_gates': unmet,
        'gate_evidence': deepcopy(gates), 'published_blocking_report_is_study_complete': False}


def derive_selection(final_trial, proof_receipt_ref, *, model_id, experiment_id, historical_receipt_ref):
    """Use the final trial/proof, never a preproof measurement eligibility flag."""
    measurement = final_trial.get('measurement') or {}
    proof = final_trial.get('preservation') or {}
    netlist = measurement.get('artifacts', {}).get('netlist') or {}
    if (final_trial.get('eligible') is not True or measurement.get('evidence_status') != 'valid'
            or measurement.get('ppa_feasible') is not True or measurement.get('identity_verified') is not True
            or measurement.get('coverage_complete') is not True or proof.get('qualified') is not True
            or proof.get('preservation_status') != 'pass' or not netlist.get('sha256')
            or proof.get('artifact_sha256') != netlist['sha256']):
        raise ValueError('Exact final trial measurement and preservation are not certified')
    if not proof_receipt_ref.get('sha256') or not historical_receipt_ref.get('sha256'):
        raise ValueError('Bound actual proof and unchanged historical receipt are required')
    return {'schema': 'closure_certified_selection_v1', 'run_id': final_trial['run_id'],
        'configuration': deepcopy(final_trial['configuration']), 'experiment_id': experiment_id,
        'physical_model_id': model_id, 'measurement': deepcopy(measurement),
        'certification': {'eligible': True, 'proof_status': 'passed', 'proof_receipt': deepcopy(proof_receipt_ref),
            'proof_receipt_sha256': proof_receipt_ref['sha256'], 'netlist_sha256': netlist['sha256'],
            'experiment_id': experiment_id, 'physical_model_id': model_id},
        'historical_measurement_receipt': deepcopy(historical_receipt_ref),
        'claim_scope': 'Logical/PPA certification distinct from physical-model and overall study qualification'}


def workspace_status(root, seed_summaries):
    """Conservative live-report status; offline export supplies verified gates."""
    root = Path(root)
    def read(path):
        return json.loads(path.read_text()) if path.is_file() else {}
    technology = read(root / 'repair/closure_20261024_r1/qualification/technology_qualification.json')
    functional = read(root / 'runs/functional_001/functional.json')
    final = read(root / 'runs/final_functional_47/functional.json')
    reported = lambda receipt: 'reported_passed' if receipt.get('status') == 'passed' else 'failed' if receipt.get('status') else 'unknown'
    gates = {'campaign_execution': {'status': 'completed' if len(seed_summaries) == 3 and all(row.get('confirmed') for row in seed_summaries) else 'partial'},
        'seed_winner_confirmed': {str(row['seed']): row.get('confirmed') is True for row in seed_summaries},
        'technology_qualification': technology, 'original_rtl_validation': {'status': reported(functional)},
        'selected_artifact_preservation': {'status': 'reported_passed' if all(row.get('confirmed') for row in seed_summaries) else 'unknown'},
        'required_final_checks': {'status': reported(final)}, 'evidence_closure': {'status': 'unknown'},
        'budget_terminal': {'status': 'unknown'}, 'archive_validation': {'status': 'not_yet_verified'}}
    return derive_status(gates, study_id='GENUS_ASAP7_SHA256_RANDOM_V1',
        physical_model_id=technology.get('physical_model_id'), repair_status='in_progress')
