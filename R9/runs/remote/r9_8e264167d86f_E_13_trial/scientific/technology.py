"""Read the selected Liberty inputs without inferring native Genus units.

Library units describe these files only.  SDC/database/report units must be
qualified by the native discovery receipt before generating measured trials.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re


class TechnologyError(ValueError):
    pass


_SCALES = {
    "time": {"s": 1.0, "ms": 1e-3, "us": 1e-6, "ns": 1e-9, "ps": 1e-12, "fs": 1e-15},
    "capacitance": {"f": 1.0, "mf": 1e-3, "uf": 1e-6, "nf": 1e-9, "pf": 1e-12, "ff": 1e-15, "af": 1e-18},
    "voltage": {"v": 1.0, "mv": 1e-3},
}
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"


def unit_scale(value: str, quantity: str) -> float:
    match = re.fullmatch(rf"\s*({_NUMBER})\s*([A-Za-z]+)\s*", value.strip('"'))
    if not match or quantity not in _SCALES or match[2].lower() not in _SCALES[quantity]:
        raise TechnologyError(f"Unsupported {quantity} unit: {value!r}")
    result = float(match[1]) * _SCALES[quantity][match[2].lower()]
    if not math.isfinite(result) or result <= 0:
        raise TechnologyError(f"Invalid {quantity} unit: {value!r}")
    return result


def _uncomment(text: str) -> str:
    # Preserve quoted strings, including URLs or escaped quotes.
    return re.sub(r'"(?:\\.|[^"\\])*"|/\*.*?\*/|//[^\n]*',
                  lambda m: m[0] if m[0].startswith('"') else " " * len(m[0]),
                  text, flags=re.S)


def _end(text: str, start: int) -> int:
    depth, quoted, escaped = 0, False, False
    for index in range(start, len(text)):
        char = text[index]
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
    raise TechnologyError("Truncated Liberty group")


def _group(text: str, kind: str, name: str | None = None) -> tuple[str, str]:
    expression = rf"\b{re.escape(kind)}\s*\(\s*(\"[^\"]*\"|[^()]+?)\s*\)\s*\{{"
    matches = [m for m in re.finditer(expression, text) if name is None or m[1].strip('" ') == name]
    if len(matches) != 1:
        raise TechnologyError(f"Expected exactly one {kind}({name or '*'}) group; found {len(matches)}")
    match = matches[0]
    opening = match.end() - 1
    return match[1].strip('" '), text[opening + 1:_end(text, opening)]


def _direct(text: str) -> str:
    """Remove nested group bodies so a timing attribute cannot shadow a pin."""
    result, cursor = [], 0
    while cursor < len(text):
        match = re.search(r'"(?:\\.|[^"\\])*"|\{', text[cursor:])
        if match is None:
            result.append(text[cursor:])
            break
        start = cursor + match.start()
        if text[start] == '"':
            stop = cursor + match.end()
            result.append(text[cursor:stop])
        else:
            stop = _end(text, start) + 1
            result.append(text[cursor:start] + " " * (stop - start))
        cursor = stop
    return "".join(result)


def _attribute(body: str, name: str, *, required: bool = True) -> str | None:
    values = re.findall(rf"\b{re.escape(name)}\s*:\s*(\"(?:\\.|[^\"\\])*\"|[^;]+)\s*;", _direct(body))
    if not values and not required:
        return None
    if len(values) != 1:
        raise TechnologyError(f"Expected exactly one {name}; found {len(values)}")
    return values[0].strip().strip('"')


def _numeric(value: str, name: str, *, positive: bool = False) -> float:
    if not re.fullmatch(_NUMBER, value):
        raise TechnologyError(f"Invalid numeric {name}: {value!r}")
    result = float(value)
    if not math.isfinite(result) or (positive and result <= 0):
        raise TechnologyError(f"Invalid {name}: {value!r}")
    return result


def parse_liberty_header(path: str | Path) -> dict:
    path = Path(path).resolve()
    data = path.read_bytes()
    text = _uncomment(data.decode("utf-8"))
    library_name, body = _group(text, "library")
    # Only the library header precedes the first cell.  Avoid repeatedly walking
    # the large timing tables when collecting header attributes.
    cell_start = re.search(r"\bcell\s*\(", body)
    header = body[:cell_start.start()] if cell_start else body
    cap_matches = re.findall(rf"\bcapacitive_load_unit\s*\(\s*({_NUMBER})\s*,\s*([A-Za-z]+)\s*\)\s*;", header)
    if len(cap_matches) != 1:
        raise TechnologyError("Missing/duplicate capacitive_load_unit")
    time_raw = _attribute(header, "time_unit")
    voltage_raw = _attribute(header, "voltage_unit")
    cap_raw = "".join(cap_matches[0])
    result = {
        "schema": "liberty_header_v1", "path": str(path),
        "sha256": hashlib.sha256(data).hexdigest(), "library_name": library_name,
        "revision": _attribute(header, "revision"), "delay_model": _attribute(header, "delay_model"),
        "date": _attribute(header, "date", required=False),
        "time_unit": {"raw": time_raw, "seconds_per_unit": unit_scale(time_raw, "time")},
        "capacitance_unit": {"raw": cap_raw, "farads_per_unit": unit_scale(cap_raw, "capacitance")},
        "voltage_unit": {"raw": voltage_raw, "volts_per_unit": unit_scale(voltage_raw, "voltage")},
        "nom_voltage_V": _numeric(_attribute(header, "nom_voltage"), "nom_voltage", positive=True) * unit_scale(voltage_raw, "voltage"),
        "nom_temperature_C": _numeric(_attribute(header, "nom_temperature"), "nom_temperature"),
        "nom_process": _numeric(_attribute(header, "nom_process"), "nom_process", positive=True),
        "default_operating_conditions": _attribute(header, "default_operating_conditions"),
        "default_max_transition": _attribute(header, "default_max_transition", required=False),
        "area_unit": "library_area", "native_session_units_qualified": False,
    }
    _, operating = _group(header, "operating_conditions", result["default_operating_conditions"])
    result["operating_conditions"] = {
        "name": result["default_operating_conditions"],
        "process": _numeric(_attribute(operating, "process"), "operating_conditions.process", positive=True),
        "temperature_C": _numeric(_attribute(operating, "temperature"), "operating_conditions.temperature"),
        "voltage_V": _numeric(_attribute(operating, "voltage"), "operating_conditions.voltage", positive=True) * unit_scale(voltage_raw, "voltage"),
    }
    return result


def extract_reference_capacitance(path: str | Path, cell: str = "INVx1_ASAP7_75t_L",
                                  pin: str = "A", multiplier: float = 4.0) -> dict:
    if not math.isfinite(multiplier) or multiplier <= 0:
        raise TechnologyError("Load multiplier must be finite and positive")
    header = parse_liberty_header(path)
    text = _uncomment(Path(path).read_text(encoding="utf-8"))
    _, cell_body = _group(text, "cell", cell)
    if _attribute(cell_body, "dont_use", required=False) == "true":
        raise TechnologyError("Reference cell is marked dont_use")
    _, pin_body = _group(cell_body, "pin", pin)
    if _attribute(pin_body, "direction") != "input":
        raise TechnologyError("Reference capacitance requires an input pin")
    values = {}
    for field in ("capacitance", "rise_capacitance", "fall_capacitance"):
        value = _attribute(pin_body, field, required=False)
        if value is not None:
            values[field] = _numeric(value, field, positive=True)
    if not values:
        raise TechnologyError("No scalar/rise/fall reference pin capacitance")
    native = max(values.values())
    capacitance = native * header["capacitance_unit"]["farads_per_unit"]
    return {
        "schema": "reference_capacitance_v1", "library_path": header["path"],
        "library_sha256": header["sha256"], "library_name": header["library_name"],
        "cell": cell, "pin": pin, "selection_rule": "max_of_present_scalar_rise_fall_capacitance",
        "raw_values": values, "raw_unit": header["capacitance_unit"]["raw"],
        "selected_raw_value": native, "reference_capacitance_F": capacitance,
        "multiplier": multiplier, "resolved_load_per_output_F": multiplier * capacitance,
        "native_cell_availability_qualified": False,
    }


def resolve_profile(paths: list[str | Path], native_readbacks: dict | None = None) -> dict:
    """Collect file facts; no native qualification is manufactured from headers."""
    if not paths:
        raise TechnologyError("An explicit nonempty Liberty selection is required")
    libraries = [parse_liberty_header(path) for path in paths]
    for field in ("nom_voltage_V", "nom_temperature_C", "nom_process", "delay_model"):
        if len({lib[field] for lib in libraries}) != 1:
            raise TechnologyError(f"Incoherent selected Liberty {field}")
    return {"schema": "selected_liberty_profile_v1", "libraries": libraries,
            "area_unit": "library_area", "native_readbacks": native_readbacks,
            "native_qualified": False}


def liberty_cell_areas(paths: list[str | Path]) -> dict:
    """Exact cell-to-library area table, including the source's bare area lines.

    These locked libraries omit the semicolon on cell ``area``.  Accept only
    that single scalar line in the cell header, never a nested timing value.
    """
    result = {}
    for path in paths:
        header = parse_liberty_header(path)
        text = _uncomment(Path(path).read_text(encoding="utf-8"))
        for match in re.finditer(r'\bcell\s*\(\s*("[^"]+"|[^()]+?)\s*\)\s*\{', text):
            cell = match[1].strip('" ')
            start = match.end()
            opening = text.find("{", start)
            prefix = text[start:opening if opening >= 0 else len(text)]
            values = re.findall(rf"(?m)^\s*area\s*:\s*({_NUMBER})\s*;?\s*$", prefix)
            if len(values) != 1:
                raise TechnologyError(f"Missing/duplicate cell area: {cell}")
            area = _numeric(values[0], f"{cell}.area", positive=True)
            key = (header["library_name"], cell)
            if key in result:
                raise TechnologyError(f"Duplicate selected library/cell: {key}")
            result[key] = {"area": area, "raw_area": values[0],
                           "library_sha256": header["sha256"], "library_path": header["path"]}
    if not result:
        raise TechnologyError("Selected Liberty files contain no cells")
    return result


def lef_cell_areas(paths: list[str | Path]) -> dict:
    result = {}
    for path in paths:
        path = Path(path)
        data = path.read_bytes()
        text = data.decode("utf-8")
        for match in re.finditer(r"(?ms)^MACRO\s+(\S+)\s*$\n(.*?)^END\s+\1\s*$", text.replace("\r\n", "\n")):
            values = re.findall(rf"(?m)^\s*SIZE\s+({_NUMBER})\s+BY\s+({_NUMBER})\s*;\s*$", match[2])
            if len(values) != 1 or match[1] in result:
                raise TechnologyError(f"Missing/duplicate LEF SIZE for {match[1]}")
            width, height = (_numeric(value, "LEF SIZE", positive=True) for value in values[0])
            result[match[1]] = {"width": width, "height": height, "area": width * height,
                                "path": str(path.resolve()), "sha256": hashlib.sha256(data).hexdigest()}
    if not result:
        raise TechnologyError("No selected LEF macro areas")
    return result


def resolve_tutorial_profile(root: str | Path, native_readbacks: dict | None = None) -> dict:
    """Separate reproducible bundled PDK identity from actual cell revisions.

    A LEF VERSION is its syntax version.  The tutorial bundle does not supply
    an authenticated upstream PDK release mapping; do not invent an official
    tag from filenames or the LEF header.
    """
    root = Path(root).resolve()
    contract = json.loads((root / "config" / "project_contract.json").read_text(encoding="utf-8"))
    selected = contract["technology"]["default_paths"]
    source_lock = json.loads((root / "sources" / "SOURCE_LOCK.json").read_text(encoding="utf-8"))
    locked = {item["local_path"]: item for item in source_lock["files"]}
    libraries = [root / path for path in selected if path.endswith(".lib")]
    profile = resolve_profile(libraries, native_readbacks)
    physical = []
    for relative in selected:
        if relative.endswith(".lib"):
            continue
        path = root / relative
        data = path.read_bytes()
        source = locked.get(relative)
        if source is None:
            raise TechnologyError(f"Selected physical view is not in source lock: {relative}")
        record = {"path": str(path), "sha256": hashlib.sha256(data).hexdigest(),
                  "bundle_repository": source["repository"], "bundle_commit": source["commit"],
                  "bundle_path": source["path"], "git_blob": source["git_blob"]}
        if path.suffix.lower() == ".lef":
            text = data.decode("utf-8")
            version = re.findall(r"(?m)^\s*VERSION\s+(\S+)\s*;", text)
            record["lef_syntax_version"] = version[0] if len(version) == 1 else None
            record["view_kind"] = "technology_LEF" if "techlef/" in relative else "cell_LEF"
        else:
            record["view_kind"] = "QRC"
            record["upstream_release_from_header"] = None
        physical.append(record)
    return {**profile, "requested_profile": contract["technology"]["default_profile"],
            "vt": contract["technology"]["vt"], "corner_label": contract["technology"]["corner_label"],
            "timing_model": contract["technology"]["timing_model"],
            "geometry_scale": contract["technology"]["geometry_scale"],
            "pdk_revision_identity": {"kind": "exact_pinned_tutorial_bundled_physical_views",
                                      "upstream_official_release": None,
                                      "upstream_provenance_status": "not_disclosed_by_source_lock_no_official_tag_inferred",
                                      "views": physical},
            "standard_cell_revision_identity": [{key: value for key, value in lib.items()
                                                   if key in {"path", "sha256", "library_name", "revision", "date"}}
                                                for lib in profile["libraries"]],
            "reference_capacitance": extract_reference_capacitance(next(path for path in libraries if "INVBUF" in path.name))}
