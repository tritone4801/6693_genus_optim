"""Reverify source bytes read-only and prepare the first candidate's local files."""
import hashlib
import json
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.remote import SSHTransport
sys.path.insert(0, str(HERE.parent))
from render_binding import render, SETTINGS

REMOTE = '/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_MODEL_R7'
modules = {name: (ROOT / 'src/genus_random' / (name + '.py')).read_text()
           for name in ('ledger', 'technology_identity')}
projection = json.loads((HERE / 'direct_source_references.json').read_text())
payload = {'modules': modules, 'inputs': projection['inputs'],
           'technology_load_order': projection['technology_load_order']}
SOURCE = r'''
import json,sys,types,time,signal,os,hashlib
from pathlib import Path
signal.signal(signal.SIGALRM,lambda *a:(_ for _ in ()).throw(TimeoutError('35s exact identity derivation')))
signal.alarm(35);os.sched_setaffinity(0,{0,1});sys.dont_write_bytecode=True
p=json.loads(sys.stdin.buffer.read());package=types.ModuleType('bound_identity');package.__path__=[];sys.modules[package.__name__]=package
for name in ['ledger','technology_identity']:
 m=types.ModuleType('bound_identity.'+name);m.__package__='bound_identity';sys.modules[m.__name__]=m
 exec(compile(p['modules'][name],'<bound '+name+'>','exec'),m.__dict__)
start=time.time();identity=sys.modules['bound_identity.technology_identity'].technology_input_identity(
 p['inputs'],resolve=lambda ref:Path(ref['path']),load_order=p['technology_load_order'],deadline=start+30)
print(json.dumps({'schema':'asap7_readonly_derived_technology_identity_v1','host':socket.getfqdn(),'user':getpass.getuser(),
 'uid':os.getuid(),'started_utc':start,'ended_utc':time.time(),'remote_writes':0,'native_EDA_launches':0,
 'implementation_sources':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in p['modules'].items()},'identity':identity}))
'''
raw = SSHTransport()._python(SOURCE, data=json.dumps(payload).encode(), timeout=40)
observed = json.loads(raw)
with (HERE / 'identity_derivation.json').open('xb') as stream:
    stream.write(raw)
technology = observed['identity']

# The setup files are actual local candidate bytes pending exact deployment.
# Derive their setup identity with the same helper, never by hashing a label.
package = types.ModuleType('candidate_local_identity')
package.__path__ = []
sys.modules[package.__name__] = package
for name in ('ledger', 'technology_identity'):
    module = types.ModuleType(package.__name__ + '.' + name)
    module.__package__ = package.__name__
    sys.modules[module.__name__] = module
    exec(compile(modules[name], '<local bound ' + name + '>', 'exec'), module.__dict__)
identity_module = sys.modules[package.__name__ + '.technology_identity']

mapping = [
    ('model_candidate/asap7_identity_none.ccl', 'model_candidate/asap7_identity_none.ccl'),
    ('model_candidate/loader.tcl', 'model_candidate/loader.tcl'),
    ('model_candidate/probe_load_raw.tcl', 'model_candidate/probe_load_raw.tcl'),
    ('model_candidate/context.json', 'model_candidate/context.json'),
    ('model_candidate/fixture.v', 'model_candidate/fixture.v'),
    ('model_candidate/candidate_native_wrapper.py', 'model_candidate/candidate_native_wrapper.py'),
    ('model_candidate/input_binding_r7/selected_inputs.json', 'model_candidate/selected_inputs.json'),
    ('model_candidate/input_binding_r7/runtime_binding.tcl', 'model_candidate/runtime_binding.tcl'),
    ('src/genus_random/__init__.py', 'src/genus_random/__init__.py'),
    ('src/genus_random/ledger.py', 'src/genus_random/ledger.py'),
    ('src/genus_random/technology_identity.py', 'src/genus_random/technology_identity.py')]
local_by_remote = {REMOTE + '/' + dst: ROOT / src for src, dst in mapping}


def ref(relative):
    path = REMOTE + '/' + relative
    contents = local_by_remote[path].read_bytes()
    return {'path': path, 'sha256': hashlib.sha256(contents).hexdigest(), 'bytes': len(contents)}


setup = {'schema': 'asap7_model_setup_v1', 'tool_build': '21.16-s062_1',
         'interconnect_mode': 'ple', 'settings': SETTINGS.copy(),
         'loading_script': ref('model_candidate/loader.tcl'),
         'layer_map': ref('model_candidate/asap7_identity_none.ccl')}
setup_identity = identity_module.model_setup_identity(setup, resolve=lambda r: local_by_remote[r['path']],
    technology_input_sha256=technology['technology_input_sha256'])
selected = {'schema': 'asap7_candidate_selected_inputs_v2', 'stage': 'first_load',
    'tool_build': setup['tool_build'], 'settings': SETTINGS.copy(),
    'inputs': [{k: x[k] for k in ('technology_role', 'path', 'sha256', 'bytes')} for x in projection['inputs']],
    'technology_input_sha256': technology['technology_input_sha256'],
    'model_setup_sha256': setup_identity['model_setup_sha256'],
    'loading_script': setup['loading_script'], 'layer_map': setup['layer_map'],
    'native_script': ref('model_candidate/probe_load_raw.tcl'), 'context': ref('model_candidate/context.json'),
    'tiny_source': ref('model_candidate/fixture.v'), 'tiny_top': 'closure_ple_tiny'}
with (HERE / 'selected_inputs.json').open('x', encoding='utf-8') as stream:
    json.dump(selected, stream, indent=2); stream.write('\n')
with (HERE / 'runtime_binding.tcl').open('x', encoding='utf-8', newline='\n') as stream:
    stream.write(render(selected))
with (HERE / 'model_setup.json').open('x', encoding='utf-8') as stream:
    json.dump({'model_setup': setup, 'derived': setup_identity,
               'basis': 'actual local candidate map/loader bytes; remote deployment still unverified'}, stream, indent=2)
    stream.write('\n')
deploy = [{'source_path': src, 'path': dst, 'reference': ref(dst)} for src, dst in mapping]
with (HERE / 'deployment_mapping.json').open('x', encoding='utf-8') as stream:
    json.dump({'remote_root': REMOTE, 'status': 'prepared_locally_not_deployed', 'files': deploy}, stream, indent=2)
    stream.write('\n')
native = {'schema': 'asap7_candidate_native_manifest_v2',
    'operation_id': None, 'deadline_utc': None,
    'native_argv': ['/tools/cadence/GENUS/21.16/bin/genus', '-no_gui', '-files', selected['native_script']['path']],
    'input_refs': projection['inputs'] + [item['reference'] for item in deploy],
    'technology_load_order': projection['technology_load_order'], 'model_setup': setup,
    'technology_input_sha256': technology['technology_input_sha256'],
    'model_setup_sha256': setup_identity['model_setup_sha256'],
    'native_script': selected['native_script'], 'runtime_binding': ref('model_candidate/runtime_binding.tcl'),
    'identity_module_root': REMOTE + '/src',
    'identity_modules': [ref('src/genus_random/' + n) for n in ('__init__.py', 'ledger.py', 'technology_identity.py')],
    'fixture': {'source': selected['tiny_source'], 'top': selected['tiny_top'], 'role': 'bounded_model_probe_only'}}
with (HERE / 'native_manifest.base.json').open('x', encoding='utf-8') as stream:
    json.dump(native, stream, indent=2); stream.write('\n')
print(json.dumps({'technology_input_sha256': technology['technology_input_sha256'],
                  'model_setup_sha256': setup_identity['model_setup_sha256'],
                  'deploy_files': len(deploy), 'native_manifest_is_incomplete_until_owner_fields_added': True}))
