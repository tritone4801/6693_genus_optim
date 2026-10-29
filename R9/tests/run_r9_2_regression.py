#!/usr/bin/env python3
"""Run retained finite R9.2 RTL evidence; never launches native EDA."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
CANDIDATES=('original','combo_t1_w0_b1_d1','round_csa_t1','round_csa_fused',
            'wrapper_flat','wrapper_banked','wrapper_onehot',
            'round_fused_wrapper_banked','round_fused_wrapper_onehot')
PILOTS=('combo_t1_w0_b1_d1','round_csa_t1','wrapper_flat','round_csa_fused',
        'wrapper_banked','wrapper_onehot','round_fused_wrapper_banked','round_fused_wrapper_onehot')
CSA=tuple(n for n in CANDIDATES if n.startswith('round_'))


def generator(root=ROOT):
    spec=importlib.util.spec_from_file_location('r9_2_validation_generator',Path(root)/'rtl_tools/generate.py')
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result


def file_ref(path,root=ROOT):
    path=Path(path).resolve();raw=path.read_bytes()
    return {'path':path.relative_to(Path(root).resolve()).as_posix(),
            'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def padded_blocks(message):
    value=message+b'\x80';value+=b'\0'*((56-len(value))%64);value+=(len(message)*8).to_bytes(8,'big')
    return [value[i:i+64] for i in range(0,len(value),64)]


def kat_driver():
    rng=random.Random(9202901)
    messages=[('empty',b''),('abc',b'abc'),
      ('nist_56',b'abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq'),
      *[(f'boundary_{n}',bytes((i*29+3)%256 for i in range(n))) for n in (55,56,63,64,65)],
      ('multi_129',bytes((i*17+11)%256 for i in range(129))),
      ('random_127',bytes(rng.getrandbits(8) for _ in range(127))),
      ('random_255',bytes(rng.getrandbits(8) for _ in range(255)))]
    calls=[];records=[]
    for name,message in messages:
        for mode,algorithm in ((1,'sha256'),(0,'sha224')):
            blocks=padded_blocks(message);expected=hashlib.new(algorithm,message).hexdigest()
            calls.append(f"    load_block(512'h{blocks[0].hex()});")
            for i,block in enumerate(blocks):
                calls.append(f"    start_block(1'b{mode},1'b{int(i==0)});")
                if i+1<len(blocks):calls.append(f"    load_block(512'h{blocks[i+1].hex()});")
                calls.extend(('    check_snapshot;','    finish_block;'))
            calls.append(f"    check_digest(1'b{mode},256'h{expected if mode else expected+'00000000'});")
            records.append({'algorithm':algorithm,'name':name,'message_hex':message.hex(),
                            'blocks':len(blocks),'expected_digest':expected})
    return '\n'.join(calls)+'\n',records


def arithmetic_vectors():
    mask=0xffffffff;rng=random.Random(9202902)
    rows=[(mask,)*8]
    rows.extend(tuple(mask if bits&(1<<j) else 0 for j in range(8)) for bits in range(256))
    rows.extend(tuple((1<<bit) if j==lane else 0 for j in range(8)) for lane in range(8) for bit in range(32))
    # Directed carry propagation boundaries, distinct from the random suffix.
    for i in range(165):
        bit=i%32;rows.append(tuple(((1<<bit)-1 if j==i%8 else 1<<bit if j==(i+1)%8 else mask if (i+j)%5==0 else 0) for j in range(8)))
    assert len(rows)==678
    rows.extend(tuple(rng.getrandbits(32) for _ in range(8)) for _ in range(6000))
    lines=[]
    for h,s1,ch,w,k,s0,maj,d in rows:
        t1=(h+s1+ch+w+k)&mask;a=(t1+s0+maj)&mask;e=(t1+d)&mask
        lines.append(''.join(f'{v:08x}' for v in (h,s1,ch,w,k,s0,maj,d,t1,a,e)))
    return '\n'.join(lines)+'\n'


def renamed(text,prefix):
    names='sha256_k_constants|sha256_core|sha256_w_mem|sha256'
    return re.sub(r'\b('+names+r')\b',lambda m:prefix+m.group(1),text)


def command(args,cwd,timeout=90):
    start=time.monotonic()
    try:
        p=subprocess.run(args,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                         text=True,encoding='utf-8',errors='replace',timeout=timeout)
        return p.returncode,time.monotonic()-start,p.stdout
    except subprocess.TimeoutExpired as e:
        output=e.stdout or b''
        if isinstance(output,bytes):output=output.decode('utf-8',errors='replace')
        return 124,time.monotonic()-start,output+'\nTIMEOUT\n'
    except OSError as e:return 127,time.monotonic()-start,str(e)+'\n'


def parse_coverage(output,kind):
    marker='R9_2_COVERAGE' if kind=='top' else 'ARITH_PASS'
    matches=re.findall(r'^'+marker+r'\s+([^\n]+)$',output,re.M)
    if len(matches)!=1:return None
    return {key:int(value) for key,value in re.findall(r'(\w+)=(\d+)',matches[0])}


def compile_and_run(args,build,original,candidate,*,kind='top',negative=False,structural=None,round_impl=None):
    build.mkdir(parents=True,exist_ok=False);files=[]
    for role,texts in (('golden_',original),('candidate_',candidate)):
        if kind=='arithmetic' and role=='golden_':continue
        for name,text in texts.items():
            p=build/(role+name);p.write_bytes(renamed(text,role).encode());files.append(p)
    bench=ROOT/'tests'/('tb_sha256_r9_2.v' if kind=='top' else 'tb_sha256_r9_2_arithmetic.v')
    bench_text=bench.read_text(encoding='utf-8-sig')
    if structural:
        bench_text=bench_text.replace('endmodule',structural_monitor(structural)+'\nendmodule')
    copied_bench=build/bench.name;copied_bench.write_bytes(bench_text.encode());files.insert(0,copied_bench)
    if kind=='top':(build/'kat_calls.vh').write_bytes(kat_driver()[0].encode())
    else:(build/'arithmetic_vectors.mem').write_bytes(arithmetic_vectors().encode())
    output=build/'simulation.vvp'
    argv=[args.iverilog_bin]+(['-B',args.iverilog_base] if args.iverilog_base else [])
    argv+=['-g2012','-I',str(build),'-s','tb_sha256_r9_2' if kind=='top' else 'tb_sha256_r9_2_arithmetic','-o',str(output)]
    if negative or structural:argv+=['-DR9_2_DIAGNOSTIC']
    if kind=='arithmetic' and round_impl=='csa_t1':argv+=['-DR9_2_T1_ONLY']
    argv +=[str(p) for p in files]
    compile_rc,compile_wall,compile_out=command(argv,build)
    (build/'compile.log').write_bytes(compile_out.encode())
    record={'kind':kind,'negative_control':negative,'structural_diagnostic':structural,
      'arithmetic_boundary':('independent upstream T2 supplied; modified T1 and native a/e sums checked' if round_impl=='csa_t1'
        else 'independent nonlinear-function outputs supplied; entire modified T1/a/e CSA network checked') if kind=='arithmetic' else None,
      'compile':{'argv':argv,'returncode':compile_rc,'elapsed_s':compile_wall,'output':file_ref(build/'compile.log')},
      'compiled_sources':[file_ref(p) for p in files],'testbench':file_ref(copied_bench),
      'driver':file_ref(build/('kat_calls.vh' if kind=='top' else 'arithmetic_vectors.mem')),
      'status':'compile_failed','coverage':None,'simulation':None,'artifact':None}
    if compile_rc==0:
        record['artifact']=file_ref(output)
        run=[args.vvp_bin]+(['-M',args.iverilog_base] if args.iverilog_base else [])+[str(output)]
        rc,wall,out=command(run,build);(build/'simulation.log').write_bytes(out.encode())
        record['simulation']={'argv':run,'returncode':rc,'elapsed_s':wall,'output':file_ref(build/'simulation.log')}
        record['coverage']=parse_coverage(out,kind)
        record['status']='pass' if rc==0 and record['coverage'] is not None else 'simulation_failed'
        if structural:
            m=re.findall(r'^STRUCTURAL_RELATION_PASS samples=(\d+) wraps=(\d+) reloads=(\d+)$',out,re.M)
            record['structural_coverage']=list(map(int,m[0])) if len(m)==1 else None
    execution=build/'execution.json';execution.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    return dict(record,execution=file_ref(execution))


def structural_monitor(kind):
    # Independent sampled recurrence from the SHA schedule, not a formal relation.
    tail="(progress<16)?model[0]:expanded" if kind=='rotate16' else 'expanded'
    return '''
  reg [31:0] model[0:15]; integer progress=0,rel_i,relation_samples=0,wraps=0,reloads=0;
  reg [31:0] expanded;
  function [31:0] sig0(input [31:0] x);sig0={x[6:0],x[31:7]}^{x[17:0],x[31:18]}^(x>>3);endfunction
  function [31:0] sig1(input [31:0] x);sig1={x[16:0],x[31:17]}^{x[18:0],x[31:19]}^(x>>10);endfunction
  always @(posedge clk or negedge reset_n) begin
    if(!reset_n) begin for(rel_i=0;rel_i<16;rel_i=rel_i+1) model[rel_i]=0;progress=0;end
    else if(candidate_dut.core.w_init) begin
      for(rel_i=0;rel_i<16;rel_i=rel_i+1) model[rel_i]=candidate_dut.core.block[511-rel_i*32-:32];
      progress=0;reloads=reloads+1;
    end else if(candidate_dut.core.w_next) begin
      expanded=sig1(model[14])+model[9]+sig0(model[1])+model[0];
      expanded=TAIL;
      for(rel_i=0;rel_i<15;rel_i=rel_i+1) model[rel_i]=model[rel_i+1];model[15]=expanded;
      if(progress==63) wraps=wraps+1;progress=(progress+1)%64;
    end
    #1;
    if(checking) begin
      for(rel_i=0;rel_i<16;rel_i=rel_i+1)
        if(model[rel_i]!==candidate_dut.core.w_mem_inst.w_mem[rel_i]) $fatal(1,"STATE_REL_FAIL index=%0d progress=%0d",rel_i,progress);
      if(progress!==candidate_dut.core.w_mem_inst.w_ctr_reg) $fatal(1,"PROGRESS_REL_FAIL");
      relation_samples=relation_samples+1;
    end
  end
  final begin $display("STRUCTURAL_RELATION_PASS samples=%0d wraps=%0d reloads=%0d",relation_samples,wraps,reloads);end
'''.replace('TAIL',tail)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-dir',type=Path,default=ROOT/'golden');p.add_argument('--spec-dir',type=Path,default=ROOT/'config/r9_2_candidates')
    p.add_argument('--report',type=Path,required=True);p.add_argument('--build-dir',type=Path,required=True)
    p.add_argument('--iverilog-bin',default='iverilog');p.add_argument('--vvp-bin',default='vvp');p.add_argument('--iverilog-base')
    p.add_argument('--include-structural-local',action='store_true');args=p.parse_args()
    args.report=args.report.resolve();args.build_dir=args.build_dir.resolve();args.source_dir=args.source_dir.resolve();args.spec_dir=args.spec_dir.resolve()
    for value in (args.report,args.build_dir,args.source_dir,args.spec_dir):
        if not value.is_relative_to(ROOT):p.error('Inputs and retained outputs must stay under this R9 workspace')
    if args.report.exists() or args.build_dir.exists():p.error('Use new report and build paths; previous evidence is immutable')
    args.build_dir.mkdir(parents=True);gen=generator();original=gen.load_golden(args.source_dir)
    source_assets=[Path(__file__),ROOT/'tests/tb_sha256_r9_2.v',ROOT/'tests/tb_sha256_r9_2_arithmetic.v',ROOT/'rtl_tools/generate.py',ROOT/'rtl_tools/r9_2_transforms.py',gen.IDENTITY_PATH]
    report={'schema':'r9_2_local_rtl_regression_v1','workspace_root':str(ROOT),'status':'running','source_assets':[file_ref(x) for x in source_assets],
      'golden_sources_sha256':gen.SOURCE_HASHES,'generator_sha256':file_ref(ROOT/'rtl_tools/generate.py')['sha256'],
      'r9_2_transforms_sha256':file_ref(ROOT/'rtl_tools/r9_2_transforms.py')['sha256'],'identity_producer_sha256':file_ref(gen.IDENTITY_PATH)['sha256'],
      'vectors':kat_driver()[1],'results':[],'structural_diagnostics':[],'formal_status':'not_run','native_ppa_status':'not_run','native_tools_launched':0,
      'native_proof_qualified':False,'admitted':False,'claim_scope':'Finite binary simulation after reset and sampled arbitrary combinational operands; not formal proof or PPA.'}
    report['simulator_probe']={}
    for name,argv in [('iverilog',[args.iverilog_bin]+(['-B',args.iverilog_base] if args.iverilog_base else [])+['-V']),('vvp',[args.vvp_bin,'-V'])]:
        rc,wall,out=command(argv,args.build_dir);log=args.build_dir/(name+'_version.log');log.write_bytes(out.encode());report['simulator_probe'][name]={'returncode':rc,'output':file_ref(log),'elapsed_s':wall,'argv':argv}
    for name in CANDIDATES:
        spec_path=args.spec_dir/(name+'.json');spec=gen.normalize_spec(json.loads(spec_path.read_text(encoding='utf-8-sig')))
        generated=args.build_dir/name;manifest=gen.generate(args.source_dir,generated,spec);gen.verify_manifest(generated,args.source_dir)
        texts={n:(generated/'sources'/n).read_text(encoding='utf-8-sig') for n in gen.SOURCE_HASHES}
        row={'candidate_id':name,'spec':spec,'spec_file':file_ref(spec_path),'generated_directory':generated.relative_to(ROOT).as_posix(),
             'manifest':file_ref(generated/'manifest.json'),'candidate_sha256':{v['file']:v['sha256'] for v in manifest['candidate']['files']},
             'top':compile_and_run(args,args.build_dir/(name+'_top'),original,texts),'arithmetic':None,
             'native_proof_qualified':False,'admitted':False}
        if name in CSA:row['arithmetic']=compile_and_run(args,args.build_dir/(name+'_arithmetic'),original,texts,kind='arithmetic',round_impl=spec['transforms']['round_impl'])
        row['status']='pass' if row['top']['status']=='pass' and (row['arithmetic'] is None or row['arithmetic']['status']=='pass') else 'failed'
        report['results'].append(row);print(name,row['status'],flush=True)
    mutant={n:(args.build_dir/'round_csa_fused/sources'/n).read_text(encoding='utf-8-sig') for n in gen.SOURCE_HASHES}
    anchor="assign round_t1_carry = {round_t1_majority[30 : 0], 1'b0};";assert mutant['sha256_core.v'].count(anchor)==1
    mutant['sha256_core.v']=mutant['sha256_core.v'].replace(anchor,"assign round_t1_carry = {round_t1_majority[29 : 0], 2'b00};")
    negative={'mutation':'wrong final T1 carry left shift by two instead of one','native_proof_qualified':False}
    for kind in ('top','arithmetic'):
        result=compile_and_run(args,args.build_dir/('wrong_carry_'+kind),original,mutant,kind=kind,negative=True)
        marker='DIFF_FAIL' if kind=='top' else 'ARITH_MISMATCH'
        output=(ROOT/result['simulation']['output']['path']).read_text(encoding='utf-8') if result['simulation'] else ''
        result['detected']=result['compile']['returncode']==0 and result['simulation'] is not None and result['simulation']['returncode']==1 and marker in output
        negative[kind]=result
    report['negative_control']=negative
    if args.include_structural_local:
        for kind in ('rotate16','queue'):
            spec=json.loads((ROOT/'config/candidates'/(kind+'.json')).read_text(encoding='utf-8-sig'));out=args.build_dir/('structural_'+kind);gen.generate(args.source_dir,out,spec)
            texts={n:(out/'sources'/n).read_text(encoding='utf-8-sig') for n in gen.SOURCE_HASHES}
            result=compile_and_run(args,args.build_dir/('structural_'+kind+'_top'),original,texts,structural=kind)
            result.update(candidate_id=kind,native_proof_qualified=False,production_candidate=False);report['structural_diagnostics'].append(result)
    report['status']='pass' if all(x['status']=='pass' for x in report['results']) and all(negative[k]['detected'] for k in ('top','arithmetic')) else 'failed'
    report['status_scope']='nine production candidates and compiled wrong-carry controls; optional structural diagnostics are separate and cannot grant production eligibility'
    report['structural_diagnostics_status']=('not_requested' if not report['structural_diagnostics'] else
      'pass' if all(x['status']=='pass' and x.get('structural_coverage') and min(x['structural_coverage'])>0 for x in report['structural_diagnostics']) else 'failed')
    report['mode_coverage_semantics']='mode_reentries counts actual golden mode_reg changes between sampled post-clock states, including resets; requested_mode_changes separately counts start_block mode requests'
    report['sample_coverage_semantics']='state_samples counts explicit post-reset compare_outputs invocations at clock and bus/reset checkpoints; it is not a count of independent random samples or unique clock cycles'
    report['tested_candidates']=len(report['results']);report['source_assets_after']=[file_ref(x) for x in source_assets]
    if report['source_assets_after']!=report['source_assets']:report['status']='producer_changed_during_run'
    args.report.parent.mkdir(parents=True,exist_ok=True)
    with args.report.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
    print(json.dumps({'status':report['status'],'tested_candidates':len(report['results']),'report':str(args.report),'native_tools_launched':0}))
    return 0 if report['status']=='pass' else 1


if __name__=='__main__':raise SystemExit(main())
