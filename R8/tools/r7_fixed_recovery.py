"""One bounded R7 invocation repair, using the existing native supervisor.

No owner/phase creation, PDK transfer, retries, period search or legacy readiness
claim. The failed predecessor consumes one of the original five admissions;
only MMM_1, MMM_2, MMM_3, HHH remain. HME is NOT_RUN; Random C stays prohibited.
--prepare is local and read-only except its own preparation artifacts.
--run is Linux/WSL only and requires an active B3 owner and qualified raw model.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import math
import os
import statistics
import sys
import time
import types
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from genus_random import metrics, preservation_merge, remote
from genus_random.closure_budget import ClosureBudget
from genus_random.functional import verify_receipt
from genus_random.ledger import FileLock, Ledger, atomic_json, canonical_json, digest
from genus_random.native_admission import validate_context
from r7_prepare_context import NATIVE_ROOT, owner_binding, read_reference, reference

PREP = ROOT/'control/fixed_recovery'
SLOTS = ('MMM_1', 'MMM_2', 'MMM_3', 'HHH')
PREFIX = 'r7_repair_fixed_'
NOMINAL_LOAD = 2.5727120000000004e-15
PARENT_LOCK_SHA = '1ff3656b0d32c3ae10e0e85943b497683f32f691c9f061e1f53ec190d8acc831'
RTL_ORDER = ('sha256_k_constants.v', 'sha256_w_mem.v', 'sha256_core.v', 'sha256.v')
CODE = ('tools/r7_fixed_recovery.py', 'tools/r7_fixed_worker.py', 'flow/synthesize.tcl',
        'flow/prove_sha_state_mapping.do', 'src/genus_random/metrics.py',
        'src/genus_random/technology.py', 'src/genus_random/preservation_merge.py')
REPAIR_EVIDENCE = ('INVOCATION_REPAIR_R7.md', 'tools/r7_fixed.py',
    'control/fixed_preparation/preparation.json', 'control/fixed_preparation/r7_fixed_MMM_1/result.json',
    'runs/remote_control/r7_fixed_MMM_1_syn/execution.json', 'runs/remote/r7_fixed_MMM_1_syn/request.json',
    'control/fixed_recovery/tcl_equivalence.json')


def canonical_bound_paths(values):
    """Canonical Tcl list for this exact bound no-special-character path set."""
    if not values or any(not value.startswith('/') or any(c.isspace() or c in '\\{}[]$;"' for c in value) for value in values):
        raise ValueError('Bound path needs unsupported Tcl quoting; no implicit alternate invocation')
    return ' '.join(values)


def recovery_owner(budget):
    phase=budget.active('B3_fixed')
    if phase['started_utc']!=1793038583.0655465 or phase['original_deadline_utc']!=1793054780.3403478:
        raise ValueError('Recovery cannot reopen or extend the original B3 owner')
    admissions=[r for r in budget.events() if r.get('phase_id')=='B3_fixed' and r.get('event')=='native_admitted']
    allowed={'r7_fixed_MMM_1'}|{PREFIX+slot for slot in SLOTS}
    if (not admissions or admissions[0]['operation_id']!='r7_fixed_MMM_1' or len(admissions)>5
            or any(r['operation_id'] not in allowed or r['kind']!='fixed_sha_trial' for r in admissions)):
        raise ValueError('Recovery requires the charged failed predecessor and at most four new trials')
    terminals=[r for r in budget.events() if r.get('operation_id')=='r7_fixed_MMM_1' and r.get('event')=='native_terminal']
    if len(terminals)!=1 or terminals[0].get('terminal') is not True or terminals[0].get('native_executed') is not True:
        raise ValueError('Actual failed predecessor must remain terminal and charged')
    return phase


def load(path):
    return json.loads(Path(path).read_bytes())


def absolute_ref(path):
    path = Path(path).resolve()
    raw = path.read_bytes()
    return {'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def native_ref(path, raw):
    return {'path': path, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def local_path(value):
    if sys.platform == 'win32' and value.startswith('/mnt/d/'):
        return Path('D:/'+value[7:])
    if sys.platform == 'linux' and value.startswith('D:/'):
        return Path('/mnt/d/'+value[3:])
    return Path(value)


def normalized_native(value):
    # Site canonicalisation may prepend /homes to the same bound workdir.
    # This alias is used only within this exact new workspace, never globally.
    prefix='/homes'+NATIVE_ROOT
    return value[6:] if value == prefix or value.startswith(prefix+'/') else value


def verify_functional():
    old = ROOT.parent/'GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1'
    lock = old/'experiment.lock.json'
    if absolute_ref(lock)['sha256'] != PARENT_LOCK_SHA:
        raise ValueError('Immutable original baseline lock changed')
    parent = load(lock)
    mappings = {'/mnt/d/': 'D:/'} if sys.platform == 'win32' else None
    receipts = []
    for name, status in (('positive', 'passed'), ('negative', 'negative_control_detected')):
        path = old/'runs/functional_001'/name/'receipt.json'
        receipt = verify_receipt(path, path_mappings=mappings)
        if receipt['status'] != status:
            raise ValueError('Actual retained functional qualification failed')
        rtl = receipt['prepared_inputs']['rtl']
        for relative, expected in parent['inputs']['functional_inputs']['rtl'].items():
            if rtl[relative]['sha256'] != expected['sha256'] or absolute_ref(ROOT/relative)['sha256'] != expected['sha256']:
                raise ValueError('Functional qualification does not bind the fixed four RTL inputs')
        receipts.append(absolute_ref(path))
    return parent, receipts


def prepare(selected_path, tool_snapshot):
    PREP.mkdir(parents=True, exist_ok=True)
    parent, functional = verify_functional()
    baseline_path = ROOT/'model_candidate/predeclared_plan/sources/baseline_contract.json'
    baseline = load(baseline_path)
    if baseline['clock']['period_s'] != 1e-9 or baseline['constraints']['output_load']['nominal_output_load_F'] != NOMINAL_LOAD:
        raise ValueError('Immutable 1ns baseline/load differs')
    selected = load(selected_path)
    tools = load(tool_snapshot)
    if tools.get('schema') != 'r7_fixed_tool_snapshot_v1' or tools.get('real_remote_observation') is not True:
        raise ValueError('Exact read-only remote executable snapshot required')
    wanted_tools = ['/tools/cadence/GENUS/21.16/bin/genus', '/tools/cadence/CONFRML/21.20/bin/lec', remote.NATIVE_PYTHON]
    if [r['path'] for r in tools['tools']] != wanted_tools or any(set(r) != {'path','sha256','bytes'} for r in tools['tools']):
        raise ValueError('Exactly selected Genus, Conformal and native Python byte references required')
    sources = load(ROOT/'model_candidate/input_binding/source_manifest.json')['entries']
    derivations = []
    for row in selected['inputs'][:5]:
        matches = [x for x in sources if x['source']['path'] == row['path'] and x['source']['sha256'] == row['sha256']]
        if len(matches) != 1 or matches[0]['content']['transform'] != 'gzip_decompress':
            raise ValueError('Actual gzip source/content binding absent')
        derivations.append({'source': {k: row[k] for k in ('path', 'sha256', 'bytes')},
                            'decoded': {k: matches[0]['content'][k] for k in ('sha256', 'bytes')}})
    failure=load(ROOT/'runs/remote_control/r7_fixed_MMM_1_syn/execution.json')
    if failure.get('execution_status')!='tool_error' or failure.get('exit_code')!=3 or failure.get('terminal') is not True:
        raise ValueError('Bound invocation failure differs from the terminal actual execution')
    proof=load(PREP/'tcl_equivalence.json')
    if proof.get('both_environment_lists_equivalent') is not True or proof.get('native_EDA_launches')!=0:
        raise ValueError('Actual-list Tcl equivalence evidence is required')
    value = {'schema': 'r7_fixed_recovery_preparation_v1', 'slots': list(SLOTS),
        'scientific_claim': 'Bounded invocation correction under the unchanged qualified scientific model; incomplete five-slot milestone',
        'recovery_evidence':[reference(ROOT/path) for path in REPAIR_EVIDENCE],
        'original_owner_start_utc':1793038583.0655465,'original_owner_deadline_utc':1793054780.3403478,
        'original_complete_trial_maximum':5,'failed_predecessor_consumed':1,'maximum_recovery_admissions':4,
        'HME':'NOT_RUN_remaining_admission_count_exhausted','Random_C':'NOT_ADMITTED',
        'baseline': reference(baseline_path), 'selected_manifest': reference(selected_path),
        'parent_lock': absolute_ref(ROOT.parent/'GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/experiment.lock.json'),
        'functional_receipts': functional, 'code': [reference(ROOT/p) for p in CODE],
        'tool_snapshot': reference(tool_snapshot), 'tools': tools['tools'],
        'rtl': [reference(ROOT/'vendor/tutorial_genus/sources'/name) for name in RTL_ORDER],
        'frozen_policy': parent['resolved_contract']['technology']['actual_dont_use_policy']['values'],
        'gzip_derivations': derivations, 'period_s': 1e-9, 'nominal_output_load_F': NOMINAL_LOAD,
        'effective_output_load_F': 2.573e-15,
        'stage_caps': {'synthesis': 1800, 'proof': 900, 'complete': 3000, 'cleanup': 60},
        'remote_technology_copy_to_local': False}
    path = PREP/'preparation.json'
    if path.exists() and load(path) != value:
        raise ValueError('Existing preparation is immutable')
    atomic_json(path, value)
    return value


def qualify(preparation, receipt_path, deadline=None):
    from genus_random.model_validation import validate_raw_model_qualification
    for ref in preparation['code']+[preparation['baseline'], preparation['selected_manifest'], preparation['tool_snapshot']]+preparation['rtl']:
        read_reference(ref)
    for ref in preparation['recovery_evidence']:read_reference(ref)
    verify_functional()
    qualified = validate_raw_model_qualification(ROOT, receipt_path, deadline_utc=deadline)
    selected = json.loads(read_reference(preparation['selected_manifest']))
    if qualified.get('qualified') is not True or qualified.get('physical_status') != 'qualified_revised':
        raise ValueError('Raw model is not fully qualified for fixed SHA')
    if any(qualified.get(k) != selected[k] for k in ('technology_input_sha256', 'model_setup_sha256', 'tool_build')):
        raise ValueError('Fixed selected manifest differs from freshly revalidated model')
    if qualified.get('selected_manifest') != preparation['selected_manifest']:
        raise ValueError('Fixed manifest bytes differ from the actual qualified raw-model manifest')
    return qualified, selected


def configuration(slot):
    values = ('medium',)*3 if slot.startswith('MMM_') else ('high',)*3 if slot == 'HHH' else ('high', 'medium', 'extreme')
    return dict(zip(('syn_generic_effort', 'syn_map_effort', 'syn_opt_effort'), values))


def payload(preparation, selected, trial_id, kind, synthesis=None):
    operation = trial_id+('_syn' if kind == 'synthesis' else '_lec')
    directory = NATIVE_ROOT+'/operations/'+operation
    files = {'worker.py': (ROOT/'tools/r7_fixed_worker.py').read_text(), 'pylib/genus_random/__init__.py': ''}
    for name in ('metrics', 'technology', 'preservation_merge'):
        files['pylib/genus_random/'+name+'.py'] = (ROOT/'src/genus_random'/f'{name}.py').read_text()
    for name in RTL_ORDER:
        files['rtl/'+name] = (ROOT/'vendor/tutorial_genus/sources'/name).read_text()
        frozen=next(r for r in preparation['rtl'] if r['path'].endswith('/'+name))
        if hashlib.sha256(files['rtl/'+name].encode()).hexdigest()!=frozen['sha256']:
            raise ValueError('Rendered RTL bytes differ from the immutable functional baseline')
    files['synthesize.tcl' if kind == 'synthesis' else 'flow/prove_template.do'] = (
        ROOT/('flow/synthesize.tcl' if kind == 'synthesis' else 'flow/prove_sha_state_mapping.do')).read_text()
    sources = [directory+'/rtl/'+name for name in RTL_ORDER]
    refs = [dict(row) for row in selected['inputs']]
    refs += [selected[k] for k in ('loading_script', 'layer_map')]
    refs += preparation['tools']
    refs += [native_ref(directory+'/'+name, body.encode()) for name,body in files.items()]
    job = {'schema': 'r7_fixed_native_job_v1', 'kind': kind, 'input_bindings': refs,
        'technology_input_sha256': selected['technology_input_sha256'], 'model_setup_sha256': selected['model_setup_sha256']}
    environment = {'SHA_ROOT': NATIVE_ROOT}
    if kind == 'synthesis':
        config = configuration(trial_id.removeprefix(PREFIX))
        job.update(argv=['/tools/cadence/GENUS/21.16/bin/genus', '-no_gui', '-batch', '-files', directory+'/synthesize.tcl'],
            gzip_derivations=preparation['gzip_derivations'], lef_paths=[r['path'] for r in selected['inputs'][5:9]],
            frozen_policy=preparation['frozen_policy'], expected_identity={'top': 'sha256', 'configuration': config,
                'period_s': 1e-9, 'output_load_F': NOMINAL_LOAD, 'ordered_sources': sources, 'input_bindings': refs})
        tcl_list = lambda values: ' '.join('{'+x+'}' for x in values)
        environment.update(SHA_OUT=directory+'/native', SHA_TOP='sha256', SHA_CLOCK='clk', SHA_RESET='reset_n',
            SHA_RESET_KIND='asynchronous_active_low', SHA_SOURCES=tcl_list(sources), SHA_PERIOD_S='1e-9',
            SHA_LOAD_F=str(NOMINAL_LOAD), SHA_GENERIC=config['syn_generic_effort'], SHA_MAP=config['syn_map_effort'], SHA_OPT=config['syn_opt_effort'],
            SHA_LIBRARIES=canonical_bound_paths([r['path'] for r in selected['inputs'][:5]]),
            SHA_LEFS=canonical_bound_paths([r['path'] for r in selected['inputs'][5:9]]), SHA_QRC=selected['inputs'][9]['path'],
            SHA_MODEL_SETUP_TCL=selected['loading_script']['path'], SHA_MODEL_LAYER_MAP=selected['layer_map']['path'],
            SHA_MODEL_SETUP_SHA256=selected['model_setup_sha256'], SHA_INTERCONNECT_MODE='ple')
    else:
        syn = Path(synthesis['output_dir'])
        derived = load(syn/'gzip_derivations.json')
        decoded = [r['decoded'] for r in derived]
        netlist = native_ref(NATIVE_ROOT+'/operations/'+trial_id+'_syn/native/final.v', (syn/'native/final.v').read_bytes())
        job.update(golden_sources=sources, decoded_libraries=decoded, netlist=netlist['path'])
        refs.extend(decoded+[netlist])
    files['job.json'] = canonical_json(job)
    return operation, files, environment, job


def validate_observation(execution, job):
    if execution.get('terminal') is not True or execution.get('execution_status') != 'completed' or execution.get('exit_code') != 0:
        raise ValueError('Native stage is not normally completed and terminal')
    if not execution.get('accepted_before_deadline'):
        raise ValueError('Native artifacts returned after the original deadline')
    directory = Path(execution['output_dir'])
    expected = [dict(r, actual_sha256=r['sha256'], actual_bytes=r['bytes']) for r in job['input_bindings']]
    if load(directory/'input_before.json') != expected or load(directory/'input_after.json') != expected:
        raise ValueError('Real remote before/after input identity differs')
    control = ROOT/'runs/remote_control'/execution['operation_id']
    request = load(control/'native_request.json')
    state=load(directory/'state.json')
    reported={k:v for k,v in execution['native_state'].items()
              if k not in {'manager_alive_now','native_leader_alive_now','owned_alive_now'}}
    expected_argv=[a.replace('{run_dir}',execution['native_output_dir']).replace('{root}',NATIVE_ROOT) for a in request['argv']]
    if (state!=reported or load(directory/'request.json')!=request
            or execution.get('actual_host')!='cadpc12.ee.columbia.edu' or execution.get('actual_user')!='sh4801'
            or execution.get('remaining_owned')!=[] or state.get('remaining_owned_after_termination')!=[]
            or state.get('status')!='complete' or state.get('returncode')!=0
            or state.get('operation_id')!=execution['operation_id']
            or state.get('allocated_cpu_ids')!=list(range(8))
            or state.get('argv')!=expected_argv or execution.get('argv')!=expected_argv
            or any(state.get(k) is None for k in ('boot_id','manager_pid','manager_birth'))
            or not state.get('native_process',{}).get('pid') or not state['native_process'].get('birth')):
        raise ValueError('Actual authenticated request/state/process/CPU association differs')
    ended=datetime.fromisoformat(state['ended_utc'].replace('Z','+00:00')).timestamp()
    if ended>request['deadline_utc'] or request['deadline_utc']>request['resource_admission']['context']['child_admission']['effective_deadline_utc']:
        raise ValueError('Native stage exceeded its original admitted deadline')
    if json.loads(request['input_text_files']['job.json']) != job:
        raise ValueError('Authenticated native request differs from the bound fixed job')
    for name, body in request['input_text_files'].items():
        if (directory/name).read_bytes() != body.encode():
            raise ValueError('Transferred actual operation input changed: '+name)
    return directory


def replay_synthesis(execution, job, preparation):
    directory = validate_observation(execution, job)
    facts = load(directory/'technology_facts.json')
    if any(facts[k] != job[k] for k in ('technology_input_sha256', 'model_setup_sha256')):
        raise ValueError('Remote technology facts belong to another model')
    expected_derivations = []
    for row in preparation['gzip_derivations']:
        expected_derivations.append(dict(row, transform='gzip_decompress', decoded=dict(row['decoded'],
            path=NATIVE_ROOT+'/operations/'+execution['operation_id']+'/decoded_libraries/'+Path(row['source']['path']).name.removesuffix('.gz'))))
    normalized=copy.deepcopy(facts['gzip_derivations'])
    for row in normalized:
        row['decoded']['path']=normalized_native(row['decoded']['path'])
    if normalized != expected_derivations or load(directory/'gzip_derivations.json') != facts['gzip_derivations']:
        raise ValueError('Compressed and decoded source identities are not losslessly bound')
    areas = {(r['library'], r['cell']): {k:v for k,v in r.items() if k not in ('library','cell')} for r in facts['liberty_areas']}
    lefs = {r['cell']: {k:v for k,v in r.items() if k != 'cell'} for r in facts['lef_areas']}
    # Explicit R7 report replay: these two source tables were produced remotely
    # by the bound unchanged parser against real source bytes. No local PDK.
    scope = dict(metrics.__dict__, liberty_cell_areas=lambda _: areas, lef_cell_areas=lambda _: lefs)
    replay = types.FunctionType(metrics.parse_native_run.__code__, scope, argdefs=metrics.parse_native_run.__defaults__)
    replay.__kwdefaults__ = metrics.parse_native_run.__kwdefaults__
    measurement = replay(directory/'native', library_paths=['remote_verified'], lef_paths=['remote_verified'])
    policy_parser = types.FunctionType(metrics.native_policy_facts.__code__, scope)
    policy = policy_parser(directory/'native', ['remote_verified'])
    if any(policy[k] != preparation['frozen_policy'][k] for k in ('cells','dont_use_cells','scan_policy')):
        raise ValueError('Frozen dont_use or transformation policy changed')
    scalar = measurement['native_evidence']['scalars']
    expected = job['expected_identity']
    if (measurement['top'] != 'sha256' or measurement['tool_build'] != '21.16-s062_1'
            or measurement['configuration'] != expected['configuration']
            or float(scalar['clock_period']) != 1000 or float(scalar['clock_setup_uncertainty']) != 50
            or float(scalar['nominal_output_load_F']) != NOMINAL_LOAD
            or scalar['model_setup_identity'] != job['model_setup_sha256']):
        raise ValueError('Native top/build/configuration/1ns/load/model setup identity differs')
    selected = json.loads(read_reference(preparation['selected_manifest']))
    for name, wanted in (('ordered_sources',expected['ordered_sources']), ('loaded_libraries',[r['path'] for r in selected['inputs'][:5]]),
                         ('loaded_lefs',[r['path'] for r in selected['inputs'][5:9]]), ('loaded_qrc',[selected['inputs'][9]['path']])):
        if metrics._tcl_paths(scalar[name]) != wanted:
            raise ValueError('Actual ordered input load differs: '+name)
    remote_report = load(directory/'worker_result.json')
    if remote_report.get('diagnostics') or not remote_report.get('measurement',{}).get('identity_verified'):
        raise ValueError('Remote parser did not independently verify all actual source bytes')
    for key in ('mapped_standard_cell_area','worst_setup_slack_s','setup_tns_s','setup_violations','leaf_area_comparison'):
        if measurement[key] != remote_report['measurement'][key]:
            raise ValueError('Independent raw report replay differs: '+key)
    measurement['identity_verified'] = True
    measurement['ppa_feasible'] = metrics.assess_ppa(measurement)['ppa_feasible']
    measurement['identity_protocol'] = 'r7_authenticated_remote_source_bytes_and_local_raw_report_replay_v1'
    return measurement


def replay_proof(execution, job):
    directory = validate_observation(execution, job)
    binding = load(directory/'proof/binding.json')
    allowed = {normalized_native(r['path']):r['sha256'] for r in job['decoded_libraries']}
    if {normalized_native(r['path']):r['sha256'] for r in binding['libraries']} != allowed:
        raise ValueError('Proof libraries differ from the explicit gzip derivations')
    mappings = {NATIVE_ROOT+'/operations': str(ROOT/'runs/remote'), '/homes'+NATIVE_ROOT+'/operations': str(ROOT/'runs/remote')}
    def checked(ref, unused=None):
        native=normalized_native(ref['path'])
        if native in allowed:
            if ref['sha256'] != allowed[native]:
                raise ValueError('Remote-verified proof library identity changed')
            return Path(ref['path'])
        return preservation_merge._check(ref, mappings)
    # Only losslessly decoded technology files use authenticated remote byte
    # receipts. Every RTL, netlist, script and generated export is checked local.
    scope = dict(preservation_merge.__dict__, _check=checked)
    replay = types.FunctionType(preservation_merge.parse_receipt.__code__, scope, argdefs=preservation_merge.parse_receipt.__defaults__)
    replay.__kwdefaults__ = preservation_merge.parse_receipt.__kwdefaults__
    actual = dict(execution, argv=load(directory/'actual_command.json')['argv'], committed_before_deadline=execution['accepted_before_deadline'])
    return replay(directory/'stdout.log', binding, actual, path_mappings=mappings)


def trial_plan(preparation, qualification, selected, slot, context, budget):
    """Bind all complete-trial fields before the existing admission validator."""
    phase = recovery_owner(budget)
    trial = PREFIX+slot
    now=budget.clock()
    remaining=budget.remaining('B3_fixed')
    # Plan before admission, conservatively within the same original owner
    # allowance. The one-second planning margin is never refunded or extended.
    child=min(now+3000, phase['original_deadline_utc']-budget.reserve_s('B3_fixed'),
              now+remaining-budget.reserve_s('B3_fixed'))-1
    inputs={'technology':selected['inputs'], 'loading_script':selected['loading_script'],
            'layer_map':selected['layer_map'], 'rtl':preparation['rtl'], 'tools':preparation['tools'],
            'producer':preparation['code'], 'baseline':preparation['baseline'],
            'functional_receipts':preparation['functional_receipts'], 'invocation_repair':preparation['recovery_evidence']}
    plan = {'schema':'r7_fixed_trial_v1','slot':slot,'reproduction_id':trial,'preparation':reference(PREP/'preparation.json'),
            'qualification':reference(ROOT/'model_candidate/qualification_r7.json'), 'configuration':configuration(slot),
            'owner_phase_id':'B3_fixed','owner_phase_start':phase['started_utc'],'owner_envelope_sha256':budget.envelope_sha256,
            'model_id':qualification['model_id'],'experiment_id':context['experiment_id'],
            'input_set_sha256':digest(inputs),'input_bindings':inputs,
            'child_deadline_utc':child,'execution_deadline_utc':child-60}
    plan['plan_sha256']=digest(plan)
    return plan


def execute_slot(preparation, qualification, selected, slot, context_path, owner):
    budget = ClosureBudget(owner)
    phase = recovery_owner(budget)
    trial = PREFIX+slot
    directory = PREP/trial
    directory.mkdir(exist_ok=True)
    with FileLock(PREP/'.claim.lock'):
        events = budget.events()
        if any(r.get('operation_id') == trial and r.get('event') == 'native_admitted' for r in events):
            raise ValueError('Fixed slot already consumed; automatic retry is forbidden')
        plan=trial_plan(preparation,qualification,selected,slot,load(context_path),budget)
        plan_sha=plan['plan_sha256']
        guard = budget.admit_native('B3_fixed','fixed_sha_trial',trial,3000,5,bindings=plan)
        deadline = min(plan['execution_deadline_utc'],guard['effective_deadline_utc']-60)
        monotonic_deadline=min(guard['effective_deadline_monotonic']-60,
                               budget.monotonic()+deadline-budget.clock())
        identity = {'pid':os.getpid(),'birth':Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
                    'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
        claim = {'reproduction_id':trial,'plan_sha256':plan_sha,'owner_phase_id':'B3_fixed',
            'owner_phase_start':phase['started_utc'],'owner_envelope_sha256':budget.envelope_sha256,
            'worker_identity':identity,'status':'claimed','operation_class':'fixed_sha_trial'}
        budget.record('B3_fixed',dict(claim,event='fixed_worker_claimed'))
        atomic_json(directory/'plan.json',plan)
    ledger = Ledger(directory/'child_ledger.jsonl')
    result = {'schema':'r7_fixed_trial_result_v1','slot':slot,'run_id':trial,'eligible':False,
              'evidence_status':'invalid','preservation_status':'not_run','diagnostics':[],'started_utc':time.time()}
    stages = []
    def stage(kind, synthesis=None):
        budget.active('B3_fixed')
        if time.monotonic()>=monotonic_deadline or time.time()>=deadline:
            raise ValueError('Complete trial original execution allowance expired')
        qualify(preparation, ROOT/'model_candidate/qualification_r7.json', deadline)
        op, files, environment, job = payload(preparation, selected, trial, kind, synthesis)
        cap = 1800 if kind == 'synthesis' else 900
        ctx = load(context_path)
        parent, _ = owner_binding(budget)
        if ctx.get('repair_owner_return') != parent or ctx['canonical_root'] != NATIVE_ROOT:
            raise ValueError('Resource context belongs to another owner/workspace')
        child = {'event':'child_stage_admitted','operation_id':op,'kind':kind,'stage_cap_s':cap,
                 'effective_deadline_utc':min(time.time()+cap,deadline),'parent_plan_sha256':plan_sha,
                 'parent_reproduction_id':trial,'worker_identity':identity,'status':'admitted','nested_cost':True}
        if ledger.events() and kind == 'synthesis':
            raise ValueError('Synthesis child already consumed')
        if kind == 'proof' and not any(r.get('kind') == 'synthesis' and r.get('terminal') is True for r in ledger.events()):
            raise ValueError('Proof requires terminal synthesis')
        ledger.append(child)
        raw = budget.envelope_path.read_text()
        ctx.update(owner_phase_id='B3_fixed',owner_phase_start=phase['started_utc'],owner_role='fixed_validation',
            owner_envelope_sha256=budget.envelope_sha256,owner_deadline_utc=child['effective_deadline_utc'],owner_status='active',
            owner_checked_utc=time.time(),owner_protocol_id=budget.envelope['protocol_id'],owner_budget_policy_source_utf8=raw,
            owner_budget_policy_sha256=budget.envelope_sha256,parent_claim=claim,parent_operation_class='fixed_sha_trial',
            child_admission=child,operation_class=kind,model_id=qualification['model_id'])
        decoded_bytes=sum(row['decoded']['bytes'] for row in preparation['gzip_derivations'])
        ctx['prediction']={'bytes':max(ctx['prediction']['bytes'],1073741824),'inodes':max(ctx['prediction']['inodes'],2000),
            'basis':'Conservative 1GiB/2000-inode active fixed slot including 46MB decoded Liberty plus reports/netlists; actual supervisor samples retained'}
        ctx['retained_growth']={'bytes':5*decoded_bytes+1073741824,'inodes':10000,
            'basis':'All five fixed slots decoded Liberty bytes plus conservative 1GiB/10000-inode reports, netlists and controls; no source technology copy'}
        # Same outer gate retains one native job, eight CPUs and conservative
        # 1GiB prediction; each slot has exactly two subordinate stage caps.
        validate_context(ctx)
        remote.NATIVE_ROOT = NATIVE_ROOT
        runner = remote.RemoteRunner(ROOT, admission_context=ctx, poll_s=3, observe_timeout_s=None)
        execution = runner.run(op,[remote.NATIVE_PYTHON,'-B','{run_dir}/worker.py','{run_dir}'],
            files,environment,child['effective_deadline_utc']+60,cap,synthesis_launch=kind=='synthesis')
        stages.append(execution)
        ledger.append({'event':'child_stage_terminal','operation_id':op,'kind':kind,'terminal':execution.get('terminal') is True,
            'execution_status':execution['execution_status'],'nested_cost':True})
        return execution,job
    try:
        synthesis, synjob = stage('synthesis')
        result['synthesis_execution'] = synthesis
        synpath = validate_observation(synthesis,synjob)
        # Every complete netlist receives full-top LEC, including PPA-infeasible
        # trials and native report parsing failures. No extra full pilot.
        complete = (synpath/'native/native_complete.txt').read_text().strip() == 'SHA_NATIVE_MEASUREMENT_COMPLETE'
        if complete and (synpath/'native/final.v').is_file():
            try:
                result['measurement'] = replay_synthesis(synthesis,synjob,preparation)
                result['evidence_status'] = 'valid'
            except (ValueError,OSError,KeyError) as error:
                result['diagnostics'].append(str(error))
            proof, proofjob = stage('proof',synthesis)
            result['proof_execution'] = proof
            result['preservation'] = replay_proof(proof,proofjob)
            result['preservation_status'] = result['preservation']['preservation_status']
            result['eligible'] = bool(result['evidence_status']=='valid' and result['measurement']['ppa_feasible'] and result['preservation']['qualified'])
        else:
            raise ValueError('Synthesis has no complete final netlist')
    except remote.RemoteObservationPending as error:
        result['diagnostics'].append(str(error));result['observation_pending']=error.receipt
        atomic_json(directory/'result.json',result)
        raise
    except (ValueError,OSError,KeyError) as error:
        result['diagnostics'].append(str(error))
    result.update(ended_utc=time.time(),elapsed_seconds=time.time()-result['started_utc'])
    atomic_json(directory/'result.json',result)
    budget.record('B3_fixed',{'event':'native_terminal','operation_id':trial,'terminal':True,
        'execution_status':'completed' if result['evidence_status']=='valid' and result['preservation_status']=='pass' else 'invalid',
        'native_started':any(r.get('started') for r in stages),'native_executed':any(r.get('started') for r in stages),
        'native_elapsed_s':sum(r.get('elapsed_s',0) or 0 for r in stages),
        'cpu_user_plus_system_s':sum(r.get('cpu_seconds',0) or 0 for r in stages),
        'cost_nested_in_phase':True,'receipt':str(directory/'result.json')})
    return result


def run(context, owner, limit):
    if sys.platform != 'linux':
        raise ValueError('Native fixed execution requires the prepared WSL owner clock')
    preparation = load(PREP/'preparation.json')
    results = []
    stopped_reason = None
    for slot in SLOTS:
        qualified, selected = qualify(preparation,ROOT/'model_candidate/qualification_r7.json')
        path = PREP/(PREFIX+slot)/'result.json'
        if path.exists():
            result = load(path)
            if result.get('evidence_status')=='valid' and result.get('preservation_status')=='pass':
                _,_,_,synjob=payload(preparation,selected,PREFIX+slot,'synthesis')
                current_measurement=replay_synthesis(result['synthesis_execution'],synjob,preparation)
                _,_,_,proofjob=payload(preparation,selected,PREFIX+slot,'proof',result['synthesis_execution'])
                current_proof=replay_proof(result['proof_execution'],proofjob)
                if (current_measurement['ppa_feasible']!=result['measurement']['ppa_feasible']
                        or current_proof['preservation_status']!='pass' or not current_proof['qualified']):
                    raise ValueError('Prior fixed result no longer passes raw replay')
        else:
            result = execute_slot(preparation,qualified,selected,slot,context,owner)
        results.append(result)
        if result.get('observation_pending') or result['evidence_status']!='valid' or result['preservation_status']!='pass':
            stopped_reason='invalid_or_unresolved_fixed_slot'
            break
        if slot.startswith('MMM_') and not result['eligible']:
            stopped_reason='MMM_infeasible'
            break
        if slot == 'MMM_3':
            areas=[r['measurement']['mapped_standard_cell_area'] for r in results[:3]]
            slacks=[r['measurement']['worst_setup_slack_s'] for r in results[:3]]
            if (max(areas)-min(areas))/statistics.median(areas)>.001 or max(slacks)-min(slacks)>5e-12:
                stopped_reason='MMM_repeat_spread_exceeds_frozen_limit'
                break
        if len(results)>=limit:
            break
    summary={'schema':'r7_fixed_recovery_summary_v1','results':results,'all_five_complete':False,
        'recovery_four_complete':len(results)==4 and all(
        r['evidence_status']=='valid' and r['preservation_status']=='pass' for r in results),
        'HME':'NOT_RUN_remaining_admission_count_exhausted','Random_C':'NOT_ADMITTED',
        'failed_predecessor_preserved_and_charged':True,'random_started':False,'legacy_canonical_ready_claim':False}
    summary['stopped_reason']=stopped_reason
    atomic_json(PREP/'summary.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='results'}))
    return 0 if summary['recovery_four_complete'] or len(results)>=limit and stopped_reason is None else 2


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare',action='store_true')
    parser.add_argument('--selected',type=Path,default=ROOT/'model_candidate/input_binding_r7/selected_inputs.json')
    parser.add_argument('--tool-snapshot',type=Path,default=ROOT/'control/fixed_preparation/tool_snapshot.json')
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--context',type=Path)
    parser.add_argument('--owner',type=Path,default=ROOT/'repair/native_20261026_r7')
    parser.add_argument('--slots',type=int,choices=range(1,5),default=1)
    args=parser.parse_args()
    if args.prepare:
        print(json.dumps({'preparation':str(PREP/'preparation.json'),'slots':prepare(args.selected,args.tool_snapshot)['slots'],'native_EDA_launches':0}))
        return 0
    if not args.run or args.context is None:
        parser.error('Use --prepare or --run --context PATH; no implicit native execution')
    return run(args.context,args.owner,args.slots)


if __name__=='__main__':
    raise SystemExit(main())
