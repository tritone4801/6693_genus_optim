"""Isolated synthetic native-boundary fixture; no EDA or actual qualification.

Uses the existing ContractFixture, with parser-boundary mocks explicit. Native
operation files, science identity, sequence, source guards and admission logic
remain the real production code. Historical HME bytes are used only as the
fixed selection-source identity, never as new-model PPA.
"""
from tests.fixture_paths import TASKPACK
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import json
from unittest.mock import patch

from tests.test_contracts import ContractFixture, PROJECT
from genus_random import contracts as c, science_validation as s
from genus_random.ledger import atomic_json,digest
from genus_random.closure_budget import ClosureBudget,clock_domain


class ScienceFixture(ContractFixture):
    def __init__(self,root,protocol=s.R3):
        super().__init__(root)
        self.protocol=protocol; self.counter=0
        self.baseline=json.loads((TASKPACK/'config/baseline_contract.json').read_text())
        self.nominal=self.baseline['constraints']['output_load']['nominal_output_load_F']
        self.profile['reference_capacitance']['resolved_load_per_output_F']=self.nominal
        self.write('baseline.json',json.dumps(self.baseline))
        self.inputs=[]
        from genus_random.reproduce_fixed import _required_inputs
        for target in sorted(_required_inputs()):
            path=root/target
            if not path.exists():self.write(target,'SOFTWARE FIXTURE '+target+'\n')
            self.inputs.append(dict(target=target,**c._bound(path)))
        input_hash=digest([{'target':r['target'],'sha256':r['sha256']} for r in self.inputs])
        self.write('qualification.json',json.dumps({'physical_status':'qualified_revised','model_id':'synthetic_model','input_set_sha256':input_hash}))
        from genus_random import engine,remote,preservation
        self.physical={'schema':'fixed_physical_contract_v1','technology_status':'qualified_revised',
            'model_id':'synthetic_model','experiment_id':'synthetic_experiment','parent_study_id':'fixture_parent',
            'inputs':self.inputs,'qualification':c._bound(root/'qualification.json'),'period_s':1e-9,'output_load_F':self.nominal,
            'tools':{'genus':{'build':'fixture-build','executable':engine.GENUS,'sha256':'1'*64},
                     'conformal':{'build':preservation.BUILD,'executable':preservation.TOOL,'sha256':'2'*64},
                     'python':{'build':'fixture-python','executable':remote.NATIVE_PYTHON,'sha256':'3'*64}},
            'stage_caps':{'synthesis_timeout_s':1800,'proof_timeout_s':900}}
        self.write('physical.json',json.dumps(self.physical))
        original=PROJECT/'tests/fixtures/science/seed_11_random_07.original.json'
        self.write('historical_hme.json',original.read_bytes())
        self.sequence={'schema':'sha256_fixed_sequence_v3','branch':'qualified_revised','model_id':'synthetic_model',
            'experiment_id':'synthetic_experiment','input_set_sha256':input_hash,
            'slots':[{'slot':slot,'configuration':cfg} for slot,cfg in s.SLOTS],
            'historical_representative':c._bound(root/'historical_hme.json')}
        self.write('sequence.json',json.dumps(self.sequence))
        self.context={'schema':s.CONTEXT,'protocol_id':protocol,'physical_contract':c._bound(root/'physical.json'),
            'baseline_contract':c._bound(root/'baseline.json'),'functional_receipt':self.function,
            'path_mappings':{},'plan_lock':c._bound(root/'sequence.json')}
        self.write('science_context.json',json.dumps(self.context))
        self.rows=[]
        self.owner_generation=0

    def save_context(self):
        self.write('science_context.json',json.dumps(self.context))
        return c._bound(self.root/'science_context.json')

    def row(self,name,configuration=None,*,slot=None,index=0,role='baseline_reference',seed=None,area=100,infeasible=False):
        trial=self.trial(name,'sha256',area=area)
        self.rows.append(trial)
        measurement=trial['measurement'];measurement['configuration']=configuration or dict(s.MMM)
        measurement.update(area_unit='library_area',worst_setup_slack_s=1e-11,setup_tns_s=0.0,
            setup_violations=0,max_transition_violations=1 if infeasible else 0,max_capacitance_violations=0,
            fanout_violations=0,unclassified_functional_endpoints=0,unresolved_cells=0,unintended_latches=0,
            coverage_complete=True,signed_slack_precision_qualified=True,electrical_inventory_complete=True,leaf_area_crosschecked=True)
        measurement['output_load_representation']=c.representable_load(self.nominal,['2.573','2.573'])
        self.write_native_load(measurement,str(self.nominal),'2.573')
        trial['configuration']=measurement['configuration']
        trial.update(evidence_status='valid',ppa_feasible=not infeasible,preservation_status='pass',eligible=not infeasible)
        trial['preservation'].update(qualified=True,evidence_status='valid',preservation_status='pass')
        trial['science_binding']=s.science_binding(self.root,self.context,slot=slot or 'MMM_1',role=role,index=index,seed=seed)
        for stage,suffix in (('synthesis_execution','syn'),('proof_execution','lec')):
            self.counter+=1;op=name+'_'+suffix
            execution=trial[stage];directory=Path(execution['output_dir'])
            execution.update(operation_id=op,native_output_dir='/native/'+op,terminal=True,started=True)
            start=1800000000+self.counter*20
            iso=lambda v:datetime.fromtimestamp(v,timezone.utc).isoformat()
            raw={'operation_id':op,'boot_id':'synthetic-native-boot','manager_pid':self.counter+10000,'manager_birth':str(self.counter),
                 'started_utc':iso(start),'ended_utc':iso(start+10),'returncode':0,'remaining_owned_after_termination':[],'status':'complete'}
            atomic_json(directory/'state.json',raw)
            atomic_json(directory/'request.json',{'operation_id':op,'deadline_utc':start+100})
            atomic_json(directory/'job.json',{'science_binding':trial['science_binding']})
            atomic_json(directory/'actual_command.json',{'started_utc':start+1,'argv':['fixture-native']})
        return trial

    def patches(self):
        patches=super().patches()
        patches=[p for p in patches if p.attribute not in ('parse_native_run','assess_ppa')]
        def parse(directory,**kwargs):
            row=next(r for r in self.rows if r.get('measurement') and Path(r['measurement']['native_evidence']['directory'])==Path(directory))
            if kwargs['expected_identity']['configuration'] != row['measurement']['configuration']:
                raise ValueError('native setting mismatch')
            return deepcopy(row['measurement'])
        patches += [patch.object(c,'parse_native_run',side_effect=parse),
                    patch.object(c,'_proof_command',side_effect=lambda root,binding,execution,mappings:(deepcopy(execution),None))]
        return patches

    def attach_owner(self,row,binding,phase):
        row['owner_binding']=binding;row['phase']=phase
        row['complete_trial_wall_s']=row['elapsed_seconds']
        for key in ('synthesis_execution','proof_execution'):
            if not row.get(key):continue
            directory=Path(row[key]['output_dir']);job=json.loads((directory/'job.json').read_text())
            job['owner_binding']=binding;atomic_json(directory/'job.json',job)

    def owner_fixture(self,rows):
        """Generate actual v3 software ledgers, not a passed-owner mock."""
        self.owner_generation+=1
        directory=self.root/('owner_fixture_%d'%self.owner_generation);directory.mkdir()
        name='random_budget.json' if self.protocol==s.RANDOM else 'recovery_budget.json'
        (directory/'envelope.json').write_bytes((TASKPACK/'config'/name).read_bytes())
        class Clock:
            now=1800000000.0
            def utc(self):return self.now
            def mono(self):return self.now-1790000000
        clock=Clock();budget=ClosureBudget(directory,clock=clock.utc,monotonic_clock=clock.mono,domain=clock_domain())
        policy=budget.envelope
        phase_ids=[x['phase_id'] for x in policy['phases']]
        active=None
        for row in rows:
            b=row['science_binding']
            phase=('R%d_%s'%(b['seed'],'confirm' if b['role']=='confirmation' else 'search')) if self.protocol==s.RANDOM else 'P4_fixed'
            if phase!=active:
                if active:budget.finish(active,'software_fixture_terminal')
                for pid in phase_ids:
                    if pid==phase:break
                    if pid not in budget.phases():budget.start(pid);budget.finish(pid,'software_fixture_terminal')
                budget.start(phase);active=phase
            kind={'fresh_control':'fresh_control_sha_trial','random':'random_sha_trial','confirmation':'confirmation_sha_trial'}.get(b['role'],'fixed_sha_trial')
            phase_row=budget.phases()[phase];cap=budget.effective_child_cap(phase)
            bound={'reproduction_id':row['run_id'],'plan_sha256':digest({'synthetic_plan':row['run_id']}),
                'owner_phase_id':phase,'owner_phase_start':phase_row['started_utc'],
                'owner_envelope_sha256':budget.envelope_sha256,'model_id':'synthetic_model','experiment_id':'synthetic_experiment',
                'input_set_sha256':self.sequence['input_set_sha256'],'science_binding':b,'operation_class':kind,
                'child_deadline_utc':clock.now+cap,'execution_deadline_utc':clock.now+cap-60}
            budget.admit_native(phase,kind,row['run_id'],cap,bindings=bound)
            budget.record(phase,dict(event='fixed_worker_claimed',**bound,worker_identity={'pid':1,'birth':'synthetic','boot_id':'synthetic'},status='claimed'))
            self.attach_owner(row,bound,phase)
            times=[]
            for key in ('synthesis_execution','proof_execution'):
                if row.get(key):
                    state=json.loads((Path(row[key]['output_dir'])/'state.json').read_text())
                    times.append(datetime.fromisoformat(state['ended_utc']).timestamp())
            clock.now=max(clock.now,max(times)+1)
            budget.record(phase,{'event':'native_terminal','kind':kind,'operation_id':row['run_id'],'terminal':True,
                'native_executed':True,'native_elapsed_s':20 if row.get('proof_execution') else 10,'cpu_user_plus_system_s':1})
        self.context.update(budget_root=str(directory),budget_envelope_sha256=budget.envelope_sha256)
        return budget
