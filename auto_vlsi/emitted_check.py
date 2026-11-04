"""C0 on the actual emitted target leaf, including all byte-lane bindings."""
from __future__ import annotations
from dataclasses import replace
from pathlib import Path
import re
import time
import pyslang as sl
from pyslang import ast as a
from .aes_functions import FUNCTION_HASHES
from .common import ContractError, check_ref, durable_bytes, file_ref, identity, read_json, sha256, write_json
from .combinational import certify_combinational
from .contracts import DesignSpec
from .frontend import ElaboratedDesign, constant_int
from .leaf_check import _run


def _renamed_module(path, old_name, new_name):
    tree = sl.syntax.SyntaxTree.fromFile(str(path))
    modules = []
    def visit(n):
        if isinstance(n, sl.syntax.ModuleDeclarationSyntax) and n.header.name.valueText == old_name:
            modules.append(n)
    tree.root.visit(visit)
    if len(modules) != 1:
        raise ContractError("Exactly one bound original/candidate leaf definition is required")
    node = modules[0]
    raw = Path(path).read_bytes()
    start, end = node.sourceRange.start.offset, node.sourceRange.end.offset
    offset = node.header.name.location.offset
    original = old_name.encode()
    if raw[offset:offset+len(original)] != original:
        raise ContractError("Leaf declaration token does not bind original source bytes")
    return raw[start:offset]+new_name.encode()+raw[offset+len(original):end]+b"\n"


def _interface(design, region):
    if design.ports() != region["interface"]:
        raise ContractError("Actual emitted leaf interface changed")
    inputs = [p for p in design.top.body.portList if p.direction == a.ArgumentDirection.In]
    outputs = [p for p in design.top.body.portList if p.direction == a.ArgumentDirection.Out]
    if len(inputs) != 1 or len(outputs) != 1 or inputs[0].type.bitWidth != 8*len(region["sites"]):
        raise ContractError("Leaf byte-domain interface is not complete")
    if any(p.type.isSigned for p in inputs+outputs):
        raise ContractError("Signed byte-vector leaf interface is unsupported")
    return inputs[0], outputs[0]


def validate_emitted_bindings(design, region, entry):
    """Prove direct byte separability from the actual elaborated connections."""
    input_port, output_port = _interface(design, region)
    purity = certify_combinational(design)
    if entry["identity"]:
        actual = design.inventory()["regions"]
        if len(actual) != 1 or actual[0]["function_hash"] != region["function_hash"]:
            raise ContractError("Identity leaf no longer implements the original function")
        pairs = [(s["input_bits"], s["output_bits"]) for s in actual[0]["sites"]]
    else:
        pairs = []
        for child in design.top.body:
            if not isinstance(child, a.InstanceSymbol):
                continue
            if child.definition.name != entry["module"] or child.body.parameters:
                raise ContractError("Unexpected provider or parameter binding at an emitted leaf use")
            connections = {c.port.name: c.expression for c in child.portConnections}
            if set(connections) != {"data_i", "data_o"}:
                raise ContractError("Actual emitted byte interface differs")
            source, target = connections["data_i"], connections["data_o"]
            target = target.left if isinstance(target, a.AssignmentExpression) else target
            if not isinstance(source, a.RangeSelectExpression) or not isinstance(target, a.RangeSelectExpression):
                raise ContractError("Byte use is not a direct input/output range")
            if (source.value.getSymbolReference() != input_port.internalSymbol or
                target.value.getSymbolReference() != output_port.internalSymbol or
                source.type.bitWidth != 8 or target.type.bitWidth != 8 or source.type.isSigned):
                raise ContractError("Emitted byte use crosses an unrelated signal or width")
            pairs.append(([constant_int(source.left), constant_int(source.right)],
                          [constant_int(target.left), constant_int(target.right)]))
        for member in design.top.body:
            if isinstance(member, a.ContinuousAssignSymbol):
                symbol = member.assignment.left.getSymbolReference()
                if symbol == output_port.internalSymbol:
                    raise ContractError("An unrelated driver bypasses the chosen byte implementation")
    expected = [(s["input_bits"], s["output_bits"]) for s in region["sites"]]
    if sorted(pairs) != sorted(expected):
        raise ContractError("Missing, swapped, repeated or altered byte-lane bindings")
    return {"pure_combinational": purity, "byte_separable": True,
            "actual_typed_bindings": [{"input_bits": i, "output_bits": o} for i, o in sorted(pairs)]}


def target_testbench(width, lanes, input_name, output_name):
    """One deterministic harness shared by production and independent replay."""
    if width != 8*lanes or not all(re.fullmatch(r"[A-Za-z_][\w$]*", n) for n in (input_name, output_name)):
        raise ContractError("Invalid target byte-domain testbench contract")
    return f"""module av_target_leaf_check;
reg [{width-1}:0] word_i;
wire [{width-1}:0] original_word, candidate_word;
integer lane, value;
av_c0_original golden(.{input_name}(word_i), .{output_name}(original_word));
av_c0_candidate revised(.{input_name}(word_i), .{output_name}(candidate_word));
initial begin
 for(lane=0;lane<{lanes};lane=lane+1) begin
  for(value=0;value<256;value=value+1) begin
   word_i = {width}'h5aa59669;
   word_i[lane*8 +: 8] = value;
   #1;
   if ((^original_word === 1'bx) || (^candidate_word === 1'bx) || original_word !== candidate_word) begin
    $display("AV_TARGET_MISMATCH %0d %0d %h %h",lane,value,original_word,candidate_word);
    $fatal(1,"actual emitted target leaf mismatch or unknown output");
   end
   $display("AV_TARGET_VECTOR %0d %0d",lane,value);
  end
 end
 $display("AV_TARGET_COMPLETE {lanes*256}");
 $finish;
end
endmodule
""".encode()


def check_emitted_target(original_root, original_spec, original_inventory, candidate_root,
                         candidate, catalog, directory, compiler, *, campaign_id, deadline=None):
    """Compare actual original and actual emitted HDL; never substitute an oracle.

    The complete 32-bit domain is discharged by typed separability plus complete
    byte checks. This does not discharge the target's sequential C1 obligation.
    """
    if original_spec.defines or original_spec.parameters or original_spec.include_dirs:
        raise ContractError("Target C0 preprocessing profile is not qualified for these options")
    root, original_root, candidate_root = Path(directory).resolve(), Path(original_root).resolve(), Path(candidate_root).resolve()
    root.mkdir(parents=True, exist_ok=False)
    by_id = {e["implementation_id"]: e for e in catalog["entries"]}
    for ref in original_inventory["source_manifest"]["files"]:
        check_ref(original_root, ref)
    for ref in candidate["source_manifest"]["files"]:
        check_ref(candidate_root, ref)
    chosen = {"forward": by_id[candidate["forward_id"]], "inverse": by_id[candidate["inverse_id"]]}
    helpers = [p for p in candidate["design_spec"]["sources"] if p not in original_spec.sources]
    expected_helpers = {r["sha256"] for e in chosen.values() for r in e["sources"]}
    actual_helpers = [sha256(candidate_root/p) for p in helpers]
    if len(actual_helpers) != len(set(actual_helpers)) or set(actual_helpers) != expected_helpers:
        raise ContractError("Actual helper sources differ from the frozen selected catalog entries")
    checks = []
    seen = set()
    for region in original_inventory["regions"]:
        direction = next((d for d, h in FUNCTION_HASHES.items() if h == region["function_hash"]), None)
        if direction is None:
            continue
        leaf_path = region["sites"][0]["assignment"]["path"]
        key = (leaf_path, direction)
        if key in seen:
            continue
        seen.add(key)
        sub = root/direction
        sub.mkdir()
        candidate_sources = tuple(helpers+[leaf_path])
        actual = ElaboratedDesign(candidate_root, replace(original_spec, top=region["definition"], sources=candidate_sources))
        binding = validate_emitted_bindings(actual, region, chosen[direction])
        reference = ElaboratedDesign(original_root, replace(original_spec, top=region["definition"], sources=(leaf_path,)))
        _interface(reference, region)
        certify_combinational(reference)
        ports = region["interface"]
        input_name = next(p["name"] for p in ports if p["direction"] == "in")
        output_name = next(p["name"] for p in ports if p["direction"] == "out")
        if not all(re.fullmatch(r"[A-Za-z_][\w$]*", n) for n in (input_name, output_name)):
            raise ContractError("Unsupported leaf port spelling")
        width, lanes = next(p["width"] for p in ports if p["direction"] == "in"), len(region["sites"])
        durable_bytes(sub/"original_leaf.v", _renamed_module(original_root/leaf_path, region["definition"], "av_c0_original"))
        durable_bytes(sub/"candidate_leaf.v", _renamed_module(candidate_root/leaf_path, region["definition"], "av_c0_candidate"))
        durable_bytes(sub/"tb.sv", target_testbench(width, lanes, input_name, output_name))
        sources = [candidate_root/p for p in helpers]+[sub/"original_leaf.v", sub/"candidate_leaf.v", sub/"tb.sv"]
        before = [file_ref(p) for p in sources]
        args = [compiler.executable]+(["-B", compiler.ivl_root] if compiler.ivl_root else [])
        args += ["-g2012", "-s", "av_target_leaf_check", "-o", str(sub/"sim.vvp")]+[str(p) for p in sources]
        remaining = lambda: max(.01, min(120, deadline-time.time())) if deadline else 120
        compile_run = _run(args, sub, "compile", remaining())
        simulation = _run([compiler.vvp, str(sub/"sim.vvp")], sub, "simulation", remaining()) if compile_run["exit_code"] == 0 else None
        text = (sub/"simulation.log").read_text() if simulation else ""
        observed = [(int(x), int(y)) for x, y in re.findall(r"(?m)^AV_TARGET_VECTOR (\d+) (\d+)$", text)]
        expected = [(lane, v) for lane in range(lanes) for v in range(256)]
        good = bool(simulation and simulation["exit_code"] == 0 and observed == expected and
                    text.count(f"AV_TARGET_COMPLETE {lanes*256}\n") == 1 and before == [file_ref(p) for p in sources])
        record = {"direction": direction, "leaf_path": leaf_path, "binding": binding,
                  "status": "LEAF_CHECK_PASS" if good else "LEAF_CHECK_FAIL", "sources": before,
                  "compile": compile_run, "simulation": simulation, "covered_lane_byte_pairs": len(observed),
                  "unique_lane_byte_pairs": len(set(observed)), "expected_lane_byte_pairs": len(expected)}
        write_json(sub/"receipt.json", record)
        checks.append(record)
    if not checks and all(e["identity"] for e in chosen.values()):
        status = "NOT_APPLICABLE_IDENTITY_ONLY"
    elif not checks or any(check["status"] != "LEAF_CHECK_PASS" for check in checks):
        status = "LEAF_CHECK_FAIL"
    else:
        status = "LEAF_CHECK_PASS"
    for ref in candidate["source_manifest"]["files"]:
        check_ref(candidate_root, ref)
    for ref in original_inventory["source_manifest"]["files"]:
        check_ref(original_root, ref)
    if deadline is not None and time.time() > deadline:
        status = "LEAF_CHECK_LATE"
    result = {"schema_version": "auto_vlsi.target_c0.v1", "campaign_id": campaign_id, "status": status,
              "original_source_sha256": original_inventory["source_manifest"]["sha256"],
              "candidate_source_sha256": candidate["source_manifest"]["sha256"],
              "checks": checks, "compiler": compiler.fingerprint(), "checker_sha256": sha256(__file__),
              "scope": "actual emitted leaf binary functions with typed byte separability; not sequential full-top C1"}
    write_json(root/"receipt.json", result)
    return result


def consume_target_c0(path, *, campaign_id, original_root, original_spec, original_inventory,
                      candidate_root, candidate, catalog, compiler, started_utc, deadline_utc):
    """Reparse retained actual-HDL vectors and rebuild the harness and bindings.

    This executes no simulation and never treats the producer's PASS flag as
    evidence. The qualified native stage receipt is validated by the caller.
    """
    path = Path(path).resolve()
    root, original_root, candidate_root = path.parent, Path(original_root).resolve(), Path(candidate_root).resolve()
    receipt = read_json(path)
    if (receipt["campaign_id"] != campaign_id or receipt["checker_sha256"] != sha256(__file__) or
            receipt["original_source_sha256"] != original_inventory["source_manifest"]["sha256"] or
            receipt["candidate_source_sha256"] != candidate["source_manifest"]["sha256"] or
            receipt["compiler"] != compiler.fingerprint()):
        raise ContractError("Target C0 context/source/compiler/checker binding changed")
    by_id = {e["implementation_id"]: e for e in catalog["entries"]}
    chosen = {"forward": by_id[candidate["forward_id"]], "inverse": by_id[candidate["inverse_id"]]}
    helpers = [p for p in candidate["design_spec"]["sources"] if p not in original_spec.sources]
    expected_helpers = {r["sha256"] for e in chosen.values() for r in e["sources"]}
    actual_helpers = [sha256(candidate_root/p) for p in helpers]
    if len(actual_helpers) != len(set(actual_helpers)) or set(actual_helpers) != expected_helpers:
        raise ContractError("Target C0 helper sources do not match the chosen library entries")
    checks, seen = [], set()
    for region in original_inventory["regions"]:
        direction = next((d for d, h in FUNCTION_HASHES.items() if h == region["function_hash"]), None)
        if direction is None:
            continue
        leaf_path = region["sites"][0]["assignment"]["path"]
        if (leaf_path, direction) in seen:
            continue
        seen.add((leaf_path, direction))
        sub = root/direction
        record = read_json(sub/"receipt.json")
        actual = ElaboratedDesign(candidate_root, replace(original_spec, top=region["definition"], sources=tuple(helpers+[leaf_path])))
        binding = validate_emitted_bindings(actual, region, chosen[direction])
        reference = ElaboratedDesign(original_root, replace(original_spec, top=region["definition"], sources=(leaf_path,)))
        _interface(reference, region)
        certify_combinational(reference)
        inputs = [p for p in region["interface"] if p["direction"] == "in"]
        outputs = [p for p in region["interface"] if p["direction"] == "out"]
        width, lanes = inputs[0]["width"], len(region["sites"])
        expected_bytes = {"original_leaf.v": _renamed_module(original_root/leaf_path, region["definition"], "av_c0_original"),
            "candidate_leaf.v": _renamed_module(candidate_root/leaf_path, region["definition"], "av_c0_candidate"),
            "tb.sv": target_testbench(width, lanes, inputs[0]["name"], outputs[0]["name"])}
        for name, raw in expected_bytes.items():
            if (sub/name).read_bytes() != raw:
                raise ContractError("Target C0 retained harness/leaf bytes differ from independent derivation")
        sources = [candidate_root/p for p in helpers]+[sub/"original_leaf.v", sub/"candidate_leaf.v", sub/"tb.sv"]
        if record["sources"] != [file_ref(p) for p in sources] or record["binding"] != binding:
            raise ContractError("Target C0 source set or typed lane bindings changed")
        args = [compiler.executable]+(["-B", compiler.ivl_root] if compiler.ivl_root else [])
        args += ["-g2012", "-s", "av_target_leaf_check", "-o", str(sub/"sim.vvp")]+[str(p) for p in sources]
        for run, argv, name in ((record["compile"], args, "compile"),
                                (record["simulation"], [compiler.vvp, str(sub/"sim.vvp")], "simulation")):
            if (not run or run["argv"] != argv or run["exit_code"] != 0 or run["timeout"] or
                    run["log"] != file_ref(sub/(name+".log")) or
                    not started_utc <= run["started_utc"] <= run["ended_utc"] <= deadline_utc):
                raise ContractError("Target C0 execution/log/timing is incomplete or belongs to another context")
        text = (sub/"simulation.log").read_text()
        observed = [(int(x), int(y)) for x, y in re.findall(r"(?m)^AV_TARGET_VECTOR (\d+) (\d+)$", text)]
        expected = [(lane, v) for lane in range(lanes) for v in range(256)]
        if (observed != expected or text.count(f"AV_TARGET_COMPLETE {lanes*256}\n") != 1 or
                "AV_TARGET_MISMATCH" in text or record["status"] != "LEAF_CHECK_PASS" or
                any(record[k] != len(expected) for k in ("covered_lane_byte_pairs", "unique_lane_byte_pairs", "expected_lane_byte_pairs"))):
            raise ContractError("Target C0 actual vector coverage or completion is incomplete")
        checks.append(record)
    expected_status = "LEAF_CHECK_PASS" if checks else "NOT_APPLICABLE_IDENTITY_ONLY"
    if (not checks and not all(e["identity"] for e in chosen.values())) or receipt["status"] != expected_status or receipt["checks"] != checks:
        raise ContractError("Target C0 scope/closure is incomplete")
    return {"status": expected_status, "coverage_complete": True, "campaign_id": campaign_id,
            "raw_receipt": file_ref(path), "checker_sha256": sha256(__file__),
            "scope": receipt["scope"], "directions": len(checks),
            "covered_lane_byte_pairs": sum(c["covered_lane_byte_pairs"] for c in checks)}
