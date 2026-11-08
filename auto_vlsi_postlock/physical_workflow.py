"""Finite matched physical confirmation of the locked fresh diagonal replays."""
from decimal import Decimal
import os
from pathlib import Path
import re
import time
from auto_vlsi.common import ContractError,file_ref,read_json,write_json
from auto_vlsi.contracts import DesignSpec
from auto_vlsi.frontend import ElaboratedDesign
from auto_vlsi.proof import prepare_native_proof
from auto_vlsi.report import read_sealed
from auto_vlsi.technology_store import TechnologyStore
from .consume_physical import consume
from .owner import PhysicalOwner
from .physical_plan import derive_geometry,prepare
from .native_capability import capability_build


def native_failure(receipt, label):
    reference=receipt.get('stdout')
    raw=''
    if reference:
        if file_ref(reference['path'])!=reference:
            raise ContractError('Physical failure stdout changed')
        raw=Path(reference['path']).read_text(errors='replace')
    decisive=[line for line in raw.splitlines() if re.search(
        r'(?i)(?:\*\*\s*ERROR|FATAL|TCLCMD-|AV_PHYSICAL_(?:CAPABILITY_)?ERROR|AV_ERROR|license.*(?:fail|denied|unavailable)|checkout.*(?:fail|denied))',line)]
    admission=receipt.get('launch_admission') or {}
    details={'stage_id':receipt['stage_id'],'state':receipt['state'],'exit_code':receipt.get('exit_code'),
        'stdout':reference,'decisive_native_lines':decisive[-20:],
        'supervisor_diagnostics':receipt.get('diagnostics',[]),'launch_admission_reasons':admission.get('reasons',[])}
    explanation='; '.join(details['decisive_native_lines'][-3:] or details['supervisor_diagnostics'] or
        details['launch_admission_reasons'] or ['Native completion marker absent; raw receipt retained'])
    return details, f"{label}: state={details['state']}, exit={details['exit_code']}; {explanation}"


def run(parent,confirmation,root,inherited_fd,*,clock_anchor=None,recovery=None,prequalification=None):
    parent,confirmation,root=Path(parent).resolve(),Path(confirmation).resolve(),Path(root).resolve()
    metadata,_,locked=read_sealed(parent)
    _,_,confirmed=read_sealed(confirmation)
    report=read_json(confirmation/'confirmation_report.json')
    protocol=read_json(parent/'protocol.json')
    expected_kind = 'COMPARISON' if prequalification else 'MAIN'
    if (metadata['context_kind']!=expected_kind or not locked['winner_trial_id'] or
            report['parent_campaign_id']!=metadata['campaign_id'] or report['locked_winner_trial_id']!=locked['winner_trial_id']):
        raise ContractError('Physical confirmation requires the exact sealed parent and locked winner')
    refs=[file_ref(p) for p in (parent/'campaign.sqlite3',parent/'protocol.json',parent/'sealed_result.json',
        confirmation/'campaign.sqlite3',confirmation/'sealed_result.json',confirmation/'confirmation_report.json')]
    if prequalification:
        if file_ref(prequalification['path']) != prequalification:
            raise ContractError('Physical qualification receipt changed')
        qualified = read_json(prequalification['path'])
        if (protocol['search']['method'] != 'JOINT_GUIDED' or not report['all_corners_feasible'] or
                qualified['status'] != 'QUALIFIED_API_AND_TECHNOLOGY' or qualified['platform'] != protocol['platform']):
            raise ContractError('Matched physical execution requires the qualified platform and fresh guided diagonals')
        refs.append(prequalification)
    if recovery:
        if file_ref(recovery['prior_result']['path']) != recovery['prior_result']:
            raise ContractError('Historical physical failure changed before recovery')
        refs.append(recovery['prior_result'])
    package=Path(__file__).parent
    implementation=protocol['implementation_files']+[file_ref(p) for p in package.rglob('*')
        if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py','.tcl','.json')]
    for name in ('admission.py','settings_readback.py'):
        from R9.physical import admission
        implementation.append(file_ref(Path(admission.__file__).parent/name))
    owner=PhysicalOwner(root,protocol,inherited_fd,implementation,clock_anchor=clock_anchor)
    result={'schema_version':'auto_vlsi.physical_confirmation.v1','status':'UNAVAILABLE','parent_references':refs,
            'locked_winner_trial_id':locked['winner_trial_id'],'main_history_modified':False,'winner_reselected':False,
            'roles':{},'area_gain_percent':None,'cause':None}
    if recovery:
        result['recovery'] = recovery
    try:
        winner=next(t for t in locked['trials'] if t['trial_id']==locked['winner_trial_id'])
        selected={}
        for role,corner in (('baseline','A00'),('locked_winner','A11')):
            trial_id=report['corners'][corner]['trial_id']
            trial=next(t for t in confirmed['trials'] if t['trial_id']==trial_id)
            if (not trial['record'] or not trial['record']['measurement']['valid'] or
                    trial['record']['proofs']['c1']['status'] not in ('PASS_IDENTITY','PASS_PROVEN') or
                    trial['record']['proofs']['c2']['status']!='PASS_PROVEN'):
                raise ContractError('A fresh diagonal has no complete physical input: '+corner)
            if role=='locked_winner' and any(trial['request'][k]!=winner['request'][k] for k in ('forward_id','inverse_id','recipe')):
                raise ContractError('Fresh physical winner input differs from the locked main configuration')
            if role=='baseline' and ((trial['request']['forward_id'],trial['request']['inverse_id'])!=('forward:original','inverse:original') or
                    trial['request']['recipe']!={'generic':'medium','map':'high','opt':'high'}):
                raise ContractError('Fresh physical baseline input differs from original MHH')
            binding=read_json(confirmation/trial['request']['genus_directory']/'binding.json')
            netlist=Path(binding['actual_netlist_path']).resolve()
            c2=read_json(confirmation/trial['request']['c2_directory']/'binding.json')
            if not netlist.is_relative_to(confirmation) or c2['actual_netlist']!=file_ref(netlist):
                raise ContractError('Fresh physical input is not the exact proven mapped netlist')
            selected[role]={'trial_id':trial_id,'netlist':netlist,'native':Path(binding['output_directory'])}
        capability=package/'capability.tcl'
        argv=[owner.tools['innovus']['path'],'-stylus','-no_gui','-batch','-abort_on_error','-wait','0',
              '-files',str(capability),'-log',str(root/'innovus_capability')]
        receipt=owner.execute('innovus_capability','INNOVUS_CHECK',argv,[file_ref(capability)]+refs)
        raw=Path(receipt['stdout']['path']).read_text() if receipt.get('stdout') else ''
        if receipt['state']!='SUCCEEDED' or receipt['exit_code']!=0 or raw.count('\nAV_PHYSICAL_CAPABILITY_COMPLETE\n')!=1:
            result['native_failure'],cause=native_failure(receipt,'Actual Innovus startup/command qualification')
            raise ContractError(cause)
        build=capability_build(raw)
        result['native_capability']={'receipt':file_ref(root/'stages/innovus_capability/receipt.json'),'build':build,'native_cpus':2}
        resolved=TechnologyStore(root/'technology_store').resolve([r['path'] for r in protocol['platform']['libraries']],
            [r['path'] for r in protocol['platform']['lefs']],protocol['technology_interpretation'])
        cell_lefs=[r['path'] for r in protocol['platform']['lefs'] if '_L_4x_' in Path(r['path']).name]
        if len(cell_lefs)!=1: raise ContractError('Original physical LVT LEF is ambiguous')
        geometry=derive_geometry(selected['baseline']['native']/'leaf_cells.tsv',cell_lefs[0],protocol['platform']['lefs'][0]['path'],
            protocol['equivalence_contract']['ports'])
        write_json(root/'matched_geometry.json',geometry)
        original_root=parent/'inputs/original'
        spec=DesignSpec(**protocol['design_spec'])
        original=ElaboratedDesign(original_root,spec).inventory()
        if original['source_manifest']!=protocol['original_sources']:
            raise ContractError('Immutable original changed before final physical proof')
        common_sdc=selected['baseline']['native']/'final.sdc'
        functional_cells={cell for _,cell in resolved['tables']['liberty']}
        physical_proof_profile=dict(protocol['proof_profile'],models=[file_ref(p) for p in resolved['libraries']])
        for role in ('baseline','locked_winner'):
            plan,inputs=prepare(root/'bundles'/role,template_root=package/'prepared/templates_06',role=role,parent_refs=refs,
                protocol=protocol,geometry_plan=geometry,netlist=selected[role]['netlist'],common_sdc=common_sdc,
                native_build=build,functional_cells=functional_cells)
            bundle=root/'bundles'/role
            deadline=int(min(time.time()+5400,owner.clock.anchor['deadline_utc']-1900))
            environment={'AV_PHYSICAL_RUNTIME_READY':'1','AV_PHYSICAL_OWNER_ID':owner.context_id,
                'AV_PHYSICAL_PLAN_SHA256':plan['sha256'],'AV_PHYSICAL_EXECUTION_DEADLINE':str(deadline)}
            argv=[owner.tools['innovus']['path'],'-stylus','-no_gui','-batch','-abort_on_error','-wait','0',
                  '-files',str(bundle/'run.tcl'),'-log',str(root/(role+'_innovus'))]
            innovus=owner.execute(role+'_innovus','INNOVUS',argv,inputs,cwd=bundle,environment=environment,remaining_path_s=7290)
            result['roles'][role]={'input_trial_id':selected[role]['trial_id'],'plan':file_ref(bundle/'plan.json'),
                'innovus_receipt':file_ref(root/'stages'/(role+'_innovus')/'receipt.json')}
            if innovus['state']!='SUCCEEDED' or innovus['exit_code']!=0:
                result['native_failure'],cause=native_failure(innovus,'Actual matched physical flow at '+role)
                raise ContractError(cause)
            proof_dir=root/'proofs'/role
            binding=prepare_native_proof(proof_dir,campaign_id=owner.context_id,kind='C2',spec=spec,
                golden_root=original_root,golden_sources=spec.sources,revised_root=bundle/'output',revised_sources=['postroute.v'],
                candidate_elaboration=original['elaboration_key'],original_elaboration=original['elaboration_key'],
                original_inventory=original,libraries=resolved['libraries'],contract=protocol['equivalence_contract'],profile=physical_proof_profile)
            inputs=binding['golden_sources']+binding['revised_sources']+binding['models']+[binding['script'],binding['template'],file_ref(proof_dir/'binding.json')]
            proof=owner.execute(role+'_final_c2','C2',binding['argv'],inputs,key=binding['cache_key'])
            measured=consume(bundle,plan,innovus,protocol=protocol,resolved=resolved,proof_binding=proof_dir/'binding.json',proof_receipt=proof)
            write_json(root/(role+'_physical_measurement.json'),measured)
            result['roles'][role]['measurement']=file_ref(root/(role+'_physical_measurement.json'))
            result['roles'][role]['status']=measured['status']
        values={role:read_json(result['roles'][role]['measurement']['path']) for role in result['roles']}
        result['status']='COMPLETE' if all(v['status']=='COMPLETE' for v in values.values()) else 'FAILED_CONSTRAINTS'
        if result['status']=='COMPLETE':
            a0=Decimal(values['baseline']['stages']['route']['library_area_decimal'])
            astar=Decimal(values['locked_winner']['stages']['route']['library_area_decimal'])
            result.update(area_gain_percent=str(100*(a0-astar)/a0),positive_area_gain_persists=astar<a0,
                          strict_3_percent_persists=100*astar<97*a0)
    except (OSError,ValueError,KeyError,TypeError,IndexError) as error:
        result.update(status='UNAVAILABLE',cause=type(error).__name__+': '+str(error))
    finally:
        if refs!=[file_ref(r['path']) for r in refs]:
            raise ContractError('Sealed main/confirmation input changed during physical work')
        try:
            if not owner.runner.active_resources(): owner.finish(result)
        finally:
            owner.lease.close()
    return result
