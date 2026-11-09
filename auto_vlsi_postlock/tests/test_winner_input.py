"""Bind the approved evidence and reject near-miss physical inputs."""

import os
from pathlib import Path

import pytest

from auto_vlsi.common import ContractError
from auto_vlsi_postlock.winner_input import EVIDENCE_ARCHIVE, PARENT, RTL_ID, pinned, select
from auto_vlsi_postlock.winner_plan import compatibility_sdc, native_template


@pytest.fixture
def evidence():
    value = os.environ.get("WINNER_REVIEW_EVIDENCE")
    if not value:
        pytest.skip("Set WINNER_REVIEW_EVIDENCE to the exact expanded evidence directory")
    return Path(value)


def test_exact_winner(evidence):
    lock = select(evidence, evidence.parent/EVIDENCE_ARCHIVE, "test-fixture")
    assert lock["parent_campaign"] == PARENT
    assert lock["rtl_identity"] == RTL_ID
    assert lock["recipe_code"] == "MHE"
    assert lock["public_signal_bits"] == 76 and lock["output_signal_bits"] == 32
    assert all(r["archived"]["sha256"] == r["resolved"]["sha256"] for r in lock["relocation"])


def test_reject_a11_and_mutated_proof_or_sdc(evidence, tmp_path):
    a11 = evidence/"raw_study_mirror/study/locked_2x2/jobs/trial_0004/genus/native/final.v"
    assert a11.is_file()
    with pytest.raises(ContractError):
        pinned(a11, "mapped_netlist.v")
    for name in ("final.sdc", "c1_certificate.json", "c2_certificate.json"):
        changed = tmp_path/name
        changed.write_bytes((evidence/"locked_guided_winner"/name).read_bytes() + b" ")
        with pytest.raises(ContractError):
            pinned(changed, name)


def test_reject_historical_hhe():
    historical = os.environ.get("HISTORICAL_HHE_NETLIST")
    if not historical:
        pytest.skip("Set HISTORICAL_HHE_NETLIST to the exact older HHE winner")
    with pytest.raises(ContractError):
        pinned(historical, "mapped_netlist.v")


def test_sdc_translation_exact_scope(evidence):
    path = evidence/"locked_guided_winner/final.sdc"
    expected = [line for line in path.read_bytes().splitlines(keepends=True)
                if line.strip() not in (b"set_units -capacitance 1fF", b"set_units -time 1ps")]
    assert compatibility_sdc(path) == b"".join(expected)


def test_template_has_one_import_and_separate_probe():
    script = native_template().decode()
    assert script.count("read_netlist $av(mapped_netlist)") == 1
    assert "AV_WINNER_GEOMETRY_COMPLETE" in script
    assert "AV_WINNER_CTS_PROBE_COMPLETE" in script
    assert "route_design -global_detail" in script
