"""Prepare an immutable physical bundle from the fresh main baseline or winner.

No owner or native workload is started. Environment/source observations are
read-only and explicit. Every later candidate reuses the baseline geometry.
"""
from pathlib import Path
import argparse
import json
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from identity import canonical,file_ref,source_manifest
from adapter.build_plan import prepare
from main_binding import selected_baseline,confirmed_winner
from derive_geometry import observe_lef,derive
from control_runtime.owner import verify_handoff

def load(p):return json.loads(Path(p).read_bytes())

def historical_geometry_comparison(layout, source=None):
    """Record prior coordinates only as provenance; never feed them to derive."""
    source=Path(source) if source is not None else ROOT.parent/'physical/prepared/baseline_20261028_v1/layout_basis.json'
    if not source.is_file():
        return {'status':'historical_source_unavailable','path':str(source),'coordinates_inherited':False}
    prior=load(source)
    return {'status':'provenance_only','source':file_ref(source),'coordinates_inherited':False,
        'previous_geometry':prior['geometry'],'same_geometry':layout['geometry']==prior['geometry'],
        'same_pins':layout['pins']==prior['pins'],
        'interpretation':'Fresh original-baseline nominal0.30/site-grid derivation; no per-candidate resize or die-shrink claim'}

def environment():
    from genus_random.remote import SSHTransport
    source='''import os,json,hashlib
from pathlib import Path
def ref(p):
 p=Path(p);raw=p.read_bytes()
 return {'path':str(p),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
paths=[Path('/tools/cadence/INNOVUS/21.16/etc/innovus/enc.tcl'),Path.home()/'enc.tcl']
print(json.dumps({'schema':'r9_physical_environment_sources_v1','tools':[ref('/tools/cadence/INNOVUS/21.16/bin/innovus'),ref('/tools/cadence/CONFRML/21.20/bin/lec')],
'startup_files':[dict(ref(p),exists=True) if p.is_file() else {'path':str(p),'exists':False} for p in paths]}))
'''
    return json.loads(SSHTransport()._python(source,timeout=20))

def build(args):
    args.output=args.output.resolve()
    if not args.output.is_relative_to(ROOT):raise ValueError('Physical preparation output must stay under physical_r9_2/')
    verify_handoff(args.handoff,{'main_contract':file_ref(args.main_contract),'attempts':[{'role':args.role}]})
    baseline=selected_baseline(args.main_contract,args.baseline_lock,args.receipts,args.ledger,args.trial_control)
    selected=baseline
    if args.role=='confirmed_winner':
        selected=confirmed_winner(args.main_contract,args.baseline_lock.parent,args.receipts,args.ledger,args.main_owner,args.trial_control)
    args.output.mkdir(parents=True,exist_ok=False)
    ledger_snapshot=args.output/'main_ledger_snapshot.jsonl'
    ledger_snapshot.write_bytes(args.ledger.read_bytes())
    replay={'schema':'r9_physical_main_replay_inputs_v1','main_contract':file_ref(args.main_contract),
      'baseline_lock':file_ref(args.baseline_lock),'ledger':file_ref(ledger_snapshot),
      'receipts_directory':str(args.receipts.resolve()),'trial_control':str(args.trial_control.resolve()),
      'main_owner':file_ref(args.main_owner) if args.main_owner else None,'handoff':file_ref(args.handoff)}
    (args.output/'main_replay_inputs.json').write_bytes(canonical(replay))
    if args.role=='baseline_pilot':
        if args.baseline_plan:raise ValueError('First pilot cannot inherit a physical epoch')
        facts=load(args.lef_facts) if args.lef_facts else observe_lef()
        # The facts bind the exact already selected source LEF.
        expected=next(r for r in load(ROOT.parent/'config/native_inputs/selected_inputs.json')['inputs'] if r['technology_role']=='cell_LEF_L')
        if facts['source']!=expected:raise ValueError('LEF geometry facts use different source')
        layout=derive(load(baseline['files']['leaf_areas'][0]),facts)
        layout['prior_geometry_comparison']=historical_geometry_comparison(layout)
        (args.output/'lef_geometry.json').write_bytes(canonical(facts))
    else:
        if not args.baseline_plan:raise ValueError('Later attempt requires exact baseline physical plan')
        previous=load(args.baseline_plan);layout={k:previous[k] for k in ('geometry','pins')}
    request={'schema':'r9_physical_input_request_v1','role':args.role,
        'main':{'run_id':selected['receipt']['run_id'],'candidate':selected['receipt']['candidate'],
                'contract':file_ref(args.main_contract),'receipt':file_ref(selected['source_receipt_path']),
                'selection_lock':file_ref(args.baseline_lock)},
        'mapped_netlist':file_ref(selected['files']['final_netlist'][0]),
        'emitted_sdc':file_ref(selected['files']['sdc'][0]),'power_grid_def':None,
        'expected_innovus_version':args.version,'baseline_physical_plan':file_ref(args.baseline_plan) if args.baseline_plan else None,
        **{k:layout[k] for k in ('geometry','pins')}}
    (args.output/'request.json').write_bytes(canonical(request))
    (args.output/'layout_basis.json').write_bytes(canonical(layout))
    plan=prepare(request,args.output,args.output/'bundle')
    env=load(args.environment) if args.environment else environment()
    (args.output/'environment.json').write_bytes(canonical(env))
    return {'schema':'r9_physical_prepared_input_v1','bundle':file_ref(args.output/'bundle/plan.json'),
            'environment':file_ref(args.output/'environment.json'),'golden_manifest':source_manifest(ROOT.parent/'golden'),
            'native_started':False,'execution_admitted':False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('main_contract','baseline_lock','receipts','ledger','trial_control','output','handoff'):
        p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    for name in ('baseline_plan','main_owner','lef_facts','environment'):p.add_argument('--'+name.replace('_','-'),type=Path)
    p.add_argument('--role',choices=['baseline_pilot','confirmed_winner','baseline_repeat'],default='baseline_pilot')
    p.add_argument('--version',required=True)
    args=p.parse_args();print(json.dumps(build(args)))

if __name__=='__main__':main()
