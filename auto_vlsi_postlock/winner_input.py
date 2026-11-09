"""Select and bind the exact accepted guided AES physical input."""

from collections import Counter
from contextlib import closing
import csv
from pathlib import Path, PurePosixPath
import sqlite3

from auto_vlsi.common import ContractError, check_ref, file_ref, identity, read_json

EVIDENCE_REVISION = "65a4b910595572334725c06cada47132678eca3e"
EVIDENCE_ARCHIVE = "AUTO_VLSI_AES_CONT_EVAL_20261109_R1.zip"
EVIDENCE_ARCHIVE_SHA = "1881c5d3742b5f03db74ab3d25f0a773257505508e6e74180f0042dc90175000"
PARENT = "AUTO_VLSI_COMPARISON_V1_SEED20261108_JOINT_GUIDED"
TRIAL = "trial_0016"
FORWARD = "forward:explorer_normal"
INVERSE = "inverse:nist_low_depth"
RECIPE = {"generic": "medium", "map": "high", "opt": "extreme"}
RECIPE_CODE = "MHE"
RTL_ID = "d7b15f7324f5f60f92316b6319be5c36af7c26df5e1016cfa1429a7f6ee619d5"
AREA = "2053.08270"
LOCK_SCHEMA = "auto_vlsi.winner_input_lock.v1"

LOCKED = {
    "WINNER.json": (7721, "758836a80f44f4a4f37b1d0b72d0507b9cb64e74772d9af2abba8dcc99bb66f7"),
    "mapped_netlist.v": (2157503, "8446dee4cc3d1e593b2cc0e8eca3fa0232dd11078a41be1790d838af1ea29b81"),
    "final.sdc": (454214, "365299ba7ade714868ed88ffa7f57eb1423f9c7e12cb1ead26651d2487dffd55"),
    "c1_certificate.json": (12536, "0ccc4e69d821a50dc78f9bd2f2d91e5f2ffbd394094949ba2e325e9828e55371"),
    "c2_certificate.json": (14187, "670505be4b7bcd88c2632a9ce6b6653354c05a61461f145269d47b8f4341b34f"),
}
CAPSULE_SHA = "8bb68337014f11605a6e131c416b1a40d07e52e8c39b9da3dc0a60e385654ee0"
COMMON_SHA = "236cd14ad9993d988613f9899c236181c05f7fd838c8356c206dd037a4c3d497"


def require(condition, message):
    if not condition:
        raise ContractError(message)


def same_bytes(left, right):
    return (left["bytes"], left["sha256"]) == (right["bytes"], right["sha256"])


def pinned(path, name):
    ref = file_ref(path)
    require((ref["bytes"], ref["sha256"]) == LOCKED[name], "Wrong locked " + name)
    return ref


def absolute_to_relative(path, native_root):
    remote = PurePosixPath(path)
    require(remote.is_absolute() and ".." not in remote.parts and remote.is_relative_to(native_root),
            "Archived reference is outside the declared native parent: " + path)
    return remote.relative_to(native_root).as_posix()


def committed_point(parent, acceptance):
    """Read the sealed parent and its exact accepted events without opening a writable WAL."""
    from json import loads
    database = parent/"campaign.sqlite3"
    wal = database.with_suffix(".sqlite3-wal")
    require(not wal.exists() or wal.stat().st_size == 0, "Sealed parent has uncheckpointed WAL data")
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        metadata = {k: loads(v) for k, v in db.execute("SELECT key,value FROM metadata")}
        seals = [loads(row[0]) for row in db.execute("SELECT payload FROM events WHERE kind='CAMPAIGN_SEALED'")]
        require(metadata["sealed"] is True and metadata["campaign_id"] == PARENT
                and metadata["context_kind"] == "COMPARISON"
                and seals == [read_json(parent/"sealed_result.json")], "Parent seal or identity differs")
        seq = acceptance["authoritative_acceptance_event_sequence"]
        rows = list(db.execute("SELECT kind,payload FROM events WHERE sequence=?", (seq,)))
        require(len(rows) == 1 and rows[0][0] == "VALIDATED_ACCEPTANCE", "Missing durable validation event")
        validation = loads(rows[0][1])
        require(validation["trial_id"] == TRIAL and validation["validation"] == acceptance["validation"],
                "Durable validation is for another trial or receipt")
        observations = [loads(row[0]) for row in db.execute("SELECT payload FROM events WHERE kind='ACCEPTANCE_OBSERVED'")]
        matching = [row["acceptance"] for row in observations if row["trial_id"] == TRIAL]
        relative = f"acceptance/{TRIAL}/0001/commit_observation.json"
        observed_ref = file_ref(parent/relative, logical_path=relative)
        expected = dict(acceptance, observation=observed_ref, acceptance_receipt_sha256=observed_ref["sha256"])
        require(matching == [expected], "Accepted point has no exact post-commit clock observation")
    sealed = seals[0]
    require(sealed["winner_trial_id"] == TRIAL and TRIAL in sealed["eligible_trial_ids"]
            and acceptance["evidence_durable"] and acceptance["observed_after_durable_commit"]
            and acceptance["eligible_for_incumbent"] and acceptance["disposition"] == "ELIGIBLE"
            and 0 <= acceptance["accepted_elapsed_s"] <= metadata["clock"]["budget_s"] == 18000,
            "Trial does not hold the guided lock with timely durable eligibility")
    points = [point for point in sealed["trials"] if point["trial_id"] == TRIAL]
    require(len(points) == 1 and points[0]["acceptance"] == acceptance, "Winner seal and acceptance differ")
    return metadata, points[0]


def verify_recipe(settings, binding, request):
    expected = {f"syn_{stage}_effort": value for stage, value in RECIPE.items()}
    with Path(settings).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.reader(stream, delimiter="\t"))
    require(rows[0] == ["stage", "attribute", "requested", "actual", "elapsed_s"]
            and rows[-1] == ["END_NATIVE_TABLE"] and len(rows) == 5
            and all(len(row) == 5 and row[2] == row[3] and row[1] == row[0] + "_effort" for row in rows[1:-1])
            and {r[1]: r[3] for r in rows[1:-1]} == expected
            and binding["expected_identity"]["configuration"] == expected
            and request["recipe"] == binding["recipe"] == RECIPE,
            "Genus settings, request and mapped recipe do not establish MHE")


def select(evidence, archive, implementation_revision):
    evidence, archive = Path(evidence).resolve(), Path(archive).resolve()
    require(evidence.name == "AUTO_VLSI_CONTINUATION_20261108_R1", "Wrong expanded evidence directory")
    archive_ref = file_ref(archive)
    require(archive.name == EVIDENCE_ARCHIVE and archive_ref["sha256"] == EVIDENCE_ARCHIVE_SHA,
            "Wrong evaluation archive")
    locked = evidence/"locked_guided_winner"
    artifacts = {name: pinned(locked/name, name) for name in LOCKED}
    winner = read_json(locked/"WINNER.json")
    require((winner["campaign_id"], winner["trial_id"], winner["forward_id"], winner["inverse_id"],
             winner["recipe"], winner["rtl_sha256"], winner["netlist_sha256"],
             winner["best_area_decimal"], winner["area_unit"], winner["setup_wns_ps"], winner["setup_tns_ps"])
            == (PARENT, TRIAL, FORWARD, INVERSE, RECIPE, RTL_ID, LOCKED["mapped_netlist.v"][1],
                AREA, "library_area", .1, 0), "Wrong winner selection")
    for ref in winner["artifacts"]:
        check_ref(locked, ref)
    common_path = evidence/"raw_study_mirror/common_protocol.json"
    capsule_path = evidence/"native_correction_inputs/SOURCE_CAPSULE.tar"
    common_ref, capsule_ref = file_ref(common_path), file_ref(capsule_path)
    require(common_ref["sha256"] == COMMON_SHA and capsule_ref["sha256"] == CAPSULE_SHA,
            "Common protocol or evidence implementation capsule differs")
    common = read_json(common_path)
    study = read_json(evidence/"FROZEN_STUDY_MANIFEST.json")
    arm = next(row for row in study["arms"] if row["campaign_id"] == PARENT)
    native_parent = PurePosixPath(arm["root"])
    require(study["implementation_revision"] == EVIDENCE_REVISION and arm["method"] == "JOINT_GUIDED"
            and study["common_protocol"]["sha256"] == COMMON_SHA, "Study/source binding differs")
    parent = evidence/"raw_study_mirror/study/JOINT_GUIDED"
    protocol = read_json(parent/"protocol.json")
    acceptance_path = parent/"acceptance"/TRIAL/"0001/commit_observation.json"
    acceptance = read_json(acceptance_path)
    meta, point = committed_point(parent, acceptance)
    require(meta["protocol_sha256"] == identity("auto_vlsi.protocol.v1", protocol)
            and point["record"]["identity"]["protocol_sha256"] == meta["protocol_sha256"]
            and all(protocol[k] == common[k] for k in ("original_sources", "platform", "timing",
                    "equivalence_contract", "proof_profile", "design_spec")),
            "Parent protocol conflicts with the frozen common contract")
    validation_path = check_ref(parent, acceptance["validation"])
    validation = read_json(validation_path)
    record, request = point["record"], point["request"]
    measurement = record["measurement"]
    require(validation["record"] == record and validation["consumer_id"] == acceptance["independent_consumer_id"]
            and request["forward_id"] == FORWARD and request["inverse_id"] == INVERSE
            and record["candidate_rtl_id"] == RTL_ID and record["original_rtl_id"] == protocol["original_sources"]["sha256"]
            and record["identity"]["netlist_sha256"] == artifacts["mapped_netlist.v"]["sha256"]
            and record["semantic_validation_complete"] and measurement["valid"]
            and measurement["hard_constraints_pass"] and measurement["timing_coverage_valid"]
            and (measurement["area_decimal"], measurement["area_unit"], measurement["setup_wns_ps"],
                 measurement["setup_tns_ps"]) == (AREA, "library_area", .1, 0),
            "Accepted record has a different design, proof or measurement")
    refs = {ref["path"]: ref for ref in validation["artifacts"]}
    require(len(refs) == len(validation["artifacts"]), "Duplicate validated artifact path")
    genus = request["genus_directory"]
    native = genus + "/native"
    names = [f"{genus}/binding.json"] + [f"{native}/{n}" for n in (
        "final.v", "final.sdc", "settings.tsv", "effective_settings.tsv", "leaf_cells.tsv",
        "ports.tsv", "delays.tsv", "scalars.tsv", "reset_exceptions_final.tsv")]
    names += [request[k+"_directory"]+"/binding.json" for k in ("c1", "c2")]
    names += [f"consumption/{TRIAL}/0001/{k}.json" for k in ("c1", "c2")]
    selected = {name: check_ref(parent, refs[name]) for name in names}
    native_bindings = {name: {"path": str(native_parent/name), "bytes": refs[name]["bytes"],
                              "sha256": refs[name]["sha256"]} for name in names}
    synth = read_json(selected[genus+"/binding.json"])
    verify_recipe(selected[native+"/settings.tsv"], synth, request)
    require(synth["campaign_id"] == PARENT and synth["actual_netlist_path"] == str(native_parent/native/"final.v")
            and synth["output_directory"] == str(native_parent/native)
            and same_bytes(refs[native+"/final.v"], artifacts["mapped_netlist.v"])
            and same_bytes(refs[native+"/final.sdc"], artifacts["final.sdc"]),
            "Accepted mapped bytes or SDC do not match the Genus artifact binding")

    relocation = [{"archived": native_bindings[name], "resolved": file_ref(selected[name])} for name in names]
    original, candidate = protocol["original_sources"], read_json(locked/"rtl/candidate.json")
    require(candidate["source_manifest"]["sha256"] == RTL_ID and candidate["original_source_sha256"] == original["sha256"],
            "The winner's defined source identity differs")
    for ref in candidate["source_manifest"]["files"]:
        check_ref(locked/"rtl", ref)
    candidate_prefix = request["candidate_root"] + "/"
    original_prefix = "inputs/original/"
    for kind in ("c1", "c2"):
        binding_name = request[kind+"_directory"] + "/binding.json"
        proof = read_json(selected[binding_name])
        cert = read_json(locked/(kind+"_certificate.json"))
        selected_cert = refs[f"consumption/{TRIAL}/0001/{kind}.json"]
        require(same_bytes(selected_cert, artifacts[kind+"_certificate.json"])
                and cert["binding"] == native_bindings[binding_name]
                and cert["campaign_id"] == proof["campaign_id"] == PARENT
                and cert["status"] == record["proofs"][kind]["status"] == "PASS_PROVEN"
                and cert["coverage_complete"] and record["proofs"][kind]["coverage_complete"]
                and proof["kind"] == kind.upper() and proof["unrestricted_sequential_scope"]
                and proof["assumptions"] == [] and proof["hierarchical_blackboxes"] is False
                and cert["actual_netlist"] == proof["actual_netlist"],
                "Proof certificate/obligation is not the accepted full-top " + kind)
        if kind == "c2":
            require(proof["actual_netlist"] == native_bindings[native+"/final.v"], "C2 proved another mapped netlist")
        for ref in (proof["script"], cert["diagnostic"]["raw_log"]):
            relative = absolute_to_relative(ref["path"], native_parent)
            require(same_bytes(ref, refs[relative]), "Proof script or native log differs from its acceptance")
            path = check_ref(parent, dict(ref, path=relative))
            native_bindings[relative] = ref
            relocation.append({"archived": ref, "resolved": file_ref(path)})
        inventories = ((proof["golden_sources"], original if kind == "c1" else candidate["source_manifest"],
                        original_prefix if kind == "c1" else candidate_prefix),)
        if kind == "c1":
            inventories += ((proof["revised_sources"], candidate["source_manifest"], candidate_prefix),)
        for actual, manifest, prefix in inventories:
            require([absolute_to_relative(ref["path"], native_parent) for ref in actual]
                    == [prefix + name for name in manifest["ordered_sources"]], "Bound RTL source order differs")
            expected = {ref["path"]: ref for ref in manifest["files"]}
            for ref in actual:
                relative = absolute_to_relative(ref["path"], native_parent)
                require(same_bytes(ref, expected[relative[len(prefix):]]), "Bound RTL file identity differs")
                path = check_ref(parent, dict(ref, path=relative))
                relocation.append({"archived": ref, "resolved": file_ref(path)})

    ports = protocol["equivalence_contract"]["ports"]
    counts = Counter()
    for port in ports:
        counts[port["direction"]] += port["width"]
    require(counts == {"in": 44, "out": 32}
            and [(p["name"], p["width"]) for p in ports if p["direction"] == "out"] == [("read_data", 32)],
            "Frozen public AES interface is incomplete")
    return {
        "schema_version": LOCK_SCHEMA, "evidence_revision": EVIDENCE_REVISION,
        "implementation_revision": implementation_revision, "evidence_archive": archive_ref,
        "evidence_source_capsule": capsule_ref, "common_protocol": common_ref,
        "parent_campaign": PARENT, "winner_trial_id": TRIAL, "recipe": RECIPE, "recipe_code": RECIPE_CODE,
        "forward_id": FORWARD, "inverse_id": INVERSE, "rtl_identity": RTL_ID, "synthesis_area_library": AREA,
        "synthesis_setup_wns_ps": .1, "synthesis_setup_tns_ps": 0,
        "locked_files": artifacts, "native_parent_root": str(native_parent),
        "native_relative_bindings": native_bindings, "relocation": relocation,
        "parent_protocol": file_ref(parent/"protocol.json"), "parent_protocol_identity": meta["protocol_sha256"],
        "parent_seal": file_ref(parent/"sealed_result.json"), "parent_database": file_ref(parent/"campaign.sqlite3"),
        "acceptance_observation": file_ref(acceptance_path), "acceptance_validation": file_ref(validation_path),
        "original_sources": original, "original_native_root": str(native_parent/"inputs/original"),
        "platform": protocol["platform"], "models": protocol["proof_profile"]["models"],
        "public_signal_bits": 76, "output_signal_bits": 32,
        "recipe_discrepancy": "Some sealed prose says HHE. The native generic/map/opt readback establishes MHE.",
    }
