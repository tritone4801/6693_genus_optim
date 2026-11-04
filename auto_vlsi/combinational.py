"""Fail-closed typed analysis of the supported binary combinational subset.

This certifies absence of binary-domain storage and combinational cycles. It
does not claim equivalence for X/Z inputs; C0 separately checks four-state
outputs for every binary byte input and full-top C1 remains mandatory.
"""
from __future__ import annotations
from collections import defaultdict
from pyslang import ast as a
from .common import ContractError, identity, sha256
from .frontend import constant_int


def _references(expr):
    refs = set()
    if expr is None:
        return refs
    def visit(n):
        if isinstance(n, a.HierarchicalValueExpression):
            raise ContractError("Cross-hierarchy references are outside the combinational subset")
        if isinstance(n, a.NamedValueExpression):
            if not isinstance(n.symbol, (a.ParameterSymbol, a.EnumValueSymbol)):
                refs.add(n.symbol)
        if isinstance(n, a.CallExpression) and n.isSystemCall and n.constant is None:
            raise ContractError("A runtime system call is not a pure combinational expression")
    expr.visit(visit)
    return refs


def _target(expr):
    if isinstance(expr, a.NamedValueExpression):
        return expr.symbol, set(range(expr.type.bitWidth))
    if isinstance(expr, a.RangeSelectExpression):
        if getattr(expr.selectionKind, "value", expr.selectionKind) != 0:
            raise ContractError("Indexed variable range assignments are unsupported")
        lo, hi = sorted((constant_int(expr.left), constant_int(expr.right)))
        return expr.value.getSymbolReference(), set(range(lo, hi+1))
    if isinstance(expr, a.ElementSelectExpression):
        index = constant_int(expr.selector)
        symbol = expr.value.getSymbolReference()
        width = expr.type.bitWidth
        return symbol, set(range(index*width, (index+1)*width))
    raise ContractError("Unsupported combinational assignment target")


def _merge(left, right):
    result = {k: set(v) for k, v in left.items()}
    for key, bits in right.items():
        result.setdefault(key, set()).update(bits)
    return result


def _intersection(branches):
    keys = set.intersection(*(set(b) for b in branches)) if branches else set()
    return {k: set.intersection(*(set(b[k]) for b in branches)) for k in keys}


def _statement(stmt):
    """Return guaranteed writes, possible writes, reads for a supported block."""
    if stmt is None or isinstance(stmt, a.EmptyStatement):
        return {}, {}, set()
    if isinstance(stmt, a.BlockStatement):
        if stmt.blockKind != a.StatementBlockKind.Sequential:
            raise ContractError("Concurrent procedural blocks are unsupported")
        return _statement(stmt.body)
    if isinstance(stmt, a.StatementList):
        guaranteed, possible, reads = {}, {}, set()
        for child in stmt.list:
            g, p, r = _statement(child)
            guaranteed, possible = _merge(guaranteed, g), _merge(possible, p)
            reads |= r
        return guaranteed, possible, reads
    if isinstance(stmt, a.ExpressionStatement) and isinstance(stmt.expr, a.AssignmentExpression):
        e = stmt.expr
        if e.isNonBlocking or e.isCompound or e.timingControl is not None:
            raise ContractError("Nonblocking, compound or delayed assignment is unsupported")
        symbol, bits = _target(e.left)
        writes = {symbol: bits}
        return writes, writes, _references(e.right)
    if isinstance(stmt, a.ConditionalStatement):
        branches = [_statement(stmt.ifTrue), _statement(stmt.ifFalse)]
        reads = set().union(*(b[2] for b in branches))
        for condition in stmt.conditions:
            reads |= _references(condition.expr)
        return _intersection([b[0] for b in branches]), _merge(branches[0][1], branches[1][1]), reads
    if isinstance(stmt, a.CaseStatement):
        selector = stmt.expr
        while (isinstance(selector, a.ConversionExpression) and selector.isImplicit and
               selector.operand.type.isIntegral and not selector.operand.type.isSigned and
               selector.type.bitWidth >= selector.operand.type.bitWidth):
            selector = selector.operand
        width = selector.type.bitWidth
        if stmt.condition != a.CaseStatementCondition.Normal or not 0 < width <= 8:
            raise ContractError("Only complete ordinary small binary cases are supported")
        values, branches = set(), []
        for item in stmt.items:
            for expr in item.expressions:
                value = constant_int(expr)
                if value in values:
                    raise ContractError("Duplicate/ambiguous case item")
                values.add(value)
            branches.append(_statement(item.stmt))
        if stmt.defaultCase is not None:
            branches.append(_statement(stmt.defaultCase))
        elif values != set(range(1 << width)):
            raise ContractError("Incomplete case would retain a previous value")
        possible, reads = {}, _references(stmt.expr)
        for _, p, r in branches:
            possible, reads = _merge(possible, p), reads | r
        return _intersection([b[0] for b in branches]), possible, reads
    raise ContractError("Unsupported combinational statement: " + stmt.kind.name)


def _sensitivity(timing):
    if isinstance(timing, a.ImplicitEventControl):
        return None
    if isinstance(timing, a.SignalEventControl):
        if timing.edge is not None and getattr(timing.edge, "value", timing.edge) != 0:
            raise ContractError("An edge-sensitive process is stateful")
        if timing.iffCondition is not None:
            raise ContractError("Conditional event sensitivity is unsupported")
        return _references(timing.expr)
    if isinstance(timing, a.EventListControl):
        lists = [_sensitivity(t) for t in timing.events]
        if any(x is None for x in lists):
            raise ContractError("Ambiguous mixed event sensitivity")
        return set().union(*lists)
    raise ContractError("A delay or non-combinational timing control is unsupported")


def certify_combinational(design):
    graph, driven, functions, procedures = defaultdict(set), defaultdict(set), set(), []
    def add_driver(left, reads):
        symbol, bits = _target(left)
        graph[symbol] |= reads
        driven[symbol] |= bits
    def visit(n):
        if isinstance(n, a.SubroutineSymbol):
            functions.add(n)
            return a.VisitAction.Skip
        if isinstance(n, a.ProceduralBlockSymbol):
            if n.procedureKind not in (a.ProceduralBlockKind.Always, a.ProceduralBlockKind.AlwaysComb):
                raise ContractError("Initial/final/clocked/latch processes are not combinational")
            statement, sensitive = n.body, None
            if isinstance(statement, a.TimedStatement):
                sensitive = _sensitivity(statement.timing)
                statement = statement.stmt
            elif n.procedureKind == a.ProceduralBlockKind.Always:
                raise ContractError("An ordinary always block needs complete level sensitivity")
            guaranteed, possible, reads = _statement(statement)
            if not possible or any(bits != guaranteed.get(symbol, set()) for symbol, bits in possible.items()):
                raise ContractError("A procedural path leaves a value unassigned (latch)")
            if sensitive is not None and not reads-set(possible) <= sensitive:
                raise ContractError("Explicit sensitivity omits a value read by the block")
            for symbol, bits in possible.items():
                # Keep self-dependencies. The supported procedural subset is
                # deliberately conservative about read-after-write temporaries;
                # dropping written symbols would hide real feedback/storage.
                graph[symbol] |= reads
                driven[symbol] |= bits
            procedures.append(n.hierarchicalPath)
            return a.VisitAction.Skip
        if isinstance(n, a.ContinuousAssignSymbol):
            assignment = n.assignment
            if not isinstance(assignment, a.AssignmentExpression) or assignment.timingControl is not None or n.delay is not None:
                raise ContractError("Unsupported continuous driver")
            add_driver(assignment.left, _references(assignment.right))
            return a.VisitAction.Skip
        if isinstance(n, a.VariableSymbol) and n.initializer is not None:
            raise ContractError("A module variable initializer adds hidden initial behavior")
        if isinstance(n, a.NetSymbol) and n.delay is not None:
            raise ContractError("Delayed nets are outside zero-latency combinational replacement")
        if isinstance(n, a.InstanceSymbol):
            for connection in n.portConnections:
                port, expr = connection.port, connection.expression
                if not isinstance(port, a.PortSymbol) or expr is None:
                    raise ContractError("Unconnected or unsupported hierarchy boundary")
                if port.direction == a.ArgumentDirection.In:
                    graph[port.internalSymbol] |= _references(expr)
                    driven[port.internalSymbol] |= set(range(port.type.bitWidth))
                elif port.direction == a.ArgumentDirection.Out:
                    # Slang represents an output connection as an implicit
                    # assignment from the port's lvalue reference to its net.
                    target = expr.left if isinstance(expr, a.AssignmentExpression) else expr
                    add_driver(target, {port.internalSymbol})
                else:
                    raise ContractError("Inout/reference ports are unsupported")
        if isinstance(n, a.HierarchicalValueExpression):
            raise ContractError("Cross-hierarchy reference is unsupported")
    design.ast.visit(visit)

    checked, pending = set(), set()
    function_stack = [(fn, False) for fn in functions]
    while function_stack:
        fn, leaving = function_stack.pop()
        if leaving:
            pending.remove(fn)
            checked.add(fn)
            continue
        if fn in checked:
            continue
        if fn in pending or fn.defaultLifetime != a.VariableLifetime.Automatic or fn.subroutineKind != a.SubroutineKind.Function:
            raise ContractError("Stateful or recursive function is unsupported")
        pending.add(fn)
        local, calls = set(), set()
        def declarations(n):
            if isinstance(n, a.VariableSymbol):
                if n.lifetime != a.VariableLifetime.Automatic:
                    raise ContractError("Static function storage is unsupported")
                local.add(n)
        fn.visit(declarations)
        def expressions(n):
            if isinstance(n, a.HierarchicalValueExpression):
                raise ContractError("Function crosses a hierarchy boundary")
            if isinstance(n, a.NamedValueExpression) and n.symbol not in local and not isinstance(n.symbol, (a.ParameterSymbol, a.EnumValueSymbol)):
                raise ContractError("Function reads undeclared external state")
            if isinstance(n, a.CallExpression):
                if n.isSystemCall:
                    if n.constant is None:
                        raise ContractError("Runtime system call in function")
                else:
                    calls.add(n.subroutine)
        fn.visit(expressions)
        if any(arg.direction != a.ArgumentDirection.In for arg in fn.arguments):
            raise ContractError("Function writes an external argument")
        function_stack.append((fn, True))
        function_stack.extend((callee, False) for callee in calls)

    visited, visiting = set(), set()
    # Recursive local functions would retain AST wrappers in Python closure
    # cycles after the owning C++ compilation was released. Besides leaking
    # memory this can collide with nanobind's native instance cache when a new
    # compilation reuses an address. Iterative stacks keep ownership lexical.
    for root_symbol in list(graph):
        graph_stack = [(root_symbol, False)]
        while graph_stack:
            symbol, leaving = graph_stack.pop()
            if leaving:
                visiting.remove(symbol)
                visited.add(symbol)
                continue
            if symbol in visiting:
                raise ContractError("Combinational dependency cycle")
            if symbol in visited:
                continue
            visiting.add(symbol)
            graph_stack.append((symbol, True))
            graph_stack.extend((source, False) for source in graph.get(symbol, ()))
    for port in design.top.body.portList:
        if port.direction == a.ArgumentDirection.Out and driven[port.internalSymbol] != set(range(port.type.bitWidth)):
            raise ContractError("Top output contains undriven or incorrectly indexed bits")
    facts = {"schema_version": "auto_vlsi.combinational_certificate.v1", "frontend": design.inventory()["frontend"],
             "checker_sha256": sha256(__file__),
             "input_semantics": "binary", "xz_input_equivalence_claim": False,
             "storage": "none_in_supported_binary_subset", "acyclic": True,
             "functions_checked": len(checked), "procedures_checked": len(procedures),
             "structure_hash": design.structure_hash()}
    return dict(facts, sha256=identity("auto_vlsi.combinational_certificate.v1", facts))
