"""Apply only explicit epoch routing updates after preserving epoch1 sources."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def edit(name,pairs):
    p=root/'tools'/name
    text=p.read_text()
    for old,new in pairs:
        if old not in text:raise ValueError(name+' missing expected anchor '+old)
        text=text.replace(old,new)
    p.write_text(text,newline='\n')

edit('r9_prepare_context.py',[
 ('from r9_config import PROTOCOL as NATIVE','from r9_config import PROTOCOL as NATIVE, NATIVE_ROOT, POLICY_FILE, AUTHORIZATION_FILE'),
 ("NATIVE_ROOT = PARENT + '/SHA256_ASAP7_PROJECT_R9_1_20261028'",'# NATIVE_ROOT is the current explicitly authorized epoch leaf.'),
 ("ROOT/'config/r9_1_policy.json'",'POLICY_FILE'),
 ("reference(ROOT / 'AUTHORIZATION_R9.md')",'reference(AUTHORIZATION_FILE)'),
 ("'owner_protocol_id':'SHA256_ASAP7_R9_1_20261028'","'owner_protocol_id':'SHA256_ASAP7_R9_1_EPOCH2_20261028'")])
edit('r9_stage_package.py',[
 ("OWNER = ROOT / 'control/owner_r9_1'","sys.path.insert(0, str(ROOT/'tools'))\nfrom r9_config import OWNER, NATIVE_ROOT"),
 ("NATIVE = '/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PROJECT_R9_1_20261028'",'NATIVE = NATIVE_ROOT'),
 ("'r9_1_deploy_001'","'r9_1_epoch2_deploy_001'"),
 ("'r9_1_bootstrap_001'","'r9_1_epoch2_bootstrap_001'"),
 ("'basename': 'SHA256_ASAP7_PROJECT_R9_1_20261028'","'basename': Path(NATIVE).name"),
 ("'experiment_id': 'SHA256_ASAP7_R9_1_20261028'","'experiment_id': 'SHA256_ASAP7_R9_1_EPOCH2_20261028'")])
edit('r9_execute.py',[
 ('from r9_config import ROOT,OWNER,PROTOCOL,NATIVE_ROOT',
  'from r9_config import ROOT,OWNER,PROTOCOL,NATIVE_ROOT,RESULTS,TRIAL_CONTROL\nRESULTS_REL=RESULTS.relative_to(ROOT)\nCONTROL_REL=TRIAL_CONTROL.relative_to(ROOT)'),
 ("ROOT/'control/trials'","ROOT/CONTROL_REL"),
 ("ROOT/'results/lifecycle.jsonl'","ROOT/RESULTS_REL/'lifecycle.jsonl'"),
 ("ROOT/'results/trials'","ROOT/RESULTS_REL/'trials'"),
 ("ROOT/'PROJECT_PENDING_OPERATION.json'","ROOT/CONTROL_REL.parent/'pending_operation.json'")])
edit('r9_run_campaign.py',[
 ('from r9_config import ROOT, OWNER','from r9_config import ROOT, OWNER, RESULTS, TRIAL_CONTROL, SELECTIONS, CAMPAIGN\nRESULTS_REL=RESULTS.relative_to(ROOT)\nTRIAL_CONTROL_REL=TRIAL_CONTROL.relative_to(ROOT)\nSELECTIONS_REL=SELECTIONS.relative_to(ROOT)\nCAMPAIGN_REL=CAMPAIGN.relative_to(ROOT)'),
 ("root/'results/trials'","root/RESULTS_REL/'trials'"),
 ("root/'results/lifecycle.jsonl'","root/RESULTS_REL/'lifecycle.jsonl'"),
 ("root/'control/trials'","root/TRIAL_CONTROL_REL"),
 ("ROOT/'results'","ROOT/RESULTS_REL"),
 ("ROOT/'results/partial_owner.json'","ROOT/RESULTS_REL/'partial_owner.json'"),
 ("ROOT/'control/selections'","ROOT/SELECTIONS_REL"),
 ("ROOT/'control/campaign/controller.jsonl'","ROOT/CAMPAIGN_REL/'controller.jsonl'"),
 ("ROOT/'control/campaign/attention.json'","ROOT/CAMPAIGN_REL/'attention.json'"),
 ("ROOT/'control/campaign/progress.json'","ROOT/CAMPAIGN_REL/'progress.json'"),
 ("ROOT/'control/campaign/requests'","ROOT/CAMPAIGN_REL/'requests'"),
 ("ROOT/'control/trials'","ROOT/TRIAL_CONTROL_REL")])
edit('r9_environment_observe.py',[
 ("from genus_random.remote import SSHTransport","from genus_random.remote import SSHTransport\nfrom r9_config import PRESTART_FACTS"),
 ("facts=ROOT/'control/development/prestart_facts.json'",'facts=PRESTART_FACTS')])

policy=json.loads((root/'config/r9_1_policy.json').read_bytes())
policy['recovery_amendment']={'schema':'r9_1_authorized_recovery_v1',
 'authorization':'AUTHORIZATION_R9_EPOCH2.md','lineage':'control/recovery_epoch2/recovery_lineage.json',
 'original_epoch_id':'r9_1_epoch1','new_epoch_id':'r9_1_epoch2',
 'original_started_utc':1793215661.6265488,'original_owner_deadline_utc':1793244461.6265488,
 'original_qualification_deadline_utc':1793219261.6265488,
 'prior_qualification_attempts':2,'replacement_qualification_attempts_max':2,
 'all_epoch_qualification_attempts_max':4,'owner_clock_reset':False,
 'historical_failed_receipts_preserved':True,'PPA_before_recovery':0,
 'negative_fixture_completion':'exact exit16 only, declared /error mismatch, full reports and verified termination'}
policy['native_budget']['phases'][0]['max_predeclared_proof_only_fixtures']=4
policy['native_budget']['phases'][0]['prior_epoch_fixtures_consumed']=2
policy['native_budget']['phases'][0]['new_epoch_fixture_cap']=2
with (root/'config/r9_1_policy_epoch2.json').open('x') as f:json.dump(policy,f,indent=2);f.write('\n')
roots=json.loads((root/'control/development/managed_roots.json').read_bytes())
roots.append('/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PROJECT_R9_1_EPOCH2_20261028')
with (root/'control/development/managed_roots_epoch2.json').open('x') as f:json.dump(roots,f,indent=2);f.write('\n')
print('Epoch2 routing and explicit amended policy prepared; no owner or native launched')
