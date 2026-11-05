"""Native readiness must be derived from artifacts, never an edited marker."""
import pytest
pytest.importorskip('resource',reason='Linux-native entry checker')
from auto_vlsi.common import ContractError, write_json
from auto_vlsi.entry import verify_qualification


def test_ready_marker_without_native_closure_is_refused(tmp_path):
    path=tmp_path/'edited_ready.json'
    write_json(path,{'schema_version':'auto_vlsi.entry_request.v1','ready':True,'status':'PASS'})
    with pytest.raises(ContractError,match='actual closed qualification artifacts'):
        verify_qualification(path,tmp_path/'must_not_become_ready')
    assert not (tmp_path/'must_not_become_ready').exists()
