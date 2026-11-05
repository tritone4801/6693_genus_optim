"""Narrow, content-bound runtime amendment of the qualified five-hour engine.

The native RTL, models, producers, proof keys, target checks, and search policy
remain bound to their original files. Only the authorized deadline and its
historical-clock provenance change. Derived methods retain original module
globals and are reproduced by exact, single-occurrence source substitutions.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
import importlib.machinery
import inspect
import json
import os
from pathlib import Path
import sys
import textwrap
from types import SimpleNamespace
import xml.etree.ElementTree as ET

APPLIED = False
MANIFEST = None
RECORD = None
BASE_RECONCILE = None
BASE_VERIFY_ENTRY = None
DERIVATIONS = []


def frame(clock):
    return {k: clock[k] for k in ('started_utc', 'started_boottime', 'boot_id', 'budget_s', 'deadline_utc')}


def validate_clock_amendment(record):
    old, new = record['original_clock'], record['effective_clock']
    if (old['budget_s'] != 18000 or new['budget_s'] != 28800
            or old['deadline_utc'] != old['started_utc']+18000
            or new['deadline_utc'] != old['started_utc']+28800
            or any(old[k] != new[k] for k in ('started_utc', 'started_boottime', 'boot_id'))
            or new['last_elapsed_s'] < old['last_elapsed_s']
            or record['clock_restarted'] is not False
            or record['campaign_id'] != 'auto_vlsi_main_20261104_01'):
        raise ValueError('Budget amendment must preserve the exact original clock and campaign')


def is_amended_main(meta):
    return meta['context_kind'] == 'MAIN' and meta['campaign_id'] == RECORD['campaign_id']


def adjusted_actor(actor, context_id, context_kind, campaign_root, clock, protocol_sha256):
    """Normalize a historical clock for comparison without rewriting history."""
    if (context_kind == 'MAIN' and context_id == RECORD['campaign_id']
            and str(Path(campaign_root).resolve()) == RECORD['campaign_root']
            and actor['protocol_sha256'] == protocol_sha256 == RECORD['protocol_identity']
            and frame(actor['clock']) == frame(RECORD['original_clock'])
            and frame(clock) == frame(RECORD['effective_clock'])):
        from auto_vlsi.runtime import same_process
        if actor['owner_process'] != RECORD['original_controller'] or same_process(actor['owner_process']):
            raise ValueError('The original writer must be terminal before budget handoff')
        return dict(actor, clock=dict(clock))
    return actor


def authorized_stage_deadline(consumer, spec):
    if spec['deadline_utc'] == consumer.store.clock.anchor['deadline_utc']:
        return True
    if not is_amended_main(consumer.meta) or spec['deadline_utc'] != RECORD['original_clock']['deadline_utc']:
        return False
    from auto_vlsi.common import file_ref
    path = consumer.root/'stages'/spec['stage_id']/'specification.json'
    return (file_ref(path) in RECORD['preexisting_stage_specifications']
            and frame(spec['clock']) == frame(RECORD['original_clock']))


def effective_c0_deadline(context):
    if context['campaign_id'] == RECORD['campaign_id']:
        if frame(context['clock']) != frame(RECORD['original_clock']):
            raise ValueError('Original C0 context clock changed')
        return RECORD['effective_clock']['deadline_utc']
    return context['clock']['deadline_utc']


def qualify_manifest():
    from auto_vlsi.common import file_ref, identity, read_json
    reference = MANIFEST.get('qualification_receipt')
    if not reference or file_ref(reference['path']) != reference:
        raise ValueError('Budget runtime has no content-bound software qualification')
    receipt = read_json(reference['path'])
    bound = {k: v for k, v in MANIFEST.items() if k != 'qualification_receipt'}
    if (receipt['status'] != 'QUALIFIED_BUDGET_AMENDMENT_ONLY'
            or receipt['source_manifest_identity'] != identity('auto_vlsi.budget_runtime_source.v1', bound)):
        raise ValueError('Budget qualification belongs to different runtime sources')
    for key in ('software_tests', 'native_entry_recheck'):
        if file_ref(receipt[key]['path']) != receipt[key]:
            raise ValueError('Budget qualification evidence changed')
    suite = ET.parse(receipt['software_tests']['path']).getroot()
    suites = list(suite.iter('testsuite'))
    if (sum(int(s.attrib.get('tests', 0)) for s in suites) < 12
            or any(int(s.attrib.get(k, 0)) for s in suites for k in ('failures', 'errors', 'skipped'))):
        raise ValueError('Budget amendment software checks are incomplete')
    native = read_json(receipt['native_entry_recheck']['path'])
    if native['status'] != 'QUALIFIED' or native['implementation_files'] != RECORD['base_implementation_files']:
        raise ValueError('The unchanged native pipeline no longer requalifies')
    return receipt


def authority_additions():
    from auto_vlsi.common import file_ref
    return MANIFEST['supplemental_files']+[MANIFEST['record'], RECORD['request'],
        file_ref(os.environ['AUTO_VLSI_BUDGET_AMENDMENT_MANIFEST']), MANIFEST['qualification_receipt']]


def verify_entry(reference, authority=None):
    receipt = BASE_VERIFY_ENTRY(reference)
    if not authority:
        return receipt
    if authority.get('budget_amendment'):
        from auto_vlsi.common import file_ref
        qualify_manifest()
        expected = receipt['implementation_files']+authority_additions()
        if (authority['implementation_files'] != expected
                or authority['resource_profile_sha256'] != receipt['resource_profile_sha256']
                or authority['budget_amendment'] != MANIFEST['record']
                or file_ref(MANIFEST['record']['path']) != MANIFEST['record']):
            raise ValueError('Amended execution is outside the qualified source/resource envelope')
        return receipt
    return BASE_VERIFY_ENTRY(reference, authority)


def reconcile(committer, trial_id):
    from auto_vlsi.common import file_ref, read_json
    row = committer.store.db.execute('SELECT acceptance FROM trials WHERE trial_id=?', (trial_id,)).fetchone()
    if row and row['acceptance']:
        accepted = json.loads(row['acceptance'])
        observation = accepted.get('observation')
        if observation:
            path = committer.store.root/observation['path']
            absolute = file_ref(path)
            if absolute in RECORD['preexisting_acceptance_observations']:
                old = read_json(path)
                if (frame(old['clock']) != frame(RECORD['original_clock'])
                        or old['accepted_elapsed_s'] > RECORD['original_clock']['budget_s']):
                    raise ValueError('Historical acceptance does not satisfy its original deadline')
                store = SimpleNamespace(root=committer.store.root, db=committer.store.db,
                    clock=SimpleNamespace(anchor=old['clock'], BUDGET=old['clock']['budget_s']))
                original = type(committer)(store, independent_consumer_id=old['independent_consumer_id'])
                return BASE_RECONCILE(original, trial_id)
    return BASE_RECONCILE(committer, trial_id)


def derive(owner, name, substitutions, helpers=None):
    original = getattr(owner, name)
    source = textwrap.dedent(inspect.getsource(original))
    before = hashlib.sha256(source.encode()).hexdigest()
    for old, new in substitutions:
        if source.count(old) != 1:
            raise ValueError('Budget derivation anchor is absent or ambiguous: '+name+' '+old)
        source = source.replace(old, new, 1)
    namespace = dict(original.__globals__)
    namespace.update(helpers or {})
    exec(compile(source, str(Path(__file__).resolve())+'::'+name, 'exec'), namespace)
    setattr(owner, name, namespace[original.__name__])
    DERIVATIONS.append({'method': owner.__name__+'.'+name, 'original_source_sha256': before,
        'derived_source_sha256': hashlib.sha256(source.encode()).hexdigest(), 'substitutions': substitutions})


def install(manifest_path=None, expected_sha256=None):
    global APPLIED, MANIFEST, RECORD, BASE_RECONCILE, BASE_VERIFY_ENTRY
    if APPLIED:
        return
    manifest_path = manifest_path or os.environ['AUTO_VLSI_BUDGET_AMENDMENT_MANIFEST']
    expected_sha256 = expected_sha256 or os.environ['AUTO_VLSI_BUDGET_AMENDMENT_SHA256']
    if hashlib.sha256(Path(manifest_path).read_bytes()).hexdigest() != expected_sha256:
        raise ValueError('Budget runtime manifest changed')
    MANIFEST = json.loads(Path(manifest_path).read_bytes())
    from auto_vlsi import acceptance, c0_job, commit, controller, entry, resources, search, state
    from auto_vlsi.common import file_ref, identity, read_json
    for ref in MANIFEST['base_files']+MANIFEST['supplemental_files']+[MANIFEST['record']]:
        if file_ref(ref['path']) != ref:
            raise ValueError('Budget runtime source or amendment record changed: '+ref['path'])
    RECORD = read_json(MANIFEST['record']['path'])
    validate_clock_amendment(RECORD)
    if RECORD['protocol_identity'] != identity('auto_vlsi.protocol.v1', read_json(RECORD['original_protocol']['path'])):
        raise ValueError('Budget amendment changed the original protocol identity')
    for ref in [RECORD['original_protocol'], RECORD['original_context'], RECORD['request']]:
        if file_ref(ref['path']) != ref:
            raise ValueError('An original frozen budget input changed')
    state.CampaignClock.BUDGET = 28800
    derive(resources.HostRegistry, 'claim', [
        ('clock_anchor["budget_s"] != 18000', 'clock_anchor["budget_s"] != 28800'),
        ('if previous:\n', 'if previous:\n        previous = _budget_actor(previous, context_id, context_kind, campaign_root, clock_anchor, protocol_sha256)\n'),
        ('prior = value["active_context"]', 'prior = value["active_context"]\n    if prior and prior["context_id"] == context_id:\n        prior = _budget_actor(prior, context_id, context_kind, campaign_root, clock_anchor, protocol_sha256)')],
        {'_budget_actor': adjusted_actor})
    derive(acceptance.EvidenceConsumer, '_stage', [
        ('spec["deadline_utc"] != self.store.clock.anchor["deadline_utc"]', 'not _budget_stage_deadline(self, spec)')],
        {'_budget_stage_deadline': authorized_stage_deadline})
    derive(c0_job, 'execute', [('deadline=context["clock"]["deadline_utc"]', 'deadline=_budget_c0_deadline(context)')],
        {'_budget_c0_deadline': effective_c0_deadline})
    # Python -m executes a fresh __main__ namespace, so changing the already
    # imported function alone would leave native C0 helpers on the old cutoff.
    # Derive only that exact loader's module code, from the checked base bytes.
    base_get_code = importlib.machinery.SourceFileLoader.get_code
    c0_path = Path(c0_job.__file__).resolve()
    def get_code(loader, fullname):
        if fullname != 'auto_vlsi.c0_job' or Path(loader.path).resolve() != c0_path:
            return base_get_code(loader, fullname)
        source = c0_path.read_text()
        old = 'deadline=context["clock"]["deadline_utc"]'
        if source.count(old) != 1:
            raise ValueError('Fresh C0 module deadline derivation changed')
        source = source.replace(old, "deadline=__import__('runtime_patch').effective_c0_deadline(context)")
        return compile(source, str(c0_path), 'exec')
    importlib.machinery.SourceFileLoader.get_code = get_code
    DERIVATIONS.append({'method': 'auto_vlsi.c0_job.module_execution',
        'scope': 'same exact C0 deadline substitution in the fresh Python -m namespace'})
    eligible = search.Observation.eligible.fget
    source = textwrap.dedent(inspect.getsource(eligible)).replace('@property\n', '', 1)
    if source.count('<= 18000') != 1:
        raise ValueError('Search eligibility horizon anchor changed')
    source = source.replace('<= 18000', '<= 28800')
    namespace = dict(eligible.__globals__)
    exec(compile(source, str(Path(__file__))+'::Observation.eligible', 'exec'), namespace)
    search.Observation.eligible = property(namespace['eligible'])
    DERIVATIONS.append({'method': 'Observation.eligible', 'derived_source_sha256': hashlib.sha256(source.encode()).hexdigest()})
    BASE_RECONCILE = commit.DeadlineCommitter.reconcile
    commit.DeadlineCommitter.reconcile = reconcile
    BASE_VERIFY_ENTRY = entry.verify_entry_receipt
    entry.verify_entry_receipt = verify_entry
    base_authority = controller.Session._authority
    def authority(session):
        if not is_amended_main(session.store.metadata()):
            return base_authority(session)
        qualify_manifest()
        base_authority(session)
        path = Path(session.authority_ref['path'])
        value = read_json(path)
        value['implementation_files'] += authority_additions()
        value['budget_amendment'] = MANIFEST['record']
        value['budget_runtime_manifest'] = file_ref(manifest_path)
        # This newly created generation authority has not been used by a stage.
        # Publish its complete amended value before returning it to the runner.
        from auto_vlsi.common import write_json
        write_json(path, value, replace=True)
        session.authority_ref = file_ref(path)
    controller.Session._authority = authority
    base_consumer = acceptance.EvidenceConsumer.__init__
    def consumer_init(consumer, *args, **kwargs):
        base_consumer(consumer, *args, **kwargs)
        if is_amended_main(consumer.meta):
            consumer.consumer_id = identity('auto_vlsi.budget_amended_independent_consumer.v1',
                {'original_consumer': consumer.consumer_id, 'runtime_manifest': file_ref(manifest_path)})
            consumer.committer = commit.DeadlineCommitter(consumer.store, independent_consumer_id=consumer.consumer_id)
    acceptance.EvidenceConsumer.__init__ = consumer_init
    APPLIED = True
