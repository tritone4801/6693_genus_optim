"""Actual adapter/template derivation fixtures; no native tool is invoked."""
from pathlib import Path
import os
import re
import sys
import pytest
from auto_vlsi.common import ContractError, file_ref
from auto_vlsi.contracts import DesignSpec
from auto_vlsi.proof import prepare_native_proof, validate_native_binding
from auto_vlsi.proof import effective_environment
from auto_vlsi.native import prepare_synthesis, validate_synthesis_binding


def fixture(tmp_path):
    original, candidate = tmp_path/"original", tmp_path/"candidate"
    for root in (original, candidate):
        root.mkdir()
        (root/"unit.v").write_text("module unit(input clk, input reset_n, input d, output q); assign q=d; endmodule\n")
    libs = []
    for n in range(5):
        path = tmp_path/f"synthetic_model_{n}.lib"
        path.write_text(f"/* fixture model identity {n}; never passed to an EDA tool */\n")
        libs.append(path)
    return dict(campaign_id="BINDING_FIXTURE", kind="C1", spec=DesignSpec("unit", ("unit.v",)),
        golden_root=original, golden_sources=["unit.v"], revised_root=candidate, revised_sources=["unit.v"],
        candidate_elaboration="c"*64, original_elaboration="o"*64,
        original_inventory={"ports": [{"name": "q", "direction": "out", "width": 1}]}, libraries=libs,
        contract={"all_outputs_every_cycle": True, "added_assumptions": []},
        profile={"tool": {"executable": sys.executable, "build": "SYNTHETIC_NOT_NATIVE"},
                 "x_handling": {"C1": {"golden": "E", "revised": "E"}, "C2": {"golden": "DC", "revised": "E"}},
                 "flatten_model": {"dff_to_dlat_feedback": False, "dff_to_dlat_zero": False},
                 "models": [file_ref(p) for p in libs]})


def test_full_template_has_two_explicit_top_bindings_and_replays_exactly(tmp_path):
    arguments = fixture(tmp_path)
    binding = prepare_native_proof(tmp_path/"proof", **arguments)
    script = (tmp_path/"proof/proof.do").read_text()
    assert script.count("elaborate_design -root {unit}") == 2
    assert "@TOP@" not in script
    assert "compare -threads 1,2" in script
    assert "set_x_conversion E -golden\nset_x_conversion E -revised" in script
    assert "set_flatten_model -nodff_to_dlat_feedback -nodff_to_dlat_zero" in script
    assert 'set_flatten_model -noseq_constant -seq_constant_x_to NONE' in script
    assert validate_native_binding(tmp_path/"proof/binding.json", **arguments) == binding


def test_c2_proven_constant_normalization_never_forces_unknown_states(tmp_path):
    arguments=fixture(tmp_path)
    arguments['kind']='C2'
    arguments['profile']['flatten_model'].update(sequential_constant={'C1':False,'C2':True},sequential_constant_x_to='NONE')
    prepare_native_proof(tmp_path/'c2_normalized',**arguments)
    assert 'set_flatten_model -seq_constant -seq_constant_x_to NONE' in (tmp_path/'c2_normalized/proof.do').read_text()
    arguments['profile']['flatten_model']['sequential_constant_x_to']='0'
    with pytest.raises(ContractError,match='X-state forcing'):
        prepare_native_proof(tmp_path/'must_reject_forcing',**arguments)


def test_changed_native_script_or_model_cannot_reuse_a_binding(tmp_path):
    arguments = fixture(tmp_path)
    prepare_native_proof(tmp_path/"proof", **arguments)
    script = tmp_path/"proof/proof.do"
    original = script.read_bytes()
    script.write_bytes(original+b"add_pin_constraint 0 reset_n -Golden\n")
    with pytest.raises(ContractError, match="script differs"):
        validate_native_binding(tmp_path/"proof/binding.json", **arguments)
    script.write_bytes(original)
    arguments["libraries"][0].write_text("/* mutated functional model */\n")
    with pytest.raises(ContractError, match="binding differs"):
        validate_native_binding(tmp_path/"proof/binding.json", **arguments)


def test_incomplete_functional_model_set_is_rejected_before_native_launch(tmp_path):
    arguments = fixture(tmp_path)
    arguments["libraries"] = arguments["libraries"][:-1]
    with pytest.raises(ContractError, match="functional model set"):
        prepare_native_proof(tmp_path/"proof", **arguments)


def test_revised_x_masking_is_never_an_allowed_proof_profile(tmp_path):
    arguments = fixture(tmp_path)
    arguments["profile"]["x_handling"]["C1"]["revised"] = "DC"
    with pytest.raises(ContractError, match="X modeling"):
        prepare_native_proof(tmp_path/"proof", **arguments)


@pytest.mark.skipif(os.name == "nt", reason="Canonical Unix Tcl readback contract is a Linux-native profile")
def test_synthesis_invocation_uses_canonical_model_lists_and_exact_input_bindings(tmp_path):
    source = tmp_path/"original"
    source.mkdir()
    (source/"unit.v").write_text("module unit(input clk,reset_n,d,output q); assign q=d; endmodule\n")
    spec = DesignSpec("unit", ("unit.v",))
    candidate = {"design_spec": spec.record(), "source_manifest": spec.source_manifest(source), "elaboration_key": "c"*64}
    def artifact(name):
        path = tmp_path/name
        path.write_text("synthetic model/loader identity; never executed by native tools\n")
        return file_ref(path)
    technology = {"libraries": [artifact(f"synthetic_{n}_LVT_TT.lib.gz") for n in range(5)],
        "lefs": [artifact(f"synthetic_{n}.lef") for n in range(4)], "qrc": artifact("synthetic.qrc"),
        "model_loader": artifact("synthetic_loader.tcl"), "layer_map": artifact("synthetic_map.ccl")}
    checkout = Path(__file__).parents[1]
    protocol = {"qualified_recipes": ["MHH"], "platform": technology, "resource_profile": {"synthetic_fixture": True},
        "timing": {"period_s": 1e-9, "output_load_F": 2.5727120000000004e-15},
        "genus_profile": {"producer": file_ref(checkout/"auto_vlsi/native/synthesize.tcl"),
                          "tool": {"executable": sys.executable, "file": file_ref(sys.executable), "build": "SYNTHETIC_NOT_NATIVE"}}}
    expected = dict(campaign_id="BINDING_FIXTURE", candidate_root=source, candidate=candidate,
        recipe={"generic": "medium", "map": "high", "opt": "high"}, protocol=protocol)
    binding = prepare_synthesis(tmp_path/"synthesis", **expected)
    assert binding["environment"]["AV_LIBRARIES"] == " ".join(r["path"] for r in technology["libraries"])
    assert binding["environment"]["AV_LEFS"] == " ".join(r["path"] for r in technology["lefs"])
    assert binding["environment"]["SHA_MODEL_LAYER_MAP"] == technology["layer_map"]["path"]
    assert validate_synthesis_binding(tmp_path/"synthesis/binding.json", **expected) == binding
    Path(technology["qrc"]["path"]).write_text("changed native technology input")
    with pytest.raises(ContractError, match="input changed"):
        validate_synthesis_binding(tmp_path/"synthesis/binding.json", **expected)


NATIVE_CLONE_LOG = Path(__file__).parents[1]/"auto_vlsi/evidence/native_fixtures/clone_20261104_04.log"


@pytest.mark.skipif(not NATIVE_CLONE_LOG.is_file(), reason="Requires retained actual native modeling readbacks")
@pytest.mark.parametrize("corruption", [None, ("X conversion", "DC"), ("Undefined cell", "black_box"), ("Sequential constant", "ON")])
def test_actual_native_environment_readbacks_reject_ignored_or_changed_settings(corruption):
    # This captured clone is NOT a qualified C1: its disabled-clock data-cone
    # diagnostic remains rejected by the full consumer. Only settings parsing
    # is tested here, independently of its native PASS summary.
    text = NATIVE_CLONE_LOG.read_text()
    if corruption:
        label, bad = corruption
        text, changed = re.subn(r"(?m)^(\s*"+re.escape(label)+r"\s*:\s*)\S+", r"\g<1>"+bad, text, count=1)
        assert changed == 1
    profile = {"x_handling": {"C1": {"golden": "E", "revised": "E"}}}
    if corruption:
        with pytest.raises(ContractError):
            effective_environment(text, "C1", profile)
    else:
        assert effective_environment(text, "C1", profile)["golden"]["X conversion"] == "E"


@pytest.mark.parametrize('changed_marker', ['', ' (*)'])
@pytest.mark.parametrize('x_to', ['NONE', '0', '1'])
def test_native_sequential_constant_changed_marker_does_not_mask_x_forcing(changed_marker, x_to):
    text = ('\nSHA_LEC_REPORT_BEGIN environment\nGolden:\n'
            '  X conversion : DC\n  Undriven signal : TIEZ\n'
            '  Undefined cell : error\n  Undefined port : error\nRevised:\n'
            '  X conversion : E\n  Undriven signal : TIEZ\n'
            '  Undefined cell : error\n  Undefined port : error\nLogfile : native.log\n'
            '  Sequential constant : ON'+changed_marker+'\n'
            '  Sequential merging : OFF\n  Sequential redundant : OFF\n  Gated clock : OFF\n'
            'SHA_LEC_REPORT_END environment\n\nSHA_LEC_REPORT_BEGIN flatten_options\n'
            '  SEQ_CONSTANT_X_TO : '+x_to+'\nSHA_LEC_REPORT_END flatten_options\n')
    profile = {'x_handling': {'C2': {'golden': 'DC', 'revised': 'E'}},
               'flatten_model': {'sequential_constant': {'C1': False, 'C2': True}, 'sequential_constant_x_to': 'NONE'}}
    if x_to == 'NONE':
        assert effective_environment(text, 'C2', profile)['sequential_constant_x_to'] == 'NONE'
    else:
        with pytest.raises(ContractError, match='X-to-NONE'):
            effective_environment(text, 'C2', profile)
