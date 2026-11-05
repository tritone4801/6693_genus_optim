"""Write the pinned public circuit/source inventory from the resolved catalog."""
import argparse
import json
from pathlib import Path
from urllib.parse import quote
from auto_vlsi.common import file_ref,write_json


def export(contract_path,destination):
    contract_path=Path(contract_path).resolve()
    value=json.loads(contract_path.read_text(encoding='utf-8-sig'))
    entries=value['catalog_entries'];protocol=value['protocol']
    destination=Path(destination).resolve();destination.mkdir(parents=True,exist_ok=False)
    sources={}
    for entry in entries:
        for source in entry.get('attribution',{}).get('files',[]):
            key=(source['repository'],source['revision'],source['path'])
            if key in sources and sources[key]!=source:
                raise ValueError('Provider source provenance disagrees across catalog entries')
            sources[key]=source
    text=['# Catalog and public source provenance','',
        f"Native catalog identity: `{protocol['catalog']['sha256']}`. Original source bundle identity: "
        f"`{protocol['original_sources']['sha256']}`.",'',
        'The catalog is frozen generic implementation knowledge. Its structural and anchor ranks are not '
        'selected using qualification target PPA. The optimizer recognizes supported byte-function use sites, '
        'materializes alternatives and selects only independently proven, timing-feasible whole-top results. '
        'The alternatives are public circuit implementations, not a claim of newly invented S-box mathematics.','',
        '| Entry | Family | Static novelty / anchor rank | Emitted identity prefix / original |',
        '| --- | --- | --- | --- |']
    for entry in entries:
        source_label='Retained original target bytes' if entry['identity'] else entry['source_identity'][:16]
        text.append(f"| {entry['implementation_id']} | {entry['structural_family']} | "
            f"{entry['static_novelty_rank']} / {entry['static_anchor_rank']} | {source_label} |")
    text+=['','Six forward by three inverse entries give 18 distinct complete RTL materializations; '
        'the 12 frozen effort recipes give 216 joint actions. Complete hashes and bindings remain in the '
        'catalog manifest and candidate source manifests.','',
        '## Generic knowledge bundle sources','',
        'The table records the pinned provider bundle. Each entry\'s descriptor, selected source spans and '
        'emitted source manifest identify its actual projection/dependencies. A bundle-wide attribution list '
        'does not mean every source below contributes to every entry.','',
        '| Pinned source | Revision | Git blob SHA-1 |','| --- | --- | --- |']
    for (repository,revision,path),source in sorted(sources.items()):
        url='https://github.com/'+repository+'/blob/'+revision+'/'+quote(path,safe='/')
        text.append(f"| [{repository}: {path}]({url}) | `{revision}` | `{source['git_blob_sha1']}` |")
    text+=['',
        'The original complete AES RTL is secworks/aes revision '
        '[80dc4718e1dcbbdb4b0dd1bdb393d8f7b98981dc](https://github.com/secworks/aes/tree/80dc4718e1dcbbdb4b0dd1bdb393d8f7b98981dc). '
        'Pinned attributions and the available copyright/license notices accompany the source capsule. '
        'Proprietary platform libraries, LEFs, QRC data and licensed tool binaries remain external.','']
    (destination/'CATALOG_PROVENANCE.md').write_text('\n'.join(text),encoding='utf-8')
    write_json(destination/'catalog_provenance.json',{'schema_version':'auto_vlsi.catalog_provenance.v1',
        'source_contract':file_ref(contract_path),'catalog':protocol['catalog'],
        'original_sources':protocol['original_sources'],'entries':entries,'provider_sources':list(sources.values()),
        'qualification_target_ppa_used_to_select_catalog':False})
    return {'entries':len(entries),'provider_files':len(sources),'target_measurements_imported':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--contract',required=True);parser.add_argument('--out',required=True)
    arguments=parser.parse_args()
    print(json.dumps(export(arguments.contract,arguments.out),sort_keys=True))
