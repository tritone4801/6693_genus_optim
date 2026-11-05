"""Synthetic geometry/binding checks, not native physical qualification."""
from decimal import Decimal
import pytest
from auto_vlsi.common import ContractError
from auto_vlsi_postlock.physical_plan import derive_geometry, port_bits


def inputs(tmp_path):
    cell=tmp_path/'cells.lef'
    cell.write_text('SITE asap7sc7p5t\n SIZE 0.216 BY 1.08 ;\nEND asap7sc7p5t\n'
                    'MACRO BUF_ASAP7_75t_L\n SIZE 0.432 BY 1.08 ;\nEND BUF_ASAP7_75t_L\n')
    tech=tmp_path/'tech.lef'
    tech.write_text('MANUFACTURINGGRID 0.004 ;\n'
        'LAYER M3\n TYPE ROUTING ;\n DIRECTION VERTICAL ;\n PITCH 0.144 ;\n OFFSET 0.0 ;\nEND M3\n'
        'LAYER M4\n TYPE ROUTING ;\n DIRECTION HORIZONTAL ;\n PITCH 0.192 ;\n OFFSET 0.012 ;\nEND M4\n')
    leaves=tmp_path/'leaf_cells.tsv'
    leaves.write_text('instance\tlib_cell\tnative_area\n'
                      'u0\tlib_cell:fixture/LVT/BUF_ASAP7_75t_L\t0.46656\nEND_NATIVE_TABLE\n')
    ports=[{'name':name,'width':width} for name,width in
           [('clk',1),('reset_n',1),('cs',1),('we',1),('address',8),('write_data',32),('read_data',32)]]
    return leaves,cell,tech,ports


def test_complete_aes_pin_bits_are_fixed_to_original_grid(tmp_path):
    leaves,cell,tech,ports=inputs(tmp_path)
    plan=derive_geometry(leaves,cell,tech,ports)
    assert len(plan['pins'])==76
    assert {p['name'] for p in plan['pins']}==set(port_bits(ports))
    assert len({(p['layer'],p['x'],p['y']) for p in plan['pins']})==76
    for pin in plan['pins']:
        for key in ('x','y'):
            assert Decimal(str(pin[key]))%Decimal('.004')==0
        coordinate=Decimal(str(pin['y'] if pin['layer']=='M4' else pin['x']))
        pitch,offset=(Decimal(plan['basis']['pin_tracks'][pin['layer']][key]) for key in ('pitch','offset'))
        assert (coordinate-offset)%pitch==0
    assert plan['basis']['baseline_lef_coordinate_area_decimal']=='0.46656'


def test_foreign_or_duplicate_baseline_geometry_cannot_define_a_matched_plan(tmp_path):
    leaves,cell,tech,ports=inputs(tmp_path)
    leaves.write_text(leaves.read_text().replace('BUF_ASAP7_75t_L','BUF_ASAP7_75t_R'))
    with pytest.raises(ContractError,match='foreign'):
        derive_geometry(leaves,cell,tech,ports)


def test_changed_technology_grid_is_rejected(tmp_path):
    leaves,cell,tech,ports=inputs(tmp_path)
    tech.write_text('MANUFACTURINGGRID 0.008 ;\n')
    with pytest.raises(ContractError,match='grid changed'):
        derive_geometry(leaves,cell,tech,ports)


def test_nonuniform_selected_layer_is_rejected(tmp_path):
    leaves,cell,tech,ports=inputs(tmp_path)
    tech.write_text(tech.read_text().replace('END M4',' PROPERTY LEF58_PITCH "PITCH 0.192 FIRSTLASTPITCH 0.2 ;" ;\nEND M4'))
    with pytest.raises(ContractError,match='not the original uniform'):
        derive_geometry(leaves,cell,tech,ports)


def test_missing_selected_layer_cannot_invent_pin_tracks(tmp_path):
    leaves,cell,tech,ports=inputs(tmp_path)
    tech.write_text(tech.read_text().replace('LAYER M4','LAYER M5').replace('END M4','END M5'))
    with pytest.raises(ContractError,match='Missing original uniform pin layer'):
        derive_geometry(leaves,cell,tech,ports)
