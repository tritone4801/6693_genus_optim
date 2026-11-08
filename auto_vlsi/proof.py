"""Generic complete C1/C2 binding around the qualified full-top parser.

The reused parser's historical wire labels do not select the design: explicit
source, top, output inventory, model, tool and script hashes do.
"""
from __future__ import annotations
from pathlib import Path
import re
import time
from R9.native.scientific import preservation_merge as flat
from .common import ContractError, file_ref, identity, read_json, sha256, write_json, durable_bytes
from .proof_diagnostics import classify


def _quote(value):
    value = str(value).replace("\\", "/")
    if any(c in value for c in ("{", "}", "\r", "\n")):
        raise ContractError("Unsafe native literal path")
    return "{" + value + "}"


def full_output_bits(inventory):
    result = []
    for port in inventory["ports"]:
        if port["direction"] == "out":
            result += [port["name"]] if port["width"] == 1 else [f"{port['name']}[{b}]" for b in range(port["width"]-1, -1, -1)]
    if not result or len(set(result)) != len(result):
        raise ContractError("Expected complete, nonempty observable output inventory")
    return result


def semantic_proof_key(kind, original_elaboration, candidate_elaboration, contract, profile, *, netlist_ref=None):
    if kind not in ("C1", "C2") or (kind == "C2") != (netlist_ref is not None):
        raise ContractError("C1/C2 artifact roles differ")
    return identity("auto_vlsi." + kind.lower() + ".v1", {
        "original_elaboration": original_elaboration if kind == "C1" else None,
        "candidate_elaboration": candidate_elaboration, "contract": contract,
        "profile": profile, "actual_netlist": netlist_ref if kind == "C2" else None,
        "validator": file_ref(__file__)["sha256"], "full_top_validator": sha256(flat.__file__)})


def identity_c1(campaign_id, original, candidate, contract, profile, destination):
    if (original["source_manifest"] != candidate["source_manifest"] or
            original["elaboration_key"] != candidate["elaboration_key"]):
        raise ContractError("Source bytes and complete elaboration environment are not identical")
    start = time.monotonic()
    key = semantic_proof_key("C1", original["elaboration_key"], candidate["elaboration_key"], contract, profile)
    record = {"schema_version": "auto_vlsi.proof_certificate.v1", "campaign_id": campaign_id,
        "kind": "C1", "status": "PASS_IDENTITY", "cache_key": key,
        "original_elaboration": original["elaboration_key"], "candidate_elaboration": candidate["elaboration_key"],
        "original_source_sha256": original["source_manifest"]["sha256"],
        "candidate_source_sha256": candidate["source_manifest"]["sha256"],
        "contract_sha256": identity("auto_vlsi.equivalence_contract.v1", contract),
        "profile_sha256": identity("auto_vlsi.proof_profile.v1", profile), "coverage_complete": True,
        "solver_invoked": False, "cost_scope": "exact_identity_validation_not_a_measured_native_proof",
        "validation_wall_s": time.monotonic()-start}
    write_json(destination, record)
    return record


def prepare_native_proof(directory, *, campaign_id, kind, spec, golden_root, golden_sources,
                         revised_root, revised_sources, candidate_elaboration,
                         original_elaboration, original_inventory, libraries, contract, profile,
                         _verify_existing=False):
    if spec.defines or spec.include_dirs or spec.parameters or spec.compilation_unit_policy != "single_unit":
        raise ContractError("Native preprocessing/parameter profile is not yet qualified for these fields")
    if kind not in ("C1", "C2"):
        raise ContractError("Unsupported complete proof kind")
    root = Path(directory).resolve()
    if not _verify_existing:
        root.mkdir(parents=True, exist_ok=False)
    golden = [Path(golden_root).resolve()/p for p in golden_sources]
    revised = [Path(revised_root).resolve()/p for p in revised_sources]
    if not golden or not revised or (kind == "C2" and len(revised) != 1):
        raise ContractError("Complete source sets and one actual mapped netlist are required")
    libraries = [Path(p).resolve() for p in libraries]
    # The current selected ASAP7 profile is five immutable Liberty sources.
    if len(libraries) != 5 or len(set(libraries)) != 5:
        raise ContractError("Selected functional model set differs from the fixed platform")
    template = Path(__file__).parent/"native/prove_template.do"
    raw = template.read_text()
    x_model = profile["x_handling"][kind]
    allowed_x = {"C1": {"golden": "E", "revised": "E"}, "C2": {"golden": "DC", "revised": "E"}}
    if x_model != allowed_x[kind]:
        raise ContractError("Unqualified X modeling profile; revised X masking and state forcing are prohibited")
    flatten = profile['flatten_model']
    if flatten.get('dff_to_dlat_feedback') is not False or flatten.get('dff_to_dlat_zero') is not False:
        raise ContractError("Feedback/zero-clock DFF abstraction is outside the complete data-cone proof profile")
    constant = flatten.get('sequential_constant',{}).get(kind,False)
    if type(constant) is not bool or (kind=='C1' and constant):
        raise ContractError('C1 retains its original complete unnormalized sequential correspondence')
    if flatten.get('sequential_constant_x_to','NONE')!='NONE':
        raise ContractError('Sequential X-state forcing is prohibited')
    replacements = {"@NATIVE_LOG@": _quote(root/"conformal.log"), "@TOP@": _quote(spec.top),
        "@X_MODELING@": f"set_x_conversion {x_model['golden']} -golden\nset_x_conversion {x_model['revised']} -revised",
        '@SEQUENTIAL_MODELING@': 'set_flatten_model '+('-seq_constant' if constant else '-noseq_constant')+' -seq_constant_x_to NONE',
        "@READ_LIBRARIES@": "read_library " + " ".join(_quote(p) for p in libraries) + " -liberty -both",
        "@READ_GOLDEN@": "read_design " + " ".join(_quote(p) for p in golden) + " -sv09 -noelaborate -Golden",
        "@READ_REVISED@": "read_design " + " ".join(_quote(p) for p in revised) + (" -sv09" if kind == "C1" else " -verilog95") + " -noelaborate -Revised",
        "@GOLDEN_EXPORT@": _quote(root/"golden_native.v"), "@REVISED_EXPORT@": _quote(root/"revised_native.v")}
    for name, text in replacements.items():
        expected_occurrences = 2 if name == "@TOP@" else 1
        if raw.count(name) != expected_occurrences:
            raise ContractError("Proof template substitution count differs")
        raw = raw.replace(name, text)
    script = root/"proof.do"
    if _verify_existing:
        if script.read_bytes() != raw.encode():
            raise ContractError("Actual proof script differs from the frozen full-top derivation")
    else:
        durable_bytes(script, raw.encode())
    executable = profile["tool"]["executable"]
    argv = [executable, "-xl", "-nogui", "-nobanner", "-nolicwait", "-dofile", str(script), "-logfile", str(root/"cli.log")]
    # The legacy parser's positive path is generic. It validates every bound
    # file and all native comparison/coverage records, including state merges.
    legacy = {"schema": "sha256_flat_preservation_binding_v1", "policy": flat.POLICY, "role": "production",
        "top": spec.top, "golden_sources": [flat.bound(p) for p in golden],
        "netlist": flat.bound(revised[0]), "libraries": [flat.bound(p) for p in libraries],
        "template": flat.bound(template), "implementation": flat.bound(flat.__file__), "dofile": flat.bound(script),
        "argv": argv, "tool": profile["tool"], "expected_output_bits": full_output_bits(original_inventory),
        "known_constant_outputs": {}, "generated_evidence": {"golden_export": str(root/"golden_native.v"), "revised_export": str(root/"revised_native.v")}}
    # For C1 with multiple revised files, the first-file legacy field is only
    # compatibility glue. The complete ordered set is separately hashed below.
    actual_netlist = file_ref(revised[0]) if kind == "C2" else None
    key = semantic_proof_key(kind, original_elaboration, candidate_elaboration, contract, profile, netlist_ref=actual_netlist)
    binding = {"schema_version": "auto_vlsi.native_proof_binding.v1", "campaign_id": campaign_id,
        "kind": kind, "cache_key": key, "legacy_binding": legacy, "argv": argv,
        "golden_sources": [file_ref(p) for p in golden], "revised_sources": [file_ref(p) for p in revised],
        "models": [file_ref(p) for p in libraries], "script": file_ref(script), "template": file_ref(template),
        "original_elaboration": original_elaboration, "candidate_elaboration": candidate_elaboration,
        "actual_netlist": actual_netlist, "contract": contract, "profile": profile,
        "assumptions": [], "hierarchical_blackboxes": False, "unrestricted_sequential_scope": True}
    if not _verify_existing:
        write_json(root/"binding.json", binding)
    return binding


def validate_native_binding(binding_path, **expected):
    """Rebuild the whole native invocation from the controller's frozen inputs."""
    actual = read_json(binding_path)
    derived = prepare_native_proof(Path(binding_path).parent, _verify_existing=True, **expected)
    if actual != derived:
        raise ContractError("Proof binding differs from complete independent derivation")
    return derived


def sequential_constant_coverage(text, kind, profile):
    """Discharge only native SEQCONST state, never unresolved mapping or cuts.

    Conformal 21.20's summary can print both designs even with a side option.
    Cross-check both summaries against separately scoped detailed reports.
    """
    flatten = profile.get('flatten_model', {})
    if kind != 'C2' or flatten.get('sequential_constant', {}).get(kind) is not True:
        raise ContractError('Unreachable-state discharge requires the explicit C2 normalization profile')
    if flatten.get('sequential_constant_x_to') != 'NONE':
        raise ContractError('Unreachable-state discharge cannot force unknown state')
    states, inventories = {}, {}
    for side, tag in (('golden', 'G'), ('revised', 'R')):
        notmapped = flat._section(text, 'notmapped_'+side)
        if re.findall(r'(?m)^(\d+) unmapped points reported\s*$', notmapped) != ['0']:
            raise ContractError('Native unresolved mapping remains for '+side)
        report = flat._section(text, 'unreachable_'+side)
        rows = re.findall(r'(?m)^\s*\(([GR])\)\s+(\d+)\s+(\S+)\s+(\S+)\s+\(([^)]+)\)\s*$', report)
        counts = re.findall(r'(?m)^(\d+) unmapped points reported\s*$', report)
        if len(counts) != 1 or int(counts[0]) != len(rows):
            raise ContractError('Native unreachable inventory is incomplete for '+side)
        if any(r[0] != tag or r[2] not in ('DFF', 'DLAT') or r[4] != 'SEQCONST' for r in rows):
            raise ContractError('Only native sequential-constant state can be discharged')
        if len({r[1] for r in rows}) != len(rows) or len({r[3] for r in rows}) != len(rows):
            raise ContractError('Duplicate unreachable state identity')
        if rows:
            reach = dict(re.findall(r'(?m)^(\d+) (Golden|Revised) unreachable points reported\s*$', report))
            expected = {str(len(rows)): side.capitalize(), '0': ('Revised' if side=='golden' else 'Golden')}
            if reach != expected:
                raise ContractError('Native side-scoped unreachable accounting differs')
        states[side] = [{'native_id':r[1], 'type':r[2], 'path':r[3], 'class':r[4]} for r in rows]
        inventories[side] = flat._section(text, 'unmapped_'+side)
    seen = {}
    for section in inventories.values():
        if flat._explicit_zero(section, r'unmapped(?:\s+points?)?'):
            continue
        active, types = None, None
        for line in section.splitlines():
            match = re.fullmatch(r'\s*(Golden|Revised):\s*', line)
            if match:
                active, types = match[1].lower(), None
                continue
            match = re.fullmatch(r'\s*Unmapped points\s+(.+?)\s*', line)
            if match:
                types = match[1].split()
                if active is None or types[-1].lower() != 'total' or any(t not in ('DFF','DLAT') for t in types[:-1]):
                    raise ContractError('Unsupported unreachable summary state types')
                continue
            match = re.fullmatch(r'\s*([A-Za-z][A-Za-z -]*?)\s+((?:\d+\s+)*\d+)\s*', line)
            if match and types:
                label, values = match[1].strip(), [int(n) for n in match[2].split()]
                if len(values) != len(types) or sum(values[:-1]) != values[-1]:
                    raise ContractError('Native unreachable summary totals differ')
                if label != 'Unreachable':
                    if any(values):
                        raise ContractError('Nonconstant/unresolved native unmapped category remains')
                    continue
                typed = {t:n for t,n in zip(types[:-1], values[:-1]) if n}
                if active in seen and seen[active] != typed:
                    raise ContractError('Side queries disagree about unreachable state')
                seen[active] = typed
    for side in ('golden', 'revised'):
        expected = {t:sum(r['type']==t for r in states[side]) for t in ('DFF','DLAT')}
        if seen.get(side, {}) != {t:n for t,n in expected.items() if n}:
            raise ContractError('Unreachable summary differs from complete SEQCONST detail')
    def discharge(section, side):
        if section != inventories[side]:
            raise ContractError('Unreachable summary differs from independently checked raw section')
        return states[side]
    return states, discharge


def require_counterexample_verdict(verification):
    if re.findall(r"(?mi)^\s*(?:6\.[ \t]+)?Compare Results?\s*:\s*(\S+)[ \t]*$", verification) != ['FAIL:NONEQ']:
        raise ContractError("Native final counterexample verdict is absent")


def _negative_complete(log, binding, execution, *, unmapped_coverage=None):
    """A counterexample needs complete setup/coverage, never a PASS substring."""
    text = Path(log).read_text()
    legacy = binding["legacy_binding"]
    if execution["exit_code"] not in (0, 16, 24):
        raise ContractError("Unqualified native counterexample exit code")
    if text.count("\nSHA_LEC_PROOF_COMPLETE\n") != 1:
        raise ContractError("Counterexample lacks complete final reports")
    if set(re.findall(r"(?m)^// LEC version (\S+)", text)) != {legacy["tool"]["build"]}:
        raise ContractError("Actual native proof build changed")
    names = ("setup_design", "outputs_golden", "outputs_revised", "blackboxes_golden", "blackboxes_revised",
             "floating", "mapped_golden", "mapped_revised", "unmapped_golden", "unmapped_revised", "comparison", "verification")
    sections = {n: flat._section(text, n) for n in names}
    points, merges = flat._comparison_points(sections["comparison"])
    failed = [p for p in points if p["status"].lower().startswith("non-equivalent")]
    if not failed or any(not p["status"].lower().startswith(("equivalent", "non-equivalent")) for p in points+merges):
        raise ContractError("Counterexample contains unresolved comparisons")
    if any(p[side][3] in ("BBOX", "CUT", "BBOX_INPUT") for p in points for side in ("golden", "revised")):
        raise ContractError("Counterexample depends on an unproved cut or blackbox")
    for side, capital in (("golden", "Golden"), ("revised", "Revised")):
        for section, noun, command in (("blackboxes_", r"black[- ]?box(?:es|s)?", "report_black_box -detail -class full -"),
                                      ("unmapped_", r"unmapped(?:\s+points?)?", "report_unmapped_points -summary -")):
            if not (flat._explicit_zero(sections[section+side], noun) or flat._empty_native_inventory(sections[section+side], command+capital)):
                if section == 'unmapped_' and unmapped_coverage is not None:
                    unmapped_coverage(sections[section+side], side)
                else:
                    raise ContractError("Counterexample lacks zero unmapped/blackbox scope")
        observed = {p[side][4].lstrip("/") for p in points if p[side][3] == "PO"}
        if observed != set(legacy["expected_output_bits"]):
            raise ContractError("Counterexample has incomplete observable output coverage")
    verification = sections["verification"]
    require_counterexample_verdict(verification)
    counts = dict(re.findall(r"(?mi)^\s*Number of (EQ|NON-EQ|Aborted|Uncompared) compare points\s*:\s*(\d+)\s*$", verification))
    if counts != {"EQ": str(len(points)+len(merges)-len(failed)), "NON-EQ": str(len(failed)), "Aborted": "0", "Uncompared": "0"}:
        raise ContractError("Counterexample comparison accounting differs")
    categories = re.findall(r"(?m)^\s*([1-5])\.\s+[^\n:]+:\s*(\d+)\s*$", verification)
    if [int(x[0]) for x in categories] != [1, 2, 3, 4, 5] or any(int(x[1]) for x in categories):
        raise ContractError("Counterexample diagnostic categories are incomplete/nonzero")
    for field in ("All primary outputs are mapped", "All mapped points are added as compare points", "All compared points are compared"):
        if not re.search(r"(?mi)^\s*" + re.escape(field) + r":\s*yes\s*$", verification):
            raise ContractError("Counterexample lacks complete comparison closure")
    if re.search(r"(?mi)^.*(?:\*\*\s*Error|\*F,|\*E,|Error:|Command.*not found|license (?:error|failure)).*$", text):
        raise ContractError("Counterexample retains a native setup/tool error")
    return {"coverage_complete": True, "failed_points": failed, "compared_points": len(points)+len(merges)}


def effective_environment(text, kind, profile):
    """Read actual engine settings; accepted script text alone is insufficient."""
    environment = flat._section(text, "environment")
    side_text = {
        "golden": re.search(r"(?ms)^Golden:\s*\n(.*?)^Revised:", environment),
        "revised": re.search(r"(?ms)^Revised:\s*\n(.*?)^Logfile\s*:", environment)}
    observed = {}
    for side, match in side_text.items():
        if match is None:
            raise ContractError("Native environment omits a complete Golden/Revised readback")
        settings = {}
        for label in ("X conversion", "Undriven signal", "Undefined cell", "Undefined port"):
            values = re.findall(r"(?m)^\s*"+re.escape(label)+r"\s*:\s*(\S+)(?:\s+\(\*\))?\s*$", match[1])
            if len(values) != 1:
                raise ContractError("Ambiguous native modeling readback: "+label)
            settings[label] = values[0]
        if (settings["X conversion"] != profile["x_handling"][kind][side] or settings["Undriven signal"] != "TIEZ" or
                settings["Undefined cell"] != "error" or settings["Undefined port"] != "error"):
            raise ContractError("Actual X/undriven/undefined-object modeling differs from the frozen profile")
        observed[side] = settings
    flatten=profile.get('flatten_model',{})
    for label in ("Sequential constant", "Sequential merging", "Sequential redundant", "Gated clock"):
        wanted='ON' if label=='Sequential constant' and flatten.get('sequential_constant',{}).get(kind,False) else 'OFF'
        if re.findall(r"(?m)^\s*"+re.escape(label)+r"\s*:\s*(\S+)(?:[ \t]+\(\*\))?[ \t]*$", environment) != [wanted]:
            raise ContractError("Unqualified native sequential abstraction: "+label)
    if 'sequential_constant_x_to' in flatten:
        options=flat._section(text,'flatten_options')
        if not re.search(r'(?i)seq[_ ]+constant[_ ]+x[_ ]+to\s*[:=]?\s+NONE\b',options):
            raise ContractError('Actual sequential constant X-to-NONE readback is absent')
        observed['sequential_constant_x_to']='NONE'
    return observed


def consume_native_proof(binding_path, stage_receipt, log, *, campaign_id):
    """Independently reparse actual logs and recheck every complete input set."""
    binding = read_json(binding_path)
    status, reasons, native, settings = "UNKNOWN", [], None, None
    unreachable = None
    text, bound, setup, global_limited = "", False, False, False
    try:
        if binding["campaign_id"] != campaign_id:
            raise ContractError("Target proof belongs to a different campaign/qualification context")
        if stage_receipt["remaining_owned"] != [] or stage_receipt["input_key"] != binding["cache_key"]:
            raise ContractError("Proof execution is not terminal or bound to the requested complete key")
        spec = read_json(stage_receipt["specification"]["path"])
        if file_ref(stage_receipt["specification"]["path"]) != stage_receipt["specification"] or spec["argv"] != binding["argv"]:
            raise ContractError("Actual native proof invocation changed")
        if stage_receipt["inputs_before"] != stage_receipt["inputs_after"]:
            raise ContractError("Proof inputs changed during execution")
        refs = binding["golden_sources"] + binding["revised_sources"] + binding["models"] + [binding["script"], binding["template"]]
        for ref in refs:
            if file_ref(ref["path"]) != ref or ref not in stage_receipt["inputs_before"]:
                raise ContractError("Incomplete or changed proof input binding")
        if stage_receipt["stdout"] is not None:
            if file_ref(log) != stage_receipt["stdout"]:
                raise ContractError("Actual raw proof log identity differs")
            text = Path(log).read_text()
        elif stage_receipt["state"] in ("SUCCEEDED", "FAILED") and stage_receipt.get("launch_attempted"):
            raise ContractError("Native proof has no bound raw log")
        bound = True
        execution = {"argv": binding["argv"], "execution_status": "completed" if stage_receipt["exit_code"] == 0 else "tool_error",
                     "exit_code": stage_receipt["exit_code"], "terminal": True,
                     "remaining_owned": [], "remaining_stage_owned": [],
                     "committed_before_deadline": stage_receipt["ended_utc"] <= spec["deadline_utc"],
                     "started_at": stage_receipt["started_utc"], "ended_at": stage_receipt["ended_utc"],
                     "deadline": spec["deadline_utc"]}
        if stage_receipt["state"] == "TIMEOUT":
            status = "TIMEOUT"
            global_limited = spec["deadline_utc"]-spec.get("cleanup_allowance_s", 0) <= stage_receipt["started_utc"]+spec.get("stage_cap_s", 0)
        elif stage_receipt["state"] not in ("SUCCEEDED", "FAILED"):
            status = "INFRA_ERROR"
        else:
            settings = effective_environment(text, binding["kind"], binding["profile"])
            if re.search(r"(?i)skipped data cone comparison", text):
                raise ContractError("Native clock abstraction skipped a required data-cone obligation")
            coverage = None
            if binding['profile'].get('flatten_model',{}).get('sequential_constant',{}).get(binding['kind'],False):
                unreachable, coverage = sequential_constant_coverage(text, binding['kind'], binding['profile'])
            setup = True
            native = flat.parse_receipt(log, binding["legacy_binding"], execution, unmapped_coverage=coverage)
            if native.get("qualified") is True:
                status = "PASS_PROVEN"
            elif native.get("credible_counterexample"):
                native = _negative_complete(log, binding, execution, unmapped_coverage=coverage)
                status = "NEQ"
            else:
                reasons += native.get("diagnostics", [])
    except (OSError, ValueError, KeyError, TypeError) as error:
        reasons.append(str(error))
    record = {"schema_version": "auto_vlsi.proof_certificate.v1", "campaign_id": campaign_id,
              "kind": binding["kind"], "cache_key": binding["cache_key"], "status": status,
              "coverage_complete": status in ("PASS_PROVEN", "NEQ"), "solver_invoked": True,
              "binding": file_ref(binding_path), "native_validation": native, "reasons": reasons,
              "original_elaboration": binding["original_elaboration"], "candidate_elaboration": binding["candidate_elaboration"],
              "actual_netlist": binding["actual_netlist"], "validator_sha256": sha256(__file__),
              "effective_environment": settings,
              "unreachable_state_discharge": unreachable,
              "full_top_validator_sha256": sha256(flat.__file__),
              "diagnostic": classify(text, stage_receipt, status=status, reasons=reasons,
                                     binding_verified=bound, setup_verified=setup, global_limited=global_limited),
              "attempt": {"obligation_id": binding["cache_key"], "attempt_number": 1,
                          "attempt_id": identity("auto_vlsi.proof_attempt.v1",
                              {"obligation": binding["cache_key"], "specification": stage_receipt.get("specification"),
                               "proof_profile": binding["profile"]}),
                          "stage_specification": stage_receipt.get("specification"),
                          "selection": "initial_only", "proof_profile": binding["profile"]}}
    return record
