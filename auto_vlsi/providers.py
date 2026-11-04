"""Deterministic public-provider adapters; no target QoR is an input."""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import re
import pyslang as sl
from .common import ContractError, canonical, identity, sha256


def _names(declaration):
    first, last = declaration.split(":")
    a, b = re.fullmatch(r"([A-Za-z_]+)([0-9]+)", first).groups()
    c, d = re.fullmatch(r"([A-Za-z_]+)([0-9]+)", last).groups()
    if a != c or int(b) > int(d):
        raise ContractError("Invalid SLP declaration range")
    return [a + str(i) for i in range(int(b), int(d)+1)]


def read_slp(path):
    """Read the pinned, explicit GateName Output Inputs straight-line grammar."""
    text = Path(path).read_text()
    before, body = text.split("begin SLP", 1)
    body, after = body.split("end SLP", 1)
    fields = dict(re.findall(r"(?m)^(Inputs|Outputs|Internal):\s*(\S+)\s*$", before))
    inputs, outputs, internal = (_names(fields[k]) for k in ("Inputs", "Outputs", "Internal"))
    if len(inputs) != 8 or len(outputs) != 8:
        raise ContractError("Provider SLP is not an 8-to-8 circuit")
    known = set(inputs)
    nodes, depths, uses = [], {k: 0 for k in inputs}, Counter()
    canonical_nodes = {name: ["input", i] for i, name in enumerate(inputs)}
    for line in body.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 4 or parts[0] not in ("AND", "XOR", "XNOR"):
            raise ContractError("Unsupported NIST straight-line operation")
        op, dst, left, right = parts
        if dst in known or dst not in internal + outputs or left not in known or right not in known:
            raise ContractError("SLP dependency/driver closure failed")
        nodes.append((op, dst, left, right))
        uses.update((left, right))
        depths[dst] = 1 + max(depths[left], depths[right])
        known.add(dst)
        canonical_nodes[dst] = ["node", len(nodes)-1]
    if any(x not in known for x in outputs):
        raise ContractError("SLP output is undriven")
    structure = {"inputs": 8, "nodes": [[op, canonical_nodes[l], canonical_nodes[r]] for op, _, l, r in nodes],
                 "outputs": [canonical_nodes[x] for x in outputs], "bit_order": "index_0_is_msb"}
    return {"inputs": inputs, "outputs": outputs, "nodes": nodes,
            "structure_hash": identity("auto_vlsi.bit_dag.v1", structure),
            "operator_counts": dict(Counter(n[0] for n in nodes)), "node_count": len(nodes),
            "gate_depth": max(depths[x] for x in outputs), "max_fanout": max(uses.values())}


def emit_slp(path, module):
    circuit = read_slp(path)
    lines = ["// Derived from the pinned NIST Circuit Complexity SLP; see provider manifest.",
             f"module {module}(input wire [7:0] data_i, output wire [7:0] data_o);"]
    wires = circuit["inputs"] + [x[1] for x in circuit["nodes"]]
    lines += ["wire " + ", ".join(wires) + ";"]
    lines += [f"assign {name} = data_i[{7-i}];" for i, name in enumerate(circuit["inputs"])]
    for op, dst, left, right in circuit["nodes"]:
        expression = f"{left} {'&' if op == 'AND' else '^'} {right}"
        if op == "XNOR":
            expression = "~(" + expression + ")"
        lines.append(f"assign {dst} = {expression};")
    lines += [f"assign data_o[{7-i}] = {name};" for i, name in enumerate(circuit["outputs"])]
    return ("\n".join(lines + ["endmodule", ""]).encode(), circuit)


def project_canright_package(path):
    """Project exactly the three public symbols required by the unmasked leaf.

    Syntax-node selection preserves their original bytes and records the source.
    Unrelated SoC register packages are not fictional dependencies of this leaf.
    """
    tree = sl.syntax.SyntaxTree.fromFile(str(path))
    chosen = []
    def visit(n):
        take = False
        if isinstance(n, sl.syntax.ParameterDeclarationSyntax):
            take = any(d.name.valueText == "AES_OP_WIDTH" for d in n.declarators if hasattr(d, "name"))
        elif isinstance(n, sl.syntax.TypedefDeclarationSyntax):
            take = n.name.valueText == "ciph_op_e"
        elif isinstance(n, sl.syntax.FunctionDeclarationSyntax):
            take = str(n.prototype.name).strip() == "aes_mvm"
        if take:
            chosen.append(n)
            return sl.ast.VisitAction.Skip
    tree.root.visit(visit)
    if len(chosen) != 3:
        raise ContractError("Canright dependency projection no longer matches pinned syntax")
    raw = Path(path).read_bytes()
    parts, bindings = [], []
    for n in chosen:
        span = n.sourceRange
        body = raw[span.start.offset:span.end.offset]
        # A parameter declaration's parent owns the trailing semicolon.
        if isinstance(n, sl.syntax.ParameterDeclarationSyntax) and not body.rstrip().endswith(b";"):
            if raw[span.end.offset:span.end.offset+1] != b";":
                raise ContractError("Unexpected parameter delimiter")
            body += b";"
        parts.append(body)
        bindings.append({"kind": str(n.kind), "start": span.start.offset, "end": span.end.offset})
    content = (b"// Copyright lowRISC contributors. Apache-2.0; see retained LICENSE.\n"
               b"// Deterministic dependency projection from the pinned aes_pkg.sv.\n"
               b"package aes_pkg;\n" + b"\n".join(parts) + b"\nendpackage\n")
    return content, {"source_sha256": sha256(path), "selected_symbols": ["AES_OP_WIDTH", "ciph_op_e", "aes_mvm"],
                     "source_spans": bindings, "projection_version": "slang_syntax_exact_v1"}


def canright_wrapper(direction):
    module = "av_canright_" + direction
    mode = "CIPH_FWD" if direction == "forward" else "CIPH_INV"
    content = f"""// Adapter for the pinned OpenTitan unmasked combinational Canright implementation.
module {module}(input wire [7:0] data_i, output wire [7:0] data_o);
aes_sbox_canright leaf(.op_i(aes_pkg::{mode}), .data_i(data_i), .data_o(data_o));
endmodule
""".encode()
    return module, content


def flatten_canright_matrices(projected, package):
    """Preserve array index order while using portable 64-bit constant matrices.

    The upstream array initializer maps its first byte to index zero. In the
    packed representation that byte occupies bits 63:56, hence 8*(7-j)+i.
    This adapter is pinned and both resulting directions must pass actual HDL C0.
    """
    old_type = b"logic [7:0] mat_a [8]"
    old_index = b"mat_a[j][i]"
    if projected.count(old_type) != 1 or projected.count(old_index) != 1:
        raise ContractError("Pinned Canright matrix function changed")
    projected = projected.replace(old_type, b"logic [63:0] mat_a").replace(old_index, b"mat_a[8*(7-j)+i]")
    pattern = rb"parameter logic \[7:0\] (A2X|X2A|X2S|S2X) \[8\] = '\{([^;]+)\};"
    matches = re.findall(pattern, package)
    if sorted(m[0] for m in matches) != [b"A2X", b"S2X", b"X2A", b"X2S"]:
        raise ContractError("Pinned Canright matrix constants changed")
    package = re.sub(pattern, lambda m: b"parameter logic [63:0] " + m[1] + b" = {" + m[2] + b"};", package)
    return projected, package


def syntax_modules(paths):
    """Inventory provider modules from parsed syntax, retaining exact module spans."""
    modules = {}
    for p in paths:
        path = Path(p)
        tree = sl.syntax.SyntaxTree.fromFile(str(path))
        raw = path.read_bytes()
        def visit(n):
            if isinstance(n, sl.syntax.ModuleDeclarationSyntax) and n.header.moduleKeyword.valueText == "module":
                name = n.header.name.valueText
                if name in modules:
                    raise ContractError("Duplicate provider module")
                counts = Counter()
                instances = []
                def child(x):
                    if isinstance(x, sl.syntax.BinaryExpressionSyntax):
                        counts[x.operatorToken.valueText] += 1
                    elif isinstance(x, sl.syntax.HierarchyInstantiationSyntax):
                        instances.extend([x.type.valueText] * len([i for i in x.instances if hasattr(i, "decl")]))
                n.visit(child)
                span = n.sourceRange
                modules[name] = {"source": str(path), "content": raw[span.start.offset:span.end.offset],
                                 "operators": dict(counts), "instances": instances,
                                 "source_span": [span.start.offset, span.end.offset]}
                return sl.ast.VisitAction.Skip
        tree.root.visit(visit)
    return modules


def provider_closure(modules, top):
    result, pending, visiting = [], set(), set()
    def add(name):
        if name in visiting:
            raise ContractError("Provider dependency cycle")
        if name in pending:
            return
        if name not in modules:
            raise ContractError("Unresolved provider module: " + name)
        visiting.add(name)
        for child in sorted(set(modules[name]["instances"])):
            add(child)
        visiting.remove(name)
        pending.add(name)
        result.append(name)
    add(top)
    return result


def explorer_representative(paths, prefix):
    modules = syntax_modules(paths)
    candidates = sorted(n for n in modules if n.startswith(prefix))
    inventory = []
    for name in candidates:
        def cost(n):
            return sum(modules[n]["operators"].values()) + sum(cost(c) for c in modules[n]["instances"])
        closure = provider_closure(modules, name)
        inventory.append({"module": name, "expanded_binary_operators": cost(name),
                          "dependency_modules": len(closure)})
    if not inventory:
        raise ContractError("No supported modules in pinned provider family")
    selected = min(inventory, key=lambda r: (r["expanded_binary_operators"], r["dependency_modules"], r["module"]))
    name = selected["module"]
    closure = provider_closure(modules, name)
    content = b"// Utsav Banerjee, AES S-Box Explorer. MIT; see retained LICENSE.\n" + b"\n".join(modules[n]["content"] for n in closure) + b"\n"
    return name, content, {"selected": selected, "inventory": inventory, "closure": closure,
                           "static_policy": "expanded_binary_operator_count_then_dependency_count_then_name_v1"}
