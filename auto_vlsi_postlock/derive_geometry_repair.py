"""Keep the declared site/grid-aligned floorplan unchanged by native snapping."""
from pathlib import Path
from auto_vlsi.common import ContractError,durable_bytes,file_ref,write_json


def derive():
    package=Path(__file__).parent
    source=package/'prepared/templates_04'
    out=package/'prepared/templates_05'
    out.mkdir(exist_ok=False)
    raw=(source/'run.tcl').read_text()
    old=('        create_floorplan -site $av(site) -box_size [concat $av(die_box) $av(io_box) $av(core_box)]\n'
         '        av_set design_bottom_routing_layer 2\n        av_set design_top_routing_layer 7\n')
    new=('        av_set design_bottom_routing_layer 2\n        av_set design_top_routing_layer 7\n'
         '        create_floorplan -site $av(site) -no_snap_to_grid -box_size [concat $av(die_box) $av(io_box) $av(core_box)]\n')
    if raw.count(old)!=1:
        raise ContractError('Original physical floorplan command changed')
    durable_bytes(out/'run.tcl',raw.replace(old,new).encode())
    for name in ('mmmc.tcl','power_grid.tcl'):
        durable_bytes(out/name,(source/name).read_bytes())
    write_json(out/'derivation.json',{'schema_version':'auto_vlsi.geometry_repair_derivation.v1',
        'sources':[file_ref(source/name) for name in ('run.tcl','mmmc.tcl','power_grid.tcl')],
        'outputs':[file_ref(out/name) for name in ('run.tcl','mmmc.tcl','power_grid.tcl')],
        'actual_native_failure_stdout_sha256':'4abbd4336594c202f7f1e9d8b40d12af6f02a85e85a6f64fbd5fe5e436660764',
        'installed_command_reference':'/tools/cadence/INNOVUS/21.16/doc/TCRcom/create_floorplan.html',
        'changes':['Explicit documented no_snap_to_grid preserves the already site/grid-aligned input boxes',
            'Declare the same M2-M7 signal routing range before floorplan construction'],
        'checks_weakened':False,'native_qualified':False})


if __name__=='__main__':
    derive()
