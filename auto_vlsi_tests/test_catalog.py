from dataclasses import replace
import os
from pathlib import Path
import pytest
from auto_vlsi.catalog import materialize
from auto_vlsi.common import read_json
from auto_vlsi.contracts import AES_SOURCES, DesignSpec
from auto_vlsi.frontend import ElaboratedDesign
from auto_vlsi.leaf_check import Icarus, check_byte_hdl

ROOT = Path(__file__).parents[1]/"auto_vlsi/vendor/secworks_aes"
CATALOG = Path(os.environ.get("AUTO_VLSI_TEST_CATALOG", Path(__file__).parents[1]/"auto_vlsi/work/catalog_q06"))
SPEC = DesignSpec("aes", AES_SOURCES)


@pytest.mark.skipif(not (CATALOG/"catalog.json").is_file(), reason="Requires the actual generic catalog qualification command")
def test_all_18_materializations_and_original_identity_are_deterministic(tmp_path):
    catalog = read_json(CATALOG/"catalog.json")
    assert len(catalog["entries"]) == 9 and catalog["rejected"] == []
    inventory = ElaboratedDesign(ROOT, SPEC).inventory()
    f = [e for e in catalog["entries"] if e["direction"] == "forward"]
    i = [e for e in catalog["entries"] if e["direction"] == "inverse"]
    identities = set()
    for forward in f:
        for inverse in i:
            label = forward["implementation_id"].replace(":", "_") + inverse["implementation_id"].replace(":", "_")
            a = materialize(ROOT, SPEC, inventory, CATALOG, catalog,
                            forward["implementation_id"], inverse["implementation_id"], tmp_path/(label+"_a"))
            b = materialize(ROOT, SPEC, inventory, CATALOG, catalog,
                            forward["implementation_id"], inverse["implementation_id"], tmp_path/(label+"_b"))
            assert a == b
            identities.add(a["source_manifest"]["sha256"])
            if forward["identity"] and inverse["identity"]:
                assert a["source_manifest"] == inventory["source_manifest"]
                assert a["elaboration_key"] == inventory["elaboration_key"]
                assert not a["bindings"]
            else:
                assert len(a["bindings"]) == (0 if forward["identity"] else 4) + (0 if inverse["identity"] else 4)
    assert len(identities) == 18


@pytest.mark.skipif(os.name == "nt", reason="Run through the Linux development command with qualified Icarus paths")
def test_actual_hdl_wrong_bit_is_rejected(tmp_path):
    module = tmp_path/"wrong.v"
    module.write_text("module wrong(input [7:0] data_i, output [7:0] data_o); assign data_o=data_i ^ 8'h01; endmodule")
    receipt = check_byte_hdl([module], "wrong", list(range(256)), tmp_path/"check", Icarus.discover())
    assert receipt["status"] == "LEAF_CHECK_FAIL"
    assert receipt["coverage_count"] == 0
    assert "AV_LEAF_MISMATCH 0" in (tmp_path/"check/simulation.log").read_text()
