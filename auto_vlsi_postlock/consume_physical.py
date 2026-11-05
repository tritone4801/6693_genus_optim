"""Independently consume actual matched-flow reports and final full-top proof."""
from decimal import Decimal
from pathlib import Path
import re
from R9.physical import admission as native
from R9.physical.settings_readback import check_settings
from auto_vlsi.common import ContractError,file_ref,read_json
from auto_vlsi.proof import consume_native_proof


def consume(bundle,plan,innovus_receipt,*,protocol,resolved,proof_binding,proof_receipt):
    if Path(native.__file__).resolve()!=Path(__file__).parents[1]/'R9/physical/admission.py':
        raise ContractError('Physical consumer did not load the bound generic parser package')
    bundle=Path(bundle).resolve()
    raw=[]
    def text(relative):
        path=bundle/relative
        if path.is_symlink() or not path.resolve().is_relative_to(bundle) or not path.is_file():
            raise ContractError('Physical evidence is missing, aliased or outside its bundle: '+relative)
        reference=file_ref(path)
        value=path.read_text()
        if reference!=file_ref(path): raise ContractError('Physical evidence changed while reading')
        raw.append(reference)
        return value
    if (innovus_receipt['state']!='SUCCEEDED' or innovus_receipt['exit_code']!=0 or innovus_receipt['remaining_owned'] or
            innovus_receipt['inputs_before']!=innovus_receipt['inputs_after']):
        raise ContractError('Native physical execution did not close with unchanged inputs and no descendants')
    if file_ref(innovus_receipt['stdout']['path'])!=innovus_receipt['stdout']:
        raise ContractError('Native physical stdout identity changed')
    stdout=Path(innovus_receipt['stdout']['path']).read_text()
    native.clean_report(stdout,'actual Innovus stdout')
    if re.findall(r'(?m)^AV_CPU_USAGE\s+(\d+)\s*$',stdout)!=['2']:
        raise ContractError('Actual physical native CPU getter is not exactly two')
    programs=[native.split_tcl_list(line) for line in stdout.splitlines() if line.startswith('AV_PROGRAM ')]
    if (len(programs)!=1 or len(programs[0])!=4 or 'innovus' not in programs[0][1].lower() or
            programs[0][2]!=plan['expected_native_build']):
        raise ContractError('Actual physical tool build differs from its capability receipt')
    expected_stages=['import','floorplan','place','cts','route']
    starts=re.findall(r'(?m)^AV_STAGE_BEGIN\s+(\S+)\s+(\d+)\s*$',stdout)
    stops=re.findall(r'(?m)^AV_STAGE_END\s+(\S+)\s+(\d+)\s*$',stdout)
    if [r[0] for r in starts]!=expected_stages or [r[0] for r in stops]!=expected_stages:
        raise ContractError('The physical native stage inventory is incomplete or duplicated')
    previous=innovus_receipt['started_utc']-1
    for start,stop in zip(starts,stops):
        if not previous<=int(start[1])<=int(stop[1])<=innovus_receipt['ended_utc']+1:
            raise ContractError('Physical native stage timestamps contradict execution')
        previous=int(stop[1])
    if len(re.findall(r'(?m)^AV_TOOL_STAGES_FINISHED\s+\d+\s+FINAL_LEC_PENDING\s+RESULT_GATE_PENDING\s*$',stdout))!=1:
        raise ContractError('The physical native completion marker is absent')
    settings=check_settings(stdout,bundle/'run.tcl',{'power_grid_mode':'original_rules_ring_stripe_core_pin_v1',
        'settings':{'cts_buffers':plan['cts_buffers'],'cts_inverters':plan['cts_inverters']}},prefix='av')
    units=native.parse_units(stdout,prefix='AV')
    facts={'liberty_areas':{},'lef_areas':{name:value['area'] for name,value in resolved['tables']['lef'].items()},'via_layers':{}}
    exact_library={}
    for (_,name),value in resolved['tables']['liberty'].items():
        if name in exact_library and exact_library[name]!=Decimal(value['raw_area']):
            raise ContractError('Duplicate functional cell has conflicting source-library area')
        exact_library[name]=Decimal(value['raw_area']);facts['liberty_areas'][name]=float(exact_library[name])
    for ref in protocol['platform']['lefs']:
        for match in re.finditer(r'(?ms)^VIA\s+(\S+)\s+(.*?)^END\s+\1\s*$',Path(ref['path']).read_text()):
            facts['via_layers'][match[1]]=sorted(set(re.findall(r'\bLAYER\s+(\S+)\s*;',match[2])))
    ports=protocol['equivalence_contract']['ports']
    from .physical_plan import port_bits
    inputs=set(port_bits([p for p in ports if p['direction']=='in']))
    outputs=set(port_bits([p for p in ports if p['direction']=='out']))
    expected_geometry=plan['matched_geometry']
    source_sdc=Path(plan['common_sdc']['path']).read_text()
    clock=native.sdc_clock_name(source_sdc)
    constraints=native.sdc_constraints(source_sdc)
    reset_exceptions=native.sdc_reset_exception_pins(source_sdc)
    scope=native.derive_electrical_applicability(resolved['libraries'],plan['common_sdc']['path'])
    results,violations={},[]
    for stage in ('place','cts','route'):
        base='output/reports/'+stage+'/'
        measured={}
        measured['geometry']=native.parse_geometry(text(base+'geometry_and_pins.tcllist'),
            {'geometry':expected_geometry['geometry'],'pins':expected_geometry['pins']},public_ports=inputs|outputs)
        measured['cells']=native.parse_instances(text(base+'instances.tcllist'),facts)
        measured['library_area_decimal']=str(sum((exact_library[name]*count for name,count in measured['cells']['functional_cell_histogram'].items()),Decimal(0)))
        measured['clock']=native.parse_clocks(text(base+'clocks.rpt'),stage!='place',clock)
        measured['uncertainty']=native.parse_uncertainty(text(base+'clock_uncertainty.rpt'),clock)
        measured['ports']=native.parse_ports(text(base+'ports.rpt'),protocol['timing']['output_load_F']*1e15,clock,
            expected_inputs=inputs,expected_outputs=outputs)
        measured['operating_conditions']=native.parse_operating_conditions(text(base+'operating_conditions.rpt'),top=protocol['design_spec']['top'])
        if native.sdc_constraints(text(base+'effective.sdc'))!=constraints:
            raise ContractError('Physical constraints changed at '+stage)
        measured['coverage']=native.parse_coverage(text(base+'analysis_coverage.rpt'),reset_exceptions,constant_outputs=())
        measured['setup']=native.parse_timing_paths(text(base+'setup_paths.rpt'),'setup')
        measured['hold']=native.parse_timing_paths(text(base+'hold_paths.rpt'),'hold')
        for check in ('max_transition','max_capacitance','max_fanout'):
            measured[check]=native.parse_electrical_with_scope(text(base+check+'_all.rpt'),text(base+check+'.rpt'),check,scope['checks'][check])
        for name in ('constraints.rpt','timing_coverage.rpt','unconstrained_paths.rpt','connectivity.rpt','geometry.rpt','placement.rpt'):
            native.clean_report(text(base+name),stage+'/'+name)
        if stage!='place':
            measured['propagation']=native.parse_propagation(text(base+'propagated_clock_return.tcllist'),text(base+'propagated_clock.rpt'),prefix='AV')
            measured['timing_coverage']=native.parse_zero_check(text(base+'timing_coverage.rpt'),'timing_coverage')
            measured['unconstrained']=native.parse_zero_check(text(base+'unconstrained_paths.rpt'),'unconstrained')
        if stage=='route':
            for check,name in (('connectivity','connectivity.rpt'),('geometry','geometry.rpt'),('placement','placement.rpt')):
                measured[check]=native.parse_zero_check(text(base+name),check)
            measured['congestion']=native.parse_congestion(text(base+'congestion.rpt'))
            measured['routing_summary']=native.parse_route_summary(text(base+'route_summary.rpt'))
            for check in ('setup','hold'):
                count=measured['coverage']['checks'][check]['violated']
                slack=measured[check]['worst_reported_slack_ps']
                if (count==0)!=(slack>=0): raise ContractError('Physical path slack contradicts coverage: '+check)
                measured[check].update(violations=count,tns_ps=0 if count==0 else None)
            if measured['coverage']['totals']['violated']: violations.append('route timing violations')
            for check in ('max_transition','max_capacitance','max_fanout','timing_coverage','unconstrained','connectivity','geometry','placement'):
                if measured[check]['violations']: violations.append('route '+check+' violations')
            if measured['congestion']['total_overflow']: violations.append('route congestion overflow')
        results[stage]=measured
    if native.sdc_constraints(text('output/postroute.sdc'))!=constraints:
        raise ContractError('Final physical constraints changed')
    route_geometry=native.parse_def_layers(text('output/postroute.def'),facts,top=protocol['design_spec']['top'])
    binding=read_json(proof_binding)
    proof=consume_native_proof(proof_binding,proof_receipt,proof_receipt['stdout']['path'],campaign_id=binding['campaign_id'])
    if proof['status']!='PASS_PROVEN':
        raise ContractError('Full original-to-final physical proof did not close: '+str(proof['reasons']))
    if binding['actual_netlist']!=file_ref(bundle/'output/postroute.v'):
        raise ContractError('Physical final proof uses another netlist')
    for ref in raw:
        if file_ref(ref['path'])!=ref: raise ContractError('Physical evidence changed after consumption')
    return {'schema_version':'auto_vlsi.physical_measurement.v1','status':'COMPLETE' if not violations else 'FAILED_CONSTRAINTS',
        'complete_native_flow':True,'final_proof':proof,'stages':results,'route_geometry':route_geometry,
        'settings':settings,'units':units,'violations':violations,'raw_evidence':raw,
        'scope':'predictive original scaled ASAP7 LVT TT; no foundry signoff, antenna/fill, multicorner or die-shrink claim'}
