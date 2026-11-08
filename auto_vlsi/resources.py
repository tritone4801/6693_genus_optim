"""Live host admission and the existing project-wide exclusion inode.

The user permits serial execution when resources cannot support parallel work.
One qualified lane is therefore a complete supported execution profile; it does
not create a second clock, relax the four-core ceiling, or weaken evidence.
"""
from __future__ import annotations
from dataclasses import dataclass
import getpass
import os
from pathlib import Path
import re
import socket
import stat
import subprocess
import time
from .common import ContractError, finite, identity, read_json, write_json
from .runtime import admit_memory, check_cpu_topology, process_identity
from .state import boot_id, boottime

GIB = 1024**3


def _command(argv):
    started_utc, started = time.time(), time.monotonic()
    try:
        r = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, timeout=15)
        result = {"argv": argv, "exit_code": r.returncode, "stdout": r.stdout, "stderr": r.stderr}
    except (OSError, subprocess.TimeoutExpired) as exc:
        result = {"argv": argv, "exit_code": None, "stdout": "", "stderr": str(exc)}
    return dict(result, started_utc=started_utc, ended_utc=time.time(), wall_s=time.monotonic()-started)


def parse_topology(text):
    result = []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        fields = line.split(",")
        if len(fields) != 4 or fields[3] not in ("Y", "N"):
            raise ContractError("Incomplete physical topology observation")
        cpu, core, socket_id = map(int, fields[:3])
        result.append({"cpu": cpu, "core": core, "socket": socket_id, "online": fields[3] == "Y"})
    if not result or len({r["cpu"] for r in result}) != len(result):
        raise ContractError("Empty or duplicate CPU topology")
    return result


def parse_license(text, feature):
    pattern = r"Users of " + re.escape(feature) + r":\s*\(Total of (\d+) licenses? issued;\s*Total of (\d+) licenses? in use\)"
    matches = re.findall(pattern, text)
    if len(matches) != 1:
        return {"feature": feature, "state": "UNKNOWN", "available": None}
    total, used = map(int, matches[0])
    if used > total:
        raise ContractError("Inconsistent license availability observation")
    return {"feature": feature, "state": "OBSERVED_ADVISORY", "issued": total, "in_use": used, "available": total-used}


def _mount(path):
    result = _command(["findmnt", "-n", "-o", "FSTYPE,OPTIONS,TARGET", "--target", str(path)])
    fields = result["stdout"].strip().split(maxsplit=2)
    if result["exit_code"] != 0 or len(fields) != 3:
        raise ContractError("Writable filesystem/mount is not established")
    return {"filesystem": fields[0], "options": fields[1].split(","), "target": fields[2], "observation": result}


def lock_identity(path):
    p = Path(path)
    s = p.lstat()
    if not stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode):
        raise ContractError("Shared exclusion anchor must be an existing regular file")
    return {"path": str(p), "canonical_path": str(p.resolve(strict=True)),
            "dev": s.st_dev, "ino": s.st_ino, "uid": s.st_uid}


def collect_live_facts(profile, *, cpu_mask=None):
    inherited = sorted(os.sched_getaffinity(0))
    topology_raw = _command(["lscpu", "-p=CPU,CORE,SOCKET,ONLINE"])
    if topology_raw["exit_code"] != 0:
        raise ContractError("Physical topology discovery failed")
    topology = parse_topology(topology_raw["stdout"])
    pool = profile["cpu_pool"]
    if cpu_mask is None:
        check_cpu_topology(topology, inherited, pool)
        selected = pool
    else:
        check_cpu_topology(topology, pool, pool)
        selected = list(cpu_mask)
        if set(inherited) != set(selected) or selected not in profile["lane_masks"]:
            raise ContractError("A native launch observer may not widen its inherited lane")
    # Explicit helpers remain inside the declared project pool/lane too.
    os.sched_setaffinity(0, set(selected))
    licenses = profile.get("bound_license_observations")
    features = profile.get("observation_license_features",
        sorted({f for p in profile.get("stage_profiles", {}).values() for f in p.get("license_features", [])}))
    if licenses is None:
        licenses = {}
        for feature in features:
            raw = _command([profile["lmutil"], "lmstat", "-f", feature])
            licenses[feature] = dict(parse_license(raw["stdout"], feature), raw=raw)
    # Potentially slow advisory license queries precede live memory/storage
    # sampling, so a freshly stamped receipt never hides an old memory sample.
    root = Path(profile["writable_root"]).resolve(strict=True)
    s = root.stat()
    vfs = os.statvfs(root)
    available = None
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            available = int(line.split()[1])*1024
    if available is None:
        raise ContractError("Memory admission observation is missing")
    helper_current = next(int(x.split()[1])*1024 for x in Path("/proc/self/status").read_text().splitlines() if x.startswith("VmRSS:"))
    return {"schema_version": "auto_vlsi.live_resources.v1", "observed_utc": time.time(),
        "observed_boottime": boottime(), "boot_id": boot_id(), "host": socket.getfqdn(),
        "user": getpass.getuser(), "uid": os.getuid(), "inherited_affinity": inherited,
        "cpu_scope": "controller_pool" if cpu_mask is None else "native_lane",
        "helper_affinity": sorted(os.sched_getaffinity(0)), "topology": topology,
        "available_memory_bytes": available,
        "helper_current_bytes": helper_current,
        "writable_root": {"path": str(root), "dev": s.st_dev, "ino": s.st_ino, "uid": s.st_uid,
                          "directory": stat.S_ISDIR(s.st_mode), "writable": os.access(root, os.W_OK | os.X_OK),
                          "free_bytes": vfs.f_bavail*vfs.f_frsize, "free_inodes": vfs.f_favail, "mount": _mount(root)},
        "shared_lock": lock_identity(profile["shared_lock"]["path"]),
        "licenses": licenses}


class LegacyHostLease:
    """Hold the same existing exclusion inode as all historical native jobs.

    Never create, truncate, rewrite or unlink this file. Inherited descriptors
    keep the exclusion alive while a stage outlives its controller.
    """
    def __init__(self, binding):
        self.binding, self.fd = dict(binding), None

    def acquire(self):
        import fcntl
        expected = self.binding
        if lock_identity(expected["path"]) != expected or expected["uid"] != os.getuid():
            raise ContractError("Shared project exclusion identity changed")
        fd = os.open(expected["path"], os.O_RDWR | os.O_NOFOLLOW)
        try:
            verify_inherited_lock(fd, expected, acquire=True)
        except BaseException:
            os.close(fd)
            raise
        self.fd = fd
        return self

    def check(self):
        if self.fd is None:
            raise ContractError("Campaign does not hold the existing host exclusion")
        verify_inherited_lock(self.fd, self.binding, acquire=True)

    def close(self):
        if self.fd is not None:
            # Closing, rather than LOCK_UN, preserves inherited holders.
            os.close(self.fd)
            self.fd = None

    def __enter__(self):
        return self.acquire()

    def __exit__(self, *args):
        self.close()


def verify_inherited_lock(fd, binding, *, acquire=True):
    import fcntl
    s = os.fstat(fd)
    if not stat.S_ISREG(s.st_mode) or (s.st_dev, s.st_ino, s.st_uid) != (binding["dev"], binding["ino"], binding["uid"]):
        raise ContractError("Inherited exclusion descriptor differs from its bound inode")
    if lock_identity(binding["path"]) != binding:
        raise ContractError("Existing project exclusion path was replaced or redirected")
    if acquire:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ContractError("Another native owner holds the existing project exclusion") from exc


def validate_profile(profile):
    if profile.get("schema_version") != "auto_vlsi.resource_profile.v1":
        raise ContractError("A versioned native resource profile is required")
    if profile.get("memory_soft_bytes") != 12*GIB or profile.get("system_reserve_bytes") != 16*GIB:
        amendment = profile.get("user_resource_amendment", {})
        if (amendment.get("version") != "user_actual_resources_20261104_v1" or
                amendment.get("report_actual_resources") is not True or not amendment.get("authority") or
                type(profile.get("memory_soft_bytes")) is not int or profile["memory_soft_bytes"] <= 0 or
                type(profile.get("system_reserve_bytes")) is not int or profile["system_reserve_bytes"] <= 0):
            raise ContractError("Changed resource envelope lacks the current explicit user amendment")
    pool, lanes = profile.get("cpu_pool", []), profile.get("lane_masks", [])
    if len(pool) != 4 or len(set(pool)) != 4 or len(lanes) not in (1, 2):
        raise ContractError("Four physical-core representatives and one or two lanes are required")
    if any(len(mask) != 2 or len(set(mask)) != 2 or not set(mask) <= set(pool) for mask in lanes):
        raise ContractError("Every enabled native lane uses two declared cores")
    if len(set(c for mask in lanes for c in mask)) != 2*len(lanes):
        raise ContractError("Enabled lanes overlap physical-core representatives")
    if len(lanes) == 1 and profile.get("serial_fallback_authorized") is not True:
        raise ContractError("Serial resource fallback lacks the current user contract")
    for kind, p in profile.get("stage_profiles", {}).items():
        if not isinstance(p.get("memory_bound_bytes"), int) or p["memory_bound_bytes"] <= 0:
            raise ContractError("Stage memory bound is unqualified: " + kind)
        if finite(p.get("cap_s"), "stage cap") <= 0 or not p.get("qualification_evidence"):
            raise ContractError("Stage limits need actual qualification evidence: " + kind)
        if any(type(p.get(k)) is not int or p[k] < 0 for k in ("incremental_peak_bytes", "incremental_peak_inodes")):
            raise ContractError("Stage storage prediction is not qualified: " + kind)
    if profile.get("helper_memory_bound_bytes", 0) <= 0:
        raise ContractError("Controller/helper memory growth is not bounded")
    return identity("auto_vlsi.resource_profile.v1", profile)


class ResourceAdmission:
    def __init__(self, profile, clock, lease, *, collect=collect_live_facts, license_manager=None):
        self.profile, self.clock, self.lease, self.collect = profile, clock, lease, collect
        self.profile_id = validate_profile(profile)
        self.license_manager = license_manager

    def admit(self, kind, lane, active, *, required_path_s, retained_growth_bytes=0, retained_growth_inodes=0,
              forwarded_licenses=None):
        if finite(required_path_s, "complete remaining path") < 0:
            raise ContractError("Negative remaining path estimate")
        if any(type(v) is not int or v < 0 for v in (retained_growth_bytes, retained_growth_inodes)):
            raise ContractError("Invalid retained growth prediction")
        p = self.profile
        self.lease.check()
        if kind not in p["stage_profiles"]:
            raise ContractError("No qualified stage profile for " + kind)
        stage = p["stage_profiles"][kind]
        features = stage.get("license_features", [])
        request = dict(p, observation_license_features=features)
        if "license_probe" in p:
            if forwarded_licenses is not None:
                if set(forwarded_licenses) != set(features):
                    raise ContractError("Supervisor license scope differs from controller admission")
                request["bound_license_observations"] = {f: dict(forwarded_licenses[f],
                    source="CONTROLLER_FORWARDED", probe_wall_s=0) for f in features}
            elif self.license_manager:
                request["bound_license_observations"] = {f: self.license_manager.observe(f) for f in features}
            elif features:
                raise ContractError("Advisory license policy has no bound observer")
            else:
                request["bound_license_observations"] = {}
        facts = self.collect(request)
        self.lease.check()
        reasons = []
        if (facts["host"], facts["user"], facts["uid"]) != (p["host"], p["user"], p["uid"]):
            reasons.append("HOST_IDENTITY_CHANGED")
        try:
            permitted = p["cpu_pool"] if facts.get("cpu_scope") == "native_lane" else facts["inherited_affinity"]
            check_cpu_topology(facts["topology"], permitted, p["cpu_pool"])
            if facts.get("cpu_scope") == "native_lane" and facts["helper_affinity"] != p["lane_masks"][lane]:
                reasons.append("NATIVE_OBSERVER_MASK_CHANGED")
        except (KeyError, ValueError):
            reasons.append("PHYSICAL_TOPOLOGY_CHANGED")
        if lane not in range(len(p["lane_masks"])) or any(a["lane"] == lane for a in active):
            reasons.append("LANE_UNAVAILABLE")
        if len(active) >= len(p["lane_masks"]):
            reasons.append("QUALIFIED_CONCURRENCY_LIMIT")
        memory = admit_memory(active, stage["memory_bound_bytes"], facts["available_memory_bytes"],
            soft_bytes=p["memory_soft_bytes"], reserve_bytes=p["system_reserve_bytes"],
            helper_bound_bytes=p["helper_memory_bound_bytes"], helper_current_bytes=facts["helper_current_bytes"])
        if not memory["admitted"]:
            reasons.append("MEMORY_RESERVE_OR_GROWTH")
        root = facts["writable_root"]
        expected = p["writable_root_identity"]
        if (root["path"], root["dev"], root["ino"], root["uid"]) != (expected["path"], expected["dev"], expected["ino"], expected["uid"]):
            reasons.append("WRITABLE_ROOT_CHANGED")
        mount = root["mount"]
        if not root["directory"] or not root["writable"] or mount["filesystem"] in ("nfs", "nfs4", "cifs") or "noquota" not in mount["options"]:
            reasons.append("LOCAL_NOQUOTA_WRITE_DOMAIN_NOT_PROVEN")
        peak_bytes, peak_inodes = stage["incremental_peak_bytes"], stage["incremental_peak_inodes"]
        needed_bytes = retained_growth_bytes + max(5*GIB, 2*peak_bytes)
        needed_inodes = retained_growth_inodes + max(10000, 2*peak_inodes)
        if root["free_bytes"] < needed_bytes or root["free_inodes"] < needed_inodes:
            reasons.append("STORAGE_HEADROOM")
        for feature in stage.get("license_features", []):
            observation = facts["licenses"].get(feature, {"available": None})
            if "license_probe" in p:
                from .license_probe import verify_observation
                try:
                    verify_observation(observation, p["license_probe"], feature, facts["observed_utc"])
                except (ContractError, KeyError, TypeError):
                    reasons.append("LICENSE_OBSERVATION_STALE_OR_INVALID:" + feature)
            in_flight = sum(feature in p["stage_profiles"][a["kind"]].get("license_features", []) for a in active)
            capacity = p["qualified_license_capacities"].get(feature, 0)
            if in_flight >= capacity or observation["available"] == 0:
                reasons.append("LICENSE_WAIT:" + feature)
            elif observation["available"] is None:
                allowed_unknown = (p.get("unknown_license_policy") == "qualified_single_no_wait_attempt" or
                    (p.get("execution_context") == "QUALIFICATION" and p.get("unknown_license_policy") == "bounded_single_checkout_probe"))
                if not allowed_unknown:
                    reasons.append("LICENSE_AVAILABILITY_UNKNOWN:" + feature)
        if self.clock.remaining() < required_path_s:
            reasons.append("COMPLETE_PATH_DOES_NOT_FIT")
        if time.time()-facts["observed_utc"] > p["observation_max_age_s"]:
            reasons.append("RESOURCE_OBSERVATION_STALE")
        receipt = {"schema_version": "auto_vlsi.admission.v1", "resource_profile_sha256": self.profile_id,
            "kind": kind, "lane": lane, "cpu_ids": p["lane_masks"][lane] if lane in range(len(p["lane_masks"])) else [],
            "admitted": not reasons, "reasons": reasons, "facts": facts, "memory": memory,
            "required_remaining_path_s": required_path_s, "remaining_s": self.clock.remaining(),
            "required_free_bytes": needed_bytes, "required_free_inodes": needed_inodes,
            "shared_lock": self.lease.binding, "active_stages": active,
            "observed_utc": time.time(), "observed_boottime": boottime()}
        if "license_probe" in p:
            receipt["license_probe_wall_s"] = sum(o["probe_wall_s"] for o in facts["licenses"].values())
        return dict(receipt, sha256=identity("auto_vlsi.admission.v1", receipt))


class HostRegistry:
    """One project owner and at most one formal main campaign across contexts."""
    def __init__(self, path, lease, *, project_id):
        self.path, self.lease, self.project_id = Path(path).resolve(), lease, project_id
        self.generation = None

    def claim(self, *, context_id, context_kind, campaign_root, clock_anchor, protocol_sha256,
              prior_terminal, parent_campaign=None, comparison=None):
        self.lease.check()
        if context_kind not in ("MAIN", "QUALIFICATION", "CONFIRMATION", "COMPARISON", "COMPARISON_CONFIRMATION"):
            raise ContractError("Unknown host-owner context")
        if context_kind in ("MAIN", "COMPARISON") and clock_anchor["budget_s"] != 18000:
            raise ContractError("A formal search has exactly one five-hour clock")
        if context_kind in ("COMPARISON", "COMPARISON_CONFIRMATION"):
            from .study import verify_registration
            verify_registration(comparison, campaign_root, context_id, context_kind, clock_anchor["budget_s"])
        value = read_json(self.path) if self.path.exists() else {
            "schema_version": "auto_vlsi.host_registry.v1", "project_id": self.project_id,
            "generation": 0, "main_campaign_id": None, "active_context": None, "contexts": []}
        if value["project_id"] != self.project_id:
            raise ContractError("Host registry belongs to another project")
        # Historical identities remain binding after another context becomes
        # active. Comparing only the active actor would let a MAIN resume after
        # confirmation replace its original evidence root or five-hour clock.
        previous = next((a for a in value["contexts"] if a["context_id"] == context_id), None)
        if previous:
            if previous["context_kind"] != context_kind:
                raise ContractError("A context identity cannot change its kind")
            if any(clock_anchor[k] != previous["clock"][k] for k in
                   ("started_utc", "deadline_utc", "budget_s", "started_boottime", "boot_id")):
                raise ContractError("Resume cannot renew or replace the host-owner clock")
            if (previous["protocol_sha256"] != protocol_sha256 or
                    previous["campaign_root"] != str(Path(campaign_root).resolve())):
                raise ContractError("Resume changed protocol or evidence root")
            if previous["parent_campaign"] != parent_campaign:
                raise ContractError("Resume changed the sealed-parent provenance")
            if previous.get("comparison") != comparison:
                raise ContractError("Resume changed the precommitted comparison role")
        prior = value["active_context"]
        if prior:
            if prior["context_id"] != context_id:
                if not prior_terminal(prior):
                    raise ContractError("Prior native context or descendants remain unresolved")
            else:
                old = prior["clock"]
                if any(clock_anchor[k] != old[k] for k in ("started_utc", "deadline_utc", "budget_s", "started_boottime", "boot_id")):
                    raise ContractError("Resume cannot renew or replace the host-owner clock")
                if prior["protocol_sha256"] != protocol_sha256 or prior["campaign_root"] != str(Path(campaign_root).resolve()):
                    raise ContractError("Resume changed protocol or evidence root")
        if context_kind == "MAIN":
            if value["main_campaign_id"] not in (None, context_id):
                raise ContractError("The authorized main campaign already exists; use its original resume path")
            value["main_campaign_id"] = context_id
        if context_kind == "CONFIRMATION":
            if not parent_campaign or parent_campaign["campaign_id"] != value["main_campaign_id"] or parent_campaign.get("sealed") is not True:
                raise ContractError("Confirmation needs the read-only sealed main campaign")
        if context_kind == "COMPARISON_CONFIRMATION":
            guided = next((a for a in value["contexts"] if a.get("comparison", {}).get("manifest") ==
                           comparison["manifest"] and a["context_kind"] == "COMPARISON" and
                           a["comparison"]["method"] == "JOINT_GUIDED"), None)
            if not guided or not parent_campaign or parent_campaign["campaign_id"] != guided["context_id"] or not prior_terminal(guided):
                raise ContractError("Attribution needs the sealed new guided arm")
        value["generation"] += 1
        self.generation = value["generation"]
        actor = {"context_id": context_id, "context_kind": context_kind,
                 "campaign_root": str(Path(campaign_root).resolve()), "clock": clock_anchor,
                 "protocol_sha256": protocol_sha256, "generation": self.generation,
                 "owner_process": process_identity(os.getpid()), "parent_campaign": parent_campaign,
                 "shared_lock": self.lease.binding}
        if comparison is not None:
            actor["comparison"] = comparison
        value["active_context"] = actor
        value["contexts"].append(actor)
        write_json(self.path, value, replace=self.path.exists())
        return actor

    def check(self, context_id):
        self.lease.check()
        value = read_json(self.path)
        active = value["active_context"]
        if active["context_id"] != context_id or active["generation"] != self.generation:
            raise ContractError("Stale host-controller generation")
        return active
