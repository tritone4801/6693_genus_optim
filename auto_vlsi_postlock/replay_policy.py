"""Replay recorded proposals from their preceding observations without EDA.

The recorded remaining time is an input. No deadline, trial, proof, quality
label, or incumbent is modified. A live snapshot is explicitly partial.
"""
import argparse
import json
import os
from pathlib import Path
import sqlite3

for variable in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[variable]='1'
from auto_vlsi.common import ContractError,check_ref,file_ref,identity,read_json,write_json
from auto_vlsi.contracts import Recipe
from auto_vlsi.search import Observation,RTL,SearchPolicy


def replay(parent,destination):
    parent,destination=Path(parent).resolve(),Path(destination).resolve()
    if destination==parent or destination.is_relative_to(parent):
        raise ContractError('Policy replay must leave its original history unchanged')
    protocol=read_json(parent/'protocol.json')
    os.sched_setaffinity(0,protocol['resource_profile']['cpu_pool'])
    os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
    context=read_json(parent/'context.json')
    db=sqlite3.connect((parent/'campaign.sqlite3').as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    try:
        db.execute('BEGIN')
        metadata={row['key']:json.loads(row['value']) for row in db.execute('SELECT * FROM metadata')}
        events=[{'sequence':row['sequence'],'kind':row['kind'],'payload':json.loads(row['payload'])}
            for row in db.execute('SELECT * FROM events ORDER BY sequence')]
        trials={row['trial_id']:dict(row) for row in db.execute('SELECT * FROM trials')}
        stages=[dict(row) for row in db.execute('SELECT * FROM stages')]
    finally:
        db.close()
    if (metadata['protocol_sha256']!=identity('auto_vlsi.protocol.v1',protocol)
            or context['campaign_id']!=metadata['campaign_id']):
        raise ContractError('Replay protocol/context differs from its recorded history')
    budget=metadata['clock']['budget_s']
    class ContextObservation(Observation):
        @property
        def eligible(self):
            return (self.verified and self.hard_constraints_pass and self.slack_ps>=0 and self.tns_ps==0
                and self.disposition=='ELIGIBLE' and self.accepted_elapsed_s is not None
                and 0<=self.accepted_elapsed_s<=budget)
    catalog=read_json(protocol['catalog']['manifest']['path'])
    if file_ref(protocol['catalog']['manifest']['path'])!=protocol['catalog']['manifest']:
        raise ContractError('Replay catalog changed')
    policy=SearchPolicy([RTL(**row['rtl']) for row in context['candidate_registry']],
        [Recipe(**row) for row in protocol['recipes']],catalog,seed=protocol['search']['seed'],
        clock_period_ps=protocol['timing']['period_s']*1e12)
    profiles=protocol['resource_profile']['stage_profiles']
    def estimate(action,valid_c1,pending):
        identity_only=(action.rtl.forward_id,action.rtl.inverse_id)==policy.original_pair
        return sum(profiles[name]['cap_s'] for name in ('C0','GENUS','C2'))+protocol['acceptance_cleanup_allowance_s']+(
            0 if identity_only or action.rtl.rtl_id in valid_c1 else profiles['C1']['cap_s'])
    compared=[]
    for event in events:
        payload=event['payload']
        if event['kind']=='ACTION_RESERVED':
            expected=payload['decision']
            proposed=policy.propose_next(expected['remaining_time_s'],estimate)
            if proposed is None or proposed[0].action_id!=payload['action_id'] or proposed[1]!=expected:
                raise ContractError('Recorded proposal differs from deterministic replay at event '+str(event['sequence']))
            compared.append({'trial_id':payload['trial_id'],'event_sequence':event['sequence'],
                'action_id':payload['action_id'],'decision_class':expected['decision_class']})
        elif event['kind']=='ACCEPTANCE_OBSERVED':
            trial=trials[payload['trial_id']]
            accepted=payload['acceptance']
            validation=read_json(check_ref(parent,accepted['validation']))
            for reference in validation['artifacts']:
                check_ref(parent,reference)
            observation=read_json(check_ref(parent,accepted['observation']))
            if observation['validation']!=accepted['validation']:
                raise ContractError('Replay acceptance observation changed')
            record=validation['record'];measurement=record['measurement'];proofs=record['proofs']
            receipts=[read_json(json.loads(row['receipt'])['path']) for row in stages
                if row['trial_id']==payload['trial_id'] and row['receipt']]
            cost=sum(receipt['service_wall_s'] for receipt in receipts)
            policy.ingest(ContextObservation(policy.by_id[trial['action_id']],measurement.get('area_decimal'),
                measurement.get('setup_wns_ps'),measurement.get('setup_tns_ps'),proofs['c1']['status'],proofs['c2']['status'],
                measurement['valid'],measurement['hard_constraints_pass'],observation['disposition'],
                observation.get('accepted_elapsed_s'),event['sequence'],cost,any(r['timeout_censored'] for r in receipts)))
    result={'schema_version':'auto_vlsi.policy_history_replay.v1',
        'status':'PASS_SEALED_HISTORY' if metadata['sealed'] else 'PASS_PARTIAL_LIVE_SNAPSHOT',
        'campaign_id':metadata['campaign_id'],'budget_s':budget,'source_protocol':file_ref(parent/'protocol.json'),
        'through_event_sequence':events[-1]['sequence'] if events else None,'matched_proposals':compared,
        'matched_proposal_count':len(compared),'replayed_observations':len(policy.observations),
        'recorded_time_inputs_used':True,'new_eda_started':False,'parent_history_modified':False,
        'scope':'Deterministic proposal replay with recorded remaining times and only preceding accepted observations'}
    write_json(destination,result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--campaign',required=True);parser.add_argument('--out',required=True)
    arguments=parser.parse_args()
    print(json.dumps(replay(arguments.campaign,arguments.out),sort_keys=True))
