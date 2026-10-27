"""Project verified gzip source bytes into the directly supported library load."""
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def bound(path):
    raw = path.read_bytes()
    return {'path': path.as_posix(), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


source = json.loads((HERE / 'source_manifest.json').read_text())
support = json.loads((HERE / 'genus_gzip_support.json').read_text())
assert source['source_complete'] and len(source['entries']) == 10
page = next(row for row in support['files'] if row['path'].endswith('/genus_attref/inout.html'))
excerpt = next(text for text in page['excerpts'] if 'library attribute also supports libraries' in text)
inputs = []
for item in source['entries']:
    actual = item['source']
    inputs.append({'path': actual['canonical'], 'sha256': actual['sha256'], 'bytes': actual['bytes'],
                   'technology_role': item['technology_role'], 'target': item['target']})
value = {'schema': 'asap7_direct_source_references_v1',
         'status': 'actual_source_bytes_read_no_native_load_yet',
         'inputs': inputs, 'technology_load_order': source['technology_load_order'],
         'runtime_status': 'all_ten_existing_readonly_course_sources_no_staging_required',
         'native_EDA_launches': 0, 'remote_writes': 0,
         'source_manifest': bound(HERE / 'source_manifest.json'),
         'gzip_support': {'reference': bound(HERE / 'genus_gzip_support.json'), 'path': page['path'],
                          'section': 'root library attribute', 'excerpt': excerpt},
         'identity_basis': 'Actual compressed .gz bytes for the first five library inputs. Decoded Liberty hashes retained in source_manifest for content provenance; do not substitute decoded hashes in this runtime projection.',
         'target_basis': 'Canonical target metadata indicates scientific role; runtime path is the exact existing .lib.gz source.',
         'prospective_decoded_paths': 'Not created or verified; retained only in original source_manifest and not selected here.'}
with (HERE / 'direct_source_references.json').open('x', encoding='utf-8') as stream:
    json.dump(value, stream, indent=2)
    stream.write('\n')

archived = Path('D:/Cadence_projects/SHA256_ASAP7_UNBLOCK_20261026_R5/repair/continue_20261025_r4/model/P3_001/history/R1/runs/remote/closure_c1_load_current_001/genus.log')
text = archived.read_text(encoding='utf-8')
blocks = re.findall(r'(?ms)^Object: (layer:\S+)\n(.*?)(?=^Object: |^CLOSURE_READBACK layer_attributes)', text)
attrs = ['name', 'cap_table_name', 'direction', 'width', 'pitch', 'pitch_x', 'pitch_y', 'type', 'used', 'utilization']
observed = {}
for name, block in blocks:
    fields = dict(re.findall(r'(?m)^\s+([a-z_]+):\s*(.*?)\s*$', block))
    observed[name] = {key: fields[key] for key in attrs}
assert set(observed) == {'layer:M'+str(i) for i in range(1, 10)} | {'layer:Pad'}
assert all(row['type'] == 'routing' for row in observed.values())
verification = {'schema': 'asap7_candidate_getter_source_check_v1',
                'basis': 'Actual archived Genus21.16-s062_1 get_db [get_db layers] .* dump; no new native execution',
                'source': bound(archived), 'getter_attributes': attrs, 'objects': observed,
                'all_required_properties_observed': True,
                'limit': 'Historical values and shifted cap_table_name are diagnostic only, never revised-model expected RC or mapping.'}
with (HERE / 'getter_source_check.json').open('x', encoding='utf-8') as stream:
    json.dump(verification, stream, indent=2)
    stream.write('\n')
print(json.dumps({'direct_inputs': len(inputs), 'getter_objects': len(observed), 'attributes_per_object': len(attrs)}))
