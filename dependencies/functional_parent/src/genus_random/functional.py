"""Independent SHA224/SHA256 vectors and a strict public-port RTL receipt.

This module prepares inputs and parses evidence. It never launches an EDA
process. Original tutorial RTL and retained upstream tests are read-only.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import os
import platform
from pathlib import Path
import random
import re
import ssl
import sys
import zipfile

PROTOCOL = "GENUS_ASAP7_SHA256_RANDOM_V1"
RTL = tuple("vendor/tutorial_genus/sources/" + name for name in
    ("sha256_k_constants.v", "sha256_w_mem.v", "sha256_core.v", "sha256.v"))
LENGTHS = (0,1,3,55,56,63,64,65,119,120,127,128,255,256,1024)
PROTOCOL_CHECKS = ("identity","reset_registers","inactive_cs","unsupported","block_access",
    "command_sequence","idle_gaps","consecutive","alternating_modes","reset_idle","reset_mid","reset_after")
NIST_SHA256 = "929ef80b7b3418aca026643f6f248815913b60e01741a44bba9e118067f4c9b8"


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bound(path):
    path=Path(path).resolve()
    return {"path":str(path),"sha256":sha(path)}
def dump(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    return path


def padded_blocks(message):
    """FIPS padding only; hashlib always receives the original bytes."""
    message=bytes(message)
    if len(message)>1024: raise ValueError("Functional message exceeds the declared 1024-byte bound")
    padded=message+b"\x80"
    padded+=b"\0"*((56-len(padded))%64)+(8*len(message)).to_bytes(8,"big")
    return [padded[i:i+64].hex() for i in range(0,len(padded),64)]


def upstream_nine_block(root):
    path=Path(root)/"references/secworks/tb_sha256.v"
    text=path.read_text()
    rows=re.findall(r"(?m)^\s*block([0-8])\s*=\s*512'h([0-9a-fA-F_]+);",text)
    if len(rows)!=9 or [int(i) for i,_ in rows]!=list(range(9)):
        raise ValueError("The locked upstream nine-block regression cannot be uniquely identified")
    padded=b"".join(bytes.fromhex(value.replace("_","")) for _,value in rows)
    bits=int.from_bytes(padded[-8:],"big")
    if bits%8: raise ValueError("Expected byte-oriented upstream regression")
    message=padded[:bits//8]
    if padded_blocks(message)!=[padded[i:i+64].hex() for i in range(0,len(padded),64)]:
        raise ValueError("The retained upstream block padding differs from independent packing")
    expected=re.findall(r"expected\s*=\s*256'h([0-9a-fA-F]{64});",text)
    if len(expected)!=1 or hashlib.sha256(message).hexdigest()!=expected[0].lower():
        raise ValueError("The actual upstream expected digest disagrees with hashlib")
    return message,{"source":bound(path),"bytes":len(message),"blocks":9,"sha256":expected[0].lower()}


def nist_cases(root):
    archive=Path(root)/"references/nist/shabytetestvectors.zip"
    if sha(archive)!=NIST_SHA256: raise ValueError("The pinned official NIST archive is missing or changed")
    selected={};wanted=(0,8,24,440,448,504,512)
    with zipfile.ZipFile(archive) as stream:
        for mode in (256,224):
            member="shabytetestvectors/SHA"+str(mode)+"ShortMsg.rsp"
            body=stream.read(member).decode("ascii")
            rows=re.findall(r"Len\s*=\s*(\d+)\s+Msg\s*=\s*([0-9a-fA-F]+)\s+MD\s*=\s*([0-9a-fA-F]+)",body)
            for length in wanted:
                actual=[(message,digest) for bits,message,digest in rows if int(bits)==length]
                if len(actual)!=1: raise ValueError("NIST selection is absent/ambiguous")
                message=bytes.fromhex(actual[0][0])[:length//8]
                oracle=getattr(hashlib,"sha"+str(mode))(message).hexdigest()
                if len(message)*8!=length or oracle!=actual[0][1].lower():
                    raise ValueError("NIST record differs from the independent software oracle")
                selected[mode,length]={"message":message,"expected":oracle,"member":member,"Len":length}
    records=[]
    for length in wanted:
        for mode in (256,224): records.append((mode,selected[mode,length]))
    return records,{"archive":bound(archive),"url":"https://csrc.nist.gov/CSRC/media/Projects/Cryptographic-Algorithm-Validation-Program/documents/shs/shabytetestvectors.zip",
                    "selected":[{"mode":mode,"member":row["member"],"Len":row["Len"]} for mode,row in records]}


def build_manifest(root):
    root=Path(root).resolve();nine,nine_ref=upstream_nine_block(root)
    cases=[];schedule=random.Random(20261023)
    def add(name,message,mode,kind,**fields):
        blocks=padded_blocks(message)
        fixed_gap=0 if kind=="known_answer" else None
        cases.append({"index":len(cases),"id":name+"_sha"+str(mode),"mode":mode,"kind":kind,
            "message_hex":message.hex(),"length_bytes":len(message),"blocks":blocks,
            "expected_digest":getattr(hashlib,"sha"+str(mode))(message).hexdigest(),
            "idle_gaps":[fixed_gap if fixed_gap is not None else schedule.randrange(6) for _ in blocks],
            "idle_schedule":"fixed_zero" if fixed_gap is not None else "seeded_20261023","reset_kind":0,**fields})
    known=(("empty",b""),("abc",b"abc"),("standard56",b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"),("source_nine_block",nine))
    for name,message in known:
        for mode in (256,224):add("known_"+name,message,mode,"known_answer")
    for length in LENGTHS:
        for pattern in ("zeros","ff","increasing"):
            message=(b"\0"*length if pattern=="zeros" else b"\xff"*length if pattern=="ff" else bytes(i%256 for i in range(length)))
            for mode in (256,224):add("padding_"+str(length)+"_"+pattern,message,mode,"padding_pattern")
    for seed in (101,211):
        rng=random.Random(seed)
        for index in range(64):
            length=rng.randrange(1025);message=bytes(rng.randrange(256) for _ in range(length))
            for mode in (256,224):add("random_"+str(seed)+"_"+str(index),message,mode,"random",vector_seed=seed)
    nist,nist_ref=nist_cases(root)
    for mode,row in nist:add("nist_short_"+str(row["Len"]),row["message"],mode,"nist",nist_member=row["member"],nist_Len=row["Len"])
    for kind,mode,code in (("idle",256,1),("mid",224,2),("after",256,3)):
        add("reset_"+kind+"_fresh_abc",b"abc",mode,"reset_restart",reset_kind=code)
    return {"schema":"sha256_public_functional_vectors_v1","protocol":PROTOCOL,"cases":cases,
        "coverage":{"message_cases":len(cases),"blocks":sum(len(v["blocks"]) for v in cases),
            "per_mode":{str(mode):sum(v["mode"]==mode for v in cases) for mode in (256,224)},
            "random_per_mode_seed":{str(mode)+"_"+str(seed):sum(v["kind"]=="random" and v["mode"]==mode and v["vector_seed"]==seed for v in cases) for mode in (256,224) for seed in (101,211)},
            "required_protocol_checks":list(PROTOCOL_CHECKS),"expected_reset_kinds":["boot","clean","idle","mid","after"]},
        "bounds":{"completion_wait_cycles_per_block":256,"accept_wait_cycles":16,"message_cycles":10000,"suite_wall_seconds":600,"max_bytes":1024},
        "oracle":{"implementation":"Python hashlib on original message bytes","python":sys.version,"platform":platform.platform(),
            "openssl":ssl.OPENSSL_VERSION,"sha256_type":str(type(hashlib.sha256())),"sha224_type":str(type(hashlib.sha224()))},
        "sources":{name:bound(root/name) for name in RTL},"upstream_nine_block":nine_ref,"nist":nist_ref,
        "assumptions":{"clock_period_ns":10,"reset":"external active-low asynchronous assertion; five clocks; falling-edge release",
            "ports_only":True,"sha224_eighth_word":"recorded, not algorithm-oracle checked; required full-top preservation scope",
            "idle_schedule_seed":20261023,"fixed_idle_gaps":"zero cycles for known-answer cases; additional reset-related waits are explicit in harness",
            "claim":"bounded tested algorithm/interface behavior; not formal or at-speed validation"}}


def write_vector_file(path,manifest):
    lines=[str(len(manifest["cases"]))]
    for case in manifest["cases"]:
        expected=case["expected_digest"]+("00000000" if case["mode"]==224 else "")
        lines.append(f'{case["index"]} {case["mode"]} {case["reset_kind"]} {len(case["blocks"])} {expected}')
        lines.extend(block+" "+str(gap) for block,gap in zip(case["blocks"],case["idle_gaps"]))
    lines.append("END "+str(len(manifest["cases"])))
    Path(path).write_text("\n".join(lines)+"\n",encoding="ascii")


def prepare(root,output,simulator=None):
    """Return immutable prepared argv; caller supplies supervision/accounting."""
    root,output=Path(root).resolve(),Path(output).resolve()
    output.mkdir(parents=True,exist_ok=False)
    manifest=build_manifest(root);positive=dump(output/"vectors.json",manifest)
    write_vector_file(output/"vectors.txt",manifest)
    negative=copy.deepcopy(manifest);index=next(v["index"] for v in negative["cases"] if v["id"]=="known_abc_sha256")
    old=negative["cases"][index]["expected_digest"]
    negative["cases"][index]["expected_digest"]=(int(old,16)^(1<<255)).to_bytes(32,"big").hex()
    negative["negative_control"]={"kind":"one_corrupted_expected_digest_bit","parent":bound(positive),"case_index":index,
        "case_id":negative["cases"][index]["id"],"bit":255,"original_expected_digest":old}
    dump(output/"negative_vectors.json",negative);write_vector_file(output/"negative_vectors.txt",negative)
    result={"schema":"sha256_public_functional_preparation_v1","status":"prepared_not_executed","root":str(root),
        "manifest":bound(positive),"vector_file":bound(output/"vectors.txt"),"negative_manifest":bound(output/"negative_vectors.json"),
        "negative_vector_file":bound(output/"negative_vectors.txt"),"harness":bound(root/"verification/tb_sha256_public.sv"),
        "implementation":bound(Path(__file__)),"rtl":manifest["sources"],"simulator":simulator,
        "max_wall_seconds":600,"max_allocated_cores":8,"concurrent_native_jobs":1}
    if simulator:
        executable=simulator["executable"];family=simulator["family"];sources=[str(root/name) for name in RTL]+[result["harness"]["path"]]
        if family=="verilator":
            binary=output/"obj/Vtb_sha256_public"
            result["build_argv"]=[executable,"--binary","--timing","-Wno-fatal","--top-module","tb_sha256_public",
                "--Mdir",str(output/"obj"),"-j","8","-CFLAGS","-O0",*sources]
            result["positive_argv"]=[str(binary),"+vectors="+str(output/"vectors.txt")]
            result["negative_argv"]=[str(binary),"+vectors="+str(output/"negative_vectors.txt")]
        elif family=="icarus":
            binary=output/"rtl.vvp"
            result["build_argv"]=[executable,"-g2012","-s","tb_sha256_public","-o",str(binary),*sources]
            result["positive_argv"]=[simulator["vvp"],str(binary),"+vectors="+str(output/"vectors.txt")]
            result["negative_argv"]=[simulator["vvp"],str(binary),"+vectors="+str(output/"negative_vectors.txt")]
        else: raise ValueError("Unqualified simulator family")
    dump(output/"prepared.json",result)
    return result


def bind_build(prepared,execution):
    """Bind the actual shared executable after a normally completed build."""
    prepared=copy.deepcopy(json.loads(Path(prepared).read_text()) if not isinstance(prepared,dict) else prepared)
    if (execution.get("execution_status")!="completed" or execution.get("exit_code")!=0
            or execution.get("argv")!=prepared["build_argv"]):
        raise ValueError("The actual functional build did not complete with the prepared argv")
    binary=prepared["positive_argv"][0 if prepared["simulator"]["family"]=="verilator" else 1]
    prepared.update(status="built_not_executed",binary=bound(binary),build_execution=execution)
    return prepared


def _verify_ref(reference,mappings=None):
    value=reference["path"].replace("\\","/")
    for source,target in sorted((mappings or {}).items(),key=lambda row:len(row[0]),reverse=True):
        source=source.replace("\\","/").rstrip("/")
        if value==source or value.startswith(source+"/"):
            value=str(Path(target)/value[len(source):].lstrip("/"));break
    path=Path(value)
    if not path.is_file() or sha(path)!=reference["sha256"]: raise ValueError("Functional input bytes changed: "+str(path))
    return path


def parse_receipt(log,prepared,execution,*,negative=False,path_mappings=None):
    """Parse complete identities and mandatory records, preserving real failure."""
    prepared=json.loads(Path(prepared).read_text()) if not isinstance(prepared,dict) else prepared
    result={"schema":"sha256_public_functional_receipt_v1","status":"invalid","evidence_status":"invalid",
        "functional_status":"unverified","negative_control":negative,"execution":execution,"diagnostics":[],
        "claim":"tested RTL algorithm/interface only; no synthesis preservation claim"}
    try:
        tool=prepared.get("simulator")
        if not tool or tool.get("family") not in ("verilator","icarus") or not tool.get("version") or not tool.get("inputs"):
            raise ValueError("Actual simulator identity is unresolved")
        result.update(tool=tool,evidence_kind="software_fixture" if tool.get("software_fixture") else "native_rtl_simulation")
        if not tool.get("software_fixture"):
            _verify_ref(prepared["binary"],path_mappings)
            build=prepared["build_execution"]
            if (build.get("execution_status")!="completed" or build.get("exit_code")!=0
                    or build.get("argv")!=prepared["build_argv"]
                    or execution.get("argv")!=prepared["negative_argv" if negative else "positive_argv"]):
                raise ValueError("Actual build/run argv differs from the bound preparation")
        manifest_path=_verify_ref(prepared["negative_manifest" if negative else "manifest"],path_mappings)
        manifest=json.loads(manifest_path.read_text())
        for reference in [prepared["harness"],prepared["implementation"],*prepared["rtl"].values(),
                prepared["negative_vector_file" if negative else "vector_file"]]: _verify_ref(reference,path_mappings)
        if prepared.get("simulator") and prepared["simulator"].get("inputs"):
            for reference in prepared["simulator"]["inputs"]:_verify_ref(reference,path_mappings)
        _verify_ref(manifest["nist"]["archive"],path_mappings)
        _verify_ref(manifest["upstream_nine_block"]["source"],path_mappings)
        cases=manifest["cases"];text=Path(log).read_text(errors="strict")
        result.update(log=bound(log),manifest=bound(manifest_path),prepared_inputs=prepared,
                      expected_cases=len(cases),expected_blocks=manifest["coverage"]["blocks"])
        records=[line for line in text.splitlines() if line.startswith("SHA_FUNC_")]
        known=("SHA_FUNC_BEGIN ","SHA_FUNC_CASE_BEGIN ","SHA_FUNC_CASE ","SHA_FUNC_BLOCK ","SHA_FUNC_PROTOCOL ","SHA_FUNC_RESET ","SHA_FUNC_RESET_ABORT ","SHA_FUNC_FAIL ","SHA_FUNC_DONE ")
        if any(not line.startswith(known) for line in records):raise ValueError("Unparsed mandatory functional record")
        grammars=(r"SHA_FUNC_BEGIN cases=\d+",r"SHA_FUNC_CASE_BEGIN index=\d+ mode=(?:224|256) blocks=\d+",
            r"SHA_FUNC_CASE index=\d+ mode=(?:224|256) blocks=\d+ digest=[0-9a-fA-F]{64} cycles=\d+",
            r"SHA_FUNC_BLOCK case=\d+ index=\d+ accepted=1 wait_cycles=\d+",r"SHA_FUNC_PROTOCOL name=\w+",
            r"SHA_FUNC_RESET kind=\w+",r"SHA_FUNC_RESET_ABORT case=\d+ accepted=1",
            r"SHA_FUNC_FAIL code=\w+ case=-?\d+(?: .*)?",
            r"SHA_FUNC_DONE cases=\d+ blocks=\d+ protocol=\d+ mismatches=0 cycles=\d+")
        if any(not any(re.fullmatch(pattern,line) for pattern in grammars) for line in records):
            raise ValueError("Malformed mandatory functional record")
        begins=re.findall(r"(?m)^SHA_FUNC_BEGIN cases=(\d+)$",text)
        if begins!=[str(len(cases))]:raise ValueError("Missing/duplicate/wrong suite BEGIN")
        starts=re.findall(r"(?m)^SHA_FUNC_CASE_BEGIN index=(\d+) mode=(224|256) blocks=(\d+)$",text)
        completed=re.findall(r"(?m)^SHA_FUNC_CASE index=(\d+) mode=(224|256) blocks=(\d+) digest=([0-9a-fA-F]{64}) cycles=(\d+)$",text)
        fails=re.findall(r"(?m)^SHA_FUNC_FAIL code=(\w+) case=(-?\d+)(?: (.*))?$",text)
        for index,mode,nblocks,digest,cycles in completed:
            index=int(index)
            if not 0<=index<len(cases):raise ValueError("Unknown executed case")
            case=cases[index];observed=digest[:56] if case["mode"]==224 else digest
            if int(mode)!=case["mode"] or int(nblocks)!=len(case["blocks"]) or observed.lower()!=case["expected_digest"]:
                raise ValueError("Executed digest/case metadata differs from its oracle")
            if not 0<int(cycles)<=manifest["bounds"]["message_cycles"]:raise ValueError("Message completion exceeds frozen bound")
        result["executed_case_indices"]=[int(v[0]) for v in completed]
        if negative:
            control=manifest["negative_control"];parent=json.loads(_verify_ref(control["parent"],path_mappings).read_text())
            changed=copy.deepcopy(manifest);changed.pop("negative_control")
            changed["cases"][control["case_index"]]["expected_digest"]=control["original_expected_digest"]
            if changed!=parent:raise ValueError("Negative vector copy changes more than its declared answer bit")
            expected=parent["cases"][control["case_index"]]["expected_digest"]
            wrong=manifest["cases"][control["case_index"]]["expected_digest"]
            if int(expected,16)^int(wrong,16)!=1<<255:raise ValueError("Negative answer mutation is not the declared bit")
            index=control["case_index"]
            detail=re.fullmatch(r"word=(\d+) expected=([0-9a-fA-F]{8}) observed=([0-9a-fA-F]{8})",fails[0][2]) if len(fails)==1 else None
            if (len(fails)!=1 or fails[0][0]!="digest" or int(fails[0][1])!=index
                    or result["executed_case_indices"]!=list(range(index)) or "SHA_FUNC_DONE " in text
                    or starts!=[(str(v["index"]),str(v["mode"]),str(len(v["blocks"]))) for v in cases[:index+1]]
                    or execution.get("exit_code") in (None,0) or execution.get("execution_status") not in ("tool_error","completed")
                    or detail is None or detail[1]!="0" or detail[2].lower()!=wrong[:8] or detail[3].lower()!=expected[:8]
                    or execution.get("elapsed_seconds") is None or not 0<=execution["elapsed_seconds"]<=600):
                raise ValueError("The corrupted answer did not produce its actual intended mismatch")
            result.update(status="negative_control_detected",evidence_status="valid",functional_status="expected_mismatch",
                mismatch={"case_index":index,"case_id":control["case_id"],"native_record":fails[0]})
            return result
        if fails:
            result["functional_status"]="mismatch" if any(row[0]=="digest" for row in fails) else "unverified"
            raise ValueError("Functional mismatch/watchdog record: "+str(fails))
        expected_starts=[(str(v["index"]),str(v["mode"]),str(len(v["blocks"]))) for v in cases]
        if starts!=expected_starts or result["executed_case_indices"]!=list(range(len(cases))):raise ValueError("Skipped/reordered/duplicate or missing mandatory cases")
        blocks=re.findall(r"(?m)^SHA_FUNC_BLOCK case=(\d+) index=(\d+) accepted=1 wait_cycles=(\d+)$",text)
        if [(int(a),int(b)) for a,b,_ in blocks]!=[(v["index"],i) for v in cases for i in range(len(v["blocks"]))]:raise ValueError("Incomplete/duplicate command-acceptance and block coverage")
        if any(not 0<int(wait)<=256 for _,_,wait in blocks):raise ValueError("Block wait bound differs")
        checks=re.findall(r"(?m)^SHA_FUNC_PROTOCOL name=(\w+)$",text)
        if len(checks)!=len(set(checks)) or set(checks)!=set(PROTOCOL_CHECKS):raise ValueError("Incomplete/duplicate protocol coverage")
        resets=re.findall(r"(?m)^SHA_FUNC_RESET kind=(\w+)$",text)
        if resets!=manifest["coverage"]["expected_reset_kinds"]:raise ValueError("Missing/reordered reset/restart coverage")
        aborts=re.findall(r"(?m)^SHA_FUNC_RESET_ABORT case=(\d+) accepted=1$",text)
        if aborts!=[str(next(v["index"] for v in cases if v["reset_kind"]==2))]:raise ValueError("Missing actual busy-reset acceptance")
        done=re.findall(r"(?m)^SHA_FUNC_DONE cases=(\d+) blocks=(\d+) protocol=(\d+) mismatches=0 cycles=(\d+)$",text)
        if len(done)!=1 or tuple(map(int,done[0][:3]))!=(len(cases),manifest["coverage"]["blocks"],len(PROTOCOL_CHECKS)):
            raise ValueError("Missing or inconsistent final completion receipt")
        if execution.get("execution_status")!="completed" or execution.get("exit_code")!=0:raise ValueError("Native process did not complete normally")
        if execution.get("elapsed_seconds") is None or not 0<=execution["elapsed_seconds"]<=600:raise ValueError("Central suite wall bound is missing/exceeded")
        if re.search(r"(?mi)^.*(?:%Error|\*F,|\*E,|\$fatal|FATAL:).*$",text):raise ValueError("Native fatal/tool-error text in a purported positive suite")
        result.update(status="passed",evidence_status="valid",functional_status="pass",executed_blocks=len(blocks),
            protocol_checks=checks,reset_kinds=resets,cycles=int(done[0][3]),sha224_extra_words=[{"case_index":int(v[0]),"word7":v[3][56:]} for v in completed if v[1]=="224"])
    except (ValueError,OSError,KeyError,TypeError) as error:result["diagnostics"].append(str(error))
    return result


def verify_receipt(path,*,path_mappings=None,expected_bindings=None,allow_software_fixture=False):
    receipt=json.loads(Path(path).read_text())
    actual=parse_receipt(_verify_ref(receipt["log"],path_mappings),receipt["prepared_inputs"],receipt["execution"],
        negative=receipt["negative_control"],path_mappings=path_mappings)
    if actual["status"]!=receipt["status"] or actual["evidence_status"]!="valid":raise ValueError("Stored functional receipt is not independently reproducible")
    if actual.get("evidence_kind")!="native_rtl_simulation" and not allow_software_fixture:
        raise ValueError("Software fixtures cannot qualify native functional admission")
    if expected_bindings:
        for key,value in expected_bindings.items():
            if actual["prepared_inputs"].get(key)!=value:raise ValueError("Functional receipt differs from required frozen "+key)
    return actual


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("prepare");p.add_argument("--root",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--simulator-family",choices=("verilator","icarus"));p.add_argument("--simulator-executable");p.add_argument("--simulator-version");p.add_argument("--vvp")
    p=sub.add_parser("parse");p.add_argument("--prepared",type=Path,required=True);p.add_argument("--log",type=Path,required=True);p.add_argument("--execution",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--negative",action="store_true")
    args=parser.parse_args(argv)
    if args.command=="prepare":
        simulator=None
        if args.simulator_family:
            if not args.simulator_executable or not args.simulator_version:parser.error("Actual simulator executable/version are required")
            simulator={"family":args.simulator_family,"executable":args.simulator_executable,"version":args.simulator_version,
                       "inputs":[bound(args.simulator_executable)]}
            simulator["environment"]={key:os.environ[key] for key in ("VERILATOR_ROOT","VERILATOR_BIN","CXX","CC","MAKEFLAGS") if key in os.environ}
            if os.environ.get("VERILATOR_BIN"):
                simulator["inputs"].append(bound(os.environ["VERILATOR_BIN"]))
            if os.environ.get("VERILATOR_ROOT"):
                runtime=Path(os.environ["VERILATOR_ROOT"])/"include"
                for name in ("verilated.h","verilated.cpp","verilated_timing.h","verilated_timing.cpp",
                    "verilated_threads.h","verilated_threads.cpp","verilated_types.h","verilated_funcs.h",
                    "verilated_imp.h","verilated_syms.h","verilated_config.h","verilatedos.h","verilated_std.sv"):
                    if (runtime/name).is_file():simulator["inputs"].append(bound(runtime/name))
            if args.vvp:simulator.update(vvp=args.vvp,inputs=[*simulator["inputs"],bound(args.vvp)])
        result=prepare(args.root,args.output,simulator)
    else:
        result=parse_receipt(args.log,args.prepared,json.loads(args.execution.read_text()),negative=args.negative);dump(args.output,result)
    print(json.dumps({key:result.get(key) for key in ("status","evidence_status","functional_status","diagnostics")}))
    return 0 if result["status"] in ("prepared_not_executed","passed","negative_control_detected") else 1


if __name__=="__main__":raise SystemExit(main())
