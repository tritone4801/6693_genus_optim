"""Dedicated flat full-top Conformal preparation and native evidence parser.

No EDA process is launched here. Unknown or incomplete native scope remains
inconclusive. Diagnostic negative controls never become production failures.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re

POLICY='SHA256_FLAT_FULL_TOP_V1'
TOOL='/tools/cadence/CONFRML/21.20/bin/lec'
BUILD='21.20-s200'
ROLES={'production','positive_reference','negative_control','technology_discovery'}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bound(path):
    path=Path(path).resolve();return {'path':str(path),'sha256':sha(path)}
def _dump(path,value):
    Path(path).write_text(json.dumps(value,sort_keys=True,indent=2)+'\n');return value
def _quote(value):
    value=str(value).replace('\\','/')
    if any(x in value for x in ('{','}','\r','\n')):raise ValueError('Unsafe Tcl literal path')
    return '{'+value+'}'
def _uncomment(text):return re.sub(r'/\*.*?\*/|//[^\n]*','',text,flags=re.S)


def output_bits(sources,top):
    """Read the fixed ordinary ANSI/non-ANSI output declarations exactly."""
    bodies=[]
    for source in sources:
        text=_uncomment(Path(source).read_text())
        bodies.extend(re.findall(r'\bmodule\s+'+re.escape(top)+r'\b(.*?)\bendmodule\b',text,re.S))
    if len(bodies)!=1:raise ValueError('Expected exactly one Golden top module')
    text=bodies[0];bits=[]
    for match in re.finditer(r'\boutput\s+(?:(?:wire|reg|logic|signed)\s+)*(?:\[\s*(\d+)\s*:\s*(\d+)\s*\]\s*)?([^;)]*?)(?=;|\)|,\s*(?:input|output|inout)\b)',text,re.S):
        msb,lsb,names=match.groups()
        for name in names.split(','):
            name=name.strip()
            if not re.fullmatch(r'[A-Za-z_$][\w$]*',name):raise ValueError('Unsupported Golden output declaration: '+name)
            if msb is None:bits.append(name)
            else:
                start,end=int(msb),int(lsb);step=1 if end>=start else -1
                bits.extend(f'{name}[{i}]' for i in range(start,end+step,step))
    if not bits or len(bits)!=len(set(bits)):raise ValueError('Missing/ambiguous complete Golden output declarations')
    return bits


def prepare_proof(root,out,top,golden_sources,netlist,libraries,role,*,executable=TOOL,tool_build=BUILD):
    root,out=Path(root).resolve(),Path(out).resolve()
    if role not in ROLES:raise ValueError('Unknown proof role')
    if not re.fullmatch(r'[A-Za-z_$][\w$]*',top):raise ValueError('Unsupported top identifier')
    golden_sources=[Path(path).resolve() for path in golden_sources]
    libraries=[Path(path).resolve() for path in libraries];netlist=Path(netlist).resolve()
    if len(libraries)!=5 or len(set(libraries))!=5:raise ValueError('Exactly five selected Liberty files are required')
    if not golden_sources or len(set(golden_sources))!=len(golden_sources):raise ValueError('Ordered Golden sources must be unique')
    outputs=output_bits(golden_sources,top)
    template=root/'flow/prove_template.do';text=template.read_text()
    out.mkdir(parents=True,exist_ok=False)
    replacements={'@NATIVE_LOG@':_quote(out/'conformal.log'),'@TOP@':_quote(top),
        '@READ_LIBRARIES@':'read_library '+' '.join(_quote(path) for path in libraries)+' -liberty -both',
        '@READ_GOLDEN@':'read_design '+' '.join(_quote(path) for path in golden_sources)+' -sv09 -noelaborate -Golden',
        '@READ_REVISED@':'read_design '+_quote(netlist)+' -verilog95 -noelaborate -Revised',
        '@GOLDEN_EXPORT@':_quote(out/'golden_native.v'),'@REVISED_EXPORT@':_quote(out/'revised_native.v')}
    for key,value in replacements.items():text=text.replace(key,value)
    dofile=out/'proof.do';dofile.write_text(text)
    argv=[str(executable),'-xl','-nogui','-nobanner','-nolicwait','-dofile',str(dofile),'-logfile',str(out/'cli.log')]
    binding={'schema':'sha256_flat_preservation_binding_v1','policy':POLICY,'status':'prepared_not_executed',
        'top':top,'role':role,'golden_sources':[bound(path) for path in golden_sources],
        'netlist':bound(netlist),'libraries':[bound(path) for path in libraries],
        'template':bound(template),'implementation':bound(__file__),'dofile':bound(dofile),
        'argv':argv,'tool':{'executable':str(executable),'build':tool_build},'expected_output_bits':outputs,
        'known_constant_outputs':{'error':0} if top=='sha256' else {},
        'generated_evidence':{'golden_export':str(out/'golden_native.v'),'revised_export':str(out/'revised_native.v')},
        'semantics':{'proof':'flat sequential state mapping with all compared points',
            'input_constraints':[],'reset_case_analysis':False,'seq_constant_x_to':False,
            'undriven_to_zero':False,'functional_blackboxes':False,'hierarchical_cuts':False,
            'initial_state_correspondence':'native state mapping; no forced initial state',
            'reset':'source/Liberty active-low asynchronous reset remains a free public input'}}
    _dump(out/'binding.json',binding)
    return binding


def _path(value,mappings=None):
    value=str(value).replace('\\','/')
    for source,target in sorted((mappings or {}).items(),key=lambda pair:len(pair[0]),reverse=True):
        source=source.replace('\\','/').rstrip('/')
        if value==source or value.startswith(source+'/'):
            return Path(target)/value[len(source):].lstrip('/')
    return Path(value)
def _check(reference,mappings=None):
    path=_path(reference['path'],mappings)
    if not path.is_file() or sha(path)!=reference['sha256']:raise ValueError('Proof input bytes changed: '+str(path))
    return path
def _section(text,name):
    values=re.findall(r'(?m)^SHA_LEC_REPORT_BEGIN '+re.escape(name)+r'\s*\n(.*?)^SHA_LEC_REPORT_END '+re.escape(name)+r'\s*$',text,re.S)
    if len(values)!=1:raise ValueError('Missing/duplicate/incomplete native report: '+name)
    # Native logs echo the Tcl END command immediately before printing it.
    # This echo is the framing command, not an inventory object.
    return re.sub(r'(?m)^// Command: puts "SHA_LEC_REPORT_END '+re.escape(name)+r'"\s*\n?','',values[0])


def _points(text,*,strict=True,allow_merges=False):
    rows=[]
    header=re.compile(r'^Compared points are:\s*(.+)$',re.M)
    point=re.compile(r'^\s*\(([GR])\)\s+([+-])\s+(\d+)\s+(PO|DFF|DLAT|BBOX|CUT|BBOX_INPUT)\s+(\S+)\s*$',re.M)
    matches=list(header.finditer(text))
    for i,match in enumerate(matches):
        body=text[match.end():matches[i+1].start() if i+1<len(matches) else len(text)]
        ends=re.search(r'(?m)^(?:// Command:|SHA_LEC_|\d+ compared point)',body)
        if ends:body=body[:ends.start()]
        values=point.findall(body);aliases=[]
        if allow_merges and len(values)>2:
            primary=re.findall(r'^  \(([GR])\)\s+([+-])\s+(\d+)\s+(PO|DFF|DLAT|BBOX|CUT|BBOX_INPUT)\s+(\S+)\s*$',body,re.M)
            if len(primary)==2 and [v[0] for v in primary]==['G','R']:
                aliases=[v for v in values if v not in primary];values=primary
                if any(v[3]!='DFF' or v[0] not in ('G','R') for v in aliases):
                    if strict:raise ValueError('Unknown native same-side alias format')
                    continue
        sides=[row[0] for row in values]
        merge=(allow_merges and len(values)==2 and sides in (['G','G'],['R','R'])
               and all(row[3]=='DFF' for row in values) and values[0]!=values[1])
        if len(values)!=2 or (sides!=['G','R'] and not merge):
            if not strict:continue
            raise ValueError('Native point detail lacks exactly one Golden/Revised pair')
        status=match[1].strip();row={'status':status,'golden':values[0],'revised':values[1]}
        if merge:row['obligation_kind']='native_sequential_merge'
        if aliases:row['state_aliases']=aliases
        rows.append(row)
    return rows


def _comparison_points(text):
    """Keep cross-design comparisons separate from native same-side merge proofs."""
    rows=_points(text,allow_merges=True)
    cross=[row for row in rows if 'obligation_kind' not in row]
    merges=[row for row in rows if 'obligation_kind' in row]
    totals=re.findall(r'(?m)^\s*(\d+) compared point\(s\) reported\s*$',text)
    if totals!=[str(len(cross))]+([str(len(merges))] if merges else []):
        raise ValueError('Complete native point list/count crosscheck is absent')
    if not cross or rows!=cross+merges:raise ValueError('Native comparison/merge ordering is unknown')
    if len({tuple(row['golden']) for row in cross})!=len(cross) or len({tuple(row['revised']) for row in cross})!=len(cross):
        raise ValueError('Duplicate native comparison point')
    if merges:
        marker='Compare results of instance/output/pin equivalences and/or sequential merge'
        if text.count(marker)!=1:raise ValueError('Missing/duplicate native merge proof heading')
        auxiliary=text.split(marker,1)[1]
        table=re.findall(r'(?m)^\s*Equivalent\s+(\d+)\s+(\d+)\s*$',auxiliary)
        if table!=[(str(len(merges)),str(len(merges)))]:raise ValueError('Native merge proof summary differs from point list')
        seen=set()
        for row in merges:
            a,b=row['golden'],row['revised'];key=tuple(sorted((tuple(a),tuple(b))))
            if key in seen:raise ValueError('Duplicate native merge obligation')
            seen.add(key)
            side='golden' if a[0]=='G' else 'revised'
            surviving={tuple(point[side]) for point in cross if point[side][3]=='DFF'}
            if (tuple(a) in surviving)+(tuple(b) in surviving)!=1:
                raise ValueError('Native merge lacks exactly one independently compared representative')
        for row in cross:
            for alias in row.get('state_aliases',[]):
                representative=row['golden' if alias[0]=='G' else 'revised']
                if tuple(sorted((tuple(alias),tuple(representative)))) not in seen:
                    raise ValueError('Same-side alias lacks an independently proved native merge obligation')
    elif any(row.get('state_aliases') for row in cross):raise ValueError('Native state aliases have no merge proof')
    return cross,merges


def _explicit_zero(text,noun):
    return bool(re.search(r'(?im)\b0\s+'+noun+r'|\bno\s+'+noun+r'|'+noun+r'\s*[:=]\s*0\b',text))


def _empty_native_inventory(text,command):
    """Actual 21.20 empty report: echoed full query followed only by rc 0."""
    lines=[line.strip() for line in text.splitlines() if line.strip()]
    return lines==['// Command: '+command,'0']


def _constant_export(path,top,port,value):
    text=_uncomment(Path(path).read_text())
    modules=re.findall(r'\bmodule\s+'+re.escape(top)+r'\b(.*?)\bendmodule\b',text,re.S)
    if len(modules)!=1:return False
    assignments=re.findall(r'\bassign\s+'+re.escape(port)+r'\s*=\s*([^;]+);',modules[0])
    if len(assignments)!=1:return False
    return bool(re.fullmatch(r"(?:1\s*'\s*[bhd]\s*"+str(value)+r'|'+str(value)+r')',assignments[0].strip(),re.I))


def parse_receipt(log,binding,execution,*,path_mappings=None,verified_external=None,unmapped_coverage=None):
    binding=json.loads(Path(binding).read_text()) if not isinstance(binding,dict) else binding
    result={'schema':'sha256_flat_preservation_receipt_v1','policy':POLICY,'status':'inconclusive',
        'preservation_status':'inconclusive','evidence_status':'invalid','qualified':False,
        'credible_counterexample':False,'diagnostics':[],'execution':execution}
    def check_reference(reference, mappings=None):
        # Explicit R9 replay parameter. Only exact remote library references
        # authenticated by before/after bytes may be external; RTL, netlists,
        # scripts and generated exports always require local byte verification.
        allowed = verified_external or {}
        if reference['path'] in allowed:
            if reference['sha256'] != allowed[reference['path']]:
                raise ValueError('Verified external content identity differs')
            if reference not in binding['libraries']:
                raise ValueError('Only decoded library references may be external')
            return Path(reference['path'])
        return _check(reference,mappings)
    try:
        if binding.get('policy')!=POLICY or binding.get('role') not in ROLES:raise ValueError('Unknown proof binding/policy/role')
        for ref in [*binding['golden_sources'],*binding['libraries'],binding['netlist'],binding['template'],binding['implementation'],binding['dofile']]:check_reference(ref,path_mappings)
        text=Path(log).read_text(errors='strict');result.update(log=bound(log),binding=binding,
            artifact_sha256=binding['netlist']['sha256'],role=binding['role'])
        builds=re.findall(r'(?m)^// LEC version (\S+)',text)
        if not builds or set(builds)!={binding['tool']['build']}:raise ValueError('Actual native Conformal build differs from bound build')
        if execution.get('argv') is not None and execution['argv']!=binding['argv']:raise ValueError('Actual native argv differs from bound proof')
        allpoints=_points(text,strict=False,allow_merges=True)
        failed=[row for row in allpoints if re.match(r'(?i)(?:non[- ]?equivalent|failed)',row['status'])]
        expected_noneq=(binding['role']=='negative_control' and execution.get('exit_code')==16)
        if failed and not expected_noneq:
            diagnostic=binding['role']=='negative_control'
            result.update(status='mismatch',preservation_status='mismatch',evidence_status='valid',
                credible_counterexample=not diagnostic,expected_negative_control=diagnostic,failed_points=failed,
                normal_completion=execution.get('execution_status')=='completed' and execution.get('exit_code')==0)
            return result
        if expected_noneq:
            if execution.get('execution_status')!='tool_error' or execution.get('terminal') is not True:
                raise ValueError('Expected NON-EQ requires an actually terminal exit-16 process')
            if execution.get('remaining_stage_owned')!=[] or execution.get('remaining_owned')!=[]:
                raise ValueError('Expected NON-EQ still owns descendants')
            if execution.get('committed_before_deadline') is not True:
                raise ValueError('Expected NON-EQ receipt is not committed before deadline')
            a,b,d=(execution.get(k) for k in ('started_at','ended_at','deadline'))
            if not all(type(v) in (int,float) for v in (a,b,d)) or not (a<=b<=d):
                raise ValueError('Expected NON-EQ execution interval is invalid or late')
            if text.rstrip().splitlines()[-1] != '// Command: exit -f':
                raise ValueError('Expected NON-EQ lacks the final normal exit command')
        elif execution.get('execution_status')!='completed' or execution.get('exit_code')!=0:
            raise ValueError('Native proof did not complete normally')
        if execution.get('remaining_owned',[])!=[]:raise ValueError('Native descendants are not terminal')
        if execution.get('committed_before_deadline') is False:raise ValueError('Native receipt was late')
        if len(re.findall(r'(?m)^SHA_LEC_PROOF_COMPLETE\s*$',text))!=1:raise ValueError('Missing native final completion marker')
        required=('setup_design','outputs_golden','outputs_revised','blackboxes_golden','blackboxes_revised',
                  'floating','mapped_golden','mapped_revised','unmapped_golden','unmapped_revised','comparison','verification')
        sections={name:_section(text,name) for name in required}
        points,merges=_comparison_points(sections['comparison'])
        if expected_noneq:
            failed=[row for row in points if row['status']=='Non-equivalent (reachable)']
            if len(failed)!=1 or any(failed[0][side][3:] != ('PO','/error') for side in ('golden','revised')):
                raise ValueError('Expected negative fixture must fail exactly the declared public /error output')
            if any(row not in failed and row['status']!='Equivalent (reachable)' for row in points+merges):
                raise ValueError('Negative fixture contains aborted/uncompared/nonstandard compare points')
        elif any(not row['status'].lower().startswith('equivalent') for row in points+merges):
            raise ValueError('Aborted/notcompared/nonstandard native compare point')
        if any(row[side][3] in ('BBOX','CUT','BBOX_INPUT') for row in points for side in ('golden','revised')):
            raise ValueError('Functional abstract/cut compare point is outside the flat policy')
        for side in ('golden','revised'):
            capital='Golden' if side=='golden' else 'Revised'
            if not (_explicit_zero(sections['blackboxes_'+side],r'black[- ]?box(?:es|s)?') or
                    _empty_native_inventory(sections['blackboxes_'+side],'report_black_box -detail -class full -'+capital)):
                raise ValueError('Native zero blackbox coverage is absent for '+side)
            if not (_explicit_zero(sections['unmapped_'+side],r'unmapped(?:\s+points?)?') or
                    _empty_native_inventory(sections['unmapped_'+side],'report_unmapped_points -summary -'+capital)):
                if unmapped_coverage is None:
                    raise ValueError('Unexplained native unmapped state/output scope remains for '+side)
                # The original SHA policy remains strict by default. A generic
                # caller may discharge only independently validated native
                # unreachable obligations and must retain that evidence.
                result.setdefault('unreachable_discharge',{})[side]=unmapped_coverage(sections['unmapped_'+side],side)
        required_result='FAIL:NONEQ' if expected_noneq else 'PASS'
        if not re.search(r'(?im)Compare\s+Results?\s*[:=]\s*'+re.escape(required_result)+r'\s*$',sections['verification']):
            raise ValueError('Native complete verification verdict is inconsistent')
        verification=sections['verification']
        categories=re.findall(r'(?m)^\s*([1-5])\.\s+[^\n:]+:\s*(\d+)\s*$',verification)
        if [int(row[0]) for row in categories]!=[1,2,3,4,5] or any(int(row[1]) for row in categories):
            raise ValueError('Native verification five diagnostic category counts are missing/nonzero')
        verdict_counts=dict(re.findall(r'(?mi)^\s*Number of (EQ|NON-EQ|Aborted|Uncompared) compare points\s*:\s*(\d+)\s*$',verification))
        if verdict_counts!={'EQ':str(len(points)+len(merges)-(1 if expected_noneq else 0)),
                            'NON-EQ':'1' if expected_noneq else '0','Aborted':'0','Uncompared':'0'}:
            raise ValueError('Native verification comparison accounting differs from complete point list')
        for field in ('All primary outputs are mapped','All mapped points are added as compare points','All compared points are compared'):
            if not re.search(r'(?mi)^\s*'+re.escape(field)+r':\s*yes\s*$',verification):
                raise ValueError('Native full-scope accounting is not affirmative: '+field)
        observed={side:{row[side][4].lstrip('/') for row in points if row[side][3]=='PO'} for side in ('golden','revised')}
        constant_proofs={}
        for port,value in binding['known_constant_outputs'].items():
            if all(port in values for values in observed.values()):
                # This output was actually compared on both sides; no constant
                # exemption or claim that the Golden implementation is constant.
                continue
            refs={}
            for side in ('golden','revised'):
                path=_path(binding['generated_evidence'][side+'_export'],path_mappings)
                if not _constant_export(path,binding['top'],port,value):raise ValueError('Missing native unconditional constant output proof: '+side+'/'+port)
                refs[side]=bound(path);observed[side].add(port)
            constant_proofs[port]={'value':value,'native_exports':refs}
        expected=set(binding['expected_output_bits'])
        if any(values!=expected for values in observed.values()):raise ValueError('Native compared/constant public output coverage is incomplete')
        states=[row for row in points if row['golden'][3] in ('DFF','DLAT')]
        if not states:
            setup=sections['setup_design']
            sequential=re.findall(r'(?m)^\s*(?:DFF|DLAT)\s+(\d+)\s+(\d+)\s*$',setup)
            golden_text='\n'.join(_uncomment(check_reference(ref,path_mappings).read_text()) for ref in binding['golden_sources'])
            if (not re.search(r'Primitives\s+Golden\s+Revised',setup) or
                    not re.search(r'(?m)^\s*OUTPUT\s+\d+\s+\d+\s*$',setup) or
                    any(int(value) for row in sequential for value in row) or
                    re.search(r'\b(?:posedge|negedge)\b',golden_text)):
                raise ValueError('No native sequential state correspondence or proved combinational scope')
        if re.search(r'(?im)^.*(?:\*\*\s*Error|\*F,|\*E,|Error:|Command.*not found).*$',text):raise ValueError('Native tool/script error text remains')
        if expected_noneq:
            if len(expected)!=33 or len(states)==0:
                raise ValueError('Expected negative lacks full SHA wrapper/state coverage')
            if re.search(r'(?im)^.*(?:\bfatal\b|\binternal error\b|\blicense (?:error|failure)\b).*$',text):
                raise ValueError('Native fatal/internal/license diagnostic remains')
            result.update(status='mismatch',preservation_status='mismatch',evidence_status='valid',qualified=False,
                expected_negative_control=True,credible_counterexample=False,failed_points=failed,
                normal_completion=True,native_exit_code=16,
                completion_basis='declared_error_output_noneq_only_exit16_full_reports_v1',
                compare_points=len(points)+len(merges),cross_compare_points=len(points),merge_points=len(merges),
                state_points=len(states),public_output_bits=len(expected),
                native_counts={'compared':len(points)+len(merges),'failed':1,'aborted':0,'unmapped':0,'blackboxes':0},
                parser_implementation=bound(__file__))
            return result
        if binding['role']=='negative_control':raise ValueError('Observable negative control unexpectedly proved equivalent')
        result.update(status='pass',preservation_status='pass',evidence_status='valid',qualified=True,
            compare_points=len(points)+len(merges),cross_compare_points=len(points),merge_points=len(merges),
            merge_obligations=merges,parser_implementation=bound(__file__),
            state_points=len(states),public_output_bits=len(expected),
            constant_output_proofs=constant_proofs,normal_completion=True,
            proof_scope='flat full top, native sequential state mapping, source/Liberty reset preserved',
            native_counts={'compared':len(points)+len(merges),'cross_compared':len(points),'merged_state_obligations':len(merges),'failed':0,'aborted':0,'unmapped':0,'blackboxes':0})
    except (ValueError,OSError,KeyError,TypeError) as error:result['diagnostics'].append(str(error))
    return result
