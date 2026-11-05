"""Read the actual Innovus Tcl-list marker without splitting braced words."""
import re
from auto_vlsi.common import ContractError


def capability_build(raw):
    lines = [line for line in raw.splitlines() if line.startswith('AV_PHYSICAL_PROGRAM ')]
    match = re.fullmatch(
        r'AV_PHYSICAL_PROGRAM \{Innovus Implementation System\} '
        r'(21\.16-s[0-9]+(?:_[0-9]+)?) '
        r'(/tools/cadence/INNOVUS/21\.16/[^\s{}]+)', lines[0]) if len(lines) == 1 else None
    if (match is None or not match.group(2).endswith('/innovus')
            or re.findall(r'(?m)^AV_PHYSICAL_CPU_GETTER\s+(\d+)\s*$', raw) != ['2']
            or raw.count('\nAV_PHYSICAL_CAPABILITY_COMPLETE\n') != 1):
        raise ContractError('Actual physical program, version, completion or two-CPU getter is unsupported')
    return match.group(1)
