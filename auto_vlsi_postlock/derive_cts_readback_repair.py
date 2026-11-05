"""Prepare strict structured CTS getter handling; no native qualification claim."""
from pathlib import Path
from auto_vlsi.common import ContractError,durable_bytes,file_ref,write_json


def derive():
    package=Path(__file__).parent
    source=package/'prepared/templates_05'
    out=package/'prepared/templates_06'
    out.mkdir(exist_ok=False)
    raw=(source/'run.tcl').read_text()
    old=('        set observed [av_setting_number $attribute $actual]\n'
         '        av_require {abs($wanted-$observed) <= 1e-9*max(1.0,abs($wanted))} "Numeric setting was not applied: $attribute"\n')
    new=('        if {$attribute in {cts_target_max_transition_time cts_target_skew cts_target_max_capacitance cts_max_fanout} && [llength $actual] > 1} {\n'
         '            av_require {[lsort [dict keys $actual]] eq {leaf top trunk} && [llength $actual] == 6} "Incomplete CTS branch map: $attribute"\n'
         '            foreach branch {leaf top trunk} {\n'
         '                set observed [av_setting_number $attribute [dict get $actual $branch]]\n'
         '                av_require {abs($wanted-$observed) <= 1e-9*max(1.0,abs($wanted))} "CTS branch setting was not applied: $attribute $branch"\n'
         '            }\n'
         '        } else {\n'
         '            set observed [av_setting_number $attribute $actual]\n'
         '            av_require {abs($wanted-$observed) <= 1e-9*max(1.0,abs($wanted))} "Numeric setting was not applied: $attribute"\n'
         '        }\n')
    if raw.count(old)!=1:
        raise ContractError('Original numeric setting checker changed')
    durable_bytes(out/'run.tcl',raw.replace(old,new).encode())
    for name in ('mmmc.tcl','power_grid.tcl'):
        durable_bytes(out/name,(source/name).read_bytes())
    write_json(out/'derivation.json',{'schema_version':'auto_vlsi.cts_getter_repair.v1',
        'sources':[file_ref(source/name) for name in ('run.tcl','mmmc.tcl','power_grid.tcl')],
        'outputs':[file_ref(out/name) for name in ('run.tcl','mmmc.tcl','power_grid.tcl')],
        'actual_failure_stdout_sha256':'3b0672f86b45d9e66c7237dd307007f677ee27278d58ac30f8a925f299cf1049',
        'changes':['Read exact leaf/top/trunk maps and require every branch to match the requested scalar'],
        'native_qualified':False,'native_executed':False,
        'remaining_native_profile_blocker':'Independent clean-report gate rejects the repeated IMPTR-2101 M10 track-generation error under the original technology'})


if __name__=='__main__':
    derive()
