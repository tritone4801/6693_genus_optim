"""Regression for the actual braced program name and unsupported readbacks."""
import pytest
from auto_vlsi.common import ContractError
from auto_vlsi_postlock.native_capability import capability_build


RAW = ('\nAV_PHYSICAL_PROGRAM {Innovus Implementation System} 21.16-s078_1 '
       '/tools/cadence/INNOVUS/21.16/tools.lnx86/innovus/bin/64bit/innovus\n'
       'AV_PHYSICAL_CPU_GETTER 2\nAV_PHYSICAL_CAPABILITY_COMPLETE\n')


def test_native_braced_program_name_is_one_tcl_word():
    assert capability_build(RAW) == '21.16-s078_1'


def test_alternate_build_is_bound_to_its_own_engine_and_explicit_release():
    engine = '/tools/cadence/INNOVUS/21.18/tools.lnx86/innovus/bin/64bit/innovus'
    raw = RAW.replace('21.16', '21.18').replace('s078_1', 's099_1')
    assert capability_build(raw, release='21.18', executable=engine) == '21.18-s099_1'
    with pytest.raises(ContractError):
        capability_build(raw)
    with pytest.raises(ContractError):
        capability_build(raw, release='21.18', executable=engine.replace('21.18', '21.16'))


def test_legacy_patch_requires_its_specific_installation_and_suffix():
    engine = '/tools/cadence/INNOVUS191/tools.lnx86/innovus/bin/64bit/innovus'
    raw = RAW.replace('21.16-s078_1', '19.10-p002_1').replace('/INNOVUS/21.16/', '/INNOVUS191/')
    assert capability_build(raw, release='19.10', executable=engine) == '19.10-p002_1'
    with pytest.raises(ContractError):
        capability_build(raw.replace('-p002_1', '-s002_1'), release='19.10', executable=engine)


@pytest.mark.parametrize('raw', [RAW.replace('GETTER 2','GETTER 8'),
    RAW.replace('21.16-s078_1','22.10-s001'),RAW+RAW,
    RAW.replace('AV_PHYSICAL_CAPABILITY_COMPLETE\n',''),
    RAW.replace('{Innovus Implementation System}','UnknownProgram')])
def test_unsupported_or_incomplete_native_markers_remain_rejected(raw):
    with pytest.raises(ContractError):
        capability_build(raw)
