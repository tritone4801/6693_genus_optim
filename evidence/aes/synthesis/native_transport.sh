#!/usr/bin/env bash
# Cadpc15 MobaXterm entry is established separately. This route is batch only.
set -euo pipefail
root=/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/AUTO_VLSI_CONTINUATION_20261108_R1
prior=${root%/*}/AUTO_VLSI_NATIVE_20261104_15
historical=$prior/frozen_protocol/protocol.json
observer=/courses/ee6693/code/python/miniconda3/envs/adam_env/bin/python
readback_prefix="taskset -c 12,13 nice -n 10"
delivery=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ssh_argv=(
    ssh -F /mnt/d/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/config/cadence_ssh.conf
    -o HostName=cadpc12.ee.columbia.edu -o User=sh4801
    -o UserKnownHostsFile=/mnt/d/Cadence_projects/EECS6693_DA1_20261016_R2/connection/known_hosts
    -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=10 cadence-eda
)
case "${1:-}" in
    *-correction)
        inputs="$root/correction_inputs"
        source="$root/source_correction_01"
        staging="$delivery/native_correction_inputs"
        tag=resident_correction_01
        gate=resident_correction_01_dispatch_once
        ;;
    *)
        inputs="$root"
        source="$root/source"
        staging="$delivery/native_dispatch_inputs"
        tag=resident
        gate=dispatch_once
        ;;
esac
case "${1:-}" in
    stage|stage-correction)
        tar -C "$staging" -cf - SOURCE_REVISION.json SOURCE_CAPSULE.tar SOFTWARE_REGRESSION_02.xml \
            INNOVUS_TRACK_COMMANDS_READONLY.json INNOVUS_UNIT_COMMANDS_READONLY.json |
            "${ssh_argv[@]}" "set -eu; umask 077; mkdir '$inputs'; tar -xf - -C '$inputs'; mkdir '$source'"
        "${ssh_argv[@]}" "$observer - '$inputs' '$source'" <<'PY'
import hashlib
import json
from pathlib import Path
import sys
import tarfile

root, source = map(Path, sys.argv[1:])
manifest = json.loads((root/'SOURCE_REVISION.json').read_bytes())
for item in manifest['transport_files']:
    data = (root/item['name']).read_bytes()
    if (len(data),hashlib.sha256(data).hexdigest()) != (item['bytes'],item['sha256']):
        raise SystemExit('Upload mismatch: '+item['name'])
with tarfile.open(root/'SOURCE_CAPSULE.tar') as archive:
    for member in archive.getmembers():
        path = Path(member.name)
        if path.is_absolute() or '..' in path.parts or not (member.isfile() or member.isdir()):
            raise SystemExit('Unexpected source archive member: '+member.name)
    archive.extractall(source)
print(json.dumps({'root':str(root),'source_revision':manifest['revision'],'transport_verified':True}))
PY
        ;;
    preflight|preflight-correction)
        "${ssh_argv[@]}" "set -eu; cd '$source'; PY=\$('$observer' -c 'import json; print(json.load(open(\"$historical\"))[\"python\"][\"file\"][\"path\"])'); export PYTHONPATH='$source' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1; taskset -c 10,11,12,13 \"\$PY\" -B - '$root' '$historical' '$inputs' '$source'" <<'PY'
import json
import os
from pathlib import Path
import sys
from auto_vlsi.common import read_json
from auto_vlsi.continuation_qualification import resolve_base, software_suite
from auto_vlsi.common import file_ref
from auto_vlsi.controller import prior_context_terminal
from auto_vlsi.resources import LegacyHostLease, collect_live_facts
from auto_vlsi.state import BoundedExecutionClock
from auto_vlsi.technology_store import TechnologyStore

root, historical, inputs, source = map(Path, sys.argv[1:])
protocol = resolve_base(source, root, read_json(historical))
profile = protocol['resource_profile']
tests = software_suite(file_ref(inputs/'SOFTWARE_REGRESSION_02.xml'))
correction = {}
with LegacyHostLease(profile['shared_lock']):
    registry = read_json(protocol['host_registry_path'])
    active = registry['active_context']
    if active is not None and not prior_context_terminal(active):
        raise SystemExit('Previous native owner or descendants remain unresolved')
    facts = collect_live_facts(dict(profile, observation_license_features=[]))
    if source.name == 'source_correction_01':
        from auto_vlsi.continuation_qualification import bind_decoded_models, original_failed_attempt
        previous = original_failed_attempt(root)
        clock = BoundedExecutionClock(previous['clock'])
        if clock.remaining() <= 0:
            raise SystemExit('Original common clock is already expired')
        platform = protocol['platform']
        resolved = TechnologyStore(protocol['technology_store_path']).resolve(
            [r['path'] for r in platform['libraries']], [r['path'] for r in platform['lefs']],
            protocol['technology_interpretation'])
        bound = bind_decoded_models(protocol['proof_profile'], resolved['libraries'])
        correction = {'original_common_clock':previous['clock'], 'remaining_s':clock.remaining(),
                      'previous_failed_attempt':previous['result'], 'ordered_decoded_models':bound['models']}
print(json.dumps({'mode':'headless preflight without EDA','host':facts['host'],'uid':facts['uid'],
                  'boot_id':facts['boot_id'],'affinity':facts['helper_affinity'],'available_bytes':facts['available_memory_bytes'],
                  'writable_root':facts['writable_root'],'previous_native_context_drained':True,
                  'software_tests_in_receipt':tests,'python':sys.executable,
                  'genus':protocol['genus_profile']['tool']['build'],'lec':protocol['proof_profile']['tool']['build'],
                  'correction':correction}))
PY
        ;;
    start|start-correction)
        flags=''
        if [[ "$1" == start-correction ]]; then flags='--correction'; fi
        "${ssh_argv[@]}" "set -eu; umask 077; cd '$source'; PY=\$('$observer' -c 'import json; print(json.load(open(\"$historical\"))[\"python\"][\"file\"][\"path\"])'); mkdir '$root/$gate'; export PYTHONPATH='$source' PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LC_ALL=C; nohup setsid taskset -c 10,11,12,13 nice -n 10 \"\$PY\" -B -m auto_vlsi.tools.continuation_resident --root '$root' $flags >'$root/$tag.log' 2>&1 </dev/null & echo resident_dispatch_pid=\$!"
        ;;
    snapshot)
        "${ssh_argv[@]}" "$readback_prefix '$observer' - '$root'" <<'PY'
import json
from contextlib import closing
from collections import Counter
from decimal import Decimal
from pathlib import Path
import sqlite3
import sys
import time

root = Path(sys.argv[1])
def read(path):
    return json.loads(path.read_bytes()) if path.is_file() else None

initial = read(root/'resident_status.json')
correction = read(root/'resident_correction_01_status.json')
resident = correction or initial
active = False
if resident:
    identity = resident['owner_process']
    stat = Path('/proc')/str(identity['pid'])/'stat'
    try:
        fields = stat.read_text().rsplit(')',1)[1].split()
        active = (fields[0] != 'Z' and int(fields[19]) == identity['start_ticks'] and
                  Path('/proc/sys/kernel/random/boot_id').read_text().strip() == identity['boot_id'])
    except (OSError, IndexError, ValueError):
        pass
contexts = {}
for directory in ['physical_qualification','common_qualification','common_qualification_correction_01','study/JOINT_GUIDED','study/P_ONLY',
                  'study/JOINT_RANDOM','study/RTL_ONLY','study/locked_2x2','physical_confirmation']:
    context = root/directory
    state = read(context/'status.json')
    if state is not None:
        contexts[directory] = state
    database = context/'campaign.sqlite3'
    if database.is_file():
        with closing(sqlite3.connect(database.as_uri()+'?mode=ro', uri=True, timeout=5)) as db:
            metadata = {k:json.loads(v) for k,v in db.execute(
                "SELECT key,value FROM metadata WHERE key IN ('clock','sealed','context_kind','campaign_id')")}
            consumed = db.execute("SELECT trial_id,acceptance FROM trials WHERE acceptance IS NOT NULL ORDER BY trial_id").fetchall()
        contexts.setdefault(directory,{})['authority'] = metadata
        contexts[directory]['trials_consumed'] = len(consumed)
        points, counts = [], Counter()
        for trial_id, raw in consumed:
            accepted = json.loads(raw)
            counts[accepted['disposition']] += 1
            validation = read(context/accepted['validation']['path'])
            measurement = validation['record']['measurement'] if validation else {}
            proofs = validation['record']['proofs'] if validation else {}
            point = {
                'trial_id':trial_id, 'disposition':accepted['disposition'],
                'accepted_elapsed_s':accepted.get('accepted_elapsed_s'),
                'area_decimal':measurement.get('area_decimal'),
                'setup_wns_ps':measurement.get('setup_wns_ps'),
                'c1':proofs.get('c1',{}).get('status'), 'c2':proofs.get('c2',{}).get('status')}
            contexts[directory].setdefault('first_trial', point)
            if accepted.get('eligible_for_incumbent') and point['area_decimal'] is not None:
                points.append((Decimal(point['area_decimal']), accepted['authoritative_acceptance_event_sequence'], point))
        if points:
            contexts[directory]['live_eligible_best'] = min(points, key=lambda p:p[:2])[2]
        contexts[directory]['dispositions'] = dict(counts)
    sealed = read(context/'sealed_result.json')
    if sealed is not None:
        contexts.setdefault(directory, {})['sealed'] = {k:sealed[k] for k in (
            'campaign_status','main_target','exact_gain_percent','winner_trial_id','clock')}
    physical = read(context/'physical_result.json')
    if physical is not None:
        contexts.setdefault(directory,{})['physical_result'] = {k:physical.get(k) for k in (
            'status','cause','clock','tool_build','completed_within_declared_budget')}
print(json.dumps({'observed_utc':time.time(),'resident_alive':active,'resident':resident,'contexts':contexts,
                  'study_status':read(root/'study/study_status.json'),
                  'initial_failure':read(root/'resident_failure.json'),
                  'failure':read(root/('resident_correction_01_failure.json' if correction else 'resident_failure.json'))}))
PY
        ;;
    log)
        "${ssh_argv[@]}" "if test -f '$root/resident_correction_01.log'; then tail -60 '$root/resident_correction_01.log'; else tail -60 '$root/resident.log'; fi"
        ;;
    fetch-physical)
        "${ssh_argv[@]}" "set -eu; cd '$root'; test -f physical_qualification/physical_result.json; tar --exclude=runtime_home -czf - physical_qualification" > "$delivery/physical_qualification.tar.gz"
        tar -xOzf "$delivery/physical_qualification.tar.gz" physical_qualification/physical_result.json > "$delivery/PHYSICAL_PREQUALIFICATION_RESULT.json"
        ;;
    fetch-common)
        "${ssh_argv[@]}" "set -eu; cd '$root'; test -f common_qualification/sealed_result.json; tar --exclude=runtime_home -czf - common_qualification qualification_protocol.json resident_failure.json" > "$delivery/common_initial_failure.tar.gz"
        tar -xOzf "$delivery/common_initial_failure.tar.gz" common_qualification/sealed_result.json > "$delivery/COMMON_INITIAL_FAILURE.json"
        ;;
    fetch-qualification)
        "${ssh_argv[@]}" "set -eu; cd '$root'; test -f frozen_study/study_manifest.json; tar --exclude=runtime_home -czf - common_qualification_correction_01 common_qualification_request.json common_protocol.json qualification_protocol_correction_01.json frozen_study study_request.json" > "$delivery/common_native_qualification.tar.gz"
        tar -xOzf "$delivery/common_native_qualification.tar.gz" frozen_study/common_qualification_receipt.json > "$delivery/COMMON_NATIVE_QUALIFICATION.json"
        tar -xOzf "$delivery/common_native_qualification.tar.gz" frozen_study/study_manifest.json > "$delivery/FROZEN_STUDY_MANIFEST.json"
        "${ssh_argv[@]}" "cat '$prior/generic_catalog/catalog.json'" > "$delivery/QUALIFIED_CATALOG.json"
        ;;
    fetch-arm)
        method="${2:-}"
        case "$method" in JOINT_GUIDED|P_ONLY|JOINT_RANDOM|RTL_ONLY) ;; *) exit 2 ;; esac
        mirror="$delivery/raw_study_mirror"
        mkdir -p "$mirror"
        test ! -e "$mirror/study/$method"
        "${ssh_argv[@]}" "set -eu; cd '$root'; test -f 'study/$method/sealed_result.json'; $readback_prefix tar --exclude=runtime_home -czf - 'study/$method' study/study_binding.json frozen_study common_protocol.json" |
            tar -xzf - -C "$mirror"
        "${ssh_argv[@]}" "cat '$prior/generic_catalog/catalog.json'" > "$delivery/QUALIFIED_CATALOG.json"
        ;;
    fetch-terminal)
        mirror="$delivery/raw_study_mirror"
        mkdir -p "$mirror"
        test ! -e "$mirror/report"
        "${ssh_argv[@]}" "set -eu; cd '$root'; test -f report/COMPARISON_REPORT.json; $readback_prefix tar --exclude=runtime_home -czf - study/locked_2x2 study/study_status.json report resident_correction_01_status.json" |
            tar -xzf - -C "$mirror"
        ;;
    fetch)
        # Omit regenerable caches and transient native home directories. The
        # original relative layout of owned acceptance artifacts is preserved.
        "${ssh_argv[@]}" "set -eu; cd '$root'; $readback_prefix tar --exclude=runtime_home --exclude=technology_store --exclude=SOURCE_CAPSULE.tar --exclude=source --exclude=source_correction_01 -czf - ." > "$delivery/native_evidence.tar.gz"
        "${ssh_argv[@]}" "cat '$prior/generic_catalog/catalog.json'" > "$delivery/QUALIFIED_CATALOG.json"
        ;;
    *)
        printf '%s\n' 'Usage: native_transport.sh {stage|preflight|start|stage-correction|preflight-correction|start-correction|snapshot|log|fetch-physical|fetch-common|fetch-qualification|fetch-arm METHOD|fetch-terminal|fetch}' >&2
        exit 2
        ;;
esac
