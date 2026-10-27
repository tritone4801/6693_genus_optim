"""Render a Tcl declaration from already selected, bound actual inputs.

This does not choose paths, attest remote bytes, authorize execution, or turn a
raw probe into qualification. The admitted worker must verify every reference.
"""
import argparse
import json
from pathlib import Path, PurePosixPath
import re

ROLES = ('liberty_AO', 'liberty_INVBUF', 'liberty_OA', 'liberty_SEQ',
         'liberty_SIMPLE', 'technology_LEF', 'cell_LEF_L', 'cell_LEF_R',
         'cell_LEF_SL', 'QRC')
SETTINGS = {'interconnect_mode': 'ple', 'shrink_factor': 'no_value',
            'scale_of_cap_per_unit_length': '1.0',
            'scale_of_res_per_unit_length': '1.0'}


def sha(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{64}', value):
        raise ValueError('An actual content/identity binding is required')
    return value


def ref(value):
    if not isinstance(value, dict) or set(value) != {'path', 'sha256', 'bytes'}:
        raise ValueError('Reference must contain path, sha256, bytes')
    path = value['path']
    if (not isinstance(path, str) or not PurePosixPath(path).is_absolute()
            or '..' in PurePosixPath(path).parts or any(ord(c) < 32 for c in path)
            or path.endswith('/') or '\\' in path):
        raise ValueError('Explicit absolute canonical remote file path required')
    sha(value['sha256'])
    if type(value['bytes']) is not int or value['bytes'] <= 0:
        raise ValueError('Actual nonempty file size required')
    return path


def quote(value):
    """One Tcl word with no variable, command, or backslash substitution."""
    value = str(value)
    return '"' + ''.join({'\\': '\\\\', '"': '\\"', '$': '\\$',
                         '[': '\\[', ']': '\\]', '\n': '\\n',
                         '\r': '\\r', '\t': '\\t'}.get(c, c)
                        for c in value) + '"'


def render(manifest):
    required = {'schema', 'stage', 'tool_build', 'settings', 'inputs',
                'technology_input_sha256', 'model_setup_sha256',
                'loading_script', 'layer_map', 'native_script', 'context', 'tiny_source', 'tiny_top'}
    followup = manifest.get('stage') in {'repeat_stability', 'tiny_qualification'}
    if set(manifest) != required | ({'first_validation'} if followup else set()):
        raise ValueError('Missing/unbound candidate manifest fields')
    if manifest['schema'] != 'asap7_candidate_selected_inputs_v2':
        raise ValueError('Unsupported selected-input manifest')
    if manifest['stage'] not in {'first_load', 'repeat_stability', 'tiny_qualification'}:
        raise ValueError('Only bounded load/repeat/tiny stages exist')
    if manifest['tiny_top'] != 'closure_ple_tiny':
        raise ValueError('Exact bounded probe top required')
    if manifest['tool_build'] != '21.16-s062_1' or manifest['settings'] != SETTINGS:
        raise ValueError('Candidate build or frozen scaling settings differ')
    items = manifest['inputs']
    if (not isinstance(items, list) or len(items) != len(ROLES)
            or tuple(x.get('technology_role') for x in items) != ROLES):
        raise ValueError('Exact ten ordered technology roles required')
    paths = []
    for item in items:
        if set(item) != {'technology_role', 'path', 'sha256', 'bytes'}:
            raise ValueError('Unexpected selected technology input fields')
        paths.append(ref({k: item[k] for k in ('path', 'sha256', 'bytes')}))
    if len(set(paths)) != len(paths):
        raise ValueError('Duplicated selected technology path')
    dependency_paths = [ref(manifest[k]) for k in ('loading_script', 'layer_map', 'native_script', 'context', 'tiny_source')]
    if len(set(paths + dependency_paths)) != len(paths + dependency_paths):
        raise ValueError('Candidate dependencies alias technology or one another')
    values = {'schema': 'asap7_candidate_runtime_binding_v2',
              'stage': manifest['stage'], 'tool_build': manifest['tool_build'],
              'qrc': paths[9], 'loading_script': dependency_paths[0],
              'layer_map': dependency_paths[1], 'tiny_source': dependency_paths[4],
              'tiny_top': manifest['tiny_top'],
              'technology_input_sha256': sha(manifest['technology_input_sha256']),
              'model_setup_sha256': sha(manifest['model_setup_sha256'])}
    if followup:
        decision = manifest['first_validation']
        expected_status = 'valid_for_repeat' if manifest['stage'] == 'repeat_stability' else 'valid_for_tiny'
        expected_purpose = 'repeat_stability_only' if manifest['stage'] == 'repeat_stability' else 'tiny_qualification_after_valid_loads'
        if (not isinstance(decision, dict)
                or set(decision) != {'status', 'purpose', 'first_operation_id',
                                     'technology_input_sha256', 'model_setup_sha256', 'reference'}
                or decision['status'] != expected_status
                or decision['purpose'] != expected_purpose
                or not isinstance(decision['first_operation_id'], str)
                or not decision['first_operation_id'].strip()
                or any(decision[k] != values[k] for k in
                       ('technology_input_sha256', 'model_setup_sha256'))):
            raise ValueError('Repeat requires a valid first decision for the identical model')
        values.update(first_operation_id=decision['first_operation_id'],
                      first_validation_path=ref(decision['reference']),
                      first_validation_sha256=decision['reference']['sha256'])
    lines = ['# Generated from explicit selected inputs; byte verification remains the worker responsibility.',
             '# These declared identities are not a native qualification result.',
             'set ::model_candidate_binding [dict create]']
    for key, value in values.items():
        lines.append(f'dict set ::model_candidate_binding {quote(key)} {quote(value)}')
    for key, selected in (('libraries', paths[:5]), ('lefs', paths[5:9])):
        lines.append(f'dict set ::model_candidate_binding {quote(key)} [list ' +
                     ' '.join(quote(x) for x in selected) + ']')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    body = render(json.loads(args.manifest.read_text(encoding='utf-8')))
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(body)
    print(args.output)


if __name__ == '__main__':
    main()
