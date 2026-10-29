"""Content/role/load-order identity for the fixed ASAP7 technology inputs.

Deployment paths and the four design RTL files are deliberately outside the
technology projection. Every selected file is read here; caller labels and
saved digest fields are never sufficient evidence of its actual identity.
"""
from pathlib import Path
import hashlib
import math
import re
import time

from .ledger import digest


TECHNOLOGY_TARGETS = (
    'vendor/tutorial_genus/lib/asap7sc7p5t_AO_LVT_TT_nldm_211120.lib',
    'vendor/tutorial_genus/lib/asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib',
    'vendor/tutorial_genus/lib/asap7sc7p5t_OA_LVT_TT_nldm_211120.lib',
    'vendor/tutorial_genus/lib/asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib',
    'vendor/tutorial_genus/lib/asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib',
    'vendor/tutorial_genus/techlef/asap7_tech_4x_201209.lef',
    'vendor/tutorial_genus/lef/scaled/asap7sc7p5t_28_L_4x_220121a.lef',
    'vendor/tutorial_genus/lef/scaled/asap7sc7p5t_28_R_4x_220121a.lef',
    'vendor/tutorial_genus/lef/scaled/asap7sc7p5t_28_SL_4x_220121a.lef',
    'vendor/tutorial_genus/qrc/qrcTechFile_typ03_scaled4xV06',
)
TECHNOLOGY_ROLES = ('liberty_AO', 'liberty_INVBUF', 'liberty_OA', 'liberty_SEQ',
    'liberty_SIMPLE', 'technology_LEF', 'cell_LEF_L', 'cell_LEF_R', 'cell_LEF_SL', 'QRC')
ROLE_BY_TARGET = dict(zip(TECHNOLOGY_TARGETS, TECHNOLOGY_ROLES))


def _check_deadline(deadline):
    if deadline is not None:
        if isinstance(deadline, bool) or not math.isfinite(float(deadline)):
            raise ValueError('Finite original identity deadline required')
        if time.time() >= deadline:
            raise TimeoutError('Original technology identity deadline expired')


def verified_content(reference, *, resolve, deadline=None):
    """Read a bound actual file with chunked deadline and mutation checks."""
    _check_deadline(deadline)
    if not isinstance(reference, dict) or not isinstance(reference.get('sha256'), str):
        raise ValueError('Exact content reference required')
    path = Path(resolve(reference))
    before = path.stat()
    value = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            _check_deadline(deadline)
            value.update(chunk)
    after = path.stat()
    _check_deadline(deadline)
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise ValueError('Technology/setup input changed while reading')
    if value.hexdigest() != reference['sha256'] or (
            'bytes' in reference and after.st_size != reference['bytes']):
        raise ValueError('Actual technology/setup input bytes differ from binding')
    return {'sha256': value.hexdigest(), 'bytes': after.st_size}


def _role(row):
    target = row.get('target')
    inferred = ROLE_BY_TARGET.get(target)
    explicit = row.get('technology_role')
    if explicit is not None and explicit not in TECHNOLOGY_ROLES:
        raise ValueError('Unknown technology role')
    if explicit is not None and inferred is not None and explicit != inferred:
        raise ValueError('Technology target and role disagree')
    if inferred is None and explicit is None and isinstance(target, str) and any(
            target.startswith('vendor/tutorial_genus/'+part) for part in ('lib/', 'techlef/', 'lef/', 'qrc/')):
        raise ValueError('Unrecognized fixed technology target requires an explicit role')
    return explicit or inferred


def technology_input_identity(inputs, *, resolve, load_order=None, deadline=None):
    """Project and verify exactly ten technology roles from a probe or full trial.

    Explicit load_order is the loader's ordered role/target list, not manifest
    storage order. Without it, the order of the selected input rows is used.
    Neither path relocation nor unrelated RTL changes alter this projection.
    """
    if not isinstance(inputs, list):
        raise ValueError('Technology inputs must be an explicit list')
    selected = {}
    for row in inputs:
        if not isinstance(row, dict):
            raise ValueError('Input entry must be a mapping')
        role = _role(row)
        if role is None:
            continue
        if role in selected:
            raise ValueError('Duplicate technology role: '+role)
        selected[role] = row
    if set(selected) != set(TECHNOLOGY_ROLES):
        raise ValueError('Missing or unexpected technology roles')
    if load_order is None:
        order = list(selected)
    else:
        if not isinstance(load_order, list):
            raise ValueError('Technology load order must be an explicit list')
        order = [ROLE_BY_TARGET.get(item, item) for item in load_order]
        if len(order) != len(TECHNOLOGY_ROLES) or set(order) != set(TECHNOLOGY_ROLES):
            raise ValueError('Technology load order has missing or duplicate roles')
    actual = [dict(role=role, **verified_content(selected[role], resolve=resolve, deadline=deadline))
              for role in order]
    payload = {'schema': 'asap7_technology_identity_v1', 'ordered_inputs': actual}
    return {'technology_input_sha256': digest(payload), 'technology_inputs': actual,
            'technology_load_order': order, 'schema': payload['schema']}


def model_setup_identity(setup, *, resolve, technology_input_sha256, deadline=None):
    """Bind actual setup input bytes independently of rendered deployment paths."""
    if not isinstance(setup, dict) or setup.get('schema') != 'asap7_model_setup_v1':
        raise ValueError('Explicit versioned model setup required')
    if not re.fullmatch(r'[0-9a-f]{64}',str(technology_input_sha256)):
        raise ValueError('Derived technology SHA256 required for model setup')
    if set(setup) != {'schema', 'tool_build', 'interconnect_mode', 'settings', 'loading_script', 'layer_map'}:
        raise ValueError('Model setup contains missing or unbound fields')
    if not isinstance(setup['tool_build'], str) or not setup['tool_build']:
        raise ValueError('Actual tool build required in model setup')
    if not isinstance(setup['interconnect_mode'], str) or not setup['interconnect_mode']:
        raise ValueError('Explicit interconnect mode required')
    if not isinstance(setup['settings'], dict) or not setup['settings']:
        raise ValueError('Frozen effective model settings required')
    payload = {'schema': 'asap7_model_setup_identity_v1',
        'technology_input_sha256': technology_input_sha256,
        'tool_build': setup['tool_build'], 'interconnect_mode': setup['interconnect_mode'],
        'settings': setup['settings'],
        'loading_script': verified_content(setup['loading_script'], resolve=resolve, deadline=deadline),
        'layer_map': (None if setup['layer_map'] is None else
                      verified_content(setup['layer_map'], resolve=resolve, deadline=deadline))}
    return {'model_setup_sha256': digest(payload), 'model_setup': payload}


def validate_model_input_association(plan, request=None, *, resolve, deadline=None):
    """Recompute both frozen plan and actual probe manifests; no saved pass token."""
    if not isinstance(plan.get('technology_load_order'), list):
        raise ValueError('Frozen model plan needs explicit technology load order')
    technology = technology_input_identity(plan['inputs'], resolve=resolve,
        load_order=plan['technology_load_order'], deadline=deadline)
    setup = model_setup_identity(plan['model_setup'], resolve=resolve,
        technology_input_sha256=technology['technology_input_sha256'], deadline=deadline)
    if plan.get('tool_build') != plan['model_setup']['tool_build']:
        raise ValueError('Model plan tool build differs from bound setup')
    for key, actual in (('technology_input_sha256', technology['technology_input_sha256']),
                       ('model_setup_sha256', setup['model_setup_sha256'])):
        if key in plan and plan[key] != actual:
            raise ValueError('Saved plan identity differs from actual bytes: '+key)
    rendered = verified_content(plan['native_script'], resolve=resolve, deadline=deadline)
    result = {**technology, **setup, 'rendered_native_script_sha256': rendered['sha256']}
    if request is None:
        return result
    if not isinstance(request.get('technology_load_order'), list):
        raise ValueError('Actual model request lacks declared technology load order')
    refs = request.get('input_refs', request.get('inputs'))
    observed = technology_input_identity(refs, resolve=resolve,
        load_order=request['technology_load_order'], deadline=deadline)
    actual_setup = model_setup_identity(request.get('model_setup'), resolve=resolve,
        technology_input_sha256=observed['technology_input_sha256'], deadline=deadline)
    if observed['technology_input_sha256'] != technology['technology_input_sha256']:
        raise ValueError('Actual probe technology role/order/content differs from frozen plan')
    if actual_setup['model_setup_sha256'] != setup['model_setup_sha256']:
        raise ValueError('Actual probe map/script/settings/build setup differs from frozen plan')
    for key,actual in (('technology_input_sha256',observed['technology_input_sha256']),
                      ('model_setup_sha256',actual_setup['model_setup_sha256'])):
        if key in request and request[key]!=actual:
            raise ValueError('Actual request saved identity differs from verified bytes: '+key)
    actual_script = request.get('native_script')
    if not actual_script or actual_script not in refs:
        raise ValueError('Actual rendered native script missing from request input manifest')
    actual_rendered = verified_content(actual_script, resolve=resolve, deadline=deadline)
    if actual_rendered != rendered:
        raise ValueError('Actual rendered native script differs from frozen script bytes')
    for item in (request['model_setup']['loading_script'], request['model_setup']['layer_map']):
        if item is not None and item not in refs:
            raise ValueError('Actual model setup dependency missing from request manifest')
    return result
