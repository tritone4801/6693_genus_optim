"""Normalize the constrained AES SDC subset and compare resolved native intent."""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
import re

from R9.physical.admission import split_tcl_list
from auto_vlsi.common import ContractError
from .physical_plan import port_bits
from .winner_input import require

OBJECTS = {"get_ports": "port", "get_clocks": "clock", "get_pins": "pin", "get_designs": "design"}
EDGES = ("rise", "fall")
LIMITS = ("min", "max")
LOAD_TOLERANCE_FF = Decimal("0.0005")
PATH_GROUPS = {"in2reg": ("port", "pin"), "in2out": ("port", "port"),
               "reg2out": ("pin", "port"), "reg2reg": ("pin", "pin")}


def words(line):
    """Separate Tcl words without evaluation, preserving nested collection syntax."""
    found = []
    token = []
    stack = []
    escaped = False
    for char in line:
        if escaped:
            token.append(char)
            escaped = False
            continue
        if char == "\\":
            escaped = True
        elif stack and char == stack[-1]:
            stack.pop()
        elif char == "{" and (not stack or stack[-1] != '"'):
            stack.append("}")
        elif char == "[" and (not stack or stack[-1] == "]"):
            stack.append("]")
        elif char == '"' and (not stack or stack[-1] == "]"):
            stack.append('"')
        elif char.isspace() and not stack:
            if token:
                found.append("".join(token))
                token = []
            continue
        elif char == ";" and not stack:
            raise ContractError("Unexpected second SDC command on a line")
        token.append(char)
    require(not stack and not escaped, "Incomplete Tcl word in bound SDC")
    if token:
        found.append("".join(token))
    return found


def scalar(word):
    result = split_tcl_list(word)
    require(len(result) == 1, "Expected one SDC scalar")
    return result[0]


def decimal(word):
    try:
        value = Decimal(scalar(word))
    except (InvalidOperation, ValueError) as error:
        raise ContractError("Malformed SDC numeric value " + word) from error
    require(value.is_finite(), "Nonfinite SDC value")
    return value


def selections(word, aliases, top):
    if word.startswith("$"):
        require(word[1:] in aliases, "Unbound native SDC collection alias " + word)
        return aliases[word[1:]]
    require(word.startswith("[") and word.endswith("]"), "SDC selector is not a resolved object query")
    command, *args = words(word[1:-1])
    if command == "list":
        return [obj for arg in args for obj in selections(arg, aliases, top)]
    if command == "current_design":
        require(not args, "Unexpected current_design selector")
        return [("design", top)]
    require(command in OBJECTS and len(args) == 1, "Unknown or ambiguous resolved SDC object query " + command)
    names = split_tcl_list(scalar(args[0]))
    require(names and all(not re.search(r"[\s*?$]", name) for name in names),
            "Unexpanded or ambiguous SDC selector")
    return [(OBJECTS[command], name.lstrip("/")) for name in names]


def options(args, flags=(), values=()):
    parsed = {}
    positional = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in flags:
            require(arg not in parsed, "Duplicate SDC flag " + arg)
            parsed[arg] = True
        elif arg in values:
            require(arg not in parsed and i+1 < len(args), "Missing or duplicate SDC option " + arg)
            i += 1
            parsed[arg] = args[i]
        else:
            require(not re.match(r"^-[A-Za-z_]", arg), "Unsupported SDC option " + arg)
            positional.append(arg)
        i += 1
    return parsed, positional


def axes(options, possible):
    specified = [key for key in possible if "-" + key in options]
    return specified or possible


@dataclass
class Intent:
    top: str = "aes"
    clock: dict = field(default_factory=dict)
    values: dict = field(default_factory=dict)
    exceptions: set = field(default_factory=set)
    propagated: set = field(default_factory=set)
    units: dict = field(default_factory=dict)
    path_groups: dict = field(default_factory=dict)
    source_latencies: dict = field(default_factory=dict)

    def put(self, kind, axes, number):
        row = (kind, *axes)
        if row in self.values:
            require(self.values[row] == number, "Conflicting effective SDC value for " + repr(row))
        self.values[row] = number


def parse_sdc(text, top="aes"):
    out = Intent(top=top)
    aliases = {}
    text = re.sub(r"\\[ \t]*\r?\n", " ", text)
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        command, *args = words(line)
        obj = lambda word: selections(word, aliases, top)
        if command == "current_design":
            require(len(args) == 1 and scalar(args[0]) == top, "Effective SDC uses another top")
        elif command in ("set", "append_to_collection"):
            require(len(args) == 2, "Unexpected Tcl variable statement in effective SDC")
            name, value = args
            if command == "set" and name == "sdc_version":
                require(decimal(value) == 2, "Unexpected SDC version")
                continue
            require(re.fullmatch(r"__coll_[0-9]+", name), "Unexpected SDC collection variable")
            if command == "append_to_collection":
                require(name in aliases, "Append to unknown SDC collection")
                aliases[name] += obj(value)
            else:
                require(name not in aliases, "Duplicate SDC collection definition")
                aliases[name] = obj(value)
        elif command == "set_units":
            require(len(args) == 2 and args[0] in ("-time", "-capacitance") and args[0] not in out.units,
                    "Unexpected effective SDC unit directive")
            out.units[args[0]] = scalar(args[1]).lower()
        elif command == "create_clock":
            flags, selectors = options(args, values=("-name", "-period", "-waveform"))
            require(not out.clock and len(selectors) == 1 and set(flags) == {"-name", "-period", "-waveform"},
                    "Expected one fully bound primary clock")
            wave = split_tcl_list(scalar(flags["-waveform"]))
            require(len(wave) == 2, "Missing clock waveform")
            out.clock = {"name": scalar(flags["-name"]), "period": decimal(flags["-period"]),
                         "waveform": tuple(decimal(v) for v in wave), "target": tuple(obj(selectors[0]))}
        elif command == "set_false_path":
            flags, extra = options(args, values=("-from", "-to"))
            require(not extra and set(flags) == {"-from", "-to"} and obj(flags["-from"]) == [("port", "reset_n")],
                    "Unexpected or broad reset timing exception")
            endpoints = obj(flags["-to"])
            require(all(kind == "pin" and name.endswith(("/SETN", "/RESETN")) for kind, name in endpoints),
                    "Reset exception includes an endpoint outside the bound asynchronous pin kinds")
            out.exceptions.update(name for _, name in endpoints)
        elif command == "set_propagated_clock":
            require(len(args) == 1, "Unresolved clock propagation scope")
            out.propagated.update(obj(args[0]))
        elif command == "set_clock_latency":
            flags, extra = options(args, flags=("-source", "-early", "-late", "-min", "-max", "-rise", "-fall"),
                                   values=("-clock",))
            require(out.clock and len(extra) == 2 and "-source" in flags and "-clock" in flags
                    and scalar(flags["-clock"]) == out.clock["name"]
                    and tuple(obj(extra[1])) == out.clock["target"], "Unqualified source clock latency assertion")
            for sense in axes(flags, ("early", "late")):
                for limit in axes(flags, LIMITS):
                    for edge in axes(flags, EDGES):
                        key = (sense, limit, edge)
                        latency = decimal(extra[0])
                        require(key not in out.source_latencies or out.source_latencies[key] == latency,
                                "Conflicting native source latency assertions")
                        out.source_latencies[key] = latency
        elif command == "group_path":
            flags, extra = options(args, values=("-name", "-from", "-to"))
            require(not extra and set(flags) == {"-name", "-from", "-to"},
                    "Unqualified optimization path group options")
            name = scalar(flags["-name"])
            require(name in PATH_GROUPS and name not in out.path_groups, "Unknown or duplicate optimization path group")
            sides = tuple(obj(flags[side]) for side in ("-from", "-to"))
            require(all(objects and len(objects) == len(set(objects)) and
                        all(kind == expected for kind, _ in objects)
                        for objects, expected in zip(sides, PATH_GROUPS[name])),
                    "Unresolved optimization path group endpoints")
            out.path_groups[name] = tuple({name for _, name in side} for side in sides)
        elif command in ("set_input_delay", "set_output_delay"):
            flags, positional = options(args, flags=("-add_delay", "-rise", "-fall", "-min", "-max", "-clock_fall"),
                                        values=("-clock",))
            require(len(positional) == 2 and "-clock" in flags, "Unresolved input/output delay")
            clock = obj(flags["-clock"])
            require(len(clock) == 1 and clock[0][0] == "clock", "Delay has an ambiguous related clock")
            for kind, name in obj(positional[1]):
                require(kind == "port", "Delay target is not a public port")
                for edge in axes(flags, EDGES):
                    for limit in axes(flags, LIMITS):
                        out.put(command, (name, edge, limit, clock[0][1], "-clock_fall" in flags), decimal(positional[0]))
        elif command in ("set_input_transition", "set_clock_transition", "set_load"):
            flags, positional = options(args, flags=("-rise", "-fall", "-min", "-max", "-pin_load"))
            require(len(positional) == 2 and ("-pin_load" in flags) == (command == "set_load"),
                    "Unresolved load or transition")
            for kind, name in obj(positional[1]):
                require(kind == ("clock" if command == "set_clock_transition" else "port"),
                        "Transition or load is bound to the wrong object type")
                for edge in axes(flags, EDGES):
                    for limit in axes(flags, LIMITS):
                        out.put(command, (name, edge, limit), decimal(positional[0]))
        elif command == "set_clock_uncertainty":
            flags, positional = options(args, flags=("-setup", "-hold"))
            require(len(positional) == 2, "Unresolved clock uncertainty")
            for kind, name in obj(positional[1]):
                require(kind == "clock", "Clock uncertainty is bound to another object type")
                for check in axes(flags, ("setup", "hold")):
                    out.put(command, (name, check), decimal(positional[0]))
        elif command == "set_clock_gating_check":
            flags, extra = options(args, flags=("-rise", "-fall"), values=("-setup", "-hold"))
            require(not extra and any(k in flags for k in ("-setup", "-hold")),
                    "Unresolved clock-gating check")
            for check in ("-setup", "-hold"):
                if check in flags:
                    for edge in axes(flags, EDGES):
                        out.put(command, (check, edge), decimal(flags[check]))
        elif command == "set_max_transition":
            flags, positional = options(args, flags=("-rise", "-fall"))
            require(len(positional) == 2 and obj(positional[1]) == [("design", top)],
                    "Maximum transition lacks the original top scope")
            for edge in axes(flags, EDGES):
                out.put(command, (top, edge), decimal(positional[0]))
        else:
            raise ContractError("Unqualified SDC command: " + command)
    require(out.clock and out.exceptions, "Clock or original async exceptions are absent")
    return out


def verify_source(intent, protocol, native_reset_endpoints):
    ports = protocol["equivalence_contract"]["ports"]
    all_ports = set(port_bits(ports))
    output = set(port_bits([p for p in ports if p["direction"] == "out"]))
    input_data = all_ports - output - {"clk", "reset_n"}
    checks = protocol["timing"]
    require(intent.units == {"-time": "1ps", "-capacitance": "1ff"} and not intent.propagated
            and not intent.path_groups and not intent.source_latencies
            and intent.clock == {"name": "primary", "period": Decimal(1000),
                                 "waveform": (Decimal(0), Decimal(500)), "target": (("port", "clk"),)},
            "Winner SDC conflicts with the frozen clock or units")
    require(Decimal(str(checks["period_s"])) * Decimal("1e12") == intent.clock["period"],
            "Original frozen period and winner SDC differ")
    expected = Intent()
    for edge in EDGES:
        for limit in LIMITS:
            expected.put("set_clock_transition", ("primary", edge, limit),
                         Decimal(str(checks["clock_transition_s"])) * Decimal("1e12"))
            for kind, names, prefix in (("set_input_delay", input_data, "input_delay"),
                                        ("set_output_delay", output, "output_delay")):
                for name in names:
                    expected.put(kind, (name, edge, limit, "primary", False),
                                 Decimal(str(checks[prefix + "_" + limit + "_s"])) * Decimal("1e12"))
            for name in input_data | {"reset_n"}:
                expected.put("set_input_transition", (name, edge, limit),
                             Decimal(str(checks["input_transition_s"])) * Decimal("1e12"))
            for name in output:
                expected.put("set_load", (name, edge, limit),
                             Decimal(str(checks["output_load_F"])) * Decimal("1e15"))
        expected.put("set_max_transition", ("aes", edge), Decimal(str(checks["max_transition_s"])) * Decimal("1e12"))
        expected.put("set_clock_gating_check", ("-setup", edge), Decimal(0))
    for check in ("setup", "hold"):
        expected.put("set_clock_uncertainty", ("primary", check),
                     Decimal(str(checks[check + "_uncertainty_s"])) * Decimal("1e12"))
    require(compare_values(expected.values, intent.values) == [], "Bound source SDC conflicts with the frozen effective values")
    require(intent.exceptions == set(native_reset_endpoints), "Winner reset-exception scope differs from native Genus endpoints")
    return all_ports


def compare_values(expected, actual):
    result = []
    for key in sorted(expected.keys() | actual.keys()):
        left, right = expected.get(key), actual.get(key)
        tolerance = LOAD_TOLERANCE_FF if key[0] == "set_load" else Decimal(0)
        if left is None or right is None or abs(left-right) > tolerance:
            result.append({"key": list(key), "source": str(left) if left is not None else None,
                           "effective": str(right) if right is not None else None})
    return result


def qualified_path_groups(groups, source, public_ports):
    if not groups:
        return True
    if groups.keys() != PATH_GROUPS.keys():
        return False
    in_from, reg_to = groups["in2reg"]
    reg_from, out_to = groups["reg2out"]
    outputs = {key[1] for key in source.values if key[0] == "set_load"}
    return (in_from == public_ports-outputs and out_to == outputs
            and groups["in2out"] == (in_from, out_to)
            and groups["reg2reg"] == (reg_from, reg_to)
            and all(pin.endswith("/CLK") for pin in reg_from)
            and all(pin.endswith(("/D", "/SETN", "/RESETN")) for pin in reg_to))


def parity(source, effective, *, stage, objects, public_ports, propagated_native,
           endpoint_readback=None, view="AV_TT"):
    units = [row[1:] for row in objects if row[0] == "units"]
    require(len(units) == 1 and len(units[0]) == 2, "Native time/capacitance unit evidence is absent")
    def unit(value, scales):
        match = re.fullmatch(r"([0-9.]+)([a-z]+)", value.lower())
        return match and match[2] in scales and Decimal(match[1])*scales[match[2]] == 1
    units_ok = bool(unit(units[0][0], {"ps": 1, "ns": 1000}) and
                    unit(units[0][1], {"ff": 1, "pf": 1000}))
    ports = [row[1] for row in objects if row[0] == "port"]
    clocks = [row[1:] for row in objects if row[0] == "clock"]
    stage_propagated = stage in ("cts", "route")
    allowed_clock = {("clock", source.clock["name"]), *source.clock["target"]}
    effective_values = effective.values
    expected_values = source.values
    if stage_propagated and not any(k[0] == "set_clock_transition" for k in effective_values):
        expected_values = {k: v for k, v in source.values.items() if k[0] != "set_clock_transition"}
    mismatches = compare_values(expected_values, effective_values)
    native_names = {source.clock["name"], view + "/" + source.clock["name"]}
    clock_ok = (source.clock == effective.clock and len(clocks) == 1 and len(clocks[0]) == 2
                and clocks[0][0] in native_names and decimal(clocks[0][1]) == source.clock["period"])
    endpoints = {"missing": sorted(source.exceptions - effective.exceptions),
                 "extra": sorted(effective.exceptions - source.exceptions)}
    endpoint_ok = not any(endpoints.values())
    objects_ok = endpoint_readback is not None and set(endpoint_readback) == source.exceptions
    checks = {"units": units_ok and (not effective.units or effective.units == source.units),
              "resolved_public_ports": set(ports) == public_ports and len(ports) == len(public_ports),
              "clock_definition": clock_ok, "stage_clock_propagation": propagated_native == stage_propagated
                  and effective.propagated <= (allowed_clock if stage_propagated else set()),
              "frozen_clock_source_latency": all(latency == 0 for latency in effective.source_latencies.values()),
              "effective_numeric_and_port_scope": not mismatches, "exact_reset_exceptions": endpoint_ok,
              "native_reset_endpoint_objects": objects_ok,
              "qualified_optimization_path_groups": (not effective.path_groups or stage != "import")
                  and qualified_path_groups(effective.path_groups, source, public_ports)}
    return {
        "stage": stage, "status": "PASS" if all(checks.values()) else "MISMATCH_OR_INCOMPLETE",
        "checks": checks, "unit_readback": units[0], "clock": source.clock["name"],
        "native_clock_objects": clocks, "analysis_view": view,
        "period_ps": str(source.clock["period"]), "waveform_ps": [str(x) for x in source.clock["waveform"]],
        "expected_propagation": "propagated" if stage_propagated else "ideal", "observed_propagation": propagated_native,
        "clock_source_latency_readback_ps": {" ".join(key): str(latency)
                                             for key, latency in effective.source_latencies.items()},
        "effective_values_count": len(effective_values), "mismatches": mismatches,
        "optimization_path_groups": {name: {"from_count": len(sides[0]), "to_count": len(sides[1])}
                                     for name, sides in effective.path_groups.items()},
        "reset_endpoint_count": len(source.exceptions), "reset_endpoint_delta": endpoints,
        "expected_public_bits": len(public_ports), "observed_public_bits": len(ports),
        "native_reset_objects_count": len(endpoint_readback) if endpoint_readback is not None else None,
    }
