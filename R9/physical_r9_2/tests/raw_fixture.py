"""SYNTHETIC TEST FIXTURES ONLY. No native evidence or production receipts.

Used by the offline fake-tool roundtrip. Writes report-shaped text under a
test-owned operation directory; the caller owns process/tool/proof simulation.
"""
from pathlib import Path
import csv
import io
import json

try:
    from physical_r9_2 import admission as a
except ModuleNotFoundError:
    import admission as a

LABEL='# SYNTHETIC TEST FIXTURE - NOT NATIVE EVIDENCE\n'


def write_reports(operation,plan):
    operation=Path(operation); output=operation/'bundle/output';output.mkdir(parents=True,exist_ok=True)
    facts=json.loads((operation/'source_facts.json').read_text())
    sdc=(operation/'bundle/inputs/emitted_sdc').read_text(); clock=a.sdc_clock_name(sdc)
    lib=facts['liberty_areas'];lef=facts['lef_areas']
    cell='DFF_L' if 'DFF_L' in lib else next(c for c in sorted(lib) if c in lef and c.endswith('_L'))
    instances=f'instance\tbase_cell\tcoordinate_area\tis_physical\nu_fixture\t{cell}\t{lef[cell]}\tfalse\n'
    if 'BUF_L' in lib:instances+=f'cts_fixture\tBUF_L\t{lef["BUF_L"]}\tfalse\n'
    geo=plan['geometry']
    rect=lambda v:'{'+' '.join(str(x) for x in v)+'}'
    geometry='die_bbox '+rect(geo['die_box'])+' core_bbox '+rect(geo['core_box'])+'\n'
    geometry+='\n'.join('{'+p['name']+'} '+rect([p['x'],p['y']])+' '+p['layer']+' fixed' for p in plan['pins'])+'\n'
    ports=['clk IN clock_root '+clock+'(C)(P)']
    ports += [f'{p} IN input {clock}(C)(P) 0 0 200 200' for p in sorted(a.INPUTS-{'clk'})]
    load=plan['constraints']['output_load_F']*1e15
    ports += [f'{p} OUT external {clock}(C)(P) 0 0 200 200\n{p} OUT port_cap ( {load:.3f} : {load:.3f} )' for p in sorted(a.OUTPUTS)]
    coverage='''| TIMING CHECK COVERAGE SUMMARY |
| Check Type | No. of | Met | Violated | Untested |
|            | Checks |     |          |          |
| Setup | 1 | 1 (100%) | 0 (0%) | 0 (0%) |
| Hold | 1 | 1 (100%) | 0 (0%) | 0 (0%) |
| ExternalDelay (Early) | 33 | 33 (100%) | 0 (0%) | 0 (0%) |
| ExternalDelay (Late) | 33 | 33 (100%) | 0 (0%) | 0 (0%) |
| TIMING CHECK COVERAGE DETAILS |
'''
    uncertainty=f'Clock To Clock Uncertainty (Late)\n* {clock} 50 50 50 50\nClock To Clock Uncertainty (Early)\n* {clock} 20 20 20 20\n'
    for stage in ('place','cts','route'):
        directory=output/'reports'/stage;directory.mkdir(parents=True,exist_ok=True)
        reports={'analysis_coverage.rpt':coverage,'clocks.rpt':f'Clock Name Source Period Lead Trail Generated Propagated\n{clock} clk 1000 0 500 n '+('n' if stage=='place' else 'y')+'\n',
                 'clock_uncertainty.rpt':uncertainty,'ports.rpt':'\n'.join(ports)+'\n',
                 'operating_conditions.rpt':'Design Name sha256\nProcess 1.000\nVoltage 0.700\nTemperature 25.000\n',
                 'setup_paths.rpt':'Path 1: MET Setup Check with Pin u_fixture/CLK\n= Slack Time 10.000\n',
                 'hold_paths.rpt':'Path 1: MET Hold Check with Pin u_fixture/CLK\n= Slack Time 1.000\n',
                 'constraints.rpt':'No paths found\n','timing_coverage.rpt':'No timing problems found\n',
                 'unconstrained_paths.rpt':'No paths found\n','connectivity.rpt':'Total connectivity errors: 0\n',
                 'geometry.rpt':'Verification Complete : 0 Viols.\n','placement.rpt':'Total placement errors: 0\n'}
        for kind in ('max_transition','max_capacitance','max_fanout'):
            scoped=facts.get('electrical_applicability',{}).get('checks',{}).get(kind,{})
            reports[kind+'.rpt']='Check type : '+kind+'\nNo paths found\n'
            reports[kind+'_all.rpt']=('Check type : '+kind+'\nPin Name Required Actual Slack\nu_fixture/D 10 1 9 MET\n') if scoped.get('source_applicable') is True else reports[kind+'.rpt']
        if stage!='place':
            reports['propagated_clock.rpt']='propagated\n'
            (directory/'propagated_clock_return.tcllist').write_text('R9_PROPAGATED_RETURN propagated\n')
        if stage=='route':
            reports.update({'congestion.rpt':'Overflow: 0 = 0 (0.0% H) + 0 (0.0% V)\n',
                            'route_summary.rpt':'Wire Length Statistics :\n| M2 | 100 um |\n| Total | 100 um |\nVia Count Statistics :\n| V1 | 0 |\n| Total | 0 |\n',
                            'route_multi_cut.rpt':'Via-Cut Layer Name single-cut multi-cut DFM Total\nV1 0 0 0 0\n'})
        for name,value in reports.items():(directory/name).write_text(LABEL+value)
        (directory/'instances.tcllist').write_text(instances)
        (directory/'geometry_and_pins.tcllist').write_text(geometry)
        (directory/'effective.sdc').write_text(sdc+('\nset_propagated_clock [all_clocks]\n' if stage!='place' else ''))
    (output/'sha256.postroute.sdc').write_text(sdc+'\nset_propagated_clock [all_clocks]\n')
    def_text=LABEL+'''DESIGN sha256 ;
UNITS DISTANCE MICRONS 4000 ;
NETS 1 ;
- fixture_net ( u_fixture Q ) ( PIN error ) + ROUTED M2 ( 0 0 ) ( 10 0 ) ;
END NETS
SPECIALNETS 2 ;
- DVDD + USE POWER + ROUTED M1 10 ( 0 0 ) ( 20 0 ) ;
- DVSS + USE GROUND + ROUTED M1 10 ( 0 10 ) ( 20 10 ) ;
END SPECIALNETS
END DESIGN
'''
    if 'via2' in facts.get('via_layers',{}):def_text=def_text.replace('( 10 0 ) ;','( 10 0 ) via2 ;')
    (output/'sha256.postroute.def').write_text(def_text)
    return {'synthetic_test_fixture':True,'native_tools_launched':0,'report_directory':str(output/'reports')}
