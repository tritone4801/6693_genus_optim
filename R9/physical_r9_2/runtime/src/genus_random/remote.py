"""One-shot/reattachable native SSH transport; the WSL ledger remains sole authority.

RemoteRunner(root, transport=None, clock=time.time, sleep=time.sleep, poll_s=1,
             observe_timeout_s=None).run(operation_id,argv,input_text_files,
             environment,phase_deadline,stage_cap_s,synthesis_launch=False).

Return only confirmed terminal execution (manager/leader gone, owned empty),
with native state/resources and downloaded output_dir. Unresolved observation
raises RemoteObservationPending carrying .receipt (terminal=False, execution
unknown); resume with the SAME operation ID. A launch intent is never retried.
No native ledger append, source upload, tool installation or EDA recipe occurs.
The injected transport used by software fixtures implements inspect, upload,
launch and fetch; production uses only fixed authorized SSH paths below.
"""
from __future__ import annotations
import io
import hashlib
import copy
import json
import math
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import tarfile
import time
from .ledger import FileLock, Ledger, PROTOCOL, atomic_json, canonical_json, digest
from .native_admission import (AdmissionDenied, bind_request, evaluate_facts,
    validate_context, validate_request, request_sha256)

NATIVE_ROOT = "/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1"
NATIVE_PYTHON = "/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python"
SSH_CONFIG = "/mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf"
KNOWN_HOSTS = "/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts"
HOST, USER = "cadpc12.ee.columbia.edu", "sh4801"
TERMINAL = {"complete", "tool_error", "environment_error", "budget_cutoff", "trial_timeout"}


class RemoteObservationPending(RuntimeError):
    def __init__(self, receipt):
        self.receipt = receipt
        super().__init__(receipt["reason"])


class TransportError(RuntimeError):
    pass


def _operation_id(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}",value):
        raise ValueError("Use one safe, unique operation ID")
    return value


def workspace_mutation_control_paths(operation_id,operation_class,*,control_root=None):
    operation=_operation_id(operation_id)
    if operation_class not in {'workspace_bootstrap','bounded_deployment','input_deployment'}:
        raise ValueError('Unknown workspace mutation class')
    folder=Path(control_root) if control_root is not None else Path(__file__).resolve().parents[2]/'runs/mutations'
    return folder/(operation_class+'_'+operation+'.json'),folder/'active.json'


class SSHTransport:
    """WSL OpenSSH only; existing config/strict known-host file are read, not changed."""
    def __init__(self, admission_context=None):
        self.admission_context = admission_context
        self._requests = {}

    @property
    def native_root(self):
        return self.admission_context['canonical_root'] if self.admission_context is not None else NATIVE_ROOT

    def require_context(self):
        return validate_context(self.admission_context)

    def _check_context(self, request):
        self.require_context()
        validate_request(request)
        bound = request['resource_admission']['context']
        for key, value in self.admission_context.items():
            if key not in {'operation_id', 'request_sha256', 'operation_class'} and bound.get(key) != value:
                raise AdmissionDenied('Transport context differs from bound request: '+key)

    def admit(self, request):
        """Read-only fresh early observation; direct upload/launch call this too."""
        self._check_context(request)
        base = Path(__file__).resolve().parent
        gate_source = (base/'resource_gate.py').read_text(encoding='utf-8')
        sampler_source = (base/'resource_sampler.py').read_text(encoding='utf-8')
        # Exact source is executed in memory, so an exhausted remote quota never
        # needs a new script/log just to explain the denial.
        source = ('import json,sys,types\n'
            'g=types.ModuleType("gate");s=types.ModuleType("sampler")\n'
            'exec('+repr(gate_source)+',g.__dict__)\n'
            'exec('+repr(sampler_source)+',s.__dict__)\n'
            'context=json.loads(sys.stdin.buffer.read())\n'
            'print(json.dumps(s.collect_facts(context,g.parse_quota),sort_keys=True))\n')
        try:
            facts = self._json_response(self._python(source,
                data=canonical_json(request['resource_admission']['context']).encode(),timeout=30))
        except TransportError as error:
            facts={'observation_complete':False,'errors':['read_only_transport_unavailable: '+str(error)],
                   'observed_utc':time.time(),'native_started':False,'remote_workload_writes':0}
        if not isinstance(facts,dict):
            raise AdmissionDenied('Read-only resource response is not a facts object')
        receipt = evaluate_facts(request, facts, gate='client')
        self._requests[request['operation_id']] = request
        return receipt

    def _exec(self, command, data=None, timeout=30):
        argv = ["ssh", "-F", SSH_CONFIG, "-o", "HostName="+HOST, "-o", "User="+USER,
            "-o", "UserKnownHostsFile="+KNOWN_HOSTS, "-o", "StrictHostKeyChecking=yes",
            "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "cadence-eda", command]
        try:
            result = subprocess.run(argv,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                timeout=timeout,check=False)
        except (OSError,subprocess.TimeoutExpired) as error:
            raise TransportError(type(error).__name__+": "+str(error)) from error
        if result.returncode:
            raise TransportError("SSH observation/transfer failed (not a native verdict): "+result.stderr.decode("utf-8","replace")[-2000:])
        return result.stdout

    def _python(self, source, *args, data=None, timeout=30):
        guard = ("import socket,getpass,os; os.environ['PYTHONDONTWRITEBYTECODE']='1'; "
            "assert socket.getfqdn()=="+repr(HOST)+" and getpass.getuser()=="+repr(USER)+";\n")
        return self._exec(shlex.join([NATIVE_PYTHON,"-B","-c",guard+source,*args]),data,timeout)

    @staticmethod
    def _json_response(raw):
        try:
            return json.loads(raw)
        except (ValueError,UnicodeError) as error:
            raise TransportError("SSH response is not a complete JSON observation; native state remains unknown") from error

    def inspect(self, operation_id):
        _operation_id(operation_id)
        sampler_source=(Path(__file__).resolve().parent/'resource_sampler.py').read_bytes().decode('utf-8')
        source = 'import types\nsampler=types.ModuleType("process_view_sampler")\nexec('+repr(sampler_source)+',sampler.__dict__)\n'+"""import json,sys,time
from pathlib import Path
directory=Path(sys.argv[1])
context=json.loads(sys.argv[2])
result={'exists':directory.exists(),'state':None,'request':None,'host':socket.getfqdn(),'user':getpass.getuser(),'observed_utc':time.time()}
state_path=directory/'state.json'
request_path=directory/'request.json'
if request_path.is_file(): result['request']=json.loads(request_path.read_text())
if state_path.is_file():
 state_raw=sampler.read_owned_record(state_path) if sampler.fixed_cadpc_profile(context) else state_path.read_bytes()
 state=json.loads(state_raw)
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 try:
  history=directory/'owned_processes.json'
  if sampler.fixed_cadpc_profile(context):
   history_raw=sampler.read_owned_record(history) if history.exists() else None
   reconciliation=sampler.reconcile_owned_state(state,json.loads(history_raw) if history_raw is not None else None,boot,context)
   reconciliation.update(operation_id=directory.name,root=str(directory.parent.parent),
    source_state_sha256=sampler.hashlib.sha256(state_raw).hexdigest(),
    source_ownership_sha256=sampler.hashlib.sha256(history_raw).hexdigest() if history_raw is not None else None)
   result['process_reconciliation']=reconciliation
   live={(r['pid'],str(r['birth'])) for r in reconciliation['live_identities']}
   state['manager_alive_now']=(state['manager_pid'],str(state['manager_birth'])) in live
   leader=state.get('native_process')
   state['native_leader_alive_now']=bool(leader and (leader['pid'],str(leader['birth'])) in live)
   state['owned_alive_now']=reconciliation['live_identities']
  else:
   view=sampler.process_view();sampler.verify_process_view(state,boot,view)
   def alive(identity):
    if not identity:return False
    if identity.get('pid') is None or identity.get('birth') is None:raise ValueError('Owned identity incomplete')
    actual=sampler._process(identity['pid'])
    return bool(actual and actual['birth']==str(identity['birth']))
   identities=list(state.get('owned_processes',[]))
   if history.is_file():
    stored=json.loads(history.read_text());sampler.verify_process_view(stored,boot,view);identities+=stored.get('members',[])
   state['manager_alive_now']=alive({'pid':state['manager_pid'],'birth':state['manager_birth']})
   state['native_leader_alive_now']=alive(state.get('native_process'))
   state['owned_alive_now']=[row for row in identities if alive(row)]
   if sampler.process_view()!=view:raise ValueError('Process view changed during inspection')
 except (OSError,ValueError,IndexError,KeyError,TypeError) as error:
  state.update(manager_alive_now=None,native_leader_alive_now=None,owned_alive_now=None,process_observation_error=str(error))
 result['state']=state
print(json.dumps(result,sort_keys=True))
"""
        return self._json_response(self._python(source,self.native_root+"/operations/"+operation_id,
                                                canonical_json(self.admission_context or {})))

    def upload(self, operation_id, request):
        """Keep control in controller memory; no remote file allocation."""
        if request.get('operation_id')!=_operation_id(operation_id):
            raise AdmissionDenied('Upload operation differs from request')
        self._check_context(request)
        if not request['resource_admission'].get('early_receipt'):
            request['resource_admission']['early_receipt']=self.admit(request)
        validate_request(request,require_early=True)
        self._requests[operation_id]=copy.deepcopy(request)
        return {'remote_writes':0,'control_location':'controller_and_stdin'}

    def launch(self, operation_id):
        name=_operation_id(operation_id);self.require_context()
        request=self._requests.get(name)
        if request is None:raise AdmissionDenied('No original bound controller request; reattach original operation')
        self.admit(request)  # fresh observation; original immutable request bytes stay fixed
        validate_request(request,require_early=True)
        command=shlex.join([NATIVE_PYTHON,'-B',self.native_root+'/tools/remote_operation.py',
                           '--root',self.native_root,'--launch-stdin'])
        response=self._json_response(self._exec(command,data=(canonical_json(request)+'\n').encode(),timeout=min(60,max(.01,request['deadline_utc']-time.time()))))
        if response.get('admitted') is False:raise AdmissionDenied('Locked remote launch admission refused',response)
        return response

    def _mutation_packet(self,request,action):
        base=Path(__file__).resolve().parent
        names=('resource_gate','resource_sampler','native_admission','bounded_workspace')
        sources={name:(base/(name+'.py')).read_bytes().decode('utf-8') for name in names}
        source="""import json,sys,types,hashlib
packet=json.loads(sys.stdin.buffer.read());ctx=packet['request']['resource_admission']['context']
keys={'resource_gate':'implementation_sha256','resource_sampler':'sampler_sha256','native_admission':'admission_implementation_sha256','bounded_workspace':'workspace_implementation_sha256'}
for name,source in packet['sources'].items():
 assert hashlib.sha256(source.encode('utf-8')).hexdigest()==ctx[keys[name]],'Source changed'
package=types.ModuleType('genus_random');package.__path__=[];sys.modules['genus_random']=package
for name in ('resource_gate','resource_sampler','native_admission','bounded_workspace'):
 mod=types.ModuleType('genus_random.'+name);mod.__package__='genus_random';mod.__file__='<frozen_stdin_'+name+'>'
 sys.modules[mod.__name__]=mod;setattr(package,name,mod)
 exec(packet['sources'][name],mod.__dict__)
 if name=='native_admission':mod._EMBEDDED_SOURCE_BINDINGS={k:ctx[k] for k in ('implementation_sha256','sampler_sha256','admission_implementation_sha256','supervisor_sha256','workspace_implementation_sha256')}
from genus_random.bounded_workspace import execute,reconcile
print(json.dumps((reconcile if packet['action']=='reconcile' else execute)(packet['request']),sort_keys=True))
"""
        return source,canonical_json({'request':request,'sources':sources,'action':action}).encode()

    def _mutate(self,request):
        operation=_operation_id(request['operation_id'])
        control,active=workspace_mutation_control_paths(operation,request['resource_admission']['context']['operation_class'],
            control_root=getattr(self,'mutation_control_root',None))
        folder=control.parent
        folder.mkdir(parents=True,exist_ok=True)
        key=request['resource_admission']['context']['operation_class']+'_'+operation
        with FileLock(folder/'.mutation.lock'):
            if active.exists():
                previous=json.loads(active.read_text())
                if (previous.get('terminal') is not True or previous.get('status')=='partial_failure') and previous['key']!=key:
                    raise RemoteObservationPending({'reason':'Reconcile previous unresolved workspace mutation','terminal':False,'operation_id':previous['operation_id']})
            if control.exists():
                record=json.loads(control.read_text());old=record['request']
                # Reuse original request/deadline; a second call cannot replace
                # its immutable operation with refreshed time or another file.
                if old['workspace_manifest']!=request['workspace_manifest'] or old['input_text_files']!=request['input_text_files']:
                    raise AdmissionDenied('Same mutation operation has changed manifest or payload')
                if record.get('terminal') is True:return record['receipt']
                source,data=self._mutation_packet(old,'reconcile')
                result=self._json_response(self._python(source,data=data,timeout=30))
                if result.get('terminal') is True:
                    atomic_json(control,dict(record,terminal=True,receipt=result))
                    atomic_json(active,{'key':key,'operation_id':operation,'terminal':True,'status':result.get('status')})
                return result
            request['resource_admission']['early_receipt']=self.admit(request)
            from .bounded_workspace import validate_manifest
            validate_manifest(request)
            record={'schema':'workspace_mutation_intent_v3','request':request,'terminal':False,'created_utc':time.time()}
            atomic_json(control,record);atomic_json(active,{'key':key,'operation_id':operation,'terminal':False})
            source,data=self._mutation_packet(request,'execute')
            try:result=self._json_response(self._python(source,data=data,timeout=min(120,max(.01,request['deadline_utc']-time.time()))))
            except TransportError as error:
                result={'status':'pending','terminal':False,'operation_id':operation,'reason':str(error),'remote_writes':None,'native_EDA_launches':0,'retry_allowed':False}
                atomic_json(control,dict(record,receipt=result))
                raise RemoteObservationPending(result) from error
            atomic_json(control,dict(record,terminal=result.get('terminal') is True,receipt=result))
            atomic_json(active,{'key':key,'operation_id':operation,'terminal':result.get('terminal') is True,'status':result.get('status')})
            if result.get('admitted') is False:raise AdmissionDenied('Locked workspace mutation refused',result)
            return result

    def bootstrap_workspace(self,manifest):
        context=copy.deepcopy(self.admission_context)
        context['bootstrap_manifest']={k:copy.deepcopy(manifest[k]) for k in ('parent','parent_identity','basename','directories')}
        context['operation_class']='workspace_bootstrap';self.admission_context=context
        return self._mutate(self._workspace_request(manifest,{},'workspace_bootstrap'))

    def reconcile_workspace(self,operation_id,operation_class,*,manifest,admission_deadline_utc):
        """Remote read only; retain local observations, never admit or execute.

        Original expired requests remain readable. Missing controller intent is
        unknown, not evidence that an operation did not apply remotely.
        """
        operation=_operation_id(operation_id)
        if operation_class not in {'workspace_bootstrap','bounded_deployment'}:
            raise AdmissionDenied('Only an original setup mutation can be reconciled')
        control,active=workspace_mutation_control_paths(operation,operation_class,
            control_root=getattr(self,'mutation_control_root',None))
        folder=control.parent;key=operation_class+'_'+operation
        pending={'schema':'workspace_reconciliation_v3','operation_id':operation,'status':'pending',
            'terminal':False,'remote_writes':0,'native_EDA_launches':0,'retry_allowed':False}
        if not control.is_file():
            return dict(pending,reason='Original SDK intent missing; cannot reconstruct or apply a mutation')
        with FileLock(folder/'.mutation.lock'):
            record=json.loads(control.read_bytes());old=record['request']
            ctx=old['resource_admission']['context'];expected=self.admission_context
            if (record.get('schema')!='workspace_mutation_intent_v3'
                or old.get('operation_id')!=operation or ctx.get('operation_class')!=operation_class
                or old.get('workspace_manifest')!=manifest or ctx.get('request_sha256')!=request_sha256(old)):
                raise AdmissionDenied('Original mutation request/manifest identity changed')
            for field in ('canonical_root','host','user','uid','boot_id','owner_protocol_id',
                          'owner_envelope_sha256','owner_phase_id','owner_phase_start','owner_binding_reference'):
                if ctx.get(field)!=expected.get(field):
                    raise AdmissionDenied('Original mutation owner identity differs: '+field)
            deadline=old.get('deadline_utc')
            if (isinstance(deadline,bool) or not isinstance(deadline,(int,float)) or not math.isfinite(deadline)
                or isinstance(admission_deadline_utc,bool) or not isinstance(admission_deadline_utc,(int,float))
                or not math.isfinite(admission_deadline_utc) or deadline>admission_deadline_utc
                or old.get('timeout_seconds')!=120):
                raise AdmissionDenied('Original mutation exceeds its consumed admission/deadline')
            if record.get('terminal') is True:
                original=record['receipt']
                if original.get('terminal') is not True:raise AdmissionDenied('SDK terminal receipt contradicts its intent')
                result=(copy.deepcopy(original) if original.get('schema')=='workspace_reconciliation_v3'
                    else dict(pending,status=original['status'],terminal=True,original_receipt=original))
            else:
                source,data=self._mutation_packet(old,'reconcile')
                try:result=self._json_response(self._python(source,data=data,timeout=30))
                except TransportError as error:result=dict(pending,reason=str(error))
            if (not isinstance(result,dict) or result.get('operation_id')!=operation
                or type(result.get('terminal')) is not bool):
                raise TransportError('Reconciliation did not return an exact mutation observation')
            if result['terminal'] is False and result.get('status') in {'complete','completed'}:
                raise TransportError('Nonterminal mutation cannot claim completed reconciliation')
            if result['terminal']:
                proof=result.get('original_receipt',result)
                if (proof.get('request_sha256')!=ctx['request_sha256']
                    or proof.get('canonical_root')!=ctx['canonical_root']
                    or proof.get('bundle_sha256')!=manifest['bundle_sha256']):
                    raise AdmissionDenied('Completed mutation receipt differs from original request')
            result.update(original_request_sha256=ctx['request_sha256'],original_deadline_utc=deadline,
                read_only_reconciliation=True,retry_allowed=False,remote_writes=0,native_EDA_launches=0)
            updated=dict(record);updated.setdefault('initial_receipt',record.get('receipt'))
            updated['reconciliation_observations']=record.get('reconciliation_observations',[])+[
                {'observed_utc':time.time(),'receipt':copy.deepcopy(result)}]
            updated.update(terminal=result['terminal'],receipt=result)
            atomic_json(control,updated)
            if active.is_file() and json.loads(active.read_bytes()).get('key')==key:
                atomic_json(active,{'key':key,'operation_id':operation,'terminal':result['terminal'],'status':result.get('status')})
            return result

    def _workspace_request(self,manifest,files,kind):
        now=time.time();ctx=self.admission_context
        request={'operation_id':manifest['operation_id'],'argv':[],'input_text_files':files,
            'environment':{'TMPDIR':ctx['tmp_root']},'timeout_seconds':120,
            'deadline_utc':min(now+120,ctx['owner_deadline_utc'],ctx.get('child_admission',{}).get('effective_deadline_utc',float('inf'))),
            'workspace_manifest':manifest}
        return bind_request(request,ctx,kind)

    def deploy_bundle(self,manifest,content_by_path):
        kind='input_deployment' if self.admission_context.get('child_admission') else 'bounded_deployment'
        return self._mutate(self._workspace_request(manifest,content_by_path,kind))

    def deploy_text(self,native_path,data,operation_id):
        self.require_context()
        if not isinstance(data,bytes) or len(data)>8*1024*1024:raise AdmissionDenied('Deployment text exceeds 8 MiB')
        prefix=self.native_root+'/runs/deployment/'
        if not native_path.startswith(prefix) or '/' in native_path[len(prefix):]:raise AdmissionDenied('Deployment escaped declared input directory')
        relative=native_path[len(self.native_root)+1:]
        manifest={'operation_id':operation_id,'canonical_root':self.native_root,'directories':[],
            'files':[{'path':relative,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}],
            'max_bytes':len(data)+81920,'max_inodes':2}
        from .bounded_workspace import bundle_sha256
        manifest['bundle_sha256']=bundle_sha256(manifest)
        result=self.deploy_bundle(manifest,{relative:data.decode('utf-8')})
        if result.get('status')!='complete':raise RemoteObservationPending(dict(result,reason='Input deployment outcome pending'))
        return native_path

    def fetch(self, operation_id, output_dir):
        source = """import sys,tarfile
from pathlib import Path
directory=Path(sys.argv[1]).resolve()
extensions={'.json','.jsonl','.log','.err','.do','.tcl','.rpt','.tsv','.csv','.txt','.sdc','.v','.sv','.svh','.py','.sh','.md','.yaml','.f','.hex','.mem','.def','.sdf','.spef','.db','.tcllist','.json.gz'}
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as archive:
 for path in sorted(directory.rglob('*')):
  if path.is_file() and not path.is_symlink() and 'decoded_libraries' not in path.relative_to(directory).parts:
   path.resolve().relative_to(directory)
   archive.add(path,arcname=path.relative_to(directory).as_posix(),recursive=False)
"""
        raw = self._python(source,self.native_root+"/operations/"+_operation_id(operation_id),timeout=60)
        if len(raw)>1024*1024*1024:
            raise TransportError("Native text/report archive exceeds the bounded 1-GiB fetch limit")
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True,exist_ok=True)
        uncompressed = 0
        with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as archive:
            for item in archive:
                relative = PurePosixPath(item.name)
                if not item.isfile() or relative.is_absolute() or ".." in relative.parts or "\\" in item.name:
                    raise ValueError("Unsafe native archive member")
                uncompressed += item.size
                if item.size > 1024*1024*1024 or uncompressed > 2048*1024*1024:
                    raise TransportError("Native artifact transfer exceeds bounded uncompressed size")
                target = output_dir.joinpath(*relative.parts)
                target.resolve().relative_to(output_dir.resolve())
                stream = archive.extractfile(item)
                data = stream.read()
                if target.exists():
                    if target.read_bytes()!=data:
                        raise ValueError("Existing immutable native artifact changed: "+item.name)
                else:
                    target.parent.mkdir(parents=True,exist_ok=True)
                    with target.open("xb") as out:
                        out.write(data)


def _confirmed_terminal(observation):
    state = observation.get("state") or {}
    if (state.get("status") not in TERMINAL or not state.get("ended_utc")
            or state.get("manager_alive_now") is not False
            or state.get("native_leader_alive_now") is not False
            or state.get("owned_alive_now") != []):
        return False
    if state.get("native_process"):
        return state.get("remaining_owned_after_termination") == []
    # Existing supervisor's lock/budget rejection happens before Popen and
    # predates its general finally block; retain that genuine no-launch case.
    return not state.get("argv") and state.get("status") in {"environment_error","budget_cutoff"}


class RemoteRunner:
    def __init__(self, root, transport=None, clock=time.time, sleep=time.sleep,
                 poll_s=1, observe_timeout_s=None, admission_context=None):
        self.admission_context = admission_context if admission_context is not None else getattr(transport,'admission_context',None)
        self.root, self.transport, self.clock, self.sleep = Path(root).resolve(),transport or SSHTransport(self.admission_context),clock,sleep
        self.native_root = self.admission_context["canonical_root"] if self.admission_context is not None else NATIVE_ROOT
        self.poll_s, self.observe_timeout_s = poll_s,observe_timeout_s
        if poll_s <= 0 or (observe_timeout_s is not None and observe_timeout_s <= 0):
            raise ValueError("Use a positive bounded observation/poll interval")

    def _pending(self, control, operation_id, reason, observation=None, resume_operation_id=None):
        receipt = {"protocol":PROTOCOL,"operation_id":operation_id,"terminal":False,
            "execution_status":None,"observation_status":"pending","reason":reason,
            "retry_native_launch":False,"resume_operation_id":resume_operation_id or operation_id,
            "observed_utc":self.clock(),"native_observation":observation,
            "control_dir":str(control),"native_output_dir":self.native_root+"/operations/"+operation_id}
        atomic_json(control/"observation_pending.json",receipt)
        raise RemoteObservationPending(receipt)

    def run(self, operation_id, argv, input_text_files, environment,
            phase_deadline, stage_cap_s, synthesis_launch=False):
        operation_id = _operation_id(operation_id)
        if self.admission_context is None and not (self.root/'runs/remote_control'/operation_id/'native_request.json').is_file():
            raise AdmissionDenied('RemoteRunner requires a bound v3 owner resource context')
        if (not isinstance(argv,list) or not argv or any(not isinstance(x,str) for x in argv)
                or not isinstance(input_text_files,dict) or not isinstance(environment,dict)
                or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x)
                    for x in (phase_deadline,stage_cap_s)) or stage_cap_s<=0 or type(synthesis_launch) is not bool):
            raise ValueError("Explicit argv, text inputs, environment and finite phase/stage caps are required")
        phase_deadline, stage_cap_s = float(phase_deadline),float(stage_cap_s)
        for name,content in input_text_files.items():
            if not isinstance(name,str):
                raise ValueError("Input paths must be strings")
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or "\\" in name or not path.parts or not isinstance(content,str):
                raise ValueError("Input files must be relative operation-local UTF-8 text")
        if any(not isinstance(key,str) or not isinstance(value,str) for key,value in environment.items()):
            raise ValueError("Environment must contain explicit string values, with no unresolved null")
        native_dir = self.native_root+"/operations/"+operation_id
        resolved_environment = {str(key):str(value).replace("{run_dir}",native_dir).replace("{root}",self.native_root)
            for key,value in environment.items()}
        spec = {"protocol":PROTOCOL,"operation_id":operation_id,"argv":argv,
            "input_text_files":input_text_files,"environment":resolved_environment,
            "phase_deadline":phase_deadline,"stage_cap_s":stage_cap_s,"synthesis_launch":bool(synthesis_launch)}
        spec_hash = digest(spec)
        control = self.root/"runs/remote_control"/operation_id
        mirror = self.root/"runs/remote"/operation_id
        control.mkdir(parents=True,exist_ok=True)
        active_path = self.root/"runs/remote_control/active.json"
        with FileLock(self.root/"runs/.remote_native.lock"):
            if (control/"spec.json").exists():
                if json.loads((control/"spec.json").read_text()) != spec:
                    raise ValueError("Same operation ID has a different immutable command/input/deadline")
            else:
                atomic_json(control/"spec.json",spec)
            if (control/"execution.json").exists():
                result = json.loads((control/"execution.json").read_text())
                if result.get("client_spec_hash") != spec_hash or result.get("terminal") is not True:
                    raise ValueError("Cached terminal receipt identity changed")
                if active_path.exists() and json.loads(active_path.read_text()).get("operation_id") == operation_id:
                    atomic_json(active_path,{"operation_id":operation_id,"client_spec_hash":spec_hash,"terminal":True})
                return result
            if active_path.exists():
                active = json.loads(active_path.read_text())
                if active.get("terminal") is not True and active["operation_id"] != operation_id:
                    self._pending(control,operation_id,"Attach the previous unresolved native operation first: "+active["operation_id"],
                        resume_operation_id=active["operation_id"])
            atomic_json(active_path,{"operation_id":operation_id,"client_spec_hash":spec_hash,"terminal":False})
            request_path = control/"native_request.json"
            if request_path.exists():
                request = json.loads(request_path.read_text())
            else:
                created = self.clock()
                deadline = min(created+stage_cap_s,phase_deadline-60)
                request = {"operation_id":operation_id,"argv":argv,"input_text_files":input_text_files,
                    "environment":dict(resolved_environment),"deadline_utc":deadline,
                    "timeout_seconds":stage_cap_s,"cores_max":8,"expensive_jobs_max":1,
                    "protocol":PROTOCOL,"synthesis_launch":bool(synthesis_launch),
                    "client_spec_hash":spec_hash,"client_created_utc":created,
                    "client_phase_deadline":phase_deadline}
                if self.admission_context is None:
                    raise AdmissionDenied('RemoteRunner requires a bound v3 owner resource context')
                request['deadline_utc']=min(request['deadline_utc'],self.admission_context['owner_deadline_utc'],
                    self.admission_context.get('child_admission',{}).get('effective_deadline_utc',float('inf')))
                request['environment']['TMPDIR'] = self.admission_context['tmp_root']
                operation_class = self.admission_context.get('operation_class')
                if 'job.json' in input_text_files:
                    operation_class = json.loads(input_text_files['job.json']).get('kind')
                    if self.admission_context.get('owner_protocol_id') in {'SHA256_ASAP7_R9_1_20261028','SHA256_ASAP7_R9_1_EPOCH2_20261028','SHA256_ASAP7_R9_2_EPOCH1_20261029'}:
                        operation_class = {'trial': 'r9_trial', 'qualification': 'r9_proof_fixture'}.get(operation_class, operation_class)
                request = bind_request(request,self.admission_context,operation_class)
                atomic_json(request_path,request)
            if request.get("client_spec_hash") != spec_hash:
                raise ValueError("Original native request does not match the frozen client specification")
            started = self.clock()
            observe_until = (started+self.observe_timeout_s if self.observe_timeout_s is not None
                             else max(started+30,phase_deadline))
            observe_monotonic_until = time.monotonic()+max(0,observe_until-started)
            launch_intent = control/"launch_intent.json"
            observation, last_error, attempted_fetch = None,None,False
            while True:
                try:
                    observation = self.transport.inspect(operation_id)
                    if observation.get("host") != HOST or observation.get("user") != USER:
                        raise ValueError("Observed native authority is not the fixed host/user")
                    native_request = observation.get("request")
                    if native_request is not None and native_request != request:
                        raise ValueError("Existing native operation belongs to another immutable request")
                    atomic_json(control/"last_observation.json",observation)
                    if observation.get('process_reconciliation') is not None:
                        Ledger(control/'process_reconciliation.jsonl').append({
                            'event':'fixed_cadpc_owned_process_observed', 'observed_utc':observation['observed_utc'],
                            'reconciliation':observation['process_reconciliation']})
                    if _confirmed_terminal(observation):
                        if native_request is None:
                            raise ValueError("A terminal native receipt is not bound to its actual request")
                        self.transport.fetch(operation_id,mirror)
                        attempted_fetch = True
                        final_observation = self.transport.inspect(operation_id)
                        if (not _confirmed_terminal(final_observation) or final_observation.get("host") != HOST
                                or final_observation.get("user") != USER
                                or final_observation.get("request") != request
                                or final_observation["state"] != observation["state"]):
                            self._pending(control,operation_id,"Ownership was not terminal after report transfer",final_observation)
                        state = final_observation["state"]
                        raw_state = {key:value for key,value in state.items()
                            if key not in {"manager_alive_now","native_leader_alive_now","owned_alive_now"}}
                        if (json.loads((mirror/"state.json").read_text()) != raw_state
                                or json.loads((mirror/"request.json").read_text()) != request):
                            raise ValueError("Downloaded native command/state differs from the terminal observation")
                        code = {"complete":"completed","tool_error":"tool_error","environment_error":"environment_error",
                            "budget_cutoff":"timeout" if state.get("native_process") else "interrupted","trial_timeout":"timeout"}[state["status"]]
                        user_cpu,system_cpu = state.get("cpu_user_seconds"),state.get("cpu_system_seconds")
                        result = {"protocol":PROTOCOL,"operation_id":operation_id,"terminal":True,
                            "execution_status":code,"exit_code":state.get("returncode"),
                            "started":bool(state.get("native_process")),"argv":state.get("argv",argv),
                            "elapsed_seconds":state.get("elapsed_seconds"),"elapsed_s":state.get("elapsed_seconds"),
                            "cpu_seconds":user_cpu+system_cpu if user_cpu is not None and system_cpu is not None else None,
                            "cpu_user_seconds":user_cpu,"cpu_system_seconds":system_cpu,"cpu_scope":state.get("cpu_scope"),
                            "peak_memory_bytes":state.get("peak_memory_bytes"),"memory_scope":state.get("memory_scope"),
                            "allocated_cpu_ids":state.get("allocated_cpu_ids"),"actual_host":final_observation["host"],
                            "actual_user":final_observation["user"],"native_state":state,"remaining_owned":[],
                            "output_dir":str(mirror),"native_output_dir":native_dir,
                            "client_spec_hash":spec_hash,"phase_deadline":phase_deadline,
                            "operation_deadline":request["deadline_utc"],"client_observation_elapsed_s":self.clock()-started}
                        result["artifacts_received_before_phase_deadline"] = self.clock() <= phase_deadline
                        result["accepted_before_deadline"] = result["artifacts_received_before_phase_deadline"]
                        result["path_mappings"] = [{"source":native_dir,"local":str(mirror)},
                            {"source":self.native_root,"local":str(self.root)}]
                        atomic_json(control/"execution.json",result)
                        atomic_json(active_path,{"operation_id":operation_id,"client_spec_hash":spec_hash,"terminal":True})
                        return result
                    if not observation.get("exists") and not launch_intent.exists():
                        if self.clock() >= request["deadline_utc"]:
                            result = {"protocol":PROTOCOL,"operation_id":operation_id,"terminal":True,
                                "execution_status":"interrupted","exit_code":None,"started":False,
                                "elapsed_seconds":None,"elapsed_s":None,"cpu_seconds":None,"peak_memory_bytes":None,
                                "argv":argv,"remaining_owned":[],"native_state":None,
                                "actual_host":observation["host"],"actual_user":observation["user"],
                                "output_dir":str(mirror),"native_output_dir":native_dir,"client_spec_hash":spec_hash,
                                "phase_deadline":phase_deadline,"operation_deadline":request["deadline_utc"],
                                "stop_reason":"Original deadline expired before any launch intent; native operation confirmed absent",
                                "client_observation_elapsed_s":self.clock()-started,
                                "artifacts_received_before_phase_deadline":self.clock() <= phase_deadline}
                            atomic_json(control/"execution.json",result)
                            atomic_json(active_path,{"operation_id":operation_id,"client_spec_hash":spec_hash,"terminal":True})
                            return result
                        try:
                            if not request['resource_admission'].get('early_receipt'):
                                request['resource_admission']['early_receipt'] = self.transport.admit(request)
                                atomic_json(request_path,request)
                            self.transport.upload(operation_id,request)
                        except AdmissionDenied as error:
                            return self._denied(control,active_path,operation_id,spec_hash,request,error)
                        atomic_json(launch_intent,{"operation_id":operation_id,"client_spec_hash":spec_hash,
                            "attempted_utc":self.clock(),"policy":"One launch attempt; uncertain SSH response is attached, never relaunched"})
                        try:
                            response = self.transport.launch(operation_id)
                        except AdmissionDenied as error:
                            return self._denied(control,active_path,operation_id,spec_hash,request,error)
                        atomic_json(control/"launch_response.json",response)
                    last_error = None
                except (TransportError,subprocess.TimeoutExpired,OSError) as error:
                    last_error = type(error).__name__+": "+str(error)
                if self.clock() >= observe_until or time.monotonic() >= observe_monotonic_until:
                    self._pending(control,operation_id,last_error or ("Artifact transfer is unresolved" if attempted_fetch else
                        "Observation deadline reached; native execution is not confirmed terminal"),observation)
                self.sleep(self.poll_s)

    def _denied(self,control,active_path,operation_id,spec_hash,request,error):
        result={'protocol':PROTOCOL,'operation_id':operation_id,'terminal':True,
            'execution_status':'resource_denied','exit_code':None,'started':False,
            'elapsed_seconds':0,'elapsed_s':0,'cpu_seconds':0,'peak_memory_bytes':None,
            'argv':request['argv'],'remaining_owned':[],'native_state':None,
            'client_spec_hash':spec_hash,'phase_deadline':request['client_phase_deadline'],
            'operation_deadline':request['deadline_utc'],'output_dir':None,
            'native_output_dir':self.native_root+'/operations/'+operation_id,
            'resource_admission':error.receipt,'reason':str(error),
            'observed_utc':self.clock(),'retry_native_launch':False,
            'artifacts_received_before_phase_deadline':self.clock()<=request['client_phase_deadline']}
        atomic_json(control/'admission_denied.json',result)
        atomic_json(control/'execution.json',result)
        atomic_json(active_path,{'operation_id':operation_id,'client_spec_hash':spec_hash,'terminal':True})
        return result
