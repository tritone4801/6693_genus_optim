"""Generic scope parameters preserve exact complete AES interface checks."""
import pytest
from R9.physical import admission as parser


def test_aes_port_inventory_has_32_outputs_and_rejects_missing_bit():
    inputs={'clk','reset_n','cs','we'}|{f'address[{i}]' for i in range(8)}|{f'write_data[{i}]' for i in range(32)}
    outputs={f'read_data[{i}]' for i in range(32)}
    rows=['clk IN clock_root primary(C)(P)']
    rows += [f'{p} IN input primary(C)(P) 0 0 200 200' for p in sorted(inputs-{'clk'})]
    rows += [f'{p} OUT external primary(C)(P) 0 0 200 200\n{p} OUT port_cap (2.573 : 2.573)' for p in sorted(outputs)]
    report='\n'.join(rows)+'\n'
    result=parser.parse_ports(report,2.572712,'primary',expected_inputs=inputs,expected_outputs=outputs)
    assert result['ports']==76 and result['outputs']==32
    with pytest.raises(parser.EvidenceError):
        parser.parse_ports(report.replace(rows[-1],''),2.572712,'primary',expected_inputs=inputs,expected_outputs=outputs)


def test_actual_top_and_native_marker_are_explicit_not_historical_defaults():
    report='Design Name aes\nProcess 1.000\nVoltage 0.700\nTemperature 25.000\n'
    assert parser.parse_operating_conditions(report,top='aes')['voltage']==[.7]
    with pytest.raises(parser.EvidenceError): parser.parse_operating_conditions(report)
    assert parser.parse_units('AV_UNITS time 1ps capacitance 1ff\n',prefix='AV')['time_SI']==1e-12
    with pytest.raises(parser.EvidenceError): parser.parse_units('AV_UNITS time 1ns capacitance 1ff\n',prefix='AV')
