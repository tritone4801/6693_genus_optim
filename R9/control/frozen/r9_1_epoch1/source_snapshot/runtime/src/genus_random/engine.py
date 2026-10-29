"""One fresh native synthesis and artifact-bound proof per recorded evaluation."""
from __future__ import annotations
import hashlib,json,threading,time
from pathlib import Path
from .budget import Budget
from .ledger import atomic_json, canonical_json, digest
from .remote import RemoteRunner,SSHTransport,NATIVE_ROOT,NATIVE_PYTHON
from .metrics import parse_native_run,assess_ppa
from .preservation import parse_receipt

GENUS='/tools/cadence/GENUS/21.16/bin/genus'
RTL=['sha256_k_constants.v','sha256_w_mem.v','sha256_core.v','sha256.v']
LIBS=['asap7sc7p5t_AO_LVT_TT_nldm_211120.lib','asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib','asap7sc7p5t_OA_LVT_TT_nldm_211120.lib','asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib','asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib']
LEFS=['techlef/asap7_tech_4x_201209.lef','lef/scaled/asap7sc7p5t_28_L_4x_220121a.lef','lef/scaled/asap7sc7p5t_28_R_4x_220121a.lef','lef/scaled/asap7sc7p5t_28_SL_4x_220121a.lef']
QRC='qrc/qrcTechFile_typ03_scaled4xV06'
MEDIUM={key:'medium' for key in ['syn_generic_effort','syn_map_effort','syn_opt_effort']}
HIGH={key:'high' for key in MEDIUM}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text())
def bindings(paths):return [{'path':str(Path(path).resolve()),'sha256':sha(path)} for path in paths]

def assert_native_allowed(root):
    """A retained admission stop also binds direct adapter entry points."""
    from .preservation_hold import assert_no_preservation_hold
    assert_no_preservation_hold(root)
    path=Path(root)/'runs/admission/blocker.json'
    if path.exists():
        blocker=load(path)
        if blocker.get('active') is True:
            from .precision_continuation import validate_resolution
            try:
                validate_resolution(root)
            except (ValueError,OSError,KeyError,TypeError) as error:
                raise ValueError('Native admission remains blocked: '+str(blocker.get('reason','required qualification is unresolved'))) from error

WORKER='''import hashlib,json,os,subprocess,sys,time,socket,getpass
from pathlib import Path
operation=Path(sys.argv[1]);spec=json.loads((operation/'job.json').read_text())
def observe():
 result=[]
 for item in spec['input_bindings']:
  actual=hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()
  result.append(dict(item,actual_sha256=actual))
  if actual!=item['sha256']:raise ValueError('Native frozen input changed: '+item['path'])
 return result
before=observe();(operation/'input_before.json').write_text(json.dumps(before,sort_keys=True)+'\\n')
startup={}
for name in ['.bashrc','.bash_profile','.genusrc','.synth_init']:
 path=Path.home()/name
 if path.is_file():startup[str(path)]={'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
environment={key:os.environ[key] for key in ['PATH','LD_LIBRARY_PATH','CDS_LIC_FILE','LM_LICENSE_FILE','CDS_AUTO_64BIT','CDS_Netlisting_Mode','LC_ALL','LANG'] if key in os.environ}
context={'host':socket.getfqdn(),'user':getpass.getuser(),'cpu_ids':sorted(os.sched_getaffinity(0)),
 'relevant_environment':environment,'startup_fingerprints':startup,'python':sys.executable,'python_version':sys.version}
(operation/'native_environment.json').write_text(json.dumps(context,sort_keys=True)+'\\n')
if spec['kind']=='proof':
 sys.path.insert(0,str(operation));from preservation import prepare_proof
 binding=prepare_proof(operation,operation/'proof',spec['top'],spec['golden_sources'],spec['netlist'],spec['libraries'],spec['role'])
 argv=binding['argv']
else:argv=spec['argv']
(operation/'actual_command.json').write_text(json.dumps({'argv':argv,'started_utc':time.time()},sort_keys=True)+'\\n')
result=subprocess.run(argv,check=False)
after=observe();(operation/'input_after.json').write_text(json.dumps(after,sort_keys=True)+'\\n')
raise SystemExit(result.returncode)
'''

class Engine:
    def __init__(self,root,admission_context=None):
        self.root=Path(root).resolve();self.budget=Budget(self.root);self.remote=RemoteRunner(self.root,admission_context=admission_context)
        self.native_root=admission_context['canonical_root'] if admission_context is not None else NATIVE_ROOT
        self.vendor=self.root/'vendor/tutorial_genus'
        self.libraries=[self.vendor/'lib'/name for name in LIBS]
        self.lefs=[self.vendor/path for path in LEFS];self.qrc=self.vendor/QRC
        self.sources=[self.vendor/'sources'/name for name in RTL]
        self.mappings={self.native_root+'/operations':str(self.root/'runs/remote'),self.native_root:str(self.root),
            '/homes'+self.native_root+'/operations':str(self.root/'runs/remote'),'/homes'+self.native_root:str(self.root),
            'D:/Cadence_projects/'+self.root.name:str(self.root)}

    def native_path(self,path):
        path=Path(path).resolve()
        try:return self.native_root+'/operations/'+path.relative_to(self.root/'runs/remote').as_posix()
        except ValueError:return self.native_root+'/'+path.relative_to(self.root).as_posix()

    def deploy_text(self,path):
        assert_native_allowed(self.root)
        self.remote.transport.require_context()
        path=Path(path).resolve();relative=path.relative_to(self.root/'runs/deployment')
        if len(relative.parts)!=1 or path.suffix not in ['.v','.sv','.json']:raise ValueError('Only unique deployment input text is allowed')
        native=self.native_path(path)
        context = self.remote.transport.admission_context
        operation_id = (context['child_admission']['operation_id'] if context.get('child_admission') is not None
                        else context['operation_id'])
        self.remote.transport.deploy_text(native,path.read_bytes(),operation_id)
        return native

    def _run(self,operation,files,env,phase,cap,synthesis=False,deadline_limit=None):
        assert_native_allowed(self.root)
        self.remote.transport.require_context()
        phase_data=self.budget.phase(phase)
        if phase_data['status']!='active':raise ValueError('Phase is closed')
        self.budget.heartbeat(phase,owner=operation)
        stop=threading.Event();failures=[]
        def beat():
            while not stop.wait(30):
                try:self.budget.heartbeat(phase,owner=operation)
                except Exception as error:failures.append(repr(error));return
        thread=threading.Thread(target=beat,daemon=True);thread.start()
        try:
            deadline=phase_data['deadline_utc'] if deadline_limit is None else min(phase_data['deadline_utc'],deadline_limit+60)
            result=self.remote.run(operation,[NATIVE_PYTHON,'{run_dir}/worker.py','{run_dir}'],
                dict(files,**{'worker.py':WORKER}),env,deadline,cap,synthesis_launch=synthesis)
        finally:stop.set();thread.join()
        self.budget.heartbeat(phase,owner=operation+'_terminal')
        if failures:raise RuntimeError('Budget heartbeat failed: '+str(failures))
        if result['execution_status']=='completed':
            directory=Path(result['output_dir'])
            before=load(directory/'input_before.json');after=load(directory/'input_after.json')
            if before!=after or any(row['sha256']!=row['actual_sha256'] for row in after):
                raise ValueError('Native frozen inputs changed during execution')
        return result

    def prove(self,operation,phase,top,sources,netlist,cap=900,role='production',deadline_limit=None):
        paths=[*sources,*self.libraries,netlist]
        job={'kind':'proof','top':top,'golden_sources':[self.native_path(p) for p in sources],
            'netlist':self.native_path(netlist),'libraries':[self.native_path(p) for p in self.libraries],
            'role':role,'input_bindings':[dict(row,path=self.native_path(row['path'])) for row in bindings(paths)]}
        template='flow/prove_sha_state_mapping.do' if top=='sha256' else 'flow/prove_template.do'
        execution=self._run(operation,{'job.json':canonical_json(job),
            'preservation.py':(self.root/'src/genus_random/preservation.py').read_text(),
            'flow/prove_template.do':(self.root/template).read_text()},
            {'SHA_ROOT':self.native_root},phase,cap,deadline_limit=deadline_limit)
        if execution['execution_status']=='resource_denied':
            receipt={'preservation_status':'not_run','evidence_status':'invalid','qualified':False,
                     'diagnostics':['Proof resource admission denied before native launch'],
                     'execution':execution}
            atomic_json(self.root/'runs/remote_control'/operation/'preservation_not_run.json',receipt)
            return receipt,execution
        directory=Path(execution['output_dir'])/'proof'
        try:
            binding=load(directory/'binding.json')
            actual=dict(execution)
            if (directory.parent/'actual_command.json').exists():actual['argv']=load(directory.parent/'actual_command.json')['argv']
            actual['committed_before_deadline']=execution.get('accepted_before_deadline')
            if top=='sha256':
                from .preservation_merge import parse_receipt as parse_sha_receipt
                receipt=parse_sha_receipt(directory.parent/'stdout.log',binding,actual,path_mappings=self.mappings)
            else:receipt=parse_receipt(directory.parent/'stdout.log',binding,actual,path_mappings=self.mappings)
        except (OSError,ValueError,KeyError) as error:
            receipt={'preservation_status':'inconclusive','evidence_status':'invalid','qualified':False,'diagnostics':[repr(error)],'execution':execution}
        atomic_json(directory.parent/'preservation.json',receipt)
        return receipt,execution

    def evaluate(self,run_id,configuration,phase,period_s,output_load_F,*,top='sha256',sources=None,
                 reset='reset_n',reset_kind='asynchronous_active_low',synthesis_cap=1800,proof_cap=900,
                 force_proof=False,role='production',diagnosis_deadline=None,prove_eligible=True):
        target=self.root/'results/trials'/(run_id+'.json')
        if target.exists():return load(target)
        directory=self.root/'runs/evaluations'/run_id;directory.mkdir(parents=True,exist_ok=True)
        request={'run_id':run_id,'configuration':configuration,'phase':phase,'period_s':period_s,
            'output_load_F':output_load_F,'top':top,'reset':reset,'reset_kind':reset_kind,
            'sources':[str(p) for p in (sources or self.sources)],'synthesis_cap':synthesis_cap,'proof_cap':proof_cap,'role':role,'diagnosis_deadline':diagnosis_deadline,'prove_eligible':prove_eligible}
        if (directory/'request.json').exists():
            if load(directory/'request.json')!=request:raise ValueError('Evaluation request changed')
        else:atomic_json(directory/'request.json',request)
        if not (directory/'started.json').exists():atomic_json(directory/'started.json',{'started_utc':time.time()})
        started=load(directory/'started.json')['started_utc'];sources=[Path(p) for p in request['sources']]
        inputrefs=bindings([*sources,*self.libraries,*self.lefs,self.qrc])
        synth_op=run_id+'_syn'
        native_dir=self.native_root+'/operations/'+synth_op
        job={'kind':'synthesis','input_bindings':[dict(row,path=self.native_path(row['path'])) for row in inputrefs],
            'argv':[GENUS,'-no_gui','-batch','-files',native_dir+'/synthesize.tcl']}
        env={'SHA_ROOT':self.native_root,'SHA_OUT':'{run_dir}/native','SHA_TOP':top,'SHA_CLOCK':'clk',
             'SHA_RESET':reset,'SHA_RESET_KIND':reset_kind,'SHA_SOURCES':' '.join('{'+self.native_path(p)+'}' for p in sources),
             'SHA_PERIOD_S':str(period_s),'SHA_LOAD_F':str(output_load_F),
             'SHA_GENERIC':configuration['syn_generic_effort'],'SHA_MAP':configuration['syn_map_effort'],'SHA_OPT':configuration['syn_opt_effort']}
        execution=self._run(synth_op,{'job.json':canonical_json(job),'synthesize.tcl':(self.root/'flow/synthesize.tcl').read_text()},env,phase,synthesis_cap,True,deadline_limit=diagnosis_deadline)
        result={'run_id':run_id,'configuration':configuration,'configuration_id':canonical_json(configuration),
            'phase':phase,'started_utc':started,'synthesis_execution':execution,'measurement':None,'preservation':None,
            'proof_execution':None,'execution_status':execution['execution_status'],'evidence_status':'invalid',
            'preservation_status':'not_run','ppa_feasible':None,'eligible':False,'diagnostics':[]}
        if execution['execution_status']=='completed':
            try:
                measurement=parse_native_run(Path(execution['output_dir'])/'native',expected_identity={
                    'top':top,'configuration':configuration,'period_s':period_s,'output_load_F':output_load_F,
                    'input_bindings':inputrefs,'ordered_sources':[str(p) for p in sources]},
                    library_paths=self.libraries,lef_paths=self.lefs,path_mappings=self.mappings)
                result.update(measurement=measurement,evidence_status='valid',ppa_feasible=measurement['ppa_feasible'])
                if (measurement['ppa_feasible'] and prove_eligible) or force_proof:
                    preservation,proof_execution=self.prove(run_id+'_lec',phase,top,sources,Path(measurement['artifacts']['netlist']['path']),proof_cap,role,deadline_limit=diagnosis_deadline)
                    result.update(preservation=preservation,proof_execution=proof_execution,preservation_status=preservation['preservation_status'])
                    result['eligible']=bool(measurement['ppa_feasible'] and preservation.get('qualified') and preservation['preservation_status']=='pass'
                        and execution.get('accepted_before_deadline') and proof_execution.get('accepted_before_deadline'))
            except (ValueError,OSError,KeyError) as error:result['diagnostics'].append(repr(error))
        result.update(ended_utc=time.time(),elapsed_seconds=time.time()-started)
        atomic_json(target,result)
        return result
