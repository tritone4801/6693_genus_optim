"""Slang-typed lookup recognition; unsupported regions stay unchanged.

The recognizer uses resolved symbols and expressions, never module filenames
or textual table patterns. Source slices are used only after semantic binding.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import shlex
import pyslang as sl
from pyslang import ast as a
from .common import ContractError, file_ref, identity

FRONTEND = {"name": "pyslang", "version": sl.__version__, "adapter": "typed_lut_v1"}


def constant_int(expr):
    value = expr.constant
    if value is None or value.hasUnknown() or not isinstance(value.value, sl.SVInt):
        raise ContractError("Expected a fully known elaborated integer constant")
    return int(value.value)


def function_hash(table):
    if len(table) != 256 or any(type(v) is not int or not 0 <= v < 256 for v in table):
        raise ContractError("Expected a complete binary 8-to-8 function")
    return identity("auto_vlsi.byte_function.v1", list(table))


def source_span(manager, syntax, root):
    if syntax is None:
        raise ContractError("No concrete source span")
    span = syntax.sourceRange
    if manager.isMacroLoc(span.start) or manager.isMacroLoc(span.end) or span.start.buffer != span.end.buffer:
        raise ContractError("Macro-generated or cross-buffer replacement is unsupported")
    path = manager.getFullPath(span.start.buffer).resolve()
    if not path.is_relative_to(Path(root).resolve()):
        raise ContractError("Replacement is outside the original source bundle")
    # SourceRange end is exclusive, as checked against the actual slang API.
    raw = path.read_bytes()[span.start.offset:span.end.offset]
    return {"path": path.relative_to(root).as_posix(), "start": span.start.offset,
            "end": span.end.offset, "text": raw.decode("utf-8"),
            "source_sha256": file_ref(path)["sha256"]}


class ElaboratedDesign:
    def __init__(self, root, spec):
        self.root = Path(root).resolve()
        self.spec = spec
        self.driver = sl.driver.Driver()
        self.driver.addStandardArgs()
        # Driver parses its own command-line grammar; quote file/define tokens.
        def quote(token):
            if any(c in str(token) for c in ('"', '\n', '\r')):
                raise ContractError("Unsupported compiler argument")
            return '"' + str(token).replace("\\", "/") + '"'
        args = ["slang", "--top", spec.top, "--std=" + spec.language]
        if spec.compilation_unit_policy == "single_unit":
            args += ["--single-unit"]
        args += ["-I" + quote(self.root/d) for d in spec.include_dirs]
        args += ["-D" + quote(d) for d in spec.defines]
        args += ["-G" + quote(p) for p in spec.parameters]
        args += [quote(self.root/p) for p in spec.sources]
        if not (self.driver.parseCommandLine(" ".join(args)) and self.driver.processOptions() and self.driver.parseAllSources()):
            raise ContractError("RTL parsing or compiler-option resolution failed")
        self.compilation = self.driver.createCompilation()
        self.ast = self.compilation.getRoot()
        diagnostics = self.compilation.getAllDiagnostics()
        if self.compilation.hasIssuedErrors:
            self.driver.reportCompilation(self.compilation, False)
            self.driver.reportDiagnostics(False)
            raise ContractError("RTL elaboration failed")
        tops = list(self.ast.topInstances)
        if len(tops) != 1 or tops[0].name != spec.top:
            raise ContractError("Elaborated top differs from the frozen design")
        self.top = tops[0]
        self.manager = self.driver.sourceManager

    def structure_hash(self):
        """Typed concrete structure, ignoring trivia and source locations.

        Operator nesting, identifier connectivity, repeated references, widths,
        signedness, hierarchy and evaluated constants are retained. This is a
        conservative structural identity, not a circuit-isomorphism oracle.
        """
        def syntax(node):
            if node is None:
                return None
            if isinstance(node, sl.parsing.Token):
                return [node.kind.name, node.valueText]
            return [node.kind.name, [syntax(child) for child in node]]
        typed = []
        def visit(node):
            if isinstance(node, a.Expression):
                value = node.constant
                typed.append({"kind": node.kind.name, "width": node.type.bitWidth if node.type.isIntegral else None,
                              "signed": node.type.isSigned if node.type.isIntegral else None,
                              "constant": str(value) if value is not None else None})
            elif isinstance(node, a.InstanceSymbol):
                typed.append({"kind": "Instance", "definition": node.definition.name,
                              "ports": [(p.name, p.type.bitWidth, p.type.isSigned) for p in node.body.portList]})
        self.ast.visit(visit)
        return identity("auto_vlsi.typed_concrete_structure.v1", {
            "syntax": [syntax(t.root) for t in self.driver.syntaxTrees], "typed": typed,
            "parameters": self.spec.parameters, "frontend": FRONTEND})

    def ports(self):
        result = []
        for p in self.top.body.portList:
            if not isinstance(p, a.PortSymbol) or not p.type.isIntegral:
                raise ContractError("Unsupported top-level interface")
            result.append({"name": p.name, "direction": p.direction.name.lower(),
                           "width": p.type.bitWidth, "signed": p.type.isSigned})
        return result

    def dependencies(self):
        files, edges = set(), []
        for b in self.manager.getAllBuffers():
            path = self.manager.getFullPath(b)
            if not path or not path.is_file():
                continue
            path = path.resolve()
            if not path.is_relative_to(self.root):
                raise ContractError("An RTL include escaped the frozen source bundle: " + str(path))
            relative = path.relative_to(self.root).as_posix()
            files.add(relative)
            parent = self.manager.getIncludedFrom(b)
            if parent:
                p = self.manager.getFullPath(parent.buffer).resolve().relative_to(self.root).as_posix()
                edges.append({"from": p, "to": relative, "include_offset": parent.offset})
        return sorted(files - set(self.spec.sources)), sorted(edges, key=lambda r: (r["from"], r["include_offset"], r["to"]))

    def inventory(self):
        instances, regions, unsupported = [], [], []
        def net_binding(expr):
            if isinstance(expr, a.AssignmentExpression):
                expr = expr.left
            if not isinstance(expr, (a.NamedValueExpression, a.RangeSelectExpression, a.ElementSelectExpression)):
                return None
            symbol = expr.getSymbolReference()
            if symbol is None or isinstance(symbol, (a.ParameterSymbol, a.EnumValueSymbol)):
                return None
            selection = None
            if isinstance(expr, a.RangeSelectExpression):
                try:
                    selection = [constant_int(expr.left), constant_int(expr.right)]
                except ContractError:
                    return None
            elif isinstance(expr, a.ElementSelectExpression):
                try:
                    selection = [constant_int(expr.selector)]
                except ContractError:
                    return None
            return {"symbol": symbol.hierarchicalPath, "selection": selection,
                    "width": expr.type.bitWidth, "signed": expr.type.isSigned}
        def visit(n):
            if not isinstance(n, a.InstanceSymbol):
                return
            instance = {"path": n.hierarchicalPath, "definition": n.definition.name,
                        "connections": [{"port": c.port.name, "direction": c.port.direction.name.lower(),
                                         "width": c.port.type.bitWidth,
                                         "expression": str(c.expression.syntax) if c.expression else None,
                                         "net_binding": net_binding(c.expression)}
                                        for c in n.portConnections]}
            instances.append(instance)
            try:
                region = self._lookup_region(n)
                if region:
                    regions.append(region)
            except ContractError as error:
                unsupported.append({"instance": n.hierarchicalPath, "reason": str(error)})
        self.ast.visit(visit)
        dependencies, edges = self.dependencies()
        manifest = self.spec.source_manifest(self.root, dependencies, edges)
        shared_outputs = []
        for producer in instances:
            for output in producer["connections"]:
                if output["direction"] != "out" or output["net_binding"] is None:
                    continue
                consumers = [{"instance": consumer["path"], "port": inp["port"]}
                    for consumer in instances if consumer["path"] != producer["path"]
                    for inp in consumer["connections"]
                    if inp["direction"] == "in" and inp["net_binding"] == output["net_binding"]]
                if len(consumers) >= 2:
                    shared_outputs.append({"producer": producer["path"], "port": output["port"],
                                           "net_binding": output["net_binding"], "consumers": consumers})
        return {"schema_version": "auto_vlsi.elaborated_inventory.v1", "frontend": FRONTEND,
                "ports": self.ports(), "instances": instances, "regions": regions,
                "shared_outputs": shared_outputs,
                "unsupported_regions": unsupported, "source_manifest": manifest,
                "elaboration_key": self.spec.elaboration_key(manifest, FRONTEND)}

    def _lookup_region(self, instance):
        body = list(instance.body)
        tables = [n for n in body if isinstance(n, a.NetSymbol) and
                  isinstance(n.type.canonicalType, a.FixedSizeUnpackedArrayType) and
                  n.type.canonicalType.elementType.bitWidth == 8 and
                  n.type.canonicalType.range.width == 256]
        if not tables:
            return None
        if len(tables) != 1:
            raise ContractError("Multiple candidate tables in one leaf are unsupported")
        table = tables[0]
        t = table.type.canonicalType
        if {t.range.left, t.range.right} != {0, 255} or t.elementType.isSigned:
            raise ContractError("Ambiguous table index or element signedness")
        # This supported leaf grammar has exactly two wire ports, declarations,
        # and continuous assignments. Procedures, hidden state, hierarchy and
        # auxiliary functions require a different qualified transformation.
        allowed = (a.PortSymbol, a.NetSymbol, a.ContinuousAssignSymbol)
        if any(not isinstance(n, allowed) for n in body):
            raise ContractError("Lookup module contains unsupported state, logic or dependencies")
        ports = list(instance.body.portList)
        if len(ports) != 2 or any(p.type.isSigned or p.type.bitWidth % 8 for p in ports):
            raise ContractError("Lookup leaf requires two unsigned byte-vector ports")
        inputs = [p for p in ports if p.direction == a.ArgumentDirection.In]
        outputs = [p for p in ports if p.direction == a.ArgumentDirection.Out]
        if len(inputs) != 1 or len(outputs) != 1 or inputs[0].type.bitWidth != outputs[0].type.bitWidth:
            raise ContractError("Lookup port directions/widths are unsupported")
        values, sites = {}, []
        for n in body:
            if not isinstance(n, a.ContinuousAssignSymbol):
                continue
            expr = n.assignment
            if not isinstance(expr, a.AssignmentExpression) or expr.isCompound or expr.isNonBlocking:
                raise ContractError("Unsupported assignment kind")
            left, right = expr.left, expr.right
            if isinstance(left, a.ElementSelectExpression) and left.value.getSymbolReference() == table:
                index, value = constant_int(left.selector), constant_int(right)
                if index in values or not 0 <= index < 256 or not 0 <= value < 256:
                    raise ContractError("Incomplete/multiply driven/ambiguous table")
                values[index] = value
            elif isinstance(right, a.ElementSelectExpression) and right.value.getSymbolReference() == table:
                selector = right.selector
                if not isinstance(left, a.RangeSelectExpression) or not isinstance(selector, a.RangeSelectExpression):
                    raise ContractError("Lookup wiring requires resolved byte ranges")
                if (left.type.bitWidth != 8 or selector.type.bitWidth != 8 or selector.type.isSigned or
                    selector.value.getSymbolReference() != inputs[0].internalSymbol or
                    left.value.getSymbolReference() != outputs[0].internalSymbol):
                    raise ContractError("Lookup is not a separable direct input-byte to output-byte mapping")
                if not isinstance(n.syntax.parent, sl.syntax.ContinuousAssignSyntax) or len(n.syntax.parent.assignments) != 1:
                    raise ContractError("Multiple continuous assignments in one statement are unsupported")
                sites.append({"assignment": source_span(self.manager, n.syntax.parent, self.root),
                    "input": source_span(self.manager, selector.syntax, self.root),
                    "output": source_span(self.manager, left.syntax, self.root),
                    "input_bits": [constant_int(selector.left), constant_int(selector.right)],
                    "output_bits": [constant_int(left.left), constant_int(left.right)]})
            else:
                raise ContractError("Unexpected driver or hidden table dependency")
        if set(values) != set(range(256)) or len(sites)*8 != inputs[0].type.bitWidth:
            raise ContractError("Lookup table or byte-use coverage is incomplete")
        for key in ("input_bits", "output_bits"):
            seen = [i for site in sites for i in range(min(site[key]), max(site[key])+1)]
            if sorted(seen) != list(range(inputs[0].type.bitWidth)):
                raise ContractError("Overlapping or missing byte wiring")
        table_values = [values[i] for i in range(256)]
        return {"instance": instance.hierarchicalPath, "definition": instance.definition.name,
                "table_symbol": table.hierarchicalPath, "table": table_values,
                "function_hash": function_hash(table_values), "sites": sites,
                "pure_combinational": True, "byte_separable": True,
                "interface": [{"name": p.name, "direction": p.direction.name.lower(),
                               "width": p.type.bitWidth, "signed": p.type.isSigned} for p in ports],
                "support_reason": "complete constant unsigned 256x8 wire table with exhaustive direct byte bindings"}
