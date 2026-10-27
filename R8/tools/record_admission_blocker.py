from pathlib import Path
from datetime import datetime,timezone
import time,json
from genus_random.engine import load,bindings
from genus_random.budget import Budget
from genus_random.ledger import atomic_json,PROTOCOL
ROOT=Path(__file__).resolve().parents[1]
deadline=datetime(2026,10,23,17,21,10,tzinfo=timezone.utc).timestamp()
operations=['asap7_load_diagnosis_001','asap7_load_diagnosis_002','asap7_load_diagnosis_003','asap7_measure_sequential_003_syn']
facts=[]
for operation in operations:
    directory=ROOT/'runs/remote'/operation;state=load(directory/'state.json')
    if not state.get('ended_utc') or state.get('remaining_owned_after_termination')!=[]:raise ValueError('Native operation is not terminal')
    facts.append({'operation_id':operation,'native_status':state['status'],'exit_code':state['returncode'],
        'elapsed_seconds':state['elapsed_seconds'],'state':bindings([directory/'state.json'])[0]})
blocker={'schema':'sha256_admission_blocker_v1','protocol':PROTOCOL,'active':True,'bounded_diagnosis_expired':True,
    'stage':'M1_measurement_qualification','classification':'native_precision_not_qualified_within_bounded_diagnosis',
    'reason':'The corrected fine-capacitance setting and nearest-grid load rule have not completed native measurement qualification. The final tiny job was killed at its original fixed diagnostic deadline.',
    'diagnosis_started_utc':deadline-600,'diagnosis_deadline_utc':deadline,'recorded_utc':time.time(),
    'tool':{'executable':'/tools/cadence/GENUS/21.16/bin/genus','build':'21.16-s062_1','host':'cadpc12.ee.columbia.edu'},
    'nominal_output_load_F':2.572712e-15,'proposed_effective_output_load_F':2.573e-15,'proposed_quantum_F':1e-18,
    'native_qualified':False,'diagnostic_operations':facts,
    'unaffected_completed':{'source_and_environment_bootstrap':True,'native_effort_domain_size':36,
        'RTL_functional_messages_passed':371,'RTL_functional_blocks_passed':2571,
        'RTL_corrupted_answer_negative_control':'detected','tiny_full_top_equivalent_points':12,
        'tiny_full_top_output_points':8,'tiny_full_top_state_points':4,'formal_observable_negative_control':'comb[0] uniquely rejected'},
    'not_run':['locked_GCD_integration','full_frozen_measurement_smoke_set','SHA256_clock_calibration','three_SHA256_reference_measurements',
        'experiment_freeze','seed_11_search','seed_29_search','seed_47_search','M5_confirmed_winner'],
    'promotion_allowed':False,'automatic_retry_allowed':False,
    'smallest_remedy':'A separately declared protocol continuation must authorize a bounded native precision qualification while retaining this cutoff, failed attempts, and all charged costs. No PPA search may start until the actual load and complete smoke gates pass.',
    'current_budget_snapshot':Budget(ROOT).snapshot()}
path=ROOT/'runs/admission/blocker.json'
if path.exists():raise ValueError('Preserve the existing blocker rather than replacing its original facts')
atomic_json(path,blocker)
Budget(ROOT).ledger.append({'event':'admission_blocker_recorded','protocol':PROTOCOL,'recorded_utc':time.time(),
    'evidence':bindings([path])[0],'diagnosis_deadline_utc':deadline,'new_native_launch_allowed':False})
print(json.dumps({'blocker':str(path),'native_qualified':False,'cutoff_utc':deadline}))
