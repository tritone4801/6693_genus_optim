#!/usr/bin/env python3
"""Prepare an isolated full-interface output-bit inversion control.

The original mapped artifact is read-only. The copy only renames its top
declaration and appends a Verilog-1995 public wrapper. No EDA is launched.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bound(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}
def _mask_comments(text):
    return re.sub(r'/\*.*?\*/|//[^\n]*',lambda match:re.sub(r'[^\r\n]',' ',match[0]),text,flags=re.S)
def _decl(text):
    text=text.strip()
    text=re.sub(r'^(?:(?:wire|reg|logic|signed|unsigned)\s+)+','',text)
    match=re.fullmatch(r'(?:\[\s*(\d+)\s*:\s*(\d+)\s*\]\s*)?([A-Za-z_$][\w$]*)',text)
    if not match:raise ValueError('Unsupported fixed public port declaration: '+text)
    return match[3],None if match[1] is None else [int(match[1]),int(match[2])]


def public_ports(text,top):
    masked=_mask_comments(text)
    modules=list(re.finditer(r'\bmodule\s+('+re.escape(top)+r')\b',masked))
    if len(modules)!=1:raise ValueError('Expected exactly one original top declaration')
    module=modules[0];tail=masked[module.end():]
    if re.match(r'\s*#',tail):raise ValueError('Mapped fixed top must have resolved parameters')
    opening=re.match(r'\s*\(',tail)
    if not opening:raise ValueError('Expected a literal fixed-top port list')
    start=module.end()+opening.end();close=masked.find(')',start)
    if close<0:raise ValueError('Unclosed fixed-top header')
    end=masked.find('endmodule',close)
    if end<0:raise ValueError('Unclosed top module')
    header=masked[start:close];body=masked[close:end];ports={};order=[]
    parts=[part.strip() for part in header.split(',')]
    ansi=any(re.match(r'^(?:input|output|inout)\b',part) for part in parts)
    if ansi:
        direction=None;last_range=None
        for part in parts:
            match=re.match(r'^(input|output|inout)\b\s*(.*)$',part,re.S)
            if match:direction=match[1];part=match[2];last_range=None
            if direction is None:raise ValueError('ANSI port has no direction')
            name,vector=_decl(part)
            if vector is not None:last_range=vector
            if name in ports:raise ValueError('Duplicate public port')
            ports[name]={'name':name,'direction':direction,'range':last_range};order.append(name)
    else:
        if any(not re.fullmatch(r'[A-Za-z_$][\w$]*',name) for name in parts):raise ValueError('Unsupported non-ANSI port list')
        order=parts
        for match in re.finditer(r'\b(input|output|inout)\b\s+([^;]+);',body,re.S):
            direction=match[1];last_range=None
            for item in match[2].split(','):
                name,vector=_decl(item)
                if vector is not None:last_range=vector
                if name in ports:raise ValueError('Duplicate public declaration')
                ports[name]={'name':name,'direction':direction,'range':last_range}
        if set(ports)!=set(order) or len(order)!=len(set(order)):raise ValueError('Public declarations do not exactly cover the top interface')
    for row in ports.values():
        vector=row['range']
        row['bits']=None if vector is None else list(range(vector[0],vector[1]+(1 if vector[1]>=vector[0] else -1),1 if vector[1]>=vector[0] else -1))
    return [ports[name] for name in order],module.span(1)


def mutation_text(text,top,output_bit):
    ports,span=public_ports(text,top)
    target=re.fullmatch(r'([A-Za-z_$][\w$]*)(?:\[(\d+)\])?',output_bit)
    if not target:raise ValueError('Expected one literal public output bit')
    rows=[row for row in ports if row['name']==target[1]]
    if len(rows)!=1 or rows[0]['direction']!='output':raise ValueError('Only a public output bit may be inverted')
    row=rows[0];bit=None if target[2] is None else int(target[2])
    if (row['bits'] is None and bit is not None) or (row['bits'] is not None and bit not in row['bits']):
        raise ValueError('Selected output bit is outside the exact public declaration')
    inner=top+'__negative_inner';raw='negative_raw_'+target[1]
    identifiers=set(re.findall(r'[A-Za-z_$][\w$]*',_mask_comments(text)))
    if inner in identifiers or raw in identifiers:raise ValueError('Diagnostic identifier collides with original design')
    copied=text[:span[0]]+inner+text[span[1]:]
    lines=['','// Isolated checker control: one public observable bit inversion.',f'module {top}('+', '.join(port['name'] for port in ports)+');']
    for port in ports:
        vector='' if port['range'] is None else f'[{port["range"][0]}:{port["range"][1]}] '
        lines.append(f'  {port["direction"]} {vector}{port["name"]};')
    vector='' if row['range'] is None else f'[{row["range"][0]}:{row["range"][1]}] '
    lines.append(f'  wire {vector}{raw};')
    lines.append(f'  {inner} negative_inner('+', '.join('.'+port['name']+'('+ (raw if port['name']==row['name'] else port['name'])+')' for port in ports)+');')
    if row['bits'] is None:lines.append(f'  assign {row["name"]} = ~{raw};')
    else:
        for index in row['bits']:
            lines.append(f'  assign {row["name"]}[{index}] = '+('~' if index==bit else '')+f'{raw}[{index}];')
    lines+=['endmodule','']
    return copied+'\n'.join(lines),{'top':top,'inner_top':inner,'ports':ports,
        'mutation':{'operation':'invert_one_public_output_bit','output_bit':output_bit,'expected_failed_po':'/'+output_bit},
        'original_body_unchanged_except_top_declaration':True}


def prepare(source,output,top,output_bit):
    source,output=Path(source).resolve(),Path(output).resolve()
    if source==output:raise ValueError('The original artifact is read-only')
    if output.exists():raise FileExistsError('Negative control output must be new')
    text,metadata=mutation_text(source.read_bytes().decode('utf-8'),top,output_bit)
    output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(text.encode('utf-8'))
    receipt={'schema':'sha256_observable_mutation_v1','status':'prepared_not_executed',
        'role':'negative_control','source':bound(source),'mutated':bound(output),
        'generator':bound(__file__),**metadata}
    Path(str(output)+'.mutation.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    return receipt


def verify_mutation(receipt):
    receipt=json.loads(Path(receipt).read_text()) if not isinstance(receipt,dict) else receipt
    for key in ('source','mutated','generator'):
        if sha(receipt[key]['path'])!=receipt[key]['sha256']:raise ValueError('Mutation input bytes changed: '+key)
    expected,metadata=mutation_text(Path(receipt['source']['path']).read_bytes().decode('utf-8'),receipt['top'],receipt['mutation']['output_bit'])
    if Path(receipt['mutated']['path']).read_bytes()!=expected.encode('utf-8'):raise ValueError('Negative copy contains additional changes')
    if any(receipt.get(key)!=value for key,value in metadata.items()):raise ValueError('Mutation metadata differs from rederived public wrapper')
    return receipt


def validate_negative_receipt(proof,mutation,*,path_mappings=None):
    """Recheck the copy and require the actual intended failed public point."""
    mutation=verify_mutation(mutation)
    proof=json.loads(Path(proof).read_text()) if not isinstance(proof,dict) else proof
    # Reparse actual bound native evidence rather than accepting a status stamp.
    from genus_random.preservation import parse_receipt,_check
    proof=parse_receipt(_check(proof['log'],path_mappings),proof['binding'],proof['execution'],path_mappings=path_mappings)
    if proof.get('role')!='negative_control' or proof.get('status')!='mismatch' or proof.get('credible_counterexample') is not False:
        raise ValueError('Expected an actual diagnostic negative proof result')
    if proof.get('artifact_sha256')!=mutation['mutated']['sha256']:raise ValueError('Negative proof artifact differs from isolated copy')
    target=mutation['mutation']['expected_failed_po']
    matches=[row for row in proof.get('failed_points',[]) if row['golden'][3]=='PO' and row['golden'][4]==target and row['revised'][3]=='PO' and row['revised'][4]==target]
    if len(matches)!=1 or len(proof.get('failed_points',[]))!=1:raise ValueError('The intended public output bit was not uniquely rejected')
    return {'status':'negative_control_detected','qualified_checker_negative':True,
            'production_counterexample':False,'output_bit':mutation['mutation']['output_bit'],
            'artifact_sha256':mutation['mutated']['sha256'],'failed_point':matches[0]}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--top',required=True);parser.add_argument('--output-bit',required=True)
    args=parser.parse_args(argv);receipt=prepare(args.source,args.output,args.top,args.output_bit)
    print(json.dumps(receipt,sort_keys=True));return 0


if __name__=='__main__':raise SystemExit(main())
