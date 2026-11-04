"""Proof identity fixtures; none is a native solver qualification result."""
import pytest
from auto_vlsi.common import ContractError, read_json
from auto_vlsi.proof import identity_c1, semantic_proof_key


def test_identity_requires_source_and_effective_elaboration(tmp_path):
    original = {"source_manifest": {"sha256": "s", "ordered_sources": ["a.v"]}, "elaboration_key": "e"}
    record = identity_c1("fixture_campaign", original, original, {"all_outputs_every_cycle": True}, {"fixture": True}, tmp_path/"identity.json")
    assert record["status"] == "PASS_IDENTITY" and not record["solver_invoked"]
    assert read_json(tmp_path/"identity.json") == record
    with pytest.raises(ContractError, match="elaboration"):
        identity_c1("fixture_campaign", original, dict(original, elaboration_key="changed_define"), {}, {}, tmp_path/"bad.json")


def test_cache_keys_bind_contract_models_profile_and_actual_netlist():
    common = dict(kind="C1", original_elaboration="o", candidate_elaboration="c", contract={"reset": "free"}, profile={"models": ["hash1"], "tool": "v1"})
    base = semantic_proof_key(**common)
    assert base != semantic_proof_key(**dict(common, candidate_elaboration="changed_source_or_define"))
    assert base != semantic_proof_key(**dict(common, contract={"reset": "changed"}))
    assert base != semantic_proof_key(**dict(common, profile={"models": ["hash2"], "tool": "v1"}))
    c2 = dict(common, kind="C2", netlist_ref={"sha256": "mapped_a", "bytes": 1})
    assert semantic_proof_key(**c2) != semantic_proof_key(**dict(c2, netlist_ref={"sha256": "mapped_b", "bytes": 1}))
    assert base != semantic_proof_key(**c2)
