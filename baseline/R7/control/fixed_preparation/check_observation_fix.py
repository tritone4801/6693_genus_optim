"""Check only the fixed-trial observation-window correction; no native launch."""
from pathlib import Path
import ast
import json
import sys
import time

root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'tools'),str(root/'src')]
import r7_fixed as adapter
from genus_random.remote import RemoteRunner

prior=adapter.PREP/'before_observation_fix'
old=(prior/'r7_fixed.py').read_bytes()
current=(root/'tools/r7_fixed.py').read_bytes()
needle=b'observe_timeout_s=45'
assert old.count(needle)==1
assert current==old.replace(needle,b'observe_timeout_s=None')
tree=ast.parse(current)
calls=[node for node in ast.walk(tree) if isinstance(node,ast.Call)
       and isinstance(node.func,ast.Attribute) and node.func.attr=='RemoteRunner']
assert len(calls)==1
value=next(k.value for k in calls[0].keywords if k.arg=='observe_timeout_s')
assert isinstance(value,ast.Constant) and value.value is None
runner=RemoteRunner(root,observe_timeout_s=None)
assert runner.observe_timeout_s is None
source=(root/'src/genus_random/remote.py').read_text()
assert 'observe_until = (started+self.observe_timeout_s if self.observe_timeout_s is not None' in source
assert 'else max(started+30,phase_deadline))' in source
for fragment in (b"deadline = guard['effective_deadline_utc']-60",
                 b"'effective_deadline_utc':min(time.time()+cap,deadline)",
                 b"files,environment,child['effective_deadline_utc']+60,cap",
                 b"cap = 1800 if kind == 'synthesis' else 900"):
    assert fragment in old and fragment in current
prepared=json.loads((adapter.PREP/'preparation.json').read_bytes())
for ref in prepared['code']:adapter.read_reference(ref)
checks=[{'check':'exactly_one_change_45_second_observation_window_to_None','status':'pass'},
        {'check':'RemoteRunner_None_observes_until_existing_phase_deadline','status':'pass'},
        {'check':'unchanged_original_complete_and_child_deadlines_and_caps','status':'pass'}]
receipt={'schema':'r7_fixed_software_checks_v1','ended_utc':time.time(),'checks':checks,
    'prior_four_checks_preserved_not_rerun':adapter.reference(prior/'software_checks.json'),
    'root_cause':'A normally running synthesis could exceed the separate 45-second client observation window and be saved pending; the fixed-slot adapter cannot reattach that pending result.',
    'fix':'Use no separate observation timeout; the existing child deadline plus 60 seconds bounds observation without changing native execution deadlines or allowing retries.',
    'native_EDA_launches':0,'remote_writes':0,'PDK_copies':0,
    'R7_model_qualified_by_these_checks':False,'R7_SHA_result_produced':False,
    'preparation':adapter.reference(adapter.PREP/'preparation.json')}
adapter.atomic_json(adapter.PREP/'software_checks.json',receipt)
print(json.dumps({'status':'pass','direct_checks':len(checks),'preparation':receipt['preparation'],'native_EDA_launches':0}))
