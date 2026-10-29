#!/usr/bin/env python3
"""Export an immutable, read-only snapshot of actual R9 attempts and evidence.

This is a report builder, not an execution or campaign-completion authority.
Absent, pending, rejected and never-launched attempts stay in the tables.
"""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
import csv
from datetime import datetime,timezone
import hashlib
import json
import math
from pathlib import Path,PurePosixPath
import re
import sys
import time

SOURCE_ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(SOURCE_ROOT),str(SOURCE_ROOT/'tools'),str(SOURCE_ROOT/'runtime/src')]
import r9_config
from native.identity import canonical,digest
from protocol import completion,evidence
from genus_random.closure_budget import validate_budget_records
from physical_snapshot import capture as capture_physical

PHASES={'Q_resources':'qualification','Q_proof':'qualification','B':'baseline',
        'E':'candidate','C':'confirmation','screen_and_refine':'candidate'}
TRIAL_COLUMNS=['run_id','operation_id','phase','role','variant_id','recipe_id',
 'sources_sha256','recipe_sha256','campaign_id','epoch_id','owner_id','record_sources',
 'admitted','native_executed','terminal','pending','lifecycle_state','execution_status',
 'classification','accepted_receipt','validation_error','precheck_status','proof_status',
 'proof_scope','area_library_area','setup_wns_s','setup_tns_s','setup_violations',
 'transition_applicable','transition_violations','capacitance_applicable','capacitance_violations',
 'fanout_applicable','fanout_violations','started_at','ended_at','deadline','cost_final',
 'complete_wall_s','observed_partial_wall_s','native_wall_s','genus_wall_s','proof_wall_s',
 'measured_cpu_s','owner_elapsed_start_s','owner_elapsed_end_s','receipt_path','failure_path',
 'plan_path','critical_path_excerpt','raw_netlist_sha256','historical','eligible_current_epoch',
 'original_classification','lineage_verified','proof_normal_completion','native_exit_code','historical_disposition']
MAP_COLUMNS=['run_id','operation_id','epoch_id','historical','variant_id','recipe_id','classification','raw_netlist_sha256',
 'comment_stripped_text_sha256','text_class','histogram_sha256','histogram_class',
 'leaf_count','cell_histogram_json','cell_area_json','critical_path_source','critical_path_excerpt',
 'diagnostic_only_not_equivalence','evidence_error']
COST_COLUMNS=['category','scope','status','cost_final','complete_wall_s','observed_partial_wall_s',
 'known_native_wall_subtotal_s','native_wall_s','native_unknown_count','known_cpu_subtotal_s',
 'measured_cpu_s','cpu_unknown_count','attempts','admitted_attempts','pending_attempts',
 'no_launch_attempts','rejected_attempts','phase_ids','evidence_paths','notes','epoch_id',
 'historical','aggregation_role','included_in_current_owner_wall']


def number(value):
    return value if isinstance(value,(float,int)) and not isinstance(value,bool) and math.isfinite(value) else None


def timestamp(value):
    if isinstance(value,str):
        try:return datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()
        except ValueError:return None
    return number(value)


def scalar(value):
    if value is None:return ''
    if isinstance(value,bool):return 'true' if value else 'false'
    if isinstance(value,(dict,list)):return json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False)
    return value


def portable_path(value):
    text=str(value).replace('\\','/')
    if re.match(r'^[A-Za-z]:/',text):text='/mnt/'+text[0].lower()+text[2:]
    return PurePosixPath(text)


def path_in(root,value,*,aliases=()):
    root=Path(root).resolve()
    original=portable_path(value)
    if not original.is_absolute():
        path=(root/Path(*original.parts)).resolve()
        if path.is_relative_to(root):return path
        raise ValueError('Evidence path escapes project: '+str(value))
    for alias in (root,*aliases):
        try:relative=original.relative_to(portable_path(alias))
        except ValueError:continue
        path=(root/Path(*relative.parts)).resolve()
        if path.is_relative_to(root):return path
    raise ValueError('Evidence path escapes project: '+str(value))


def current_routes(root):
    return {name:path_in(root,getattr(r9_config,name).relative_to(SOURCE_ROOT))
            for name in ('OWNER','RESULTS','TRIAL_CONTROL','SELECTIONS','CAMPAIGN','RECOVERY_LINEAGE')}


class Snapshot:
    def __init__(self,root,owner,now,*,routes=None):
        self.root=Path(root).resolve();self.routes=routes or current_routes(self.root)
        self.owner=Path(owner or self.routes['OWNER']).resolve();self.now=now
        self.index={};self.warnings=[];self.records={}
        self.lineage={};self.historical_owner={};self.historical_ledger=[]
        self.lookup_aliases=[]

    def configure_lookup_aliases(self,binding,contract_path):
        """Map only the owner-bound contract's original R9 root to this copy.

        This changes local reporting lookup, never a receipt or native identity.
        Each resolved input must still pass its original byte/hash binding.
        """
        self.lookup_aliases=[]
        actual=self.index.get(self.relative(contract_path),{}) if contract_path else {}
        expected=binding.get('contract') or {}
        if not all(actual.get(k) is not None and actual[k]==expected.get(k) for k in ('sha256','bytes')):return
        source=(self.contract.get('golden_manifest') or {}).get('provenance_directory')
        if not isinstance(source,str):return
        original=portable_path(source)
        if (original.is_absolute() and original.name=='golden'
            and original.parent.name=='R9' and '..' not in original.parts):
            self.lookup_aliases=[str(original.parent)]

    def relative(self,path):
        path=Path(path).resolve()
        return path.relative_to(self.root).as_posix() if path.is_relative_to(self.root) else str(path)

    def read(self,path,kind,default=None):
        path=Path(path);key=self.relative(path)
        if not path.is_file():return default
        raw=path.read_bytes()
        self.index[key]={'path':key,'kind':kind,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
        try:
            value=json.loads(raw)
            evidence._reject_nonfinite(value)
            return value
        except (ValueError,TypeError) as error:
            self.index[key]['read_error']=str(error);self.warnings.append(key+': '+str(error))
            return default

    def lines(self,path,kind):
        path=Path(path);key=self.relative(path)
        if not path.is_file():return []
        raw=path.read_bytes()
        self.index[key]={'path':key,'kind':kind,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
        rows=[]
        for line_no,line in enumerate(raw.splitlines(keepends=True),1):
            if not line.strip():continue
            try:
                if not line.endswith(b'\n'):raise ValueError('uncommitted trailing JSONL record')
                value=json.loads(line);evidence._reject_nonfinite(value)
                if not isinstance(value,dict):raise ValueError('record must be an object')
                rows.append(value)
            except (ValueError,TypeError) as error:self.warnings.append(f'{key}:{line_no}: {error}')
        return rows

    def record(self,op,run=None):
        row=self.records.setdefault(op,{'operation_id':op,'run_id':run,'sources':set(),'events':[],'errors':[]})
        if run and row.get('run_id') not in (None,run):row['errors'].append('Conflicting run identities')
        if run:row['run_id']=run
        return row

    def bound_input(self,ref,kind,*,json_lines=False):
        try:
            path=path_in(self.root,ref['path'],aliases=self.lookup_aliases)
            value=self.lines(path,kind) if json_lines else self.read(path,kind)
            actual=self.index.get(self.relative(path),{})
            if any(actual.get(k)!=ref.get(k) for k in ('sha256','bytes')):
                raise ValueError('Lineage reference bytes differ: '+str(ref.get('path')))
            actual['binding_verified']=True
            if portable_path(ref['path']).is_absolute() and portable_path(ref['path'])!=portable_path(path):
                actual['relocated_from']=ref['path']
                actual['lookup_only_receipt_unchanged']=True
            return value,path
        except (ValueError,KeyError,TypeError,OSError) as error:
            self.warnings.append(str(error));return None,None

    def collect_history(self):
        lineage=self.contract.get('recovery_lineage')
        if lineage is None:
            lineage=self.read(self.routes['RECOVERY_LINEAGE'],'recovery_lineage',{})
        if not lineage:return
        self.lineage=lineage
        if lineage.get('schema')!='r9_1_recovery_lineage_v1':
            self.warnings.append('Unknown recovery lineage schema; prior receipts not ingested');return
        receipts,receipt_path=self.bound_input(lineage.get('original_receipts',{}),'historical_receipts',json_lines=True)
        lifecycle,_=self.bound_input(lineage.get('original_lifecycle',{}),'historical_lifecycle',json_lines=True)
        old,_=self.bound_input(lineage.get('original_owner',{}),'historical_owner')
        disposition,_=self.bound_input(lineage.get('original_disposition',{}),'historical_disposition')
        if receipts is None or lifecycle is None or old is None or disposition is None:return
        self.historical_owner=old
        self.historical_ledger,_=self.bound_input(old.get('provenance',{}).get('budget_ledger',{}),
                                                'historical_owner_ledger',json_lines=True)
        self.historical_ledger=self.historical_ledger or []
        if len(receipts)!=lineage.get('prior_qualification_attempts'):
            self.warnings.append('Prior qualification receipt count differs from lineage')
        records={}
        for i,receipt in enumerate(receipts,1):
            native=receipt.get('native',{});op=native.get('operation_id','unresolved:prior:'+str(i))
            row=self.record('historical:'+str(lineage.get('original_epoch_id'))+':'+op,receipt.get('run_id'))
            row.update(operation_id=op,historical=True,lineage_verified=True,receipt=receipt,
                       receipt_path=self.relative(receipt_path)+'#record='+str(i),
                       historical_disposition=disposition)
            row['sources'].add('recovery_lineage');records[op]=row
            if native.get('epoch_id')!=lineage.get('original_epoch_id') or native.get('phase')!='qualification':
                row['errors'].append('Prior receipt is outside declared old Q epoch')
                row['lineage_verified']=False
        for event in lifecycle:
            if event.get('operation_id') in records:records[event['operation_id']]['events'].append(event)
        parents={}
        for event in self.historical_ledger:
            if event.get('event')=='native_admitted':
                op=event.get('bindings',{}).get('operation_id');parents[event['operation_id']]=op
                if op in records:records[op]['admission']=event
            elif event.get('event')=='native_terminal':
                op=parents.get(event.get('operation_id'))
                if op in records:records[op]['owner_terminal']=event

    def collect(self,contract_path=None):
        binding=self.read(self.owner/'binding.json','owner_binding',{})
        if contract_path is None and binding.get('contract'):
            try:contract_path=path_in(self.root,binding['contract']['path'])
            except ValueError as error:self.warnings.append(str(error))
        self.contract=self.read(contract_path,'frozen_contract',{}) if contract_path else {}
        self.configure_lookup_aliases(binding,contract_path)
        self.keeper=self.read(self.owner/'keeper_identity.json','keeper_identity',{})
        self.returned=self.read(self.owner/'keeper_return.json','keeper_terminal',{})
        self.owner_events=self.lines(self.owner/'ledger.jsonl','owner_ledger')
        self.owner_events+=self.lines(self.owner/'publication_ledger.jsonl','owner_ledger')
        envelope=self.read(self.owner/'envelope.json','owner_envelope',{})
        self.phases={};self.owner_valid=False
        if envelope:
            try:
                self.phases=validate_budget_records(envelope,self.owner_events,
                    envelope_sha256=self.index[self.relative(self.owner/'envelope.json')]['sha256'])
                self.owner_valid=True
            except (ValueError,KeyError,TypeError) as error:self.warnings.append('Owner ledger invalid: '+str(error))
        for path in sorted(self.routes['TRIAL_CONTROL'].glob('*/plan.json')):
            plan=self.read(path,'trial_plan',{})
            run=plan.get('run_id',path.parent.name);op=plan.get('operation_id','unresolved:'+run)
            row=self.record(op,run);row.update(plan=plan,plan_path=self.relative(path));row['sources'].add('control')
            for name in ('job','request_spec','failure','execution'):
                p=path.with_name(name+'.json');value=self.read(p,name)
                if value is not None:row[name]=value;row[name+'_path']=self.relative(p)
        # A crash can leave a failure/spec without a committed plan.
        for path in sorted(self.routes['TRIAL_CONTROL'].glob('*/failure.json')):
            failure=self.read(path,'failure',{});op=failure.get('operation_id','unresolved:'+path.parent.name)
            row=self.record(op,failure.get('run_id',path.parent.name));row['sources'].add('failure')
            row.update(failure=failure,failure_path=self.relative(path))
        self.lifecycle=self.lines(self.routes['RESULTS']/'lifecycle.jsonl','lifecycle')
        for event in self.lifecycle:
            op=event.get('operation_id')
            if not op:self.warnings.append('Lifecycle row lacks operation_id');continue
            row=self.record(op,event.get('run_id'));row['sources'].add('lifecycle');row['events'].append(event)
        parents={}
        for event in self.owner_events:
            if event.get('event')=='native_admitted':
                parent=event['operation_id'];plan=event.get('bindings',{})
                op=plan.get('operation_id','unresolved:'+parent);parents[parent]=op
                row=self.record(op,plan.get('run_id',parent));row['sources'].add('owner_admission')
                row.update(admission=event);row.setdefault('plan',plan)
            elif event.get('event')=='native_terminal':
                op=parents.get(event.get('operation_id'))
                if op:self.records[op]['owner_terminal']=event
                else:self.warnings.append('Owner terminal lacks preceding admission: '+str(event.get('operation_id')))
        for path in sorted((self.routes['RESULTS']/'trials').glob('*.json')):
            receipt=self.read(path,'trial_receipt',{})
            if not isinstance(receipt,dict):
                self.warnings.append(self.relative(path)+': receipt must be an object');receipt={}
            op=receipt.get('native',{}).get('operation_id','unresolved:'+path.stem)
            row=self.record(op,receipt.get('run_id',path.stem));row['sources'].add('receipt')
            if 'receipt' in row:row['errors'].append('Duplicate normalized receipt for operation')
            else:row.update(receipt=receipt,receipt_path=self.relative(path))
        pending=self.read(self.routes['TRIAL_CONTROL'].parent/'pending_operation.json','project_pending',{})
        if pending.get('operation_id'):
            row=self.record(pending['operation_id'],pending.get('run_id'));row['sources'].add('project_pending')
            row.setdefault('failure',pending);row['pending_marker']=True
        state_file=getattr(r9_config,'STATE_FILE',SOURCE_ROOT/'PROJECT_STATE.json')
        self.project_state_path=path_in(self.root,Path(state_file).relative_to(SOURCE_ROOT))
        self.project=self.read(self.project_state_path,'project_state',{})
        self.completion=self.read(self.routes['RESULTS']/'completion.json','published_completion',{})
        self.selections={self.relative(p):self.read(p,'selection') for p in sorted(self.routes['SELECTIONS'].glob('*.json'))}
        self.campaign={self.relative(p):self.read(p,'campaign_state') for p in sorted(self.routes['CAMPAIGN'].glob('*.json'))}
        self.collect_history()
        return self

    def validate(self,record,seen_stages,seen_processes):
        receipt=record.get('receipt')
        if not receipt:return None,{}
        if record.get('historical'):return None,{}  # Never requalify old producer evidence under new code.
        try:
            if record['errors']:raise ValueError('; '.join(record['errors']))
            base=completion.validate_contract(self.contract)
            q=receipt.get('native',{}).get('phase')=='qualification'
            result=(completion.qualification_receipt(receipt,base,allow_synthetic=False) if q
                    else evidence.validate_receipt(receipt,base))
            native,files=completion.check_execution(receipt,self.contract,self.root)
            completion.check_precheck(receipt,self.contract)
            completion.check_stages(receipt,files,seen_stages)
            key=completion.process_key(native['process'],native['process']['host'])
            if key in seen_processes:raise ValueError('Repeated native process birth')
            seen_processes.add(key)
            completion.check_ledger([receipt],record['events'])
            admitted=record.get('admission');terminal=record.get('owner_terminal',{})
            if not self.owner_valid or not admitted:raise ValueError('Actual owner admission is unavailable or invalid')
            if terminal.get('terminal') is not True or terminal.get('native_executed') is not True:
                raise ValueError('Actual owner lacks terminal native execution')
            if PHASES.get(admitted['phase_id'],admitted['phase_id'])!=PHASES.get(native['phase'],native['phase']):
                raise ValueError('Receipt and actual owner phase differ')
            if q:
                fixture=self.contract['qualification_fixtures'][native['fixture_id']]
                if fixture['expected_proof_status']!=receipt['proof']['status']:raise ValueError('Unexpected qualification verdict')
            return result,files
        except (ValueError,KeyError,TypeError,OSError,AttributeError) as error:
            record['errors'].append(str(error));return None,{}

    def tables(self):
        trials=[];maps=[];seen_stages=set();seen_processes=set()
        for record in self.records.values():
            if not record.get('historical') or not record.get('lineage_verified'):continue
            native=record.get('receipt',{}).get('native',{});host=native.get('process',{}).get('host')
            # Old identities exclude replay; they do not become accepted new observations.
            if native.get('process'):
                try:
                    seen_processes.add(completion.process_key(native['process'],host))
                    seen_stages.update(completion.process_key(s['process'],host) for s in native.get('stages',[]))
                except (ValueError,KeyError,TypeError) as error:
                    self.warnings.append('Historical process identity unavailable: '+str(error))
        records=sorted(self.records.values(),key=lambda r:(
            r.get('plan',{}).get('full_started_at',r.get('receipt',{}).get('native',{}).get('started_at',math.inf)),r['operation_id']))
        for record in records:
            receipt=record.get('receipt',{});native=receipt.get('native',{})
            failure=record.get('failure',{});plan=record.get('plan',{});spec=record.get('request_spec',{})
            binding=record.get('job',{}).get('binding',{});candidate=receipt.get('candidate',binding.get('candidate',{}))
            events=record['events'];last=events[-1] if events else {}
            terminal=record.get('owner_terminal',{});execution=record.get('execution',failure.get('execution')) or {}
            phase=native.get('phase',binding.get('phase',spec.get('phase',last.get('phase',PHASES.get(record.get('admission',{}).get('phase_id'))))))
            timing=receipt.get('timing',{});measured=receipt.get('measurement') or {}
            if not isinstance(measured,dict):measured={}
            validated,files=self.validate(record,seen_stages,seen_processes)
            final=timing.get('cost_final',failure.get('cost_final',terminal.get('terminal')))
            is_terminal=native.get('terminal',failure.get('terminal',terminal.get('terminal')))
            pending=(failure.get('pending') is True or is_terminal is not True) if record.get('admission') or events or failure else None
            start=native.get('started_at',plan.get('full_started_at',failure.get('started_at')))
            end=native.get('ended_at',failure.get('observed_at') if final is True else None)
            wall=timing.get('complete_wall_s',failure.get('complete_wall_s') if final is True else None)
            partial=failure.get('complete_wall_s') if final is not True else None
            native_wall=number(terminal.get('native_elapsed_s',execution.get('elapsed_seconds')))
            cpu=number(timing.get('measured_cpu_s',terminal.get('cpu_user_plus_system_s',execution.get('cpu_seconds'))))
            stages=timing.get('native_stage_wall_s',{})
            row=dict(run_id=record['run_id'],operation_id=record['operation_id'],phase=phase,
                role=receipt.get('role',binding.get('role',spec.get('role',last.get('role')))),
                variant_id=candidate.get('variant_id',spec.get('variant_id')),recipe_id=candidate.get('recipe_id',spec.get('recipe_id')),
                sources_sha256=candidate.get('sources_sha256'),recipe_sha256=candidate.get('recipe_sha256'),
                record_sources=sorted(record['sources']),admitted=True if record.get('admission') else failure.get('admitted'),
                native_executed=terminal.get('native_executed',failure.get('native_executed',execution.get('started'))),
                terminal=is_terminal,pending=pending,lifecycle_state=last.get('state'),
                execution_status=receipt.get('execution_status',execution.get('execution_status')),
                classification=validated['status'] if validated else 'invalid_receipt' if receipt else failure.get('classification','observation_pending' if pending else 'unclassified'),
                accepted_receipt=validated is not None,validation_error='; '.join(record['errors']),
                precheck_status=native.get('proof_precheck',{}).get('status'),proof_status=(receipt.get('proof') or {}).get('status'),
                proof_scope=(receipt.get('proof') or {}).get('scope'),started_at=start,ended_at=end,
                deadline=native.get('deadline',plan.get('child_deadline_utc')),cost_final=final,
                complete_wall_s=number(wall),observed_partial_wall_s=number(partial),native_wall_s=native_wall,
                genus_wall_s=number(stages.get('genus')),proof_wall_s=number(stages.get('proof')),measured_cpu_s=cpu,
                receipt_path=record.get('receipt_path'),failure_path=record.get('failure_path'),plan_path=record.get('plan_path'))
            row.update(historical=record.get('historical',False),eligible_current_epoch=not record.get('historical',False),
                original_classification=last.get('classification'),lineage_verified=record.get('lineage_verified'),
                proof_normal_completion=(receipt.get('proof') or {}).get('normal_completion'),
                native_exit_code=(receipt.get('proof') or {}).get('native_exit_code'),
                historical_disposition=record.get('historical_disposition',{}).get('status'))
            if row['historical']:
                row['classification']=last.get('classification',receipt.get('execution_status','historical_unclassified'))
            for name in ('campaign_id','epoch_id','owner_id'):
                row[name]=native.get(name,binding.get(name,last.get(name,self.contract.get(name))))
            if row['native_exit_code'] is None and phase=='qualification':
                proof_stages=[s for s in native.get('stages',[]) if s.get('name')=='precheck']
                if len(proof_stages)==1:row['native_exit_code']=proof_stages[0].get('exit_code')
            for name in ('area_library_area','setup_wns_s','setup_tns_s','setup_violations'):row[name]=measured.get(name)
            for name in ('transition','capacitance','fanout'):
                row[name+'_applicable']=measured.get('electrical_applicability',{}).get(name)
                row[name+'_violations']=measured.get('electrical_violations',{}).get(name)
            owner_start=number(self.keeper.get('started_utc'))
            for name,value in [('start',start),('end',end)]:
                row['owner_elapsed_'+name+'_s']=value-owner_start if number(value) is not None and owner_start is not None else None
            try:mapping=self.mapping(record,files,row)
            except (ValueError,KeyError,TypeError,OSError,UnicodeError) as error:
                mapping={k:row.get(k) for k in ('run_id','operation_id','epoch_id','historical','variant_id','recipe_id','classification')}
                mapping.update(diagnostic_only_not_equivalence=True,evidence_error=str(error))
                self.warnings.append(record['operation_id']+': mapping unavailable: '+str(error))
            row['critical_path_excerpt']=mapping.get('critical_path_excerpt')
            row['raw_netlist_sha256']=mapping.get('raw_netlist_sha256')
            trials.append(row);maps.append(mapping)
            for artifact in native.get('artifacts',[]):
                key=artifact.get('path','unknown')
                self.index.setdefault(key,{'path':key,'kind':artifact.get('kind'),
                    'sha256':artifact.get('sha256'),'binding_verified':artifact.get('kind') in files})
        for field,label in [('comment_stripped_text_sha256','text_class'),('histogram_sha256','histogram_class')]:
            classes={value:f'{label}_{i+1:03d}' for i,value in enumerate(sorted({r[field] for r in maps if r.get(field)}))}
            for row in maps:row[label]=classes.get(row.get(field))
        return trials,maps,self.costs(trials)

    def mapping(self,record,files,row):
        result={k:row.get(k) for k in ('run_id','operation_id','epoch_id','historical','variant_id','recipe_id','classification')}
        result['diagnostic_only_not_equivalence']=True
        if not files:
            result['evidence_error']='No validated retained artifacts';return result
        if 'final_netlist' in files and row['phase']!='qualification':
            path,sha=files['final_netlist'];text=path.read_text(encoding='utf-8')
            stripped=re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*[\s\S]*?\*/',
                lambda m:m[0] if m[0].startswith('"') else '',text)
            normalized='\n'.join(line.rstrip() for line in stripped.splitlines() if line.strip())+'\n'
            result.update(raw_netlist_sha256=sha,comment_stripped_text_sha256=hashlib.sha256(normalized.encode()).hexdigest())
        if 'leaf_areas' in files:
            leaves=json.loads(files['leaf_areas'][0].read_bytes());counts=Counter();areas=defaultdict(list)
            for leaf in leaves:counts[leaf['cell_type']]+=1;areas[leaf['cell_type']].append(leaf['area_library_area'])
            histogram=dict(sorted(counts.items()))
            result.update(leaf_count=len(leaves),cell_histogram_json=histogram,histogram_sha256=digest(histogram),
                          cell_area_json={k:math.fsum(v) for k,v in sorted(areas.items())})
        if 'critical_path' in files:
            path,_=files['critical_path'];text=path.read_text(encoding='utf-8',errors='replace')
            # Excerpts retain the original path/report words; no timing inference.
            result.update(critical_path_source=self.relative(path),critical_path_excerpt='\n'.join(text.splitlines()[:80])[:16000])
        return result

    def costs(self,trials):
        result=[]
        current_epoch=self.contract.get('epoch_id',self.lineage.get('new_epoch_id'))
        for category in ('development','qualification','baseline','candidate','confirmation','physical'):
            rows=[r for r in trials if not r['historical'] and PHASES.get(r['phase'],r['phase'])==category]
            phases=[(k,v) for k,v in self.phases.items() if PHASES.get(k)==category]
            final=bool(phases) and all(v.get('status')!='active' for _,v in phases)
            if category=='qualification' and not self.returned:
                final=final and {k for k,_ in phases}=={'Q_resources','Q_proof'}
            wall=math.fsum(v['charged_s'] for _,v in phases) if final else None
            observed=(math.fsum(v.get('charged_s',max(0,self.now-v['started_utc'])+
                       v.get('prestart_measured_charge_s',0)) for _,v in phases) if phases and not final else None)
            status='terminal' if final else 'running' if phases else 'not_observed'
            paths=[self.relative(self.owner/'ledger.jsonl')] if phases else []
            notes='Phase wall includes waiting, transport, parsing and prestart charges. Trial and native subtotals are nested, never added to phase wall.'
            if category=='qualification' and self.lineage:
                notes+=' Inherited Q wall already includes old Q and recovery wait; historical Q wall below is a nested disclosure, not an addition.'
            if category=='development':
                a=timestamp(self.project.get('development_started_utc'));b=timestamp(self.project.get('development_ended_utc'))
                wall=number(self.project.get('development_wall_s'))
                if wall is None and a is not None and b is not None and b>=a:wall=b-a
                final=wall is not None;status='terminal' if final else 'unknown'
                paths=[self.relative(self.project_state_path)];notes='Elapsed development interval only when explicitly recorded; not person-hours or native owner cost.'
                if not final:
                    observed=number(self.project.get('development_wall_before_native_s'))
                    if observed is not None:
                        status='pre_native_subtotal_only'
                        notes+=' Only the pre-native interval is measured. Later/parallel local development remains untimed and is not imputed zero or added to native owner wall.'
            if category=='physical':
                physical_path=self.routes['RESULTS']/'physical/cost.json'
                physical=self.read(physical_path,'physical_cost',{})
                final=physical.get('cost_final') is True;wall=number(physical.get('complete_wall_s')) if final else None
                observed=number(physical.get('observed_partial_wall_s'));status=physical.get('status',self.project.get('physical_status','not_observed'))
                paths=[self.relative(physical_path)] if physical else []
                notes='Independent physical budget. Missing cost is unknown; no synthesis-to-route estimate.'
            known_wall=[r['native_wall_s'] for r in rows if r['native_wall_s'] is not None]
            known_cpu=[r['measured_cpu_s'] for r in rows if r['measured_cpu_s'] is not None]
            unknown_wall=sum(r['native_wall_s'] is None for r in rows);unknown_cpu=sum(r['measured_cpu_s'] is None for r in rows)
            result.append(dict(category=category,scope='phase_owner_wall' if phases else category,status=status,cost_final=final,
                epoch_id=current_epoch,historical=False,
                aggregation_role='independent' if category in ('development','physical') else 'component',
                included_in_current_owner_wall=category not in ('development','physical'),
                complete_wall_s=wall,observed_partial_wall_s=observed,
                known_native_wall_subtotal_s=math.fsum(known_wall) if known_wall else None,
                native_wall_s=math.fsum(known_wall) if rows and unknown_wall==0 else None,native_unknown_count=unknown_wall,
                known_cpu_subtotal_s=math.fsum(known_cpu) if known_cpu else None,
                measured_cpu_s=math.fsum(known_cpu) if rows and unknown_cpu==0 else None,cpu_unknown_count=unknown_cpu,
                attempts=len(rows),admitted_attempts=sum(r['admitted'] is True for r in rows),pending_attempts=sum(r['pending'] is True for r in rows),
                no_launch_attempts=sum(r['native_executed'] is False for r in rows),
                rejected_attempts=sum(r['classification'] in ('invalid_receipt','rejected_evidence','not_started') for r in rows),
                phase_ids=[k for k,_ in phases],evidence_paths=paths,notes=notes))
            if category=='physical' and physical:
                # Physical work belongs to its independent owner, not the main
                # trial cohort. Preserve unknown native totals rather than 0.
                count=physical.get('attempts')
                cpu=[number(v) for v in physical.get('native_cpu_s',[])]
                native=[number(v) for v in physical.get('native_wall_s',[])]
                known=[v for v in cpu if v is not None]
                known_native=[v for v in native if v is not None]
                complete_cpu=isinstance(count,int) and count>0 and len(cpu)==count and len(known)==count
                complete_native=isinstance(count,int) and count>0 and len(native)==count and len(known_native)==count
                result[-1].update(attempts=count,admitted_attempts=None,
                    pending_attempts=0 if final else None,no_launch_attempts=None,rejected_attempts=None,
                    native_wall_s=math.fsum(known_native) if complete_native else None,
                    known_native_wall_subtotal_s=math.fsum(known_native) if known_native else None,
                    native_unknown_count=max(0,count-len(known_native)) if isinstance(count,int) else None,
                    measured_cpu_s=math.fsum(known) if complete_cpu else None,
                    known_cpu_subtotal_s=math.fsum(known) if known else None,
                    cpu_unknown_count=max(0,count-len(known)) if isinstance(count,int) else None)
        historical=[r for r in trials if r['historical']]
        if historical:
            old=self.historical_owner;known=[r['native_wall_s'] for r in historical if r['native_wall_s'] is not None]
            cpu=[r['measured_cpu_s'] for r in historical if r['measured_cpu_s'] is not None]
            result.append(dict(category='qualification',scope='historical_owner_wall_nested',epoch_id=old.get('epoch_id'),
                historical=True,aggregation_role='nested_prior_epoch',included_in_current_owner_wall=True,
                status='blocked_qualification_preserved',cost_final=old.get('cost_final') is True,
                complete_wall_s=number(old.get('complete_wall_s')),observed_partial_wall_s=None,
                known_native_wall_subtotal_s=math.fsum(known) if known else None,
                native_wall_s=math.fsum(known) if len(known)==len(historical) else None,
                native_unknown_count=len(historical)-len(known),known_cpu_subtotal_s=math.fsum(cpu) if cpu else None,
                measured_cpu_s=math.fsum(cpu) if len(cpu)==len(historical) else None,cpu_unknown_count=len(historical)-len(cpu),
                attempts=len(historical),admitted_attempts=sum(r['admitted'] is True for r in historical),
                pending_attempts=sum(r['pending'] is True for r in historical),
                no_launch_attempts=sum(r['native_executed'] is False for r in historical),
                rejected_attempts=sum(r['execution_status']!='completed' for r in historical),phase_ids=['Q_resources','Q_proof'],
                evidence_paths=[self.lineage['original_owner']['path'],self.lineage['original_receipts']['path']],
                notes='Retained original blocked epoch. These elapsed seconds are already inside inherited owner/Q wall; never add them again. No historical receipt qualifies the current epoch.'))
        start=number(self.keeper.get('started_utc',self.lineage.get('original_started_at')))
        end=number(self.returned.get('ended_utc'));total_final=start is not None and end is not None
        if start is not None:
            known=[r['native_wall_s'] for r in trials if r['native_wall_s'] is not None]
            cpu=[r['measured_cpu_s'] for r in trials if r['measured_cpu_s'] is not None]
            result.append(dict(category='owner',scope='inherited_owner_wall' if self.lineage else 'owner_wall',
                epoch_id=current_epoch,historical=False,aggregation_role='total',included_in_current_owner_wall=True,
                status=self.returned.get('status','running' if self.keeper else 'awaiting_successor'),cost_final=total_final,
                complete_wall_s=end-start if total_final else None,
                observed_partial_wall_s=max(0,self.now-start) if not total_final else None,
                known_native_wall_subtotal_s=math.fsum(known) if known else None,
                native_wall_s=math.fsum(known) if trials and len(known)==len(trials) else None,
                native_unknown_count=len(trials)-len(known),known_cpu_subtotal_s=math.fsum(cpu) if cpu else None,
                measured_cpu_s=math.fsum(cpu) if trials and len(cpu)==len(trials) else None,cpu_unknown_count=len(trials)-len(cpu),
                attempts=len(trials),admitted_attempts=sum(r['admitted'] is True for r in trials),
                pending_attempts=sum(r['pending'] is True for r in trials),no_launch_attempts=sum(r['native_executed'] is False for r in trials),
                rejected_attempts=sum(r['classification'] in ('invalid_receipt','rejected_evidence','not_started') for r in trials),
                phase_ids=list(self.phases),evidence_paths=[self.relative(self.owner/'keeper_identity.json'),
                    self.relative(self.owner/'keeper_return.json')],
                notes='One elapsed interval from original inherited start. Phase rows are components and prior-epoch rows are nested disclosures; do not sum all CSV rows. Native/CPU subtotals include each retained attempt once.'))
        return result


def write_csv(path,rows,columns):
    with path.open('x',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=columns,extrasaction='raise');writer.writeheader()
        writer.writerows({key:scalar(row.get(key)) for key in columns} for row in rows)


def build(root,output,*,owner=None,contract=None,plots=False):
    root=Path(root).resolve();output=Path(output).resolve()
    if not output.is_relative_to(root):raise ValueError('Derived output must remain under this R9 project')
    if output.exists():raise ValueError('Use a new snapshot directory; existing reports are immutable')
    snapshot=Snapshot(root,owner,time.time()).collect(contract)
    trials,maps,costs=snapshot.tables();output.mkdir(parents=True)
    for name,rows,columns in [('trial_results',trials,TRIAL_COLUMNS),
        ('baseline_and_confirmations',[r for r in trials if r['eligible_current_epoch'] and (r['role']=='baseline' or r['phase']=='confirmation')],TRIAL_COLUMNS),
        ('mapping_classes',maps,MAP_COLUMNS),('cost_breakdown',costs,COST_COLUMNS)]:
        write_csv(output/(name+'.csv'),rows,columns)
    physical_result=capture_physical(snapshot,output,trials)
    index={'schema':'r9_1_analysis_evidence_index_v1','snapshot_at':snapshot.now,'source_root':str(root),
        'evidence_lookup':{'original_roots':snapshot.lookup_aliases,'receipt_paths_rewritten':False,
                           'relocated_inputs_require_original_byte_binding':True},
        'report_builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'current_routes':{k:snapshot.relative(v) for k,v in snapshot.routes.items()},
        'current_epoch_id':snapshot.contract.get('epoch_id',snapshot.lineage.get('new_epoch_id')),
        'historical_attempt_count':sum(r['historical'] for r in trials),
        'current_attempt_count':sum(not r['historical'] for r in trials),
        'recovery_lineage':snapshot.lineage or None,'selection_records':snapshot.selections,'campaign_records':snapshot.campaign,
        'cost_aggregation':('owner total is one inherited elapsed interval; historical rows are nested and never added to it'
                            if snapshot.lineage else 'owner total is one fresh elapsed interval; component and nested native costs are never added to it'),
        'inputs':sorted(snapshot.index.values(),key=lambda r:r['path']),
        'warnings':snapshot.warnings,'attempt_count':len(trials),'accepted_receipts':sum(r['accepted_receipt'] for r in trials),
        'owner_ledger_valid':snapshot.owner_valid,'owner_started_at':snapshot.keeper.get('started_utc'),
        'owner_ended_at':snapshot.returned.get('ended_utc'),'published_completion':snapshot.completion or None,
        'report_is_completion_authority':False,'blank_numeric_cells_mean':'unknown or not applicable; never imputed zero'}
    index['physical_results']=physical_result
    helper=Path(__file__).with_name('physical_snapshot.py')
    index['report_helper_sources']=[{'path':'analysis/physical_snapshot.py','bytes':helper.stat().st_size,
                                    'sha256':hashlib.sha256(helper.read_bytes()).hexdigest()}]
    if plots:
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            points=sorted((r for r in trials if r['eligible_current_epoch'] and r['accepted_receipt'] and r['classification']=='valid_feasible'
                          and r['owner_elapsed_end_s'] is not None),key=lambda r:r['owner_elapsed_end_s'])
            if points:
                best=math.inf;ys=[]
                for row in points:best=min(best,row['area_library_area']);ys.append(best)
                fig,ax=plt.subplots(figsize=(7,4));ax.step([r['owner_elapsed_end_s'] for r in points],ys,where='post')
                for row in trials:
                    if row['classification']!='valid_feasible' and row['owner_elapsed_end_s'] is not None:
                        ax.axvline(row['owner_elapsed_end_s'],color='gray',alpha=.15)
                ax.set(xlabel='Actual owner elapsed (s)',ylabel='Best qualified feasible library_area',
                       title='Observed sampled trials; failures consume elapsed time')
                ax.set_xlim(left=0)
                fig.tight_layout();fig.savefig(output/'best_feasible_area.png',dpi=180);plt.close(fig)
            else:index['plot_note']='No accepted feasible measured points; no curve generated.'
        except ImportError:index['plot_note']='matplotlib unavailable; CSV evidence retained.'
    (output/'evidence_index.json').write_bytes(canonical(index))
    return {'output':str(output),'attempts':len(trials),'accepted_receipts':index['accepted_receipts'],
            'warnings':len(snapshot.warnings),'native_launches':0,'completion_claim':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=SOURCE_ROOT);parser.add_argument('--owner',type=Path)
    parser.add_argument('--contract',type=Path);parser.add_argument('--output',type=Path)
    parser.add_argument('--plots',action='store_true')
    args=parser.parse_args();out=args.output or current_routes(args.root.resolve())['RESULTS']/'analysis'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    print(json.dumps(build(args.root,out,owner=args.owner,contract=args.contract,plots=args.plots)))


if __name__=='__main__':main()
