"""Derive generic two-CPU physical templates from retained native command work.

This prepares source only. It neither launches Innovus nor qualifies a flow.
"""
import argparse
from pathlib import Path
import re
from auto_vlsi.common import ContractError, durable_bytes, file_ref, write_json


def derive(out):
    checkout = Path(__file__).parents[1]
    source = checkout/'R9/physical/adapter'
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    raw = (source/'run.tcl').read_text()
    raw = raw.replace('# PRIVATE COURSE WORK. No automatic synthesis, owner creation, retry or GUI/OA.\n'
                      '# Command sources and unresolved admission requirements are in README.md.',
                      '# Matched post-lock physical confirmation; no synthesis or OpenAccess operation.\n'
                      '# Native execution requires a separately bounded registered owner.')
    substitutions = [
        ('[dict size $observed] == 77', '[dict size $observed] == $r9(port_count)'),
        ('-local_cpu 8', '-local_cpu 2'),
        ('[get_db current_design .name] eq "sha256"', '[get_db current_design .name] eq $r9(top)'),
    ]
    for old, new in substitutions:
        if raw.count(old) != 1:
            raise ContractError('Physical derivation source differs at '+old)
        raw = raw.replace(old, new)
    raw, changed = re.subn(r'write_sdc (\[file join [^\n]+\]) -view R9_TT', r'write_sdc -view R9_TT > \1', raw)
    if changed != 3:
        raise ContractError('Physical SDC export derivation count differs')
    raw = raw.replace('sha256.postroute', 'postroute')
    cpu = 'set_multi_cpu_usage -no_cpu_auto_adjustment true -local_cpu 2 -keep_license true'
    raw = raw.replace(cpu, cpu+'\n    set observed_cpus [get_multi_cpu_usage -local_cpu]\n'
                      '    r9_require {[string is integer -strict $observed_cpus] && $observed_cpus == 2} "Native CPU getter differs"\n'
                      '    puts [list R9_CPU_USAGE $observed_cpus]')
    raw = raw.replace('get_db set_db read_mmmc', 'get_db set_db get_multi_cpu_usage read_mmmc')
    if raw.count('        init_design\n') != 1:
        raise ContractError('Physical import derivation count differs')
    raw = raw.replace('        init_design\n', '        init_design\n'
        '        r9_require {[r9_setting_number cts_target_skew [get_time_unit]] == 1.0} "Imported report time unit changed"\n'
        '        r9_require {[r9_setting_number cts_target_max_capacitance [get_capacitance_unit]] == 1.0} "Imported report capacitance unit changed"\n')
    raw = raw.replace('r9', 'av').replace('R9', 'AV')
    if 'sha256' in raw.replace('sha256sum','').replace('plan_sha256','') or '-local_cpu 8' in raw or '== 77' in raw:
        raise ContractError('Historical design or CPU scope leaked into physical template')
    durable_bytes(out/'run.tcl', raw.encode())
    for name in ('mmmc.tcl','power_grid.tcl'):
        text = (source/name).read_text().replace('r9','av').replace('R9','AV')
        durable_bytes(out/name,text.encode())
    result = {'schema_version':'auto_vlsi.physical_template_derivation.v1',
              'sources':[file_ref(source/name) for name in ('run.tcl','mmmc.tcl','power_grid.tcl')],
              'outputs':[file_ref(out/name) for name in ('run.tcl','mmmc.tcl','power_grid.tcl')],
              'changes':['generic top and complete public pin inventory','two native CPUs plus actual usage report',
                         'Common UI SDC redirection requires native qualification','independent AV names and postroute output names'],
              'native_qualified':False,'main_history_modified':False}
    write_json(out/'derivation.json',result)
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',required=True)
    args=parser.parse_args()
    print(derive(args.out)['native_qualified'])
