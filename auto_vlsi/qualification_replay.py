"""Requalify retained native commands without importing formal target caches.

Only qualification uses this path. Exact native script derivation and current
scope/model bytes are checked; a historical semantic key is not a new proof
cache entry and is never accepted by the formal trial consumer.
"""
from copy import deepcopy
from pathlib import Path
from .common import ContractError, file_ref, read_json
from .contracts import AES_SOURCES, DesignSpec
from .proof import prepare_native_proof


def same_content(first, second):
    return (first['sha256']==second['sha256'] and
            ('bytes' not in first or 'bytes' not in second or first['bytes']==second['bytes']))


def verify_case_binding(binding_path, *, case, original_inventory, protocol):
    binding_path=Path(binding_path)
    binding=read_json(binding_path)
    expected=protocol['proof_profile']
    profile=binding['profile']
    if (binding['contract']!=protocol['equivalence_contract'] or binding['assumptions'] or
            binding['hierarchical_blackboxes'] or binding['unrestricted_sequential_scope'] is not True or
            binding['original_elaboration']!=original_inventory['elaboration_key']):
        raise ContractError('Retained qualification has a different complete equivalence contract')
    for key in ('tool','x_handling','flatten_model','compare_threads','scope','assumptions'):
        if profile[key]!=expected[key]:
            raise ContractError('Retained native qualification scope differs: '+key)
    if not same_content(profile['template'],expected['template']):
        raise ContractError('Retained native qualification command template differs')
    for index,(actual,wanted) in enumerate(zip(profile['models'],expected['models'])):
        if case=='missing_models' and index==3:
            if Path(actual['path']).read_bytes()!=b'library (empty_qualification_model) { }\n':
                raise ContractError('Missing-model case is not the exact deliberate empty SEQ model')
        elif not same_content(actual,wanted):
            raise ContractError('Retained native functional model content differs')
    if len(profile['models'])!=5 or len(expected['models'])!=5:
        raise ContractError('Retained native model inventory differs')
    first=Path(binding['golden_sources'][0]['path'])
    suffix=AES_SOURCES[0]
    if not first.as_posix().endswith('/'+suffix):
        raise ContractError('Retained complete source root is not the selected AES source set')
    golden=Path(first.as_posix()[:-len(suffix)].rstrip('/'))
    if [r['path'] for r in binding['golden_sources']] != [str(golden/p) for p in AES_SOURCES]:
        raise ContractError('Retained native golden source order/scope differs')
    for actual,wanted in zip(binding['golden_sources'],protocol['original_sources']['files']):
        if not same_content(actual,wanted):
            raise ContractError('Retained native golden raw bytes differ')
    revised_first=Path(binding['revised_sources'][0]['path'])
    if binding['kind']=='C1':
        anchor='src/rtl/aes.v'
        anchors=[Path(r['path']).as_posix() for r in binding['revised_sources']
                 if Path(r['path']).as_posix().endswith('/'+anchor)]
        if len(anchors)!=1:
            raise ContractError('Retained C1 lacks one complete original top source anchor')
        revised=Path(anchors[0][:-len(anchor)].rstrip('/'))
    else:
        revised=revised_first.parent
    revised_sources=[str(Path(r['path']).relative_to(revised)) for r in binding['revised_sources']]
    derived=prepare_native_proof(binding_path.parent,_verify_existing=True,campaign_id=binding['campaign_id'],kind=binding['kind'],
        spec=DesignSpec(**protocol['design_spec']),golden_root=golden,golden_sources=AES_SOURCES,
        revised_root=revised,revised_sources=revised_sources,candidate_elaboration=binding['candidate_elaboration'],
        original_elaboration=original_inventory['elaboration_key'],original_inventory=original_inventory,
        libraries=[r['path'] for r in binding['models']],contract=binding['contract'],profile=profile)
    actual, current=deepcopy(binding),deepcopy(derived)
    # Qualification replays the actual old invocation under a corrected result
    # reader. Production still requires its freshly derived current cache key.
    actual.pop('cache_key');current.pop('cache_key')
    pairs=[(actual,'template',current),
           (actual['legacy_binding'],'template',current['legacy_binding']),
           (actual['legacy_binding'],'implementation',current['legacy_binding'])]
    for left,key,right in pairs:
        if not same_content(left[key],right[key]):
            raise ContractError('Retained native generator/parser content differs: '+key)
        left[key]=right[key]
    if actual!=current:
        raise ContractError('Retained qualification is not the exact current native command derivation')
    return {'source_binding':file_ref(binding_path),'native_script_rederived':True,
            'historical_native_key':binding['cache_key'],'current_derivation_key':derived['cache_key'],
            'scope':'qualification evidence only; no target proof/PPA cache imported'}
