"""Bind one matched physical plan to sealed main artifacts and original PDK.

The plan's preparation is not native qualification or a physical result.
"""
from decimal import Decimal
import math
from pathlib import Path
import re
from R9.native.scientific.metrics import _native_table
from auto_vlsi.common import ContractError, durable_bytes, file_ref, identity, write_json
from auto_vlsi.proof import _quote


def port_bits(ports):
    result=[]
    for port in ports:
        result.extend([port['name']] if port['width']==1 else
                      [f"{port['name']}[{i}]" for i in range(port['width'])])
    if not result or len(set(result))!=len(result):
        raise ContractError('Physical pin inventory is empty or duplicated')
    return result


def lef_geometry(path):
    raw=Path(path).read_text()
    sites, cells = {}, {}
    for kind, target in (('SITE',sites),('MACRO',cells)):
        for block in re.finditer(r'(?ms)^'+kind+r'\s+(\S+)\s+(.*?)^END\s+\1\s*$',raw):
            size=re.search(r'\bSIZE\s+([0-9.]+)\s+BY\s+([0-9.]+)\s*;',block[2])
            if size:
                target[block[1]]=[Decimal(size[1]),Decimal(size[2])]
    if not sites or not cells:
        raise ContractError('Original physical LEF has no complete site/cell geometry')
    return sites,cells


def uniform_pin_tracks(path):
    """Use original uniform M3/M4 tracks; M2 has LEF58 FIRSTLASTPITCH."""
    original=Path(path).read_text()
    def mask(match):
        return ''.join('\n' if c=='\n' else ' ' for c in match[0])
    code=re.sub(r'"(?:\\.|[^"\\])*"',mask,original,flags=re.S)
    code=re.sub(r'(?m)#[^\n]*',lambda m:' '*len(m[0]),code)
    layers={}
    for match in re.finditer(r'(?ms)^LAYER\s+(M[0-9]+)\s+(.*?)^END\s+\1\s*$',code):
        if match[1] in layers:
            raise ContractError('Duplicate original routing layer')
        layers[match[1]]=(match[2],original[match.start():match.end()])
    result={}
    for name,direction,index in (('M3','VERTICAL',0),('M4','HORIZONTAL',1)):
        if name not in layers:
            raise ContractError('Missing original uniform pin layer: '+name)
        body,raw=layers[name]
        if ('FIRSTLASTPITCH' in raw or re.findall(r'\bDIRECTION\s+(\w+)\s*;',body)!=[direction]
                or re.findall(r'\bTYPE\s+(\w+)\s*;',body)!=['ROUTING']):
            raise ContractError('Selected pin layer is not the original uniform directional layer: '+name)
        values={}
        for key in ('PITCH','OFFSET'):
            fields=re.findall(r'(?m)^\s*'+key+r'\s+([-+0-9.eE]+(?:\s+[-+0-9.eE]+)?)\s*;',body)
            if len(fields)!=1:
                raise ContractError('Ambiguous original pin track '+key+': '+name)
            coordinates=[Decimal(v) for v in fields[0].split()]
            values[key.lower()]=coordinates[0] if len(coordinates)==1 else coordinates[index]
        if values['pitch']<=0 or any(v%Decimal('.004') for v in values.values()):
            raise ContractError('Original pin track is not on the manufacturing grid')
        result[name]=dict(direction=direction,pitch=str(values['pitch']),offset=str(values['offset']))
    return result


def derive_geometry(leaf_table, cell_lef, tech_lef, ports):
    sites,cells=lef_geometry(cell_lef)
    if 'asap7sc7p5t' not in sites:
        raise ContractError('Selected original ASAP7 placement site is missing')
    width,height=sites['asap7sc7p5t']
    grid=re.findall(r'\bMANUFACTURINGGRID\s+([0-9.]+)\s*;',Path(tech_lef).read_text())
    if len(grid)!=1 or Decimal(grid[0])!=Decimal('.004'):
        raise ContractError('Selected original technology manufacturing grid changed')
    tracks=uniform_pin_tracks(tech_lef)
    leaves=_native_table(Path(leaf_table),['instance','lib_cell','native_area'])
    seen,area=set(),Decimal(0)
    for row in leaves:
        match=re.fullmatch(r'lib_cell:[^/]+/([^/]+)/([^/]+)',row['lib_cell'])
        if (not match or not match[2].endswith('_ASAP7_75t_L') or match[2] not in cells or row['instance'] in seen):
            raise ContractError('Baseline has duplicate, unresolved or foreign physical leaf')
        seen.add(row['instance'])
        x,y=cells[match[2]]
        area+=x*y
    if not seen or area<=0:
        raise ContractError('Physical geometry needs a real nonempty baseline leaf inventory')
    names=port_bits(ports)
    # A small supported design still needs a distinct track for every pin.
    minimum_pin_span=float(max(Decimal(t['pitch']) for t in tracks.values())*(math.ceil(len(names)/4)+2))
    side=max(math.sqrt(float(area)/.30),minimum_pin_span)
    core_w=Decimal(math.ceil(side/float(width)))*width
    core_h=Decimal(math.ceil(side/float(height)))*height
    margin=Decimal('8.64')
    w,h=core_w+2*margin,core_h+2*margin
    geometry={'site':'asap7sc7p5t','die_box':[0,0,float(w),float(h)],'io_box':[0,0,float(w),float(h)],
              'core_box':[float(margin),float(margin),float(margin+core_w),float(margin+core_h)]}
    pins=[]
    for side in range(4):
        group=names[side::4]
        length=h if side in (0,2) else w
        layer='M4' if side in (0,2) else 'M3'
        pitch,offset=(Decimal(tracks[layer][key]) for key in ('pitch','offset'))
        for i,name in enumerate(group,1):
            ideal=margin+(length-2*margin)*i/(len(group)+1)
            position=float(offset+((ideal-offset)/pitch).to_integral_value()*pitch)
            x,y=[(0,position),(position,float(h)),(float(w),position),(position,0)][side]
            pins.append({'name':name,'layer':layer,'x':x,'y':y})
    if len({(p['layer'],p['x'],p['y']) for p in pins})!=len(pins):
        raise ContractError('Physical pin plan has an overlapping track')
    return {'geometry':geometry,'pins':pins,'basis':{'baseline_lef_coordinate_area_decimal':str(area),
        'baseline_leaf_count':len(seen),'nominal_baseline_utilization':.30,'margin':float(margin),'grid':'.004',
        'pin_rule':'complete ordered public bits modulo four sides, source-derived uniform M3/M4 pitch and offset',
        'pin_tracks':tracks,
        'source_leaf_table':file_ref(leaf_table),'source_cell_lef':file_ref(cell_lef),'source_technology_lef':file_ref(tech_lef)}}


def prepare(directory, *, template_root, role, parent_refs, protocol, geometry_plan,
            netlist, common_sdc, native_build, functional_cells):
    directory=Path(directory).resolve()
    directory.mkdir(parents=True,exist_ok=False)
    buffers=sorted(c for c in functional_cells if re.fullmatch(r'BUFx[\w.]+_ASAP7_75t_L',c))
    inverters=sorted(c for c in functional_cells if re.fullmatch(r'CKINVDCx[\w.]+_ASAP7_75t_L',c))
    if not buffers or not inverters or protocol['cell_policy']['dont_use_cells']:
        raise ContractError('Physical CTS/cell policy requires exact native qualification')
    bindings=[file_ref(netlist),file_ref(common_sdc)]+parent_refs+protocol['platform']['libraries']+protocol['platform']['lefs']+[protocol['platform']['qrc']]
    plan={'schema_version':'auto_vlsi.matched_physical_plan.v1','role':role,'parent_references':parent_refs,
          'netlist':file_ref(netlist),'common_sdc':file_ref(common_sdc),'matched_geometry':geometry_plan,
          'platform':protocol['platform'],'expected_native_build':native_build,'native_cpus':2,
          'native_seed_policy':'installed defaults identically requested; no numeric seed command is assumed',
          'cts_buffers':buffers,'cts_inverters':inverters,'routing_layers':['M2','M7'],
          'power_grid':'original rules, enclosure ignore false','proprietary_models_distributable':False}
    plan['sha256']=identity('auto_vlsi.matched_physical_plan.v1',plan)
    write_json(directory/'plan.json',plan)
    scalar={'top':protocol['design_spec']['top'],'port_count':len(geometry_plan['pins']),'expected_version':native_build,
            'plan_sha256':plan['sha256'],'site':geometry_plan['geometry']['site'],
            'power_grid_mode':'original_rules_ring_stripe_core_pin_v1','mapped_netlist':str(netlist),
            'emitted_sdc':str(common_sdc),'QRC':protocol['platform']['qrc']['path']}
    text=['# Generated immutable data; original technology files remain remote.']
    text += [f'set av({k}) {_quote(v)}' for k,v in scalar.items()]
    lists={'libs':[r['path'] for r in protocol['platform']['libraries']],
           'lefs':[r['path'] for r in protocol['platform']['lefs']],
           'cts_buffers':buffers,'cts_inverters':inverters,'dont_use_cells':[]}
    lists.update({k:geometry_plan['geometry'][k] for k in ('die_box','io_box','core_box')})
    text += ['set av('+k+') [list '+' '.join(_quote(v) for v in values)+']' for k,values in lists.items()]
    text.append('set av(pins) {}')
    text += ['lappend av(pins) [list '+' '.join(_quote(pin[k]) for k in ('name','layer','x','y'))+']' for pin in geometry_plan['pins']]
    text.append('set av(input_bindings) {}')
    for ref in bindings:
        text.append('lappend av(input_bindings) [list '+' '.join(_quote(ref[k]) for k in ('path','sha256','bytes'))+']')
    durable_bytes(directory/'inputs.tcl', ('\n'.join(text)+'\n').encode())
    for name in ('run.tcl','mmmc.tcl','power_grid.tcl'):
        durable_bytes(directory/name,(Path(template_root)/name).read_bytes())
    return plan, bindings+[file_ref(directory/p) for p in ('plan.json','inputs.tcl','run.tcl','mmmc.tcl','power_grid.tcl')]
