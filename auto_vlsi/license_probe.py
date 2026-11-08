"""Campaign-owned advisory license observations with a bounded circuit breaker."""
import re
import subprocess
import time
from pathlib import Path

from .common import ContractError, file_ref, identity, read_json, write_json
from .state import boot_id, boottime


def checkout_failed(text):
    return bool(re.search(r"(?im)(?:licen[cs]e|checkout)[^\n]*(?:denied|failed|unavailable|not available)|"
                          r"(?:unable|failed) to (?:check\s*out|obtain)[^\n]*licen[cs]e", text))


def frozen_query(executable, server):
    if not re.fullmatch(r"[0-9]{1,5}@[A-Za-z0-9.-]+", server):
        raise ContractError("The observed Cadence license server needs a single explicit port and host")
    return {"id": "cadence_serial_advisory_v1", "executable": file_ref(executable), "server": server,
            "positive_ttl_s": 60, "zero_ttl_s": 60, "probe_timeout_s": 2,
            "unknown_retry_delay_s": 10, "open_after": 3, "open_cooldown_s": 120}


def query_identity(settings, feature):
    return identity("auto_vlsi.license_feature_query.v1", {"settings": settings, "feature": feature})


def verify_observation(observation, settings, feature, observed_utc):
    if (observation["feature"] != feature or observation["query_identity"] != query_identity(settings, feature)
            or not 0 <= observed_utc-observation["decision_utc"] <= settings["positive_ttl_s"]):
        raise ContractError("Advisory observation is stale or bound to another query")
    available = observation["available"]
    if available is not None and available > 0:
        if (observation["state"] != "OBSERVED_ADVISORY" or not
                0 <= observed_utc-observation["observed_utc"] <= settings["positive_ttl_s"]):
            raise ContractError("A stale advisory license count cannot authorize a launch")
    if available is None and observation["state"] not in ("UNKNOWN", "PROBE_ERROR", "CIRCUIT_OPEN"):
        raise ContractError("An explicit license zero cannot become unknown permission")


class LicenseProbeManager:
    def __init__(self, directory, settings, *, run=subprocess.run, clock=boottime, wall=time.time):
        self.path = Path(directory)/"license_observation_state.json"
        self.settings, self.run, self.clock, self.wall = settings, run, clock, wall
        current = {"schema_version": "auto_vlsi.license_probe_state.v1",
                   "policy": settings, "boot_id": boot_id(), "features": {}}
        self.state = read_json(self.path) if self.path.exists() else current
        if any(self.state[k] != current[k] for k in ("schema_version", "policy", "boot_id")):
            raise ContractError("Persisted license backoff belongs to another policy or boot")

    def _save(self):
        write_json(self.path, self.state, replace=self.path.exists())

    def _unknown(self, entry, now):
        entry["unknown_streak"] += 1
        duration = (self.settings["open_cooldown_s"] if entry["unknown_streak"] >= self.settings["open_after"]
                    else self.settings["unknown_retry_delay_s"])
        entry["next_probe_boottime"] = now+duration

    def observe(self, feature):
        from .resources import parse_license
        now, wall = self.clock(), self.wall()
        entry = self.state["features"].setdefault(feature, {"unknown_streak": 0, "next_probe_boottime": 0,
            "last": None, "explicit_zero_unconfirmed": False, "zero_observed_utc": None, "checkout_failures": 0})
        key = query_identity(self.settings, feature)
        if now < entry["next_probe_boottime"]:
            last = entry["last"] or {"available": None, "state": "UNKNOWN", "observed_utc": None}
            state = last["state"]
            if last["available"] is None and entry["unknown_streak"] >= self.settings["open_after"]:
                state = "CIRCUIT_OPEN"
            available = 0 if entry["explicit_zero_unconfirmed"] else last["available"]
            if available == 0:
                state = "EXPLICIT_ZERO"
            return dict(last, feature=feature, query_identity=key, state=state, available=available,
                        zero_observed_utc=entry["zero_observed_utc"], probe_wall_s=0, source="PERSISTED", decision_utc=wall)

        executable = self.settings["executable"]
        if file_ref(executable["path"]) != executable:
            raise ContractError("Bound FlexNet query executable changed")
        argv = [executable["path"], "lmstat", "-c", self.settings["server"], "-f", feature]
        started = self.clock()
        # Reserve the probe before running it so an interrupted process cannot
        # cause immediate duplicate queries on restart.
        entry["next_probe_boottime"] = started+self.settings["unknown_retry_delay_s"]
        entry["last"] = None
        self._save()
        try:
            result = self.run(argv, capture_output=True, text=True, timeout=self.settings["probe_timeout_s"])
            retained = [line.strip() for line in result.stdout.splitlines() if re.match(
                r"^\s*(?:License server status:|Vendor daemon status|cdslmd:|Users of "+re.escape(feature)+r":)", line)]
            raw = {"argv": argv, "exit_code": result.returncode, "selected_output_lines": retained,
                   "stderr": result.stderr[:2048]}
            reading = parse_license(result.stdout, feature) if result.returncode == 0 else {"state": "PROBE_ERROR", "available": None}
        except (OSError, subprocess.TimeoutExpired, ContractError) as error:
            raw = {"argv": argv, "exit_code": None, "error": str(error)}
            reading = {"state": "PROBE_ERROR", "available": None}
        finished, observed_utc = self.clock(), self.wall()
        entry["last"] = dict(reading, observed_utc=observed_utc, raw=raw)
        if reading["available"] is None:
            self._unknown(entry, finished)
        else:
            zero = reading["available"] == 0
            entry.update(unknown_streak=0, explicit_zero_unconfirmed=zero, zero_observed_utc=observed_utc if zero else None,
                         next_probe_boottime=finished+self.settings["zero_ttl_s" if zero else "positive_ttl_s"])
        self._save()
        state, available = reading["state"], reading["available"]
        if entry["explicit_zero_unconfirmed"]:
            state, available = "EXPLICIT_ZERO", 0
        return dict(entry["last"], feature=feature, query_identity=key, state=state, available=available,
                    zero_observed_utc=entry["zero_observed_utc"], probe_wall_s=finished-started,
                    source="NEW_PROBE", decision_utc=observed_utc)

    def record_checkout_failure(self, features, stage_id):
        changed = False
        for feature in features:
            entry = self.state["features"][feature]
            if entry.get("last_checkout_failure_stage") == stage_id:
                continue
            changed = True
            entry["checkout_failures"] += 1
            entry["last_checkout_failure_stage"] = stage_id
            entry["last"] = {"available": None, "state": "PROBE_ERROR", "observed_utc": self.wall()}
            self._unknown(entry, self.clock())
        if changed:
            self._save()
        return changed
