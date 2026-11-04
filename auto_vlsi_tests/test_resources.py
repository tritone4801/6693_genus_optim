"""Resource/owner fixtures do not satisfy native tool qualification gates."""
import copy
import os
from pathlib import Path
import pytest
pytest.importorskip("resource", reason="Linux-native admission fixtures")
from auto_vlsi.common import ContractError
from auto_vlsi.resources import GIB, HostRegistry, LegacyHostLease, ResourceAdmission, lock_identity, parse_license, validate_profile
from auto_vlsi.state import BoundedExecutionClock, CampaignClock


def fixture(tmp_path):
    anchor = tmp_path/"existing_legacy.lock"
    anchor.write_bytes(b"unchanged_legacy_exclusion")
    binding = lock_identity(anchor)
    root = {"path": str(tmp_path), "dev": 1, "ino": 2, "uid": os.getuid()}
    profile = {"schema_version": "auto_vlsi.resource_profile.v1", "host": "synthetic_host", "user": "synthetic_user",
        "uid": os.getuid(), "cpu_pool": [0, 1, 2, 3], "lane_masks": [[0, 1]], "serial_fallback_authorized": True,
        "memory_soft_bytes": 12*GIB, "system_reserve_bytes": 16*GIB, "helper_memory_bound_bytes": GIB,
        "writable_root": str(tmp_path), "writable_root_identity": root, "shared_lock": binding,
        "qualified_license_capacities": {"feature_fixture": 1}, "unknown_license_policy": "deny",
        "observation_max_age_s": 60, "stage_profiles": {"GENUS": {"memory_bound_bytes": 2*GIB, "cap_s": 5,
            "qualification_evidence": "SYNTHETIC_FIXTURE_NOT_NATIVE", "incremental_peak_bytes": 1000,
            "incremental_peak_inodes": 10, "license_features": ["feature_fixture"]}}}
    import time
    facts = {"host": profile["host"], "user": profile["user"], "uid": profile["uid"],
        "inherited_affinity": [0, 1, 2, 3], "topology": [{"cpu": n, "core": n, "socket": 0, "online": True} for n in range(4)],
        "available_memory_bytes": 19*GIB, "helper_current_bytes": GIB//2, "shared_lock": binding,
        "licenses": {"feature_fixture": {"available": 1}}, "observed_utc": time.time(),
        "writable_root": dict(root, directory=True, writable=True, free_bytes=10*GIB, free_inodes=100000,
                              mount={"filesystem": "xfs", "options": ["rw", "noquota"]})}
    return anchor, profile, facts


def test_existing_exclusion_is_held_without_recreation_or_content_changes(tmp_path):
    anchor, profile, facts = fixture(tmp_path)
    original = anchor.read_bytes()
    with LegacyHostLease(profile["shared_lock"]) as lease:
        lease.check()
        with pytest.raises(ContractError, match="Another native owner"):
            LegacyHostLease(profile["shared_lock"]).acquire()
        assert lock_identity(anchor) == profile["shared_lock"]
    assert anchor.read_bytes() == original
    with LegacyHostLease(profile["shared_lock"]):
        pass


def test_replaced_lock_inode_is_rejected_even_while_old_descriptor_is_held(tmp_path):
    anchor, profile, facts = fixture(tmp_path)
    with LegacyHostLease(profile["shared_lock"]) as lease:
        # Replacement is confined to this synthetic temporary fixture.
        other = tmp_path/"replacement"
        other.write_bytes(b"not_the_anchor")
        os.replace(other, anchor)
        with pytest.raises(ContractError, match="replaced|changed"):
            lease.check()


def test_serial_fallback_memory_future_growth_storage_and_license_admission(tmp_path):
    anchor, profile, facts = fixture(tmp_path)
    with LegacyHostLease(profile["shared_lock"]) as lease:
        admission = ResourceAdmission(profile, CampaignClock.start(), lease, collect=lambda _: copy.deepcopy(facts))
        assert admission.admit("GENUS", 0, [], required_path_s=10)["admitted"]
        # Already resident helpers are not charged twice against MemAvailable.
        facts["available_memory_bytes"] = int(18.5*GIB)
        assert admission.admit("GENUS", 0, [], required_path_s=10)["admitted"]
        facts["available_memory_bytes"] -= 1
        assert "MEMORY_RESERVE_OR_GROWTH" in admission.admit("GENUS", 0, [], required_path_s=10)["reasons"]
        facts["available_memory_bytes"] = 30*GIB
        facts["licenses"]["feature_fixture"]["available"] = 0
        assert "LICENSE_WAIT:feature_fixture" in admission.admit("GENUS", 0, [], required_path_s=10)["reasons"]
        facts["licenses"]["feature_fixture"]["available"] = 1
        facts["writable_root"]["free_bytes"] = 5*GIB-1
        assert "STORAGE_HEADROOM" in admission.admit("GENUS", 0, [], required_path_s=10)["reasons"]
        with pytest.raises(ContractError):
            admission.admit("GENUS", 0, [], required_path_s=float("nan"))


def test_one_main_clock_and_read_only_parent_confirmation(tmp_path):
    anchor, profile, facts = fixture(tmp_path)
    with LegacyHostLease(profile["shared_lock"]) as lease:
        registry = HostRegistry(tmp_path/"registry.json", lease, project_id="fixture_project")
        clock = CampaignClock.start()
        main = dict(context_id="main_1", context_kind="MAIN", campaign_root=tmp_path/"main",
                    clock_anchor=clock.checkpoint(), protocol_sha256="a"*64, prior_terminal=lambda p: True)
        registry.claim(**main)
        registry.claim(**main)  # Resume is the same immutable clock.
        with pytest.raises(ContractError, match="already exists"):
            registry.claim(**dict(main, context_id="main_2"))
        with pytest.raises(ContractError, match="renew"):
            bad_clock = dict(clock.checkpoint(), deadline_utc=clock.anchor["deadline_utc"]+1)
            registry.claim(**dict(main, clock_anchor=bad_clock))
        registry.claim(context_id="confirmation", context_kind="CONFIRMATION", campaign_root=tmp_path/"confirm",
            clock_anchor=BoundedExecutionClock.start_bounded(100).checkpoint(), protocol_sha256="b"*64,
            prior_terminal=lambda p: True, parent_campaign={"campaign_id": "main_1", "sealed": True})
        with pytest.raises(ContractError, match="renew"):
            registry.claim(**dict(main, clock_anchor=dict(clock.checkpoint(), deadline_utc=clock.anchor["deadline_utc"]+1)))
        with pytest.raises(ContractError, match="evidence root"):
            registry.claim(**dict(main, campaign_root=tmp_path/"replacement_main"))
        with pytest.raises(ContractError, match="kind"):
            registry.claim(**dict(main, context_kind="QUALIFICATION"))
        registry.claim(**main)


def test_license_query_is_advisory_and_unknown_is_not_zero_capacity():
    text = "Users of Feature_X:  (Total of 3 licenses issued; Total of 2 licenses in use)"
    assert parse_license(text, "Feature_X")["available"] == 1
    assert parse_license("server query failed", "Feature_X")["available"] is None


def test_explicit_user_resource_amendment_and_controlled_checkout_are_scoped(tmp_path):
    anchor, profile, facts = fixture(tmp_path)
    profile["system_reserve_bytes"] = 6*GIB
    with pytest.raises(ContractError, match="amendment"):
        validate_profile(profile)
    profile["user_resource_amendment"] = {"version": "user_actual_resources_20261104_v1",
        "authority": "Explicit current user resource amendment", "report_actual_resources": True}
    validate_profile(profile)
    facts["available_memory_bytes"] = 10*GIB
    facts["licenses"]["feature_fixture"]["available"] = None
    with LegacyHostLease(profile["shared_lock"]) as lease:
        admission = ResourceAdmission(profile, CampaignClock.start(), lease, collect=lambda _: copy.deepcopy(facts))
        assert "LICENSE_AVAILABILITY_UNKNOWN:feature_fixture" in admission.admit("GENUS", 0, [], required_path_s=10)["reasons"]
        profile["unknown_license_policy"] = "bounded_single_checkout_probe"
        assert "LICENSE_AVAILABILITY_UNKNOWN:feature_fixture" in admission.admit("GENUS", 0, [], required_path_s=10)["reasons"]
        profile["execution_context"] = "QUALIFICATION"
        admission = ResourceAdmission(profile, CampaignClock.start(), lease, collect=lambda _: copy.deepcopy(facts))
        assert admission.admit("GENUS", 0, [], required_path_s=10)["admitted"]


def test_harmless_prepare_does_not_probe_unrelated_eda_license_features(tmp_path):
    anchor, profile, facts = fixture(tmp_path)
    profile["stage_profiles"]["PREPARE"] = dict(profile["stage_profiles"]["GENUS"], license_features=[])
    observed = []
    def collect(p):
        observed.append(p["observation_license_features"])
        return copy.deepcopy(facts)
    with LegacyHostLease(profile["shared_lock"]) as lease:
        admission = ResourceAdmission(profile, CampaignClock.start(), lease, collect=collect)
        assert admission.admit("PREPARE", 0, [], required_path_s=10)["admitted"]
    assert observed == [[]]
