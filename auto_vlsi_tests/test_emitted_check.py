"""Actual HDL and retained C0 evidence; no native full-top proof claims."""
from dataclasses import replace
import os
from pathlib import Path
import time
import pytest
from auto_vlsi.catalog import materialize
from auto_vlsi.common import ContractError, file_ref, read_json, write_json
from auto_vlsi.contracts import AES_SOURCES, DesignSpec, snapshot_original
from auto_vlsi.emitted_check import check_emitted_target, consume_target_c0, validate_emitted_bindings
from auto_vlsi.frontend import ElaboratedDesign
from auto_vlsi.leaf_check import Icarus

CATALOG = Path(os.environ.get("AUTO_VLSI_TEST_CATALOG", Path(__file__).parents[1]/"auto_vlsi/work/catalog_q06"))
VENDOR = Path(__file__).parents[1]/"auto_vlsi/vendor/secworks_aes"
SPEC = DesignSpec("aes", AES_SOURCES)


def case(tmp_path):
    snapshot_original(VENDOR, tmp_path/"original", SPEC)
    inventory = ElaboratedDesign(tmp_path/"original", SPEC).inventory()
    catalog = read_json(CATALOG/"catalog.json")
    candidate = materialize(tmp_path/"original", SPEC, inventory, CATALOG, catalog,
        "forward:canright", "inverse:original", tmp_path/"candidate")
    return inventory, catalog, candidate


@pytest.mark.skipif(not (CATALOG/"catalog.json").is_file(), reason="Requires generic actual-HDL catalog qualification")
def test_actual_typed_emitted_wrong_byte_wiring_is_rejected(tmp_path):
    inventory, catalog, candidate = case(tmp_path)
    path = tmp_path/"candidate/src/rtl/aes_sbox.v"
    raw = path.read_text()
    # The Boolean leaf remains correct. Only the first input lane is changed.
    assert ".data_i(sboxw[31 : 24])" in raw
    path.write_text(raw.replace(".data_i(sboxw[31 : 24])", ".data_i(sboxw[23 : 16])", 1))
    region = next(r for r in inventory["regions"] if r["definition"] == "aes_sbox")
    entry = next(e for e in catalog["entries"] if e["implementation_id"] == "forward:canright")
    sources = tuple(p for p in candidate["design_spec"]["sources"] if p.startswith("auto_vlsi_lib/"))+("src/rtl/aes_sbox.v",)
    actual = ElaboratedDesign(tmp_path/"candidate", replace(SPEC, top="aes_sbox", sources=sources))
    with pytest.raises(ContractError, match="bindings"):
        validate_emitted_bindings(actual, region, entry)


@pytest.mark.skipif(os.name == "nt", reason="Actual four-state Icarus runs through Linux development environment")
@pytest.mark.parametrize("corruption", [None, "vectors", "harness", "campaign"])
def test_independent_c0_consumes_actual_vectors_harness_and_context(tmp_path, corruption):
    inventory, catalog, candidate = case(tmp_path)
    compiler, started = Icarus.discover(), time.time()
    root = tmp_path/"c0"
    result = check_emitted_target(tmp_path/"original", SPEC, inventory, tmp_path/"candidate", candidate,
        catalog, root, compiler, campaign_id="LOCAL_C0_FIXTURE")
    assert result["status"] == "LEAF_CHECK_PASS"
    if corruption == "vectors":
        path = root/"forward/simulation.log"
        path.write_text(path.read_text().replace("AV_TARGET_VECTOR 0 0\n", "", 1))
        # Keep the producer's summary PASS and update its hash. The independent
        # reader must still reject the missing actual vector.
        sub = read_json(root/"forward/receipt.json")
        sub["simulation"]["log"] = file_ref(path)
        write_json(root/"forward/receipt.json", sub, replace=True)
        result["checks"][0] = sub
        write_json(root/"receipt.json", result, replace=True)
    elif corruption == "harness":
        path = root/"forward/tb.sv"
        path.write_text(path.read_text().replace("original_word !== candidate_word", "1'b0"))
    kwargs = dict(campaign_id="LOCAL_C0_FIXTURE" if corruption != "campaign" else "ANOTHER_CAMPAIGN",
        original_root=tmp_path/"original", original_spec=SPEC, original_inventory=inventory,
        candidate_root=tmp_path/"candidate", candidate=candidate, catalog=catalog, compiler=compiler,
        started_utc=started, deadline_utc=time.time()+1)
    if corruption is None:
        consumed = consume_target_c0(root/"receipt.json", **kwargs)
        assert consumed["coverage_complete"] and consumed["covered_lane_byte_pairs"] == 2048
    else:
        with pytest.raises(ContractError):
            consume_target_c0(root/"receipt.json", **kwargs)
