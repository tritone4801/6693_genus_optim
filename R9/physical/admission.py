"""Fail-closed admission of actual, separately owned R9 physical results.

Parses native reports and replays the full-top final proof. This module starts no
process and does not create a physical owner. A success marker is never a result.
Unknown, empty, truncated, or contradictory formats stay inconclusive.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

SCHEMA = 'r9_physical_raw_admission_v1'
OUTPUTS = {'error'} | {f'read_data[{i}]' for i in range(32)}
INPUTS = {'clk','reset_n','cs','we'} | {f'address[{i}]' for i in range(8)} | {f'write_data[{i}]' for i in range(32)}
LIB_ROLES = {'liberty_AO','liberty_INVBUF','liberty_OA','liberty_SEQ','liberty_SIMPLE'}
# The fixed R9 selected-input bytes; changing technology is a new model scope.
TECH_SHA = {
 'liberty_AO':'d71c2cbd8778e331c6dc12538648f37a9064781e8d5b339ac2a29e612dcc3a6a',
 'liberty_INVBUF':'91af942beed0a3ee641700f8d83c3dddea72df1d8b5b405ab4926d7e39f2f871',
 'liberty_OA':'fc057a5767eecb9bcf6ad9b2aff8caf3f8653e757a5e3babea38cbff509caee9',
 'liberty_SEQ':'589bdb6a2d30f37695d91197dd51f23f81533791e1d58fcd0e7f9c2fee83b821',
 'liberty_SIMPLE':'dbdf280dc229085ece9eb188f4cc6562fcd860ef00601b2a76ff9b007f696708',
 'technology_LEF':'b4827d6695a02d1110a269ccb6818e3f4330925ca01c7fcdf4069d25f479855e',
 'cell_LEF_L':'345483307799712942ba9c40c856707ab2247ca95ffc9e1321b77db1fcab4af7',
 'cell_LEF_R':'2b54ea5b087ee7cbfa003446d8ac7d5761e68511221bb9e2b1b3b4d49137dfe6',
 'cell_LEF_SL':'fbd51cce79384ea312e047a1fe89edd45f2c26c9db7bbc9361bd1e9e7a5e839b',
 'QRC':'e72a2ae01c97013cb9c385d36e242cd714479d82d8ebb3662692a9d2bc97a9cb'}
FLOAT = r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'
CHECK_TYPES = {'setup','hold','external_delay','recovery','removal','pulse_width','clock_period',
               'clock_gating_setup','clock_gating_hold','clock_gating_pulse_width','clock_separation',
               'path_delay','no_change_hold','no_change_setup','time_borrow','skew','data_setup','data_hold',
               'external_delay_early','external_delay_late'}


class EvidenceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise EvidenceError(message)


def numeric(value, label='number'):
    require(not isinstance(value,bool), f'{label}: Boolean is not a numeric observation')
    try: result=float(value)
    except (ValueError,TypeError): raise EvidenceError(f'{label}: missing or nonnumeric value')
    require(math.isfinite(result),f'{label}: nonfinite value')
    return result


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def clean_report(text, label):
    require(bool(text.strip()),label+': empty report is not zero violations')
    require(not re.search(r'(?im)^\s*(?:\*\*\s*)?(?:FATAL|ERROR)(?:\s*[:(]|\s+\[)',text),label+': native error/fatal diagnostic')
    require(not re.search(r'(?i)\b(?:report\s+truncated|maximum\s+(?:number\s+of\s+)?(?:errors|violations)\s+(?:reached|exceeded)|limit\s+(?:reached|exceeded)|invalid\s+command|unknown\s+command|unsupported\s+command)\b',text),label+': incomplete or unsupported report')
    return text


def split_tcl_list(text):
    """Parse emitted Tcl list data, never evaluate commands or substitutions."""
    result=[]; i=0
    while i<len(text):
        while i<len(text) and text[i].isspace(): i+=1
        if i==len(text): break
        value=[]; quoted=text[i]=='"'; braced=text[i]=='{'; depth=0
        if quoted or braced: i+=1; depth=1 if braced else 0
        while i<len(text):
            c=text[i]
            if c=='\\':
                require(i+1<len(text),'Malformed Tcl list escape'); value.append(text[i+1]); i+=2; continue
            if braced:
                if c=='{': depth+=1
                elif c=='}':
                    depth-=1
                    if depth==0: i+=1; break
                value.append(c); i+=1
            elif quoted:
                if c=='"': i+=1; quoted=False; break
                value.append(c); i+=1
            else:
                if c.isspace(): break
                require(c not in '{}"','Malformed bare Tcl list word')
                value.append(c); i+=1
        require(depth==0 and not quoted,'Unterminated Tcl list data')
        require(i==len(text) or text[i].isspace(),'Tcl word has trailing nonspace data')
        result.append(''.join(value))
    return result


def flatten_numbers(value, count, label):
    words=split_tcl_list(value)
    while len(words)==1 and len(split_tcl_list(words[0]))>1: words=split_tcl_list(words[0])
    require(len(words)==count,label+': wrong coordinate count')
    return [numeric(x,label) for x in words]


def parse_geometry(text, plan, *, public_ports=None):
    lines=[x for x in text.splitlines() if x.strip()]
    require(lines,'Missing geometry and pin readback')
    header=split_tcl_list(lines[0]); require(len(header)==4 and header[::2]==['die_bbox','core_bbox'],'Unknown geometry readback format')
    geometry={}
    for key,value in zip(header[::2],header[1::2]):
        actual=flatten_numbers(value,4,key); expected=plan['geometry'][key.replace('bbox','box')]
        require(all(abs(a-numeric(b))<=1e-6 for a,b in zip(actual,expected)),key+': fixed geometry changed')
        geometry[key]=actual
    actual={}
    for line in lines[1:]:
        row=split_tcl_list(line); require(len(row)==4,'Unknown pin readback row')
        name,xy,layer,status=row; require(name not in actual,'Duplicate public pin readback')
        actual[name]={'xy':flatten_numbers(xy,2,name),'layer':layer,'status':status}
    expected={p['name']:p for p in plan['pins']}
    public_ports=INPUTS|OUTPUTS if public_ports is None else set(public_ports)
    require(set(expected)==set(actual)==public_ports,'Public pin readback must contain exactly the complete fixed interface')
    for name,pin in expected.items():
        value=actual[name]
        require(value['layer']==pin['layer'] and value['status']=='fixed',name+': layer/status changed')
        require(all(abs(a-numeric(b))<=1e-6 for a,b in zip(value['xy'],[pin['x'],pin['y']])),name+': fixed pin moved')
    geometry.update(public_pins=len(public_ports),core_area=(geometry['core_bbox'][2]-geometry['core_bbox'][0])*(geometry['core_bbox'][3]-geometry['core_bbox'][1]),
                    die_area=(geometry['die_bbox'][2]-geometry['die_bbox'][0])*(geometry['die_bbox'][3]-geometry['die_bbox'][1]))
    return geometry


def parse_instances(text, facts):
    reader=csv.DictReader(io.StringIO(text),delimiter='\t')
    require(reader.fieldnames==['instance','base_cell','coordinate_area','is_physical'],'Unknown native instance table columns')
    instances={}; histogram=Counter(); physical_histogram=Counter(); library=[]; coordinate=[]; physical_area=[]
    for row in reader:
        require(None not in row and all(v is not None for v in row.values()),'Malformed native instance row')
        name,cell=row['instance'],row['base_cell']; require(name and cell and name not in instances,'Missing/duplicate instance identity')
        require(row['is_physical'].lower() in ('true','false','1','0'),'Unknown physical-only flag')
        area=numeric(row['coordinate_area'],'coordinate area'); require(area>0,'Nonpositive instance area')
        require(cell in facts['lef_areas'],'Instance lacks a bound source-LEF area: '+cell)
        expected=numeric(facts['lef_areas'][cell],'source LEF area')
        require(math.isclose(area,expected,rel_tol=1e-6,abs_tol=1e-6),'Coordinate/source-LEF area mismatch: '+cell)
        is_physical=row['is_physical'].lower() in ('true','1')
        if cell in facts['liberty_areas']:
            require(cell.endswith('_L'),'Functional cell is outside selected LVT set: '+cell)
            lib=numeric(facts['liberty_areas'][cell],'source Liberty area'); require(lib>0,'Nonpositive source Liberty area')
            library.append(lib); histogram[cell]+=1
        else:
            require(is_physical,'Functional cell has no selected Liberty definition: '+cell)
            physical_histogram[cell]+=1; physical_area.append(area)
        coordinate.append(area); instances[name]={'cell':cell,'coordinate_area':area,'is_physical':is_physical}
    require(instances and histogram,'No functional native instances')
    return {'instances':instances,'functional_cell_histogram':dict(sorted(histogram.items())),
            'physical_only_histogram':dict(sorted(physical_histogram.items())),
            'functional_cell_count':sum(histogram.values()),'physical_only_count':sum(physical_histogram.values()),
            'library_area':math.fsum(library),'coordinate_cell_area':math.fsum(coordinate),
            'physical_only_coordinate_area':math.fsum(physical_area)}


def parse_coverage(text, reset_exception_pins=(), *, constant_outputs=('error',)):
    clean_report(text,'analysis coverage'); rows={}; in_summary=False
    for line in text.splitlines():
        line=re.sub(r'\(\s*'+FLOAT+r'\s*%\s*\)','',line).replace('|',' ').strip()
        if (re.search(r'(?i)\bCheck\s+Type\b',line) and all(re.search(r'(?i)\b'+x+r'\b',line) for x in ('Met','Violated','Untested'))):
            in_summary=True; continue
        if not in_summary: continue
        if re.search(r'(?i)\bDETAILS\b',line): break
        match=re.fullmatch(r'([A-Za-z_ ()-]+?)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)',line)
        if not match: continue
        name=match[1].strip().lower().replace(' ','_').replace('-','_')
        name={'externaldelay_(early)':'external_delay_early','externaldelay_(late)':'external_delay_late',
              'pulsewidth':'pulse_width','clockperiod':'clock_period','timeborrow':'time_borrow'}.get(name,name)
        require(name in CHECK_TYPES|{'total','all'},'Unknown timing coverage class: '+name)
        require(name not in rows,'Duplicate timing coverage class: '+name)
        total,met,violated,untested=map(int,match.groups()[1:])
        require(total==met+violated+untested,'Coverage totals disagree: '+name)
        rows[name]={'total':total,'met':met,'violated':violated,'untested':untested}
    required={'setup','hold','external_delay_early','external_delay_late'}
    require(required.issubset(rows),'Missing setup/hold/early-external/late-external timing coverage')
    require(all(rows[k]['total']>0 for k in required),'No applicable setup/hold/IO timing checks')
    counts={key:sum(v[key] for name,v in rows.items() if name not in ('total','all')) for key in ('total','met','violated','untested')}
    for name in ('total','all'):
        if name in rows: require(rows[name]==counts,'Grand coverage total disagrees with check rows')
    untested=[]; reset_exception_pins=set(reset_exception_pins)
    for line in text.splitlines():
        if re.search(r'\bUNTESTED\b',line):
            cells=[c.strip() for c in line.strip().strip('|').split('|')]
            parts=line.replace('|',' ').split()
            check=cells[2].lower().replace(' ','') if len(cells)==5 else ''
            if parts and parts[0].lstrip('/') in constant_outputs and check in ('externaldelay(early)','externaldelay(late)') and cells[-1]=='const':
                untested.append({'line':line,'reason':'const','output':parts[0].lstrip('/')})
            elif (len(cells)==5 and cells[0].split()[0].lstrip('/') in reset_exception_pins
                  and check in ('recovery','removal') and cells[-1] in ('false_path','disable','user_disable','const')):
                untested.append({'line':line,'reason':cells[-1],'basis':'exact reset_n exception in original emitted SDC'})
            else: raise EvidenceError('Unexplained untested timing check: '+line.strip())
    require(len(untested)==counts['untested'],'Untested timing details missing, duplicated, or truncated')
    return {'checks':rows,'totals':counts,'explicitly_accounted_untested_checks':untested}


def parse_timing_paths(text, kind):
    clean_report(text,kind+' paths')
    slacks=[numeric(x) for x in re.findall(r'(?im)^\s*=\s*Slack\s+Time\s+('+FLOAT+r')\s*$',text)]
    if not slacks:
        slacks=[numeric(x) for x in re.findall(r'(?im)^\s*Slack(?:\s+Time)?\s*[:=]\s*('+FLOAT+r')(?:\s*\((?:MET|VIOLATED)\))?\s*$',text)]
    require(slacks,kind+': missing actual path slack values')
    require(re.search(r'(?i)\b'+kind+r'\s+Check\b',text),kind+': report type not established')
    return {'reported_paths':len(slacks),'worst_reported_slack_ps':min(slacks)}


def parse_clocks(text, propagated, clock_name='clk'):
    clean_report(text,'clocks'); values=[]
    pattern=r'^\s*(\S+)\s+(\S+)\s+('+FLOAT+r')\s+('+FLOAT+r')\s+('+FLOAT+r')\s+([ny])\s+([ny])\s*$'
    for match in re.finditer(pattern,text,re.M|re.I): values.append(match.groups())
    require(len(values)==1,'Exactly one complete native clock row required')
    name,source,period,lead,trail,generated,actual=values[0]
    require(name==clock_name and source=='clk','Clock source/name changed')
    require(abs(numeric(period)-1000)<=1e-6,'Clock period changed')
    require(abs(numeric(lead))<=1e-6 and abs(numeric(trail)-500)<=1e-6,'Clock waveform changed')
    require(generated.lower()=='n','New generated clock')
    if propagated: require(actual.lower()=='y','Post-CTS clock is not propagated')
    return {'name':name,'source':source,'period_ps':1000,'generated':False,'propagated':actual.lower()=='y'}


def parse_ports(text, output_load_ff=2.573, clock_name='clk', *, expected_inputs=None, expected_outputs=None):
    inputs=INPUTS if expected_inputs is None else set(expected_inputs)
    outputs=OUTPUTS if expected_outputs is None else set(expected_outputs)
    clean_report(text,'ports'); directions={}; delays={}; loads={}
    for line in text.splitlines():
        match=re.match(r'^\s*(\S+)\s+(IN|OUT)\b(?:\s+(\S+)\s+(.*))?$',line)
        if not match: continue
        name,direction,assertion,value=match.groups()
        require(name in inputs|outputs,'Unexpected public port: '+name)
        require(direction==('IN' if name in inputs else 'OUT'),'Port direction changed: '+name)
        require(name not in directions or directions[name]==direction,'Conflicting port direction')
        directions[name]=direction
        if assertion in ('external','input'):
            values=re.findall(FLOAT,value or '')
            require(len(values)==4,'Incomplete min/max rise/fall delay row: '+name)
            delay=[numeric(x) for x in values]
            require(all(abs(a-b)<=1e-6 for a,b in zip(delay,[0,0,200,200])),'External delay changed: '+name)
            require(re.search(r'\b'+re.escape(clock_name)+r'(?:\(|\s)',value or ''),'Delay no longer bound to original clock: '+name)
            require(name not in delays,'Duplicate external delay row: '+name)
            delays[name]=delay
        if assertion in ('port_cap','port_wire_cap') and name in outputs:
            values=[numeric(x) for x in re.findall(FLOAT,value or '')]
            # Installed reports round to three decimals; retain the exact bound
            # source value separately and accept only that rounding interval.
            require(values and all(abs(x-output_load_ff)<=.000500001 for x in values),'Output load changed or ambiguous: '+name)
            loads[name]=values
    require(set(directions)==inputs|outputs,'Port report lacks the complete expected interface')
    require(set(delays)==(inputs-{'clk'})|outputs,'External delay coverage is incomplete')
    require(set(loads)==outputs,'Output load coverage is incomplete')
    return {'ports':len(inputs|outputs),'outputs':len(outputs),'delay_ports':len(delays),'bound_output_load_ff':output_load_ff,'report_load_resolution_ff':.001}


def parse_operating_conditions(text, *, top='sha256'):
    clean_report(text,'operating conditions')
    require(re.search(r'(?im)^\s*Design\s+Name\s+'+re.escape(top)+r'\s*$',text),'Operating condition report top differs')
    found={}
    for label,expected in [('Process',1),('Voltage',.7),('Temperature',25)]:
        match=re.search(r'(?im)^\s*'+label+r'\s+('+FLOAT+r')(?:\s+('+FLOAT+r'))?\s*$',text)
        require(match is not None,'Missing actual '+label)
        values=[numeric(x) for x in match.groups() if x is not None]
        require(all(abs(x-expected)<=1e-6 for x in values),label+' differs from fixed TT condition')
        found[label.lower()]=values
    return found


def parse_electrical(text, kind):
    """All-check report, not an empty all-violators report, establishes scope."""
    clean_report(text,kind)
    require(re.search(r'(?i)\b'+kind+r'\b',text),'Electrical check type missing: '+kind)
    rows=[]
    for line in text.splitlines():
        # Installed report_constraint Pin Name / Required / Actual / Slack table.
        match=re.fullmatch(r'\s*(\S+)\s+('+FLOAT+r')\s+('+FLOAT+r')\s+('+FLOAT+r')(?:\s+\(?\s*(MET|VIOLATED)\s*\)?)?\s*',line)
        if match:
            pin,required,actual,slack,status=match.groups(); required,actual,slack=map(numeric,(required,actual,slack))
            require(required>=0 and actual>=0,'Negative electrical quantity')
            require(math.isclose(required-actual,slack,rel_tol=1e-3,abs_tol=.005),'Electrical slack contradicts required/actual')
            if status: require((slack<0)==(status=='VIOLATED'),'Electrical status contradicts slack')
            rows.append({'pin':pin,'required':required,'actual':actual,'slack':slack})
    if not rows:
        # Without -all_violators, Innovus documents one most-critical DRV entry.
        pin=re.search(r'(?im)^\s*Pin\s*:\s*(\S+)\s*$',text)
        required=re.search(r'(?im)^\s*'+kind+r'\s*:\s*('+FLOAT+r')\s*$',text)
        actual_label={'max_transition':r'Transition\s+Time','max_capacitance':r'-?\s*Capacitance','max_fanout':r'fanout'}[kind]
        actual=re.search(r'(?im)^\s*'+actual_label+r'\s*:\s*('+FLOAT+r')\s*$',text)
        slack=re.search(r'(?im)^\s*slack\s*:\s*('+FLOAT+r')(?:\s*\(\s*(MET|VIOLATED)\s*\))?\s*$',text)
        if pin and required and actual and slack:
            req,act,val=map(numeric,(required[1],actual[1],slack[1]))
            require(req>=0 and act>=0 and math.isclose(req-act,val,rel_tol=1e-3,abs_tol=.005),'Worst electrical entry has inconsistent slack')
            if slack[2]: require((val<0)==(slack[2].upper()=='VIOLATED'),'Worst electrical status contradicts slack')
            rows.append({'pin':pin[1],'required':req,'actual':act,'slack':val})
    require(rows,'Electrical applicability is unknown or no all-check table: '+kind)
    return {'observed_native_checks':len(rows),'applicability_established':True,
            'violations':sum(r['slack']<0 for r in rows),'minimum_slack':min(r['slack'] for r in rows),
            'scope':'Native most-critical DRV check and separately retained all-violators report; not a full pin count'}


def _liberty_code(text):
    """Remove comments and quoted strings before looking for actual attributes."""
    out=[];i=0
    while i<len(text):
        if text.startswith('/*',i):
            end=text.find('*/',i+2);require(end>=0,'Unterminated Liberty comment');out.append(' ');i=end+2
        elif text.startswith('//',i):
            end=text.find('\n',i+2);i=len(text) if end<0 else end;out.append(' ')
        elif text[i]=='"':
            i+=1
            while i<len(text):
                if text[i]=='\\':i+=2;continue
                if text[i]=='"':i+=1;break
                i+=1
            else: raise EvidenceError('Unterminated Liberty quoted string')
            out.append(' ')
        else:out.append(text[i]);i+=1
    return ''.join(out)


def derive_electrical_applicability(libraries, emitted_sdc):
    """Source derivation only; native N/A report is still independently required.

    Caller first verifies the five decoded source identities. Absence means no
    max/default_max attribute in any selected library and no emitted SDC command.
    A comment or quoted library string cannot invent an applicable constraint.
    """
    require(len(libraries)==5 and len({str(Path(p).resolve()) for p in libraries})==5,'Exactly five decoded sources required')
    codes=[];refs=[]
    for value in libraries:
        path=Path(value);raw=path.read_bytes();codes.append(_liberty_code(raw.decode('utf-8')))
        refs.append({'path':str(path),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
    sdc_path=Path(emitted_sdc);raw=sdc_path.read_bytes();sdc=raw.decode('utf-8')
    # Native write_sdc emits ordinary commands. Unexpected command embedding is
    # conservatively treated as a declaration, never used to infer absence.
    sdc=re.sub(r'(?m)^\s*#.*$','',sdc).replace('\\\n',' ')
    checks={}
    for kind in ('max_transition','max_capacitance','max_fanout'):
        liberty_count=sum(len(re.findall(r'\b(?:default_)?'+kind+r'\s*:',code)) for code in codes)
        sdc_count=len(re.findall(r'\bset_'+kind+r'\b',sdc))
        checks[kind]={'liberty_declarations':liberty_count,'sdc_declarations':sdc_count,
                      'source_applicable':bool(liberty_count or sdc_count)}
    return {'schema':'r9_physical_electrical_source_scope_v1','libraries':refs,
            'emitted_sdc':{'path':str(sdc_path),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)},'checks':checks}


def parse_electrical_with_scope(text, violators, kind, source_scope):
    clean_report(text,kind);clean_report(violators,kind+' violators')
    if source_scope.get('source_applicable') is False:
        require(source_scope.get('liberty_declarations')==0 and source_scope.get('sdc_declarations')==0,'Unsupported electrical N/A declaration')
        for report in (text,violators):
            require(re.search(r'(?im)^\s*No paths found\.?\s*$',report) is not None,'Source N/A lacks explicit native no-check result')
            require(not re.search(r'\bVIOLATED\b',report),'N/A electrical report contains a violation')
            require(not re.search(r'(?im)^\s*(?:Pin\s*:|\S+\s+'+FLOAT+r'\s+'+FLOAT+r'\s+'+FLOAT+r')',report),'N/A electrical report contains an actual check')
        return {'applicability_established':True,'applicable':False,'violations':None,
                'basis':'no selected source Liberty/default attribute or SDC command, and explicit native no-check reports'}
    require(source_scope.get('source_applicable') is True,'Unknown source electrical applicability')
    value=parse_electrical(text,kind);value['applicable']=True
    if value['violations']==0:require(not re.search(r'\bVIOLATED\b',violators),'Zero electrical count contradicts violator report')
    return value


def parse_zero_check(text, kind):
    clean_report(text,kind)
    patterns={
      'geometry':[r'(?i)\bTotal\s+(?:DRC\s+)?Violations\s*[:=]\s*(\d+)',r'(?i)\bVerification\s+Complete\s*:\s*(\d+)\s+Viols?\b',r'(?i)\bNo\s+(?:DRC\s+)?violations\s+(?:were\s+)?(?:found|detected)\b'],
      'connectivity':[r'(?i)\bTotal\s+(?:connectivity\s+)?(?:violations|errors)\s*[:=]\s*(\d+)',r'(?i)\b(\d+)\s+(?:connectivity\s+)?(?:problems|violations|errors)\s+(?:found|detected)\b',r'(?i)\bNo\s+connectivity\s+(?:violations|errors|problems)\s+(?:found|detected)\b'],
      'placement':[r'(?i)\bTotal\s+(?:placement\s+)?(?:violations|errors)\s*[:=]\s*(\d+)',r'(?i)\bNo\s+(?:placement\s+)?(?:violations|errors)\s+(?:found|detected)\b'],
      'timing_coverage':[r'(?i)\b(\d+)\s+timing\s+(?:problems|warnings)\s+(?:found|detected)\b',r'(?i)\bNo\s+timing\s+(?:problems|warnings)\s+(?:found|detected)\b'],
      'unconstrained':[r'(?i)^\s*No\s+(?:unconstrained\s+)?paths\s+found\.?\s*$',r'(?i)\bTotal\s+unconstrained\s+paths\s*[:=]\s*(\d+)']}
    require(kind in patterns,'Unsupported check kind')
    values=[]
    for pattern in patterns[kind]:
        for match in re.finditer(pattern,text,re.M): values.append(int(match[1]) if match.lastindex else 0)
    require(values,'No explicit native completion/count for '+kind)
    require(len(set(values))==1,'Contradictory native '+kind+' totals')
    # A zero headline cannot conceal a detailed failure or an exclusion.
    if values[0]==0:
        require(not re.search(r'(?im)^\s*(?:VIOLATION|VIOLATED|OPEN|SHORT|UNPLACED|OVERLAP)\b',text),'Zero '+kind+' summary contradicts detail')
        if kind=='geometry':
            require(not re.search(r'(?im)^\s*(?:OFFGRID|SPACING|MINAREA|ENCLOSURE|WIDTH|MINWIDTH|ENDOFOLINE|ENDOFLINE)\s*:',text),
                    'Zero geometry summary contradicts native rule detail')
        if kind=='unconstrained': require(not re.search(r'(?im)^\s*Path\s+\d+\s*:',text),'Zero unconstrained summary contradicts actual path')
    require(not re.search(r'(?i)(?:excluded|ignored|skipped)\s*[:=]\s*[1-9]\d*',text),'Check excluded nonzero objects')
    return {'violations':values[0],'native_summary_observed':True}


def parse_congestion(text):
    clean_report(text,'congestion')
    match=re.search(r'\bOverflow\s*:\s*(\d+)\s*=\s*(\d+)\s*\([^)]*H\)\s*\+\s*(\d+)\s*\([^)]*V\)',text,re.I)
    require(match is not None,'Unknown native overflow summary')
    total,horizontal,vertical=map(int,match.groups()); require(total==horizontal+vertical,'Overflow summary inconsistent')
    return {'total_overflow':total,'horizontal_overflow':horizontal,'vertical_overflow':vertical}


def parse_route_summary(text):
    clean_report(text,'route summary')
    wire=re.search(r'Wire Length Statistics\s*:(.*?)Via Count Statistics\s*:',text,re.S|re.I)
    vias=re.search(r'Via Count Statistics\s*:(.*?)(?:\*\*\*|\Z)',text,re.S|re.I)
    require(wire is not None and vias is not None,'Native route length/via summary missing')
    lengths={}; counts={}
    for name,value in re.findall(r'\|\s*(\S+)\s*\|\s*('+FLOAT+r')\s+um\s*\|',wire[1]):
        require(name not in lengths,'Duplicate wire summary layer'); lengths[name]=numeric(value)
    for name,value in re.findall(r'\|\s*(\S+)\s*\|\s*(\d+)\s*\|',vias[1]):
        require(name not in counts,'Duplicate via-count layer'); counts[name]=int(value)
    require('Total' in lengths and 'Total' in counts,'Route summary totals missing')
    require(math.isclose(lengths['Total'],math.fsum(v for k,v in lengths.items() if k!='Total'),rel_tol=1e-5,abs_tol=.01),'Wire length sum differs')
    require(counts['Total']==sum(v for k,v in counts.items() if k!='Total'),'Via count sum differs')
    require(lengths['Total']>0 and all(v>=0 for v in lengths.values()),'No positive native routed length')
    return {'wirelength_by_layer':{k:v for k,v in lengths.items() if k!='Total'},'total_wirelength':lengths['Total'],
            'via_count_by_cut':{k:v for k,v in counts.items() if k!='Total'},'total_via_count':counts['Total'],
            'length_unit':'um in bound 4x LEF coordinate space'}


def parse_units(stdout, *, prefix='R9'):
    rows=re.findall(r'(?m)^'+re.escape(prefix)+r'_UNITS\s+time\s+(\S+)\s+capacitance\s+(\S+)\s*$',stdout)
    require(len(rows)==1,'Unique native units readback missing')
    observed={}
    for kind,token,scale,expected in [('time',rows[0][0],{'ps':1e-12,'ns':1e-9,'s':1},1e-12),
                                    ('capacitance',rows[0][1],{'ff':1e-15,'pf':1e-12,'f':1},1e-15)]:
        match=re.fullmatch('('+FLOAT+r')\s*([A-Za-z]+)',token)
        require(match is not None and match[2].lower() in scale,'Unsupported native '+kind+' unit')
        value=numeric(match[1])*scale[match[2].lower()]
        require(math.isclose(value,expected,rel_tol=1e-9,abs_tol=0),'Native '+kind+' unit differs')
        observed[kind+'_SI']=value
    return observed


def parse_propagation(raw_return, raw_report, *, prefix='R9'):
    words=split_tcl_list(raw_return.strip())
    require(words==[prefix+'_PROPAGATED_RETURN','propagated'],'Documented native clock mode is not propagated')
    require(not re.search(r'(?i)\bideal\b',raw_report),'Clock propagation report contradicts return')
    return {'propagated':True,'basis':'actual get_propagated_clock return with independently verified single clk'}


def sdc_constraints(text):
    """Conservative canonical command comparison; never execute SDC text."""
    text=re.sub(r'(?m)^\s*#.*$','',text).replace('\\\n',' ')
    tracked=('create_clock','create_generated_clock','set_input_delay','set_output_delay','set_clock_uncertainty',
             'set_clock_transition','set_clock_gating_check',
             'set_load','set_input_transition','set_max_transition','set_max_capacitance','set_max_fanout',
             'set_false_path','set_multicycle_path','set_max_delay','set_min_delay','set_clock_groups',
             'set_case_analysis','set_disable_timing','set_timing_derate','set_clock_latency','set_units')
    commands=[]
    for line in text.splitlines():
        line=line.strip()
        if any(re.match(r'^'+c+r'\b',line) for c in tracked):
            require(';' not in line,'Multiple SDC commands on a line need explicit parser support')
            commands.append(re.sub(r'\s+',' ',line))
    require(commands and any(c.startswith('create_clock ') for c in commands),'No native clock constraints in SDC')
    return sorted(commands)


def sdc_clock_name(text):
    commands=[c for c in sdc_constraints(text) if c.startswith('create_clock ')]
    require(len(commands)==1,'Expected one original primary-clock command')
    names=re.findall(r'-name\s+(?:"([A-Za-z_][A-Za-z0-9_]*)"|\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))',commands[0])
    require(len(names)==1,'Original emitted SDC lacks unambiguous clock name')
    return next(x for x in names[0] if x)


def sdc_reset_exception_pins(text):
    """Exact emitted pin list only; no wildcard, new cut, or broader path class."""
    result=set()
    for command in sdc_constraints(text):
        if not command.startswith('set_false_path '):continue
        if not re.search(r'-from\s+\[get_ports\s+(?:reset_n|\{reset_n\}|"reset_n")\s*\]',command):continue
        pins=re.findall(r'\[get_pins\s+(?:\{([^}]+)\}|"([^"]+)"|([^\s\]]+))\s*\]',command)
        for groups in pins:
            pin=next(x for x in groups if x)
            require(pin.endswith(('/SETN','/RESETN')) and '*' not in pin and '?' not in pin and not re.search(r'\s',pin),'Original reset exception needs exact asynchronous pin')
            result.add(pin.lstrip('/'))
    return result


def parse_def_layers(text, facts, *, top='sha256', require_signal_routing=True):
    """Resolve actual routed layers and via layers from final DEF and source LEF."""
    clean_report(text,'final DEF')
    require(re.search(r'\bDESIGN\s+'+re.escape(top)+r'\s*;',text),'Final DEF top changed')
    require(re.search(r'\bUNITS\s+DISTANCE\s+MICRONS\s+4000\s*;',text),'Final DEF coordinate units changed')
    via_layers={k:set(v) for k,v in facts.get('via_layers',{}).items()}
    local=re.search(r'\bVIAS\s+(\d+)\s*;(.*?)\bEND\s+VIAS\b',text,re.S)
    if local:
        definitions=re.findall(r'(?<!\S)-\s+(\S+)(.*?);',local[2],re.S)
        require(len(definitions)==int(local[1]),'DEF via count mismatch')
        for name,body in definitions:
            layers=set(re.findall(r'\+\s+RECT\s+(\S+)',body))
            layers.update(re.findall(r'\+\s+LAYERS\s+(\S+)\s+(\S+)\s+(\S+)',body)[0] if re.search(r'\+\s+LAYERS\s+',body) else [])
            require(layers,'DEF generated via has no resolved layer set: '+name)
            require(name not in via_layers or via_layers[name]==layers,'DEF overrides source via layers')
            via_layers[name]=layers
    counts={}; routed_layers=set(); actual_vias=set()
    wire_layers_by_section={}
    for section,allowed in [('NETS',{f'M{i}' for i in range(2,8)}),('SPECIALNETS',{f'M{i}' for i in range(1,8)})]:
        match=re.search(r'(?m)^\s*'+section+r'\s+(\d+)\s*;(.*?)^\s*END\s+'+section+r'\s*$',text,re.S|re.M)
        require(match is not None,'Missing final DEF '+section)
        nets=re.findall(r'(?<!\S)-\s+(\S+)(.*?);',match[2],re.S)
        require(len(nets)==int(match[1]),'DEF '+section+' count mismatch')
        names=[name for name,_ in nets]
        require(len(set(names))==len(names),'Duplicate final DEF '+section+' net')
        if section=='SPECIALNETS':
            require(set(names)=={'DVDD','DVSS'},'Final DEF omits a required supply')
        routed=0
        wire_layers=set()
        for name,body in nets:
            if section=='SPECIALNETS': require(name in {'DVDD','DVSS'},'Unexpected special net')
            # A net may have several wiring clauses, separated by DEF net attributes.
            # Strip only the complete attribute and its typed operand. Leave every
            # subsequent route/via token available for validation.
            body=re.sub(r'(?<!\S)\+\s+SOURCE\s+(?:DIST|NETLIST|TEST|TIMING|USER)(?=\s|$)', ' ', body)
            body=re.sub(r'(?<!\S)\+\s+WEIGHT\s+\d+(?=\s|$)', ' ', body)
            body=re.sub(r'(?<!\S)\+\s+USE\s+(?:SIGNAL|CLOCK|POWER|GROUND|TIEOFF|ANALOG|RESET|SCAN)(?=\s|$)', ' ', body)
            route_start=r'(?:\+\s+(?:ROUTED|FIXED|COVER)|\bNEW)\s+'
            segments=re.findall(route_start+r'(\S+)(.*?)(?='+route_start+r'|$)',body,re.S)
            if segments: routed+=1
            for layer,path in segments:
                require(layer in allowed,'Routed layer outside frozen scope: '+layer)
                routed_layers.add(layer)
                wire_layers.add(layer)
                # Remove DEF coordinates, numeric fields, routing modifiers and orientations.
                path=re.sub(r'\([^)]*\)',' ',path)
                tokens=path.replace('+',' ').split()
                keywords={'MASK','SHAPE','STRIPE','RING','FOLLOWPIN','WIDTH','STYLE','TAPER','TAPERRULE',
                          'N','S','E','W','FN','FS','FE','FW','VIRTUAL','RECT','DO','BY','STEP'}
                for token in tokens:
                    if token in keywords or re.fullmatch(FLOAT,token): continue
                    require(token in via_layers,'Unresolved routed via/modifier: '+token)
                    layers=via_layers[token]
                    require(layers and layers.issubset({f'M{i}' for i in range(1,8)}|{f'V{i}' for i in range(1,7)}),'Via reaches forbidden/unmapped layer: '+token)
                    actual_vias.add(token); routed_layers.update(layers)
        counts[section]={'nets':len(nets),'routed_nets':routed}
        wire_layers_by_section[section]=sorted(wire_layers)
    require((not require_signal_routing or counts['NETS']['routed_nets']>0)
            and counts['SPECIALNETS']['routed_nets']==2,'Missing actual signal or DVDD/DVSS routing')
    return {'sections':counts,'wire_layers_by_section':wire_layers_by_section,
            'used_layers':sorted(routed_layers),'used_vias':sorted(actual_vias),
            'via_layers':{name:sorted(via_layers[name]) for name in sorted(actual_vias)},
            'scope':'Actual exported route geometry only; antenna, fill and foundry sign-off not established'}


def parse_uncertainty(text, clock_name='clk'):
    clean_report(text,'clock uncertainty'); mode=None; rows={'late':[],'early':[]}
    for line in text.splitlines():
        if re.search(r'(?i)Clock\s+To\s+Clock\s+Uncertainty\s*\(Late\)',line): mode='late'; continue
        if re.search(r'(?i)Clock\s+To\s+Clock\s+Uncertainty\s*\(Early\)',line): mode='early'; continue
        if not mode: continue
        match=re.fullmatch(r'\s*(\S+)\s+(\S+)\s+('+FLOAT+r')\s+('+FLOAT+r')\s+('+FLOAT+r')\s+('+FLOAT+r')\s*',line)
        if match:
            start,end,*values=match.groups()
            require(start in ('*',clock_name) and end==clock_name,'Clock uncertainty applied to unexpected clock')
            values=list(map(numeric,values)); expected=50 if mode=='late' else 20
            require(all(abs(x-expected)<=1e-6 for x in values),'Setup/hold uncertainty changed')
            rows[mode].append(values)
    require(all(len(rows[k])==1 for k in rows),'Missing/ambiguous setup/hold uncertainty matrix')
    return {'setup_uncertainty_ps':50,'hold_uncertainty_ps':20}


def check_execution(execution, log_path):
    require(execution.get('terminal') is True,'Native process not terminal')
    require(execution.get('execution_status')=='completed' and execution.get('exit_code')==0,'Native process did not complete successfully')
    require(execution.get('remaining_owned')==[],'Owned descendants remain or cleanup is unknown')
    require(execution.get('committed_before_deadline') is True,'Native receipt did not commit before its deadline')
    start,end,deadline=[numeric(execution.get(k),k) for k in ('started_at','ended_at','deadline')]
    require(start<=end<=deadline,'Invalid native execution interval')
    process=execution.get('process',{})
    require(type(process.get('pid')) is int and process['pid']>0 and
            str(process.get('start_ticks','')).isdigit() and bool(process.get('boot_id')),'Native process birth identity missing')
    require(execution.get('log_sha256')==sha(log_path),'Native stdout bytes differ from execution record')
    return {'started_at':start,'ended_at':end,'deadline':deadline,'process':process,'elapsed_s':end-start}


def validate_model(plan, facts):
    require(plan.get('schema')=='r9_physical_prepared_plan_v1','Unknown physical plan')
    require(plan.get('top')=='sha256','Physical top changed')
    require(facts.get('schema')=='r9_physical_source_facts_v1','Missing actual source facts')
    rows=plan.get('technology',[]); require(len(rows)==len(TECH_SHA),'Wrong technology-view count')
    views={r['technology_role']:r for r in rows}
    require(set(views)==set(TECH_SHA),'Missing/duplicate technology role')
    for role,expected in TECH_SHA.items():
        row=views[role]
        require(row.get('sha256')==expected and type(row.get('bytes')) is int and row['bytes']>0,'Selected original technology bytes changed: '+role)
        if role in LIB_ROLES: require('_LVT_TT_' in row['path'],'Non-LVT/TT Liberty')
    require(views['technology_LEF']['path'].endswith('/asap7_tech_4x_201209.lef'),'Course-modified or unknown technology LEF')
    require(facts.get('technology')==rows,'Measured source identities do not match frozen physical plan')
    require(plan.get('settings',{}).get('drc_rule_exclusions')==[],'Physical DRC exclusions are forbidden')
    require(plan['settings'].get('antenna_closure_claimed') is False and plan['settings'].get('metal_fill_closure_claimed') is False,'Unqualified antenna/fill claim')
    require(plan.get('limits')=={'owner_seconds':21600,'attempts':3,'trial_seconds':7200,'owner_reserve_seconds':600,'automatic_retries':0},'Physical budget differs from authorized three-run plan')
    require(plan['role'] in ('baseline_pilot','confirmed_winner','baseline_repeat'),'Unregistered physical run role')
    require(plan['settings'].get('threads')==8 and plan['settings'].get('cpu_affinity')==list(range(8)),'Physical resource allocation changed')
    require(plan['settings'].get('signal_layers')==[2,7],'Physical signal layer scope changed')
    require(plan['settings'].get('numeric_random_seed') is None,'Unsupported numeric seed claimed')
    return views


def replay_final_proof(operation, plan, facts, job, read):
    try:
        from physical.proof.preservation_merge import parse_receipt
    except ModuleNotFoundError:
        # The separately frozen remote physical package has this module at root.
        from proof.preservation_merge import parse_receipt
    binding=load(read('final_proof/binding.json'))
    execution=load(read('final_proof.execution.json'))
    log=read('final_proof.stdout.log')
    check_execution(execution,log)
    require(execution['deadline']<=numeric(job.get('execution_deadline')),'Final proof exceeded original physical execution deadline')
    innovus=load(read('innovus.execution.json'))
    require(execution['started_at']>=innovus['ended_at'],'Final proof began before actual Innovus completion')
    require(execution['process']!=innovus['process'],'Final proof reused Innovus process birth identity')
    require(binding.get('role')=='production' and binding.get('top')=='sha256','Final physical proof role/top differs')
    require(set(binding.get('expected_output_bits',[]))==OUTPUTS and len(binding['expected_output_bits'])==33,'Final proof omits public output bits')
    exported=read('bundle/output/sha256.postroute.v')
    require(binding.get('netlist',{}).get('sha256')==sha(exported),'Final proof does not bind actual exported postroute netlist')
    manifest=job.get('golden_manifest')
    require(manifest and manifest==facts.get('golden_manifest'),'Original golden manifest absent or changed')
    files=manifest.get('files',[])
    require(len(files)==4 and {r['name'] for r in files}=={'sha256.v','sha256_core.v','sha256_w_mem.v','sha256_k_constants.v'},'Fixed original four RTL files required')
    expected={r['name']:r['sha256'] for r in files}
    bound={Path(r['path']).name:r['sha256'] for r in binding.get('golden_sources',[])}
    require(bound==expected and len(binding['golden_sources'])==4,'Candidate substituted for original golden')
    for row in files:
        path=read('golden/'+row['name']); require(sha(path)==row['sha256'],'Preserved original source bytes changed')
    views={r['technology_role']:r for r in plan['technology']}
    sources={views[k]['path']:views[k] for k in LIB_ROLES}
    external={}
    derivations=facts.get('gzip_derivations',[])
    require(len(derivations)==5,'Five exact Liberty derivations required')
    declared={r['source']['path']:r for r in job.get('gzip_derivations',[])}
    require(set(declared)==set(sources),'Job lacks exact five original decoded-library bindings')
    for row in derivations:
        source,decoded=row['source'],row['decoded']
        require(source.get('path') in sources,'Unselected proof library')
        expected_source=sources[source['path']]
        require(all(source.get(k)==expected_source[k] for k in ('path','sha256','bytes')),'Decoded proof library source identity differs')
        require(decoded.get('path') and re.fullmatch(r'[a-f0-9]{64}',decoded.get('sha256','')),'Decoded library identity missing')
        require(all(decoded.get(k)==declared[source['path']]['decoded'][k] for k in ('sha256','bytes')),'Decoded library bytes differ from original frozen preparation')
        require(decoded['path'] not in external,'Duplicate decoded library path')
        external[decoded['path']]=decoded['sha256']
    require({r['path']:r['sha256'] for r in binding.get('libraries',[])}==external and len(binding['libraries'])==5,'Final LEC libraries differ from fixed five LVT TT sources')
    mappings={job['operation_directory']:str(operation)}
    verdict=parse_receipt(log,binding,execution,path_mappings=mappings,verified_external=external)
    require(verdict.get('qualified') is True and verdict.get('normal_completion') is True and
            verdict.get('public_output_bits')==33,'Final full-top proof is not qualified: '+'; '.join(verdict.get('diagnostics',[])))
    require(verdict.get('native_counts',{}).get('failed')==0 and verdict.get('native_counts',{}).get('aborted')==0,'Final proof has failed/aborted points')
    return verdict


def parse_physical(operation, plan, source_facts):
    """Return a derived gate result; caller must separately settle owner accounting.

    Required layout: operation/job.json, source_facts.json, innovus.execution.json,
    innovus.stdout.log, bundle/{plan.json,inputs,output}, golden/, final_proof/.
    Main original-to-mapped qualification is replayed by the controller before
    launch. This gate independently replays original-to-exact-postroute proof.
    """
    operation=Path(operation).resolve(); evidence=[]; diagnostics=[]; infeasible=[]
    result={'schema':SCHEMA,'qualified':False,'status':'inconclusive','diagnostics':diagnostics,
            'measurement':None,'native_evidence':evidence,'postroute_claim':False,
            'nonclaims':['antenna closure','metal-fill closure','foundry DRC sign-off','multicorner sign-off',
                         'independent numerical RC calibration','die shrink','cross-seed statistical advantage']}
    def read(relative):
        unresolved=operation/relative
        require(not unresolved.is_symlink(),'Native evidence must be a retained file, not a link')
        path=unresolved.resolve()
        require(path.is_relative_to(operation),'Artifact path escapes operation directory')
        require(path.is_file(),'Missing raw artifact: '+str(relative))
        if not any(x['path']==str(relative).replace('\\','/') for x in evidence):
            evidence.append({'path':str(relative).replace('\\','/'),'sha256':sha(path),'bytes':path.stat().st_size})
        return path
    def text(relative): return read(relative).read_text(encoding='utf-8',errors='strict')
    try:
        validate_model(plan,source_facts)
        require(load(read('bundle/plan.json'))==plan,'Retained plan differs from admitted plan')
        require(load(read('source_facts.json'))==source_facts,'Measured source facts differ from retained artifact')
        job=load(read('job.json'))
        require(job.get('bundle_directory','bundle')=='bundle' and job.get('plan')==plan,'Job/bundle/plan binding mismatch')
        require(job.get('operation_id') and job.get('operation_directory'),'Operation identity missing')
        result.update(operation_id=job['operation_id'],role=plan['role'])
        for name,ref in plan['bundle_inputs'].items():
            path=read('bundle/inputs/'+name)
            require(sha(path)==ref['sha256'] and path.stat().st_size==ref['bytes'],'Physical input bytes changed: '+name)
        for name,ref in plan['adapter_sources'].items():
            if name=='build_plan.py': continue # Preparation program is content-bound by the controller package.
            path=read('bundle/'+name)
            require(sha(path)==ref['sha256'] and path.stat().st_size==ref['bytes'],'Frozen adapter bytes changed: '+name)
        stdout=text('innovus.stdout.log'); clean_report(stdout,'Innovus stdout')
        execution=load(read('innovus.execution.json')); result['execution']=check_execution(execution,operation/'innovus.stdout.log')
        require(execution['deadline']<=numeric(job.get('execution_deadline'))-900,'Innovus consumed reserved final-proof interval')
        argv=execution.get('argv',[])
        require(argv and argv[0]=='/tools/cadence/INNOVUS/21.16/bin/innovus' and '-files' in argv and
                argv[argv.index('-files')+1]==job['operation_directory']+'/bundle/run.tcl','Executed Innovus command does not bind the staged adapter')
        programs=[split_tcl_list(line) for line in stdout.splitlines() if line.startswith('R9_PROGRAM ')]
        require(len(programs)==1 and len(programs[0])==4 and 'innovus' in programs[0][1].lower() and
                programs[0][2]==plan['expected_innovus_version'],'Actual Innovus build is not the fixed build')
        owners=[split_tcl_list(line) for line in stdout.splitlines() if line.startswith('R9_OWNER ')]
        require(owners==[['R9_OWNER',job['owner_id'],'PLAN',sha(operation/'bundle/plan.json'),'SEED_CONTROL','unknown']],'Native owner/plan readback differs')
        try:
            from .settings_readback import check_settings
        except ImportError:
            from settings_readback import check_settings
        if plan['power_grid_mode']=='original_rules_ring_stripe_core_pin_v1':
            read('bundle/power_grid.tcl')
        result['settings_readback']=check_settings(stdout,read('bundle/run.tcl'),plan)
        result['units']=parse_units(stdout)
        begin=re.findall(r'(?m)^R9_STAGE_BEGIN\s+(\S+)\s+(\d+)\s*$',stdout)
        end=re.findall(r'(?m)^R9_STAGE_END\s+(\S+)\s+(\d+)\s*$',stdout)
        stages=['import','floorplan','place','cts','route']
        require([x[0] for x in begin]==[x[0] for x in end]==stages,'Incomplete/duplicate native stage lifecycle')
        previous=execution['started_at']-1
        for a,b in zip(begin,end):
            start,stop=int(a[1]),int(b[1]); require(previous<=start<=stop<=execution['ended_at']+1,'Native stage times overlap, reverse, or exceed execution')
            previous=stop
        require(len(re.findall(r'(?m)^R9_TOOL_STAGES_FINISHED\s+\d+\s+FINAL_LEC_PENDING\s+RESULT_GATE_PENDING\s*$',stdout))==1,'Missing normal native tool-stage completion')
        stage_results={}; result['observed_stages']=stage_results
        sdc_text=text('bundle/inputs/emitted_sdc'); original_sdc=sdc_constraints(sdc_text)
        clock_name=sdc_clock_name(sdc_text)
        reset_exception_pins=sdc_reset_exception_pins(sdc_text)
        scope=source_facts.get('electrical_applicability',{})
        require(scope.get('schema')=='r9_physical_electrical_source_scope_v1','Actual electrical source applicability missing')
        require(scope.get('emitted_sdc',{}).get('sha256')==sha(operation/'bundle/inputs/emitted_sdc'),'Electrical scope uses different original SDC')
        require({r['path']:r['sha256'] for r in scope.get('libraries',[])}==
                {r['decoded']['path']:r['decoded']['sha256'] for r in source_facts.get('gzip_derivations',[])} and len(scope.get('libraries',[]))==5,
                'Electrical scope uses different decoded Liberty sources')
        for stage in ('place','cts','route'):
            prefix='bundle/output/reports/'+stage+'/'
            measured={}; stage_results[stage]=measured
            measured['geometry']=parse_geometry(text(prefix+'geometry_and_pins.tcllist'),plan)
            measured['cells']=parse_instances(text(prefix+'instances.tcllist'),source_facts)
            measured['clock']=parse_clocks(text(prefix+'clocks.rpt'),stage!='place',clock_name)
            measured['uncertainty']=parse_uncertainty(text(prefix+'clock_uncertainty.rpt'),clock_name)
            measured['ports']=parse_ports(text(prefix+'ports.rpt'),numeric(plan['constraints']['output_load_F'])*1e15,clock_name)
            measured['operating_conditions']=parse_operating_conditions(text(prefix+'operating_conditions.rpt'))
            require(sdc_constraints(text(prefix+'effective.sdc'))==original_sdc,'Effective SDC constraint commands differ at '+stage)
            measured['coverage']=parse_coverage(text(prefix+'analysis_coverage.rpt'),reset_exception_pins)
            measured['setup']=parse_timing_paths(text(prefix+'setup_paths.rpt'),'setup')
            measured['hold']=parse_timing_paths(text(prefix+'hold_paths.rpt'),'hold')
            for kind in ('max_transition','max_capacitance','max_fanout'):
                measured[kind]=parse_electrical_with_scope(text(prefix+kind+'_all.rpt'),text(prefix+kind+'.rpt'),kind,scope['checks'][kind])
            # Preserve all-stage reports; place connectivity/geometry can still be unfinished.
            for name in ('constraints.rpt','timing_coverage.rpt','unconstrained_paths.rpt','connectivity.rpt','geometry.rpt','placement.rpt'):
                clean_report(text(prefix+name),stage+'/'+name)
            if stage!='place':
                measured['propagation']=parse_propagation(text(prefix+'propagated_clock_return.tcllist'),text(prefix+'propagated_clock.rpt'))
                measured['timing_coverage']=parse_zero_check(text(prefix+'timing_coverage.rpt'),'timing_coverage')
                measured['unconstrained']=parse_zero_check(text(prefix+'unconstrained_paths.rpt'),'unconstrained')
                for kind in ('setup','hold'):
                    violations=measured['coverage']['checks'][kind]['violated']
                    slack=measured[kind]['worst_reported_slack_ps']
                    require((violations==0)==(slack>=0),'Coverage and '+kind+' slack contradict')
                    measured[kind]['violations']=violations
                    measured[kind]['tns_ps']=0.0 if violations==0 else None
                    if violations: infeasible.append(stage+': '+kind+' violations')
                if measured['coverage']['totals']['violated']: infeasible.append(stage+': timing checks violated')
                for kind in ('max_transition','max_capacitance','max_fanout','timing_coverage','unconstrained'):
                    if measured[kind]['violations']: infeasible.append(stage+': '+kind+' violations')
            if stage=='route':
                for kind,file in [('connectivity','connectivity.rpt'),('geometry','geometry.rpt'),('placement','placement.rpt')]:
                    measured[kind+'_check']=parse_zero_check(text(prefix+file),kind)
                    if measured[kind+'_check']['violations']: infeasible.append('route: '+kind+' violations')
                measured['congestion']=parse_congestion(text(prefix+'congestion.rpt'))
                if measured['congestion']['total_overflow']: infeasible.append('route: congestion overflow')
                measured['routing_summary']=parse_route_summary(text(prefix+'route_summary.rpt'))
                clean_report(text(prefix+'route_multi_cut.rpt'),'route_multi_cut.rpt')
            stage_results[stage]=measured
        require(sdc_constraints(text('bundle/output/sha256.postroute.sdc'))==original_sdc,'Final SDC constraints differ')
        route=parse_def_layers(text('bundle/output/sha256.postroute.def'),source_facts)
        proof=replay_final_proof(operation,plan,source_facts,job,read)
        for stage in ('cts','route'):
            prior=stage_results['place' if stage=='cts' else 'cts']['cells']['instances']
            current=stage_results[stage]['cells']['instances']
            stage_results[stage]['instance_changes']={
                'added':sorted(set(current)-set(prior)),'removed':sorted(set(prior)-set(current)),
                'resized_or_replaced':[name for name in sorted(set(current)&set(prior)) if current[name]['cell']!=prior[name]['cell']],
                'scope':'Observed stage delta; not an inferred attribution of every cell to hold repair'}
        result['measurement']={'stages':stage_results,'route_geometry':route,
                               'area_library_area':stage_results['route']['cells']['library_area'],
                               'coordinate_cell_area':stage_results['route']['cells']['coordinate_cell_area'],
                               'coordinate_core_area':stage_results['route']['geometry']['core_area'],
                               'coordinate_die_area':stage_results['route']['geometry']['die_area'],
                               'actual_cell_utilization':stage_results['route']['cells']['coordinate_cell_area']/stage_results['route']['geometry']['core_area'],
                               'library_area_includes_CTS_and_repair_functional_cells':True,
                               'coordinate_area_scope':'bound 4x LEF coordinate space, including physical-only cells; not library_area'}
        result['final_proof']=proof
        result['diagnostics'].extend(infeasible)
        result.update(qualified=not infeasible,status='qualified_physical' if not infeasible else 'valid_infeasible',
                      postroute_claim=not infeasible)
    except (EvidenceError,KeyError,TypeError,ValueError,OSError,IndexError) as exc:
        diagnostics.append(str(exc)); result['status']='inconclusive'
    result['raw_evidence_sha256']=hashlib.sha256(canonical(sorted(evidence,key=lambda x:x['path']))).hexdigest()
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--operation',required=True,type=Path)
    parser.add_argument('--output',type=Path,help='Optional local derived result, no native process is launched')
    args=parser.parse_args(); op=args.operation.resolve()
    result=parse_physical(op,load(op/'bundle/plan.json'),load(op/'source_facts.json'))
    if args.output: args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('status','qualified','diagnostics')}))
    return 0 if result['qualified'] else 2


if __name__=='__main__':
    raise SystemExit(main())
