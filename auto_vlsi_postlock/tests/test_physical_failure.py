"""Preserve actual native failure causes and reject changed stdout evidence."""
import pytest
from auto_vlsi.common import ContractError,file_ref
from auto_vlsi_postlock.physical_workflow import native_failure


def test_no_child_admission_failure_keeps_its_actual_reason():
    receipt={'stage_id':'probe','state':'ADMISSION_REJECTED','exit_code':None,'stdout':None,
        'launch_admission':{'reasons':['MEMORY_RESERVE']},'diagnostics':[]}
    details,cause=native_failure(receipt,'Capability')
    assert 'MEMORY_RESERVE' in cause
    assert details['stdout'] is None


def test_native_tcl_failure_retains_raw_identity_and_diagnostic(tmp_path):
    path=tmp_path/'stdout.log';path.write_text('**ERROR: (TCLCMD-981): Unsupported extra argument\n')
    receipt={'stage_id':'route','state':'FAILED','exit_code':1,'stdout':file_ref(path),'diagnostics':[]}
    details,cause=native_failure(receipt,'Matched baseline')
    assert 'TCLCMD-981' in cause and details['stdout']==file_ref(path)
    path.write_text('changed')
    with pytest.raises(ContractError,match='stdout changed'):
        native_failure(receipt,'Matched baseline')


def test_final_native_geometry_error_is_not_hidden_by_an_earlier_warning(tmp_path):
    path=tmp_path/'stdout.log'
    path.write_text('**WARN: (TCLCMD-1461): skipped set_units\n'
                    'AV_PHYSICAL_ERROR {Fixed geometry changed: actual versus expected}\n')
    receipt={'stage_id':'baseline','state':'FAILED','exit_code':1,'stdout':file_ref(path),'diagnostics':[]}
    details,cause=native_failure(receipt,'Matched baseline')
    assert 'Fixed geometry changed' in cause
    assert details['decisive_native_lines'][-1].startswith('AV_PHYSICAL_ERROR')
