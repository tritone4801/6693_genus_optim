"""Regression for the actual braced program name and unsupported readbacks."""
import pytest
from auto_vlsi.common import ContractError
from auto_vlsi_postlock.native_capability import capability_build


RAW = ('\nAV_PHYSICAL_PROGRAM {Innovus Implementation System} 21.16-s078_1 '
       '/tools/cadence/INNOVUS/21.16/tools.lnx86/innovus/bin/64bit/innovus\n'
       'AV_PHYSICAL_CPU_GETTER 2\nAV_PHYSICAL_CAPABILITY_COMPLETE\n')


def test_native_braced_program_name_is_one_tcl_word():
    assert capability_build(RAW) == '21.16-s078_1'


@pytest.mark.parametrize('raw', [RAW.replace('GETTER 2','GETTER 8'),
    RAW.replace('21.16-s078_1','22.10-s001'),RAW+RAW,
    RAW.replace('AV_PHYSICAL_CAPABILITY_COMPLETE\n',''),
    RAW.replace('{Innovus Implementation System}','UnknownProgram')])
def test_unsupported_or_incomplete_native_markers_remain_rejected(raw):
    with pytest.raises(ContractError):
        capability_build(raw)
