"""Qualification-only parser replay must never relax a production cache key."""
from copy import deepcopy
from pathlib import Path
import sys
import pytest
from auto_vlsi.common import ContractError,file_ref,read_json,write_json
from auto_vlsi.contracts import AES_SOURCES,DesignSpec
from auto_vlsi.proof import prepare_native_proof,require_counterexample_verdict,validate_native_binding
from auto_vlsi.qualification_replay import verify_case_binding


@pytest.mark.parametrize('prefix',['','6. '])
def test_actual_numbered_native_noneq_verdict_is_recognized(prefix):
    require_counterexample_verdict(prefix+'Compare Results:             FAIL:NONEQ\n')


@pytest.mark.parametrize('report',['6. Compare Results: PASS\n','6. Compare Results: ABORT\n',
    '6. Compare Results: FAIL:NONEQ\n6. Compare Results: FAIL:NONEQ\n','7. Compare Results: FAIL:NONEQ\n'])
def test_missing_ambiguous_or_non_noneq_native_verdict_is_rejected(report):
    with pytest.raises(ContractError): require_counterexample_verdict(report)


def native_command_fixture(tmp_path):
    original=tmp_path/'old/original'
    candidate=tmp_path/'old/candidate'
    for root in (original,candidate):
        for n,name in enumerate(AES_SOURCES):
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(f'// synthetic command-derivation source {n}; no native tool\n')
    libraries=[]
    for n in range(5):
        p=tmp_path/f'synthetic_{n}.lib';p.write_text('/* synthetic binding; never native */\n');libraries.append(p)
    inventory={'elaboration_key':'original_fixture','ports':[{'name':'q','width':1,'direction':'out'}]}
    profile={'tool':{'executable':sys.executable,'build':'SYNTHETIC_NOT_NATIVE'},
        'template':file_ref(Path(__file__).parents[1]/'auto_vlsi/native/prove_template.do'),
        'x_handling':{'C1':{'golden':'E','revised':'E'},'C2':{'golden':'DC','revised':'E'}},
        'flatten_model':{'dff_to_dlat_feedback':False,'dff_to_dlat_zero':False},
        'compare_threads':'1,2','scope':'unrestricted_full_top_sequential','assumptions':[],
        'models':[file_ref(p) for p in libraries]}
    spec=DesignSpec('aes',AES_SOURCES)
    protocol={'design_spec':spec.record(),'original_sources':spec.source_manifest(original),
              'proof_profile':profile,'equivalence_contract':{'fixture':'command binding only'}}
    args=dict(campaign_id='OLD_QUALIFICATION_ONLY',kind='C1',spec=spec,golden_root=original,golden_sources=AES_SOURCES,
        revised_root=candidate,revised_sources=AES_SOURCES,candidate_elaboration='candidate_fixture',
        original_elaboration=inventory['elaboration_key'],original_inventory=inventory,libraries=libraries,
        contract=protocol['equivalence_contract'],profile=profile)
    directory=tmp_path/'old/proof'
    prepare_native_proof(directory,**args)
    return directory,args,inventory,protocol


def test_historical_qualification_key_never_becomes_a_current_production_key(tmp_path):
    directory,args,inventory,protocol=native_command_fixture(tmp_path)
    path=directory/'binding.json';binding=read_json(path);binding['cache_key']='retained_qualification_key'
    write_json(path,binding,replace=True)
    replay=verify_case_binding(path,case='c1_original_clone',original_inventory=inventory,protocol=protocol)
    assert replay['native_script_rederived'] and replay['historical_native_key']!=replay['current_derivation_key']
    with pytest.raises(ContractError,match='binding differs'):
        validate_native_binding(path,**args)


def test_retained_case_with_changed_script_cannot_requalify(tmp_path):
    directory,args,inventory,protocol=native_command_fixture(tmp_path)
    with (directory/'proof.do').open('a') as stream: stream.write('add_pin_constraint 0 reset_n -Golden\n')
    with pytest.raises(ContractError,match='script differs'):
        verify_case_binding(directory/'binding.json',case='c1_original_clone',original_inventory=inventory,protocol=protocol)


def test_retained_case_with_changed_x_scope_cannot_requalify(tmp_path):
    directory,args,inventory,protocol=native_command_fixture(tmp_path)
    changed=deepcopy(protocol);changed['proof_profile']['x_handling']['C1']['revised']='DC'
    with pytest.raises(ContractError,match='scope differs'):
        verify_case_binding(directory/'binding.json',case='c1_original_clone',original_inventory=inventory,protocol=changed)


@pytest.mark.parametrize('missing_module',[False,True])
def test_native_source_root_uses_top_anchor_not_package_or_missing_leaf_order(tmp_path,missing_module):
    directory,args,inventory,protocol=native_command_fixture(tmp_path)
    package=args['revised_root']/'auto_vlsi_lib/package.sv'
    package.parent.mkdir();package.write_text('// synthetic dependency preceding original source files\n')
    args['revised_sources']=['auto_vlsi_lib/package.sv']+list(AES_SOURCES[1:] if missing_module else AES_SOURCES)
    second=tmp_path/'dependency_first'
    prepare_native_proof(second,**args)
    assert verify_case_binding(second/'binding.json',case='missing_module' if missing_module else 'c1_canright',
        original_inventory=inventory,protocol=protocol)['native_script_rederived']
