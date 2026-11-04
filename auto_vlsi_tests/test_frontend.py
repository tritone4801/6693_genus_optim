from dataclasses import replace
from pathlib import Path
import hashlib
import json
import pytest
from auto_vlsi.aes_functions import FUNCTION_HASHES
from auto_vlsi.common import ContractError, identity
from auto_vlsi.contracts import AES_PORTS, AES_SOURCES, DesignSpec, G0, G1, RECIPES, snapshot_original
from auto_vlsi.frontend import ElaboratedDesign

ROOT = Path(__file__).parents[1]/"auto_vlsi/vendor/secworks_aes"
SPEC = DesignSpec("aes", AES_SOURCES)


def test_original_bytes_and_complete_actual_inventory(tmp_path):
    before = {p: (ROOT/p).read_bytes() for p in AES_SOURCES}
    upstream = json.loads((ROOT/"upstream.json").read_bytes())
    for f in upstream["files"]:
        raw = (ROOT/f["path"]).read_bytes()
        assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == f["git_blob_sha1"]
    inventory = ElaboratedDesign(ROOT, SPEC).inventory()
    assert {p["name"]: (p["direction"], p["width"]) for p in inventory["ports"]} == AES_PORTS
    assert sorted((r["function_hash"], len(r["sites"])) for r in inventory["regions"]) == sorted((h, 4) for h in FUNCTION_HASHES.values())
    assert len(inventory["instances"]) == 7
    shared_forward = [s for s in inventory["shared_outputs"] if s["producer"] == "aes.core.sbox_inst"]
    assert len(shared_forward) == 1
    assert {c["instance"] for c in shared_forward[0]["consumers"]} == {"aes.core.enc_block", "aes.core.keymem"}
    assert inventory["unsupported_regions"] == []
    assert {p: (ROOT/p).read_bytes() for p in AES_SOURCES} == before
    manifest = snapshot_original(ROOT, tmp_path/"original", SPEC)
    assert manifest == inventory["source_manifest"]
    assert all((tmp_path/"original"/p).read_bytes() == before[p] for p in AES_SOURCES)
    with pytest.raises(FileExistsError):
        snapshot_original(ROOT, tmp_path/"original", SPEC)


def _table(tmp_path, *, missing=None, unknown=None, state=False):
    lines = ["module arbitrary(input wire [15:0] x, output wire [15:0] y);",
             "wire [7:0] data [255:0];", "assign y[15:8] = data[x[15:8]];",
             "assign y[7:0] = data[x[7:0]];"]
    for i in range(256):
        if i != missing:
            value = "8'hxx" if i == unknown else f"8'd{i}"
            lines.append(f"assign data[8'd{i}] = {value};")
    if state:
        lines.append("reg hidden; always @(posedge x[0]) hidden <= x[1];")
    lines.append("endmodule")
    (tmp_path/"not_aes.v").write_text("\n".join(lines))
    return ElaboratedDesign(tmp_path, DesignSpec("arbitrary", ("not_aes.v",))).inventory()


def test_typed_recognition_is_independent_of_names_and_lookup_index_spelling(tmp_path):
    inventory = _table(tmp_path)
    assert len(inventory["regions"]) == 1
    region = inventory["regions"][0]
    assert region["table"] == list(range(256))
    assert len(region["sites"]) == 2
    assert region["sites"][0]["assignment"]["text"].startswith("assign ")
    assert region["sites"][0]["assignment"]["text"].endswith(";")


@pytest.mark.parametrize("change", [{"missing": 23}, {"unknown": 7}, {"state": True}])
def test_unsupported_tables_are_not_rewritten(tmp_path, change):
    inventory = _table(tmp_path, **change)
    assert inventory["regions"] == []
    assert inventory["unsupported_regions"]


def test_recipe_and_elaboration_identity_cover_semantic_settings():
    assert len({r.key for r in RECIPES}) == 12
    assert G0.code == "MHH" and G1.code == "HHH"
    m = SPEC.source_manifest(ROOT)
    assert SPEC.elaboration_key(m, {"version": "a"}) != replace(SPEC, defines=("MODE=1",)).elaboration_key(m, {"version": "a"})
    assert SPEC.elaboration_key(m, {"version": "a"}) != SPEC.elaboration_key(m, {"version": "b"})
    assert SPEC.elaboration_key(m, {"version": "a"}) != replace(SPEC, parameters=("X=2",)).elaboration_key(m, {"version": "a"})


def test_structure_ignores_trivia_while_source_identity_preserves_it(tmp_path):
    path = tmp_path/"simple.v"
    path.write_text("module simple(input [7:0] a, output [7:0] y); assign y = a ^ 8'h63; endmodule\n")
    spec = DesignSpec("simple", ("simple.v",))
    before = ElaboratedDesign(tmp_path, spec)
    old_source = spec.source_manifest(tmp_path)["sha256"]
    structure = before.structure_hash()
    path.write_text("// formatting is not an implementation\nmodule simple ( input [7:0] a, output [7:0] y );\n assign y=a^8'h63;\nendmodule\n")
    after = ElaboratedDesign(tmp_path, spec)
    assert structure == after.structure_hash()
    assert old_source != spec.source_manifest(tmp_path)["sha256"]
