"""Print a small, typed inventory while developing the frontend adapter."""
from pathlib import Path
import pyslang as sl
from pyslang import ast as a
paths = sorted(str(p) for p in (Path(__file__).parents[1]/'vendor/secworks_aes/src/rtl').glob('*.v'))
driver = sl.driver.Driver()
driver.addStandardArgs()
print('parse', driver.parseCommandLine('--single-unit --top aes ' + ' '.join('"'+p+'"' for p in paths)))
print('options', driver.processOptions(), 'sources', driver.parseAllSources())
comp = driver.createCompilation()
root = comp.getRoot()
print('errors', comp.hasIssuedErrors, 'top', [(x.name, x.definition.name) for x in root.topInstances])
top = root.topInstances[0]
print('ports', [(p.name, str(p.direction), p.type.bitWidth, p.type.isSigned) for p in top.body.portList])
count = 0
def visit(n):
    global count
    if isinstance(n, a.InstanceSymbol):
        print('instance', n.hierarchicalPath, n.definition.name)
    if isinstance(n, a.ContinuousAssignSymbol) and 'sbox' in str(n.assignment.syntax) and count < 7:
        e = n.assignment
        print('assign', str(e.left.kind), str(e.left.syntax), str(e.right.kind), str(e.right.syntax), 'const', e.right.constant, 'parent', type(n.syntax.parent).__name__, str(n.syntax.parent)[:110])
        if isinstance(e.left,a.ElementSelectExpression):
            print('select',e.left.value.getSymbolReference().name,e.left.selector.constant, type(e.right.constant), dir(e.right.constant))
        count += 1
root.visit(visit)
