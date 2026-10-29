"""Frozen phase-spec budgets. Legacy records are readable, never executable."""
from pathlib import Path
import hashlib, json, math, re, time
from .ledger import Ledger, FileLock

V2 = 'recovery_budget_envelope_v2'

def _number(value, name, minimum=0):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<minimum:
        raise ValueError('Invalid '+name)
    return float(value)

def phase_spec(envelope, pid):
    if envelope.get('schema') == V2:
        if pid not in envelope.get('phase_specs',{}):raise ValueError('Undeclared phase: '+str(pid))
        return envelope['phase_specs'][pid]
    return {'role':'publication' if pid=='C4' else 'legacy',
            'budget_group':'maintenance' if pid.startswith('C') else 'conditional_validation',
            'allowance_s':envelope.get('phase_allocations_s',{}).get(pid), 'native_operations':{}}

def validate_budget_records(envelope, events, *, envelope_sha256=None, require_terminal=False):
    """Shared pure producer/consumer validation; inconsistent identities fail closed."""
    result={};v2=envelope.get('schema')==V2;admitted={};terminal=set();native_counts={};terminal_rows={}
    for event in events:
        kind=event.get('event');pid=event.get('phase_id')
        if v2 and event.get('envelope_sha256') and envelope_sha256 and event['envelope_sha256']!=envelope_sha256:
            raise ValueError('Frozen envelope identity differs')
        if kind=='phase_started':
            if pid in result:raise ValueError('Phase reopened: '+str(pid))
            if any(row['status']=='active' for row in result.values()):raise ValueError('Simultaneous active phases')
            if v2:
                spec=phase_spec(envelope,pid)
                if any(dep not in result or result[dep]['status']=='active' for dep in spec['depends_on']):
                    raise ValueError('Required predecessor not terminal: '+pid)
                for key in ('role','budget_group','native_operations','allowance_s'):
                    if event.get(key)!=spec[key]:raise ValueError('Phase specification differs: '+key)
                pre=_number(event.get('prestart_measured_charge_s',0),'prestart charge')
                if pre and (pid!=envelope.get('initial_charge_owner') or pre!=envelope.get('initial_contract_read_measured_s')):
                    raise ValueError('Unbound prestart cost')
                if abs(event['original_deadline_utc']-event['started_utc']+pre-spec['allowance_s'])>1e-5:
                    raise ValueError('Original phase interval differs')
                if event.get('envelope_sha256') is None and not (pid==envelope.get('initial_charge_owner') and event['started_utc']==envelope.get('created_utc')):
                    raise ValueError('Phase envelope identity missing')
            result[pid]=dict(event,status='active')
        elif kind=='phase_finished':
            if pid not in result or result[pid]['status']!='active':raise ValueError('Unmatched phase terminal')
            old=result[pid]
            if event.get('status') in (None,'','active'):raise ValueError('Terminal status required')
            if v2:
                elapsed=_number(event['ended_utc']-old['started_utc'],'measured interval')
                pre=old.get('prestart_measured_charge_s',0);tail=_number(event.get('conservative_tail_charge_s',0),'tail')
                expected_tail=envelope['reserves_s']['S5_delivery_conservative_tail']
                if tail and (phase_spec(envelope,pid)['role']!='publication' or tail!=expected_tail):raise ValueError('Unallocated publication tail')
                if abs(event['measured_elapsed_s']-elapsed)>1e-5 or event.get('prestart_measured_charge_s',0)!=pre:raise ValueError('Measured/prestart accounting differs')
                if abs(event['charged_s']-elapsed-pre-tail)>1e-5:raise ValueError('Cost not elapsed plus prestart plus tail once')
                if event['original_deadline_utc']!=old['original_deadline_utc']:raise ValueError('Deadline changed at closure')
                if event.get('status')=='skipped' and (not old.get('conditional_skip') or not event.get('details',{}).get('reason') or not event['details'].get('gate_evidence')):
                    raise ValueError('Conditional skip lacks gate evidence')
                pending=[op for op,row in admitted.items() if row['phase_id']==pid and op not in terminal]
                if pending and event['status'] not in {'incomplete','observation_pending','budget_exhausted','blocked'}:
                    raise ValueError('Pending native observations require an explicit incomplete owner closure')
            result[pid].update(event)
        elif v2 and kind=='native_admitted':
            phase=result.get(pid)
            if not phase or phase['status']!='active':raise ValueError('Native admission under absent/closed owner')
            spec=phase_spec(envelope,pid);native_kind=event.get('kind');rule=spec['native_operations'].get(native_kind)
            if not rule:raise ValueError('Native class disallowed by owner role')
            cap=_number(event.get('stage_cap_s'),'native stage cap',0.000001)
            if cap>rule.get('stage_cap_s',rule.get('child_cap_s',0)):raise ValueError('Native cap exceeds frozen specification')
            op=event.get('operation_id')
            if not isinstance(op,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,100}',op) or op in admitted:raise ValueError('Native operation identity duplicated or invalid')
            if any(name not in terminal for name in admitted):raise ValueError('Previous admitted native operation remains pending')
            key=(pid,native_kind);native_counts[key]=native_counts.get(key,0)+1
            if native_counts[key]>rule['max_launches']:raise ValueError('Native count exceeds frozen specification')
            if event.get('owner_phase_started_utc')!=phase['started_utc'] or event.get('role')!=spec['role'] or event.get('original_phase_deadline_utc')!=phase['original_deadline_utc']:
                raise ValueError('Native owner identity differs')
            observed=_number(event.get('observed_utc'),'native admission time');deadline=_number(event.get('effective_deadline_utc'),'native deadline')
            reserve=660 if spec['role']=='fixed_validation' else envelope['reserves_s']['S3_mapping_cleanup']
            if observed<phase['started_utc'] or deadline<=observed or deadline>min(observed+cap,phase['original_deadline_utc']-reserve)+1e-5:
                raise ValueError('Native deadline exceeds its frozen owner or stage')
            if native_kind=='complete_fixed_trial':
                bound=event.get('bindings',{})
                for name,value in {'reproduction_id':op,'owner_phase_id':pid,'owner_phase_start':phase['started_utc'],'owner_envelope_sha256':envelope_sha256}.items():
                    if bound.get(name)!=value:raise ValueError('Complete-trial owner binding differs: '+name)
                if not all(bound.get(name) for name in ('model_id','experiment_id','input_set_sha256','plan_sha256')):raise ValueError('Complete-trial model/experiment/plan/input binding required')
                if not re.fullmatch(r'[0-9a-f]{64}',bound['plan_sha256']):raise ValueError('Complete plan digest required')
                if bound.get('execution_deadline_utc',float('inf'))>bound.get('child_deadline_utc',0)-60+1e-5 or bound.get('child_deadline_utc',float('inf'))>deadline+1e-5:
                    raise ValueError('Complete child deadlines exceed admission')
            admitted[op]=event
        elif v2 and kind=='native_terminal':
            op=event.get('operation_id')
            if op not in admitted:raise ValueError('Native terminal has no admission')
            if admitted[op]['phase_id']!=pid:raise ValueError('Native terminal belongs to another owner')
            if result[pid]['status']!='active':raise ValueError('Native terminal cannot mutate a closed owner')
            if type(event.get('terminal')) is not bool:raise ValueError('Explicit native terminal/unknown disposition required')
            prior=terminal_rows.get(op)
            if prior and prior['terminal'] is True:
                if event['terminal'] is not True:raise ValueError('Confirmed native terminal cannot become pending')
                for key in ('native_executed','native_elapsed_s','cpu_user_plus_system_s'):
                    if prior.get(key) is not None and event.get(key)!=prior[key]:raise ValueError('Repeated terminal observation contradicts known '+key)
            terminal_rows[op]=event
            if event['terminal'] is True:terminal.add(op)
    if require_terminal and any(row['status']=='active' for row in result.values()):raise ValueError('Active phase remains')
    return result

