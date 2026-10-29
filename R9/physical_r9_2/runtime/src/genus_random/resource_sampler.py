"""Read-only Linux facts for both client and locked supervisor admission.

This module can be sent verbatim through SSH stdin. It allocates no remote
files and never launches EDA; quota/findmnt are bounded observation commands.
"""
from __future__ import annotations
import grp
import hashlib
import json
import os
from pathlib import Path
import pwd
import socket
import subprocess
import time
import re
import stat

FIXED_PROFILE = 'cadpc12_fixed_user'
FIXED_PROTOCOLS = {'SHA256_ASAP7_R9_2_EPOCH1_20261029', 'SHA256_ASAP7_R9_2_PHYSICAL_20261029', 'SHA256_ASAP7_R9_1_EPOCH2_20261028', 'SHA256_ASAP7_R9_1_20261028', 'SHA256_ASAP7_UNBLOCK_CADPC_R5', 'SHA256_ASAP7_QUALIFY_FIXED_CADPC_R5',
                   'GENUS_ASAP7_SHA256_RANDOM_V2_CADPC_R1', 'SHA256_ASAP7_THREE_METHOD_PILOT_R8'}


def fixed_cadpc_profile(context):
    """Select only the explicitly bound fixed-host protocol; legacy stays strict."""
    profile = (context or {}).get('resource_profile')
    if profile is None:
        return False
    if (profile != FIXED_PROFILE or context.get('owner_protocol_id') not in FIXED_PROTOCOLS
            or context.get('host') != 'cadpc12.ee.columbia.edu'
            or context.get('user') != 'sh4801' or context.get('uid') != 35234):
        raise ValueError('Fixed cadpc profile/protocol/host/user/UID binding differs')
    return True


def _command(argv, timeout=10, *, deadline=None):
    start = time.time()
    if deadline is not None:
        timeout = min(timeout, deadline-time.monotonic())
    if timeout <= 0:
        return {'argv':argv,'stdout':'','stderr':'sampler deadline','returncode':None,'observation_error':'deadline','observed_utc':start}
    try:
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, errors='replace', timeout=timeout, check=False, env=dict(os.environ, LC_ALL='C'))
        return {'argv': argv, 'stdout': p.stdout, 'stderr': p.stderr,
                'returncode': p.returncode, 'observed_utc': start,
                'elapsed_s': time.time()-start}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {'argv': argv, 'stdout': '', 'stderr': str(exc), 'returncode': None,
                'observation_error': type(exc).__name__, 'observed_utc': start}


def _process(pid):
    try:
        fields = Path('/proc/%s/stat' % int(pid)).read_text().rsplit(')', 1)[1].split()
        return {'pid': int(pid), 'birth': fields[19], 'ppid': int(fields[1]), 'state': fields[0]}
    except FileNotFoundError:
        return None


def process_view(context=None):
    """Bind process numbers to this PID namespace and matching procfs view."""
    if fixed_cadpc_profile(context):
        return {'resource_profile': FIXED_PROFILE, 'host': context['host'], 'uid': 35234}
    def ns(path):
        st=os.stat(path);return {'dev':st.st_dev,'ino':st.st_ino}
    current=ns('/proc/self/ns/pid');visible=ns('/proc/1/ns/pid')
    if int(os.readlink('/proc/self'))!=os.getpid() or current!=visible:
        raise ValueError('PID namespace and procfs process-number view disagree')
    return {'pid_namespace':current,'proc_pid_namespace':visible,'procfs_dev':os.stat('/proc').st_dev}


def verify_process_view(state,boot,view,context=None):
    if fixed_cadpc_profile(context):
        if not state.get('boot_id'):
            raise ValueError('Owned operation boot identity missing')
        # The caller reconciles boot/PID/birth against current owned processes.
        # No historical process_view is required by this explicit host profile.
        return True
    if not state.get('process_view'):raise ValueError('process_view_missing; historical PID absence is not terminal proof')
    if state['process_view']!=view:raise ValueError('process_view_mismatch; PID namespace/procfs may hide the owned process')
    if state.get('boot_id')!=boot:raise ValueError('process_boot_mismatch; current PID absence is not terminal proof')
    return True


def _owned_process(pid, expected_uid):
    """Inspect only the UID-bound operation PID; never inspect unrelated tasks."""
    try:
        uid = Path('/proc/%s' % int(pid)).stat().st_uid
    except FileNotFoundError:
        return None
    if uid != expected_uid:
        return {'pid': int(pid), 'uid': uid, 'birth': None, 'state': 'foreign_uid'}
    result = _process(pid)
    return dict(result, uid=uid) if result else None


def read_owned_record(path, uid=35234):
    """Read a bounded plain record belonging to this owner, without symlinks."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != uid or info.st_size > 16*1024*1024:
            raise ValueError('Managed process record is not bounded regular fixed-user data')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            return stream.read(16*1024*1024+1)
    finally:
        os.close(fd)


def reconcile_owned_state(state, history, boot, context, *, observer=None):
    """Read-only reconciliation. Process disappearance never creates a proof."""
    if not fixed_cadpc_profile(context):
        raise ValueError('Explicit fixed cadpc profile required for reconciliation')
    if not isinstance(state, dict) or not state.get('boot_id'):
        raise ValueError('Owned state/boot is unknown')
    if state.get('host', context['host']) not in {context['host'], 'cadpc12'}:
        raise ValueError('Owned state belongs to another host')
    if state.get('uid', 35234) != 35234:
        raise ValueError('Owned state belongs to another UID')
    identities = list(state.get('owned_processes', []))
    identities.append({'pid': state.get('manager_pid'), 'birth': state.get('manager_birth')})
    if state.get('native_process'):
        identities.append(state['native_process'])
    identities.extend(state.get('remaining_owned_after_termination', []))
    if history is not None:
        if not isinstance(history, dict) or history.get('boot_id') != state['boot_id']:
            raise ValueError('Ownership history and state boot identities differ')
        identities.extend(history.get('members', []))
    unique = {}
    for item in identities:
        if (not isinstance(item, dict) or type(item.get('pid')) is not int or item['pid'] <= 1
                or item.get('birth') is None or not str(item['birth'])):
            raise ValueError('Incomplete or non-owned PID/birth identity')
        unique[(item['pid'], str(item['birth']))] = item
    changed_boot = state['boot_id'] != boot
    observations, live = [], []
    observer = observer or _owned_process
    for (pid, birth), identity in unique.items():
        actual = None if changed_boot else observer(pid, 35234)
        matches = bool(actual and actual.get('birth') == birth and actual.get('uid', 35234) == 35234)
        running = bool(matches and actual.get('state') not in {'Z', 'X'})
        if running:
            live.append(actual)
        observations.append({'expected': {'pid': pid, 'birth': birth, 'boot_id': state['boot_id']},
            'observed': actual, 'live_owned': running,
            'disposition': ('prior_boot_terminated' if changed_boot else 'live_owned' if running else
                            'not_running' if matches else 'pid_reused_or_foreign' if actual else 'pid_absent')})
    recorded_terminal = state.get('status') in {'complete', 'tool_error', 'environment_error', 'budget_cutoff', 'trial_timeout'} and bool(state.get('ended_utc'))
    process_terminal = bool(not live and (changed_boot or recorded_terminal))
    return {'schema': 'fixed_cadpc_process_reconciliation_v1', 'resource_profile': FIXED_PROFILE,
        'host': context['host'], 'uid': 35234, 'recorded_boot_id': state['boot_id'], 'observed_boot_id': boot,
        'recorded_status': state.get('status'), 'recorded_ended_utc': state.get('ended_utc'),
        'process_terminal_verified': process_terminal, 'live_identities': live, 'identities': observations,
        'legacy_process_view_missing': not bool(state.get('process_view')),
        'scientific_state': 'unchanged_from_original_evidence', 'scientific_success_inferred': False,
        'reason': 'matching_live_owned_process' if live else 'reboot_cleared_old_processes' if changed_boot else
                  'recorded_terminal_and_current_owned_processes_gone' if recorded_terminal else 'unknown_current_owned_terminal'}


def _operations(roots, boot, *, preparing_root=None, deadline=None, view=None, context=None):
    pending, observations = [], []
    fixed = fixed_cadpc_profile(context)
    view=process_view(context) if view is None else view
    complete = True
    for root in roots:
        directory = Path(root) / 'operations'
        if not directory.exists():
            row={'root': root, 'operations_directory_exists': False}
            observations.append(row)
            if str(Path(root).resolve()) != preparing_root:
                pending.append(dict(row,reason='managed_operation_inventory_unavailable'))
                complete=False
            continue
        if directory.is_symlink() or not directory.is_dir():
            pending.append({'root': root, 'reason': 'operations_directory_not_plain_directory'})
            complete = False
            continue
        try:
            children = sorted(directory.iterdir())
        except OSError as exc:
            pending.append({'root': root, 'reason': str(exc)});complete = False;continue
        for operation in children:
            if deadline is not None and time.monotonic() >= deadline:
                pending.append({'root':root,'reason':'bounded_operation_observation_expired'})
                return False,pending,observations
            if not operation.is_dir() or operation.is_symlink():
                pending.append({'path': str(operation), 'reason': 'unexpected_operation_entry'})
                complete = False;continue
            row = {'operation_id': operation.name, 'root': root, 'observed_utc': time.time()}
            try:
                state_path = operation / 'state.json'
                state_raw = read_owned_record(state_path, context['uid']) if fixed else state_path.read_bytes()
                state = json.loads(state_raw)
                if not isinstance(state, dict):
                    raise ValueError('state is not a JSON object')
                if fixed:
                    history_path = operation / 'owned_processes.json'
                    history_raw = read_owned_record(history_path, context['uid']) if history_path.exists() else None
                    reconciliation = reconcile_owned_state(state, json.loads(history_raw) if history_raw is not None else None,
                                                           boot, context)
                    reconciliation.update(operation_id=operation.name, root=root,
                        source_state_sha256=hashlib.sha256(state_raw).hexdigest(),
                        source_ownership_sha256=hashlib.sha256(history_raw).hexdigest() if history_raw else None)
                    row.update(recorded_status=state.get('status'),
                        live_identities=reconciliation['live_identities'],
                        terminal_verified=reconciliation['process_terminal_verified'], reconciliation=reconciliation)
                    if not row['terminal_verified']:
                        pending.append(row)
                    observations.append(row)
                    continue
                verify_process_view(state,boot,view)
                identities = list(state.get('owned_processes', []))
                identities += [{'pid': state.get('manager_pid'), 'birth': state.get('manager_birth')}]
                if state.get('native_process'):
                    identities.append(state['native_process'])
                history = operation / 'owned_processes.json'
                if history.exists():
                    h = json.loads(history.read_text())
                    if h.get('boot_id') != state.get('boot_id'):
                        raise ValueError('ownership and state boot identities differ')
                    if h.get('process_view')!=view:raise ValueError('ownership process view missing or differs')
                    identities.extend(h.get('members', []))
                if not state.get('boot_id') or not state.get('manager_pid') or not state.get('manager_birth'):
                    raise ValueError('incomplete manager/boot identity')
                live = []
                for identity in identities:
                    if not isinstance(identity, dict) or identity.get('pid') is None or identity.get('birth') is None:
                        raise ValueError('incomplete owned identity')
                    actual = _process(identity['pid'])
                    if actual and state['boot_id'] == boot and actual['birth'] == str(identity['birth']):
                        live.append(actual)
                terminal = state.get('status') in {'complete', 'tool_error', 'environment_error', 'budget_cutoff', 'trial_timeout'}
                terminal = bool(terminal and state.get('ended_utc') and not live
                                and state.get('remaining_owned_after_termination', []) == [])
                row.update(recorded_status=state.get('status'), live_identities=live,
                           terminal_verified=terminal)
                if not terminal:
                    pending.append(row)
            except (OSError, ValueError, TypeError, KeyError) as exc:
                row.update(terminal_verified=False, error=str(exc));pending.append(row);complete = False
            observations.append(row)
    return complete, pending, observations


def namespace_identity():
    st = os.stat('/proc/self/ns/mnt')
    return {'dev': st.st_dev, 'ino': st.st_ino}


def mount_observation_identity(context=None):
    if fixed_cadpc_profile(context):
        return {'fixed_host_profile': FIXED_PROFILE, 'namespace_attestation': 'not_required'}
    return namespace_identity()


def local_xfs_noquota(mount):
    """Linux XFS noquota disables all quota accounting/enforcement, not df limits."""
    options = set((mount.get('options', '') + ',' + mount.get('super_options', '')).split(','))
    enabled = {'quota', 'uquota', 'usrquota', 'uqnoenforce', 'gquota', 'grpquota',
               'gqnoenforce', 'pquota', 'prjquota', 'pqnoenforce', 'qnoenforce'}
    return (mount.get('fstype') == 'xfs' and str(mount.get('source', '')).startswith('/dev/')
            and 'noquota' in options and not options.intersection(enabled))


def _unescape(value):
    return re.sub(r'\\([0-7]{3})', lambda m: chr(int(m[1], 8)), value)


def parse_mountinfo(raw):
    result = []
    for line in raw.splitlines():
        left, right = line.split(' - ', 1)
        a, b = left.split(), right.split()
        if len(a) < 6 or len(b) < 3:
            raise ValueError('incomplete mountinfo')
        result.append({'mount_id':int(a[0]), 'parent_id':int(a[1]), 'major_minor':a[2],
            'fsroot':_unescape(a[3]), 'target':_unescape(a[4]), 'options':a[5],
            'optional_fields':a[6:], 'fstype':b[0], 'source':_unescape(b[1]), 'super_options':b[2]})
    if len({r['mount_id'] for r in result}) != len(result):
        raise ValueError('duplicate mount ID')
    return result


def select_active_mount(path, device, fdinfo, mountinfo, findmnt):
    """Resolve the opened object, never row order or numerical mount-ID order."""
    entries = parse_mountinfo(mountinfo)
    ids = re.findall(r'^mnt_id:\s*(\d+)\s*$', fdinfo, re.M)
    dev = '%s:%s' % (os.major(device), os.minor(device))
    contains = lambda parent: path == parent or path.startswith(parent.rstrip('/')+'/')
    if len(ids) == 1:
        candidates = [r for r in entries if r['mount_id'] == int(ids[0])]
    elif len(ids) == 0:
        # Only a unique visible target is supported without fdinfo mnt_id.
        possible = [r for r in entries if contains(r['target'])]
        depth = max((len(r['target'].split('/')) for r in possible), default=-1)
        candidates = [r for r in possible if len(r['target'].split('/')) == depth]
        if len(candidates) != 1:
            raise ValueError('fd mount ID absent and visible mount stack ambiguous')
    else:
        raise ValueError('ambiguous fd mount ID')
    if len(candidates) != 1:
        raise ValueError('opened mount not uniquely identified')
    row = candidates[0]
    if row['major_minor'] != dev or not contains(row['target']) or not row['fsroot'].startswith('/'):
        raise ValueError('opened mount device/path/root mismatch')
    by_id = {r['mount_id']:r for r in entries};seen=set();cursor=row
    while cursor['parent_id'] in by_id:
        if cursor['mount_id'] in seen:
            raise ValueError('mount ancestry cycle')
        seen.add(cursor['mount_id']);parent=by_id[cursor['parent_id']]
        if not (cursor['target'] == parent['target'] or cursor['target'].startswith(parent['target'].rstrip('/')+'/')):
            raise ValueError('mount parent path mismatch')
        cursor=parent
    rows=[]
    def flatten(items):
        for item in items:
            rows.append(item);flatten(item.get('children', []))
    flatten(findmnt.get('filesystems', []))
    required = ('id','maj:min','target','source','fstype','options','fsroot')
    if any(any(k not in r or r[k] is None for k in required) for r in rows):
        raise ValueError('findmnt actual columns incomplete')
    matches=[r for r in rows if int(r['id'])==row['mount_id']]
    if len(matches)!=1:
        raise ValueError('findmnt does not bind opened mount')
    f=matches[0]
    for fk,mk in [('maj:min','major_minor'),('target','target'),('source','source'),('fstype','fstype'),('fsroot','fsroot')]:
        if str(f[fk]) != str(row[mk]):raise ValueError('findmnt/mountinfo mismatch: '+fk)
    # findmnt combines VFS and superblock options; mountinfo preserves both.
    if not set(row['options'].split(',')).issubset(set(f['options'].split(','))):
        raise ValueError('findmnt mount options disagree')
    return dict(row, dev=device)


def directory_identity(fd):
    st=os.fstat(fd)
    if not stat.S_ISDIR(st.st_mode):raise ValueError('anchor is not a directory')
    return {k:getattr(st,'st_'+k) for k in ('dev','ino','uid','gid','mode')}


def open_directory(path):
    if not isinstance(path,str) or not path.startswith('/') or str(Path(path).resolve()) != path:
        raise ValueError('anchor path is not canonical')
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        actual=directory_identity(fd);now=os.lstat(path)
        if (now.st_dev,now.st_ino)!=(actual['dev'],actual['ino']):raise ValueError('anchor replaced')
        return fd,actual
    except BaseException:
        os.close(fd);raise


def observe_mount(fd,path,*,deadline,context=None):
    ns=mount_observation_identity(context);raw=Path('/proc/self/mountinfo').read_text()
    info=Path('/proc/self/fdinfo/%s'%fd).read_text();identity=directory_identity(fd)
    cmd=_command(['findmnt','--json','--target',path,'--output','ID,MAJ:MIN,TARGET,SOURCE,FSTYPE,OPTIONS,FSROOT'],deadline=deadline)
    if cmd['returncode']!=0:raise ValueError('findmnt failed: '+cmd['stderr'])
    mount=select_active_mount(path,identity['dev'],info,raw,json.loads(cmd['stdout']))
    if mount_observation_identity(context)!=ns:raise ValueError('mount observation identity changed during sample')
    return mount,ns,{'fdinfo':info,'mountinfo':raw,'findmnt':cmd,'fd_identity':identity}


def _authority(entry,context,facts,now):
    """Read original site evidence, not an adapter's self-certified hash.

    Site policy files must be independently owned and not writable by this
    user/group/others. Administrative replies may instead be bound to an
    original user-authorized evidence receipt, with exact original bytes and
    issuer identity; receipt path/hash is independently frozen in workspace
    authority, never accepted from the quota adapter itself.
    """
    source=entry['source'];path=Path(source['path']);st=path.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_size>262144:raise ValueError('authority source is not bounded regular evidence')
    raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    if sha!=source['sha256']:raise ValueError('authority original changed')
    if source['kind']=='site_policy':
        if st.st_uid==facts['uid'] or st.st_mode & 0o022 or not source.get('issuer'):
            raise ValueError('self-issued or writable site authority')
        if st.st_uid!=source.get('issuer_uid'):raise ValueError('site issuer owner mismatch')
    elif source['kind']=='administrative_reply':
        trusted=context.get('workspace_authority',{}).get('external_evidence',[])
        binding={k:source.get(k) for k in ('path','sha256','issuer','message_id')}
        fixed=fixed_cadpc_profile(context)
        matches=[row for row in trusted if all(row.get(k)==v for k,v in binding.items())]
        if (not source.get('issuer') or not source.get('message_id')
                or (len(matches)!=1 if fixed else binding not in trusted)):
            raise ValueError('administrative original not independently bound')
        # The authority packet must include the actual original message, not
        # a newly generated normalization claiming somebody approved it.
        attestation=source.get('issuer_receipt',{})
        proof_path=Path(attestation.get('path',''));proof_stat=proof_path.lstat()
        authenticated = bool(fixed and matches[0].get('issuer_receipt') == attestation
            and matches[0].get('provenance_kind') in {'authenticated_original_reply','explicit_user_confirmation'}
            and isinstance(matches[0].get('provenance_reference'),str) and matches[0]['provenance_reference'].strip())
        # A user-saved original is allowed when its issuer provenance is bound
        # independently in the authorized workspace context. Hash alone is not
        # an authentication assertion. Preserve the old ownership rule on replay.
        if (not stat.S_ISREG(proof_stat.st_mode) or proof_stat.st_size>65536
                or (not authenticated and (proof_stat.st_uid==facts['uid'] or proof_stat.st_mode & 0o022))):
            raise ValueError('Administrative issuer provenance is not independently protected')
        proof_raw=proof_path.read_bytes();proof=json.loads(proof_raw)
        if (hashlib.sha256(proof_raw).hexdigest()!=attestation.get('sha256')
                or proof.get('source_sha256')!=sha or proof.get('issuer')!=source['issuer']
                or proof.get('message_id')!=source['message_id']):
            raise ValueError('Administrative issuer provenance does not bind original')
        message=json.loads(raw)
        if message.get('sender')!=source['issuer'] or message.get('message_id')!=source['message_id'] or not message.get('body'):
            raise ValueError('administrative original lacks issuer/message provenance')
    else:raise ValueError('unknown authority provenance')
    scope=entry['scope'];subject=entry['subject_id']
    if entry['host']!=facts['host'] or entry['quota_domain']!=facts['quota_domain']:
        raise ValueError('authority host/domain mismatch')
    if not (entry['valid_from_utc']<=now<entry['valid_until_utc']):raise ValueError('authority expired or future')
    if scope=='user' and subject!=facts['uid']:raise ValueError('quota user mismatch')
    if scope=='group' and subject!=facts.get('billing_gid'):raise ValueError('quota billing group mismatch')
    if scope=='project' and subject!=context.get('project_id'):raise ValueError('quota project identity mismatch')
    # A quote/excerpt binds the interpretation to original text; adapter-only
    # provenance is rejected. Semantic authority remains the cited issuer.
    excerpt=entry.get('source_excerpt')
    if not isinstance(excerpt,str) or not excerpt or excerpt not in raw.decode('utf-8'):
        raise ValueError('applicability interpretation lacks original excerpt')
    return {'sha256':sha,'path':str(path),'issuer':source['issuer'],'kind':source['kind'],
            'scope':scope,'subject_id':subject,'quota_domain':facts['quota_domain'],
            'valid_until_utc':entry['valid_until_utc'],'source_excerpt':excerpt,
            **({'provenance_kind':matches[0]['provenance_kind'],
                'provenance_reference':matches[0]['provenance_reference']}
               if source['kind']=='administrative_reply' and authenticated else {})}


def billing_group(identity,mount,egid,context,facts,now):
    if identity['mode'] & stat.S_ISGID:
        return identity['gid'],'parent_setgid'
    options=set((mount['options']+','+mount['super_options']).split(','))
    if options & {'grpid','bsdgroups'}:return identity['gid'],'mount_grpid'
    if mount['fstype'] in {'ext2','ext3','ext4','xfs','tmpfs','btrfs','overlay'}:
        return egid,'Linux_effective_gid_no_setgid'
    evidence=context.get('gid_inheritance')
    if isinstance(evidence,dict):
        # Same provenance checks as quota evidence, with independent group
        # identity validation deferred until the inheritance rule is applied.
        provisional=dict(facts,billing_gid=evidence.get('subject_id'))
        _authority(evidence,context,provisional,now)
        if evidence.get('rule')=='effective_gid':return egid,'documented_effective_gid'
        if evidence.get('rule')=='parent_gid':return identity['gid'],'documented_parent_gid'
    raise ValueError('creation GID inheritance is not established for this filesystem')


def _collect_facts(context, quota_parser, *, lock=None, observed_allowed=None):
    start=time.time();mono=time.monotonic()
    fixed = fixed_cadpc_profile(context)
    deadline=mono+min(25,max(0,context['owner_deadline_utc']-start))
    facts={'schema':'cadpc_resource_facts_v3','observed_utc':start,'earliest_observed_monotonic':mono,
        'host':socket.getfqdn(),'user':pwd.getpwuid(os.geteuid()).pw_name,'uid':os.geteuid(),
        'effective_gid':os.getegid(),'supplementary_gids':os.getgroups(),
        'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
        'canonical_root':context['canonical_root'],'quotas':[],'quota_applicability':[],
        'raw_commands':[],'errors':[],'quota_scope_completeness':{k:False for k in ('user','group','project')},
        'lock':lock,'sampled_under_lock':bool(lock and lock.get('held'))}
    if fixed:
        facts['resource_profile'] = FIXED_PROFILE
    bootstrap=context.get('operation_class')=='workspace_bootstrap'
    anchor=context['bootstrap_manifest']['parent'] if bootstrap else context['canonical_root']
    facts['anchor_path']=anchor;fd=None
    try:
        if time.monotonic()>=deadline:raise ValueError('sampler budget exhausted')
        fd,identity=open_directory(anchor)
        if fixed and not os.access(anchor, os.W_OK | os.X_OK):
            raise ValueError('Selected fixed-cadpc write domain is not writable/searchable')
        if fixed and (facts['host'] != context['host'] or facts['user'] != 'sh4801' or facts['uid'] != 35234):
            raise ValueError('Observed fixed host/user/UID differs')
        mount,ns,raw=observe_mount(fd,anchor,deadline=deadline,**({'context':context} if fixed else {}))
        facts.update(mount_identity=mount,mount_namespace=ns,quota_domain=mount['source'],mount_raw=raw,
            workspace_exists=not bootstrap,workspace_identity=None if bootstrap else identity,
            anchor_identity=identity,parent_identity=identity if bootstrap else None)
        vfs=os.fstatvfs(fd);facts['filesystem']={'available_bytes':vfs.f_bavail*vfs.f_frsize,'available_inodes':vfs.f_favail,'anchor':anchor,'dev':identity['dev']}
        if bootstrap and os.path.lexists(context['canonical_root']):raise ValueError('bootstrap leaf already exists; reconcile same operation')
        if not bootstrap:
            intent=Path(anchor)/'.bootstrap_intent.json'
            if intent.exists():
                completed=Path(anchor)/'.bootstrap_receipt.json'
                original=json.loads(intent.read_bytes());receipt=json.loads(completed.read_bytes())
                if (receipt.get('status')!='complete' or receipt.get('workspace_identity')!=identity
                        or original.get('request_sha256')!=receipt.get('request_sha256')
                        or original.get('operation_id')!=receipt.get('operation_id')):
                    raise ValueError('Bootstrap is partial/foreign; ordinary writes forbidden')
            # Every writable path parent must be in this exact mount, not only
            # share st_dev (bind mounts can share st_dev).
            for path in context.get('write_paths',[context['tmp_root'],anchor+'/operations',anchor+'/runs/deployment']):
                if not (path==anchor or path.startswith(anchor+'/')):raise ValueError('write path outside approved root')
                cursor=Path(path)
                while not cursor.exists() and cursor!=Path(anchor):cursor=cursor.parent
                pfd,pid=open_directory(str(cursor))
                try:
                    pm,pns,_=observe_mount(pfd,str(cursor),deadline=deadline,**({'context':context} if fixed else {}))
                    if pm!=mount or pns!=ns:raise ValueError('write path mount/domain mismatch')
                finally:os.close(pfd)
        try:
            facts['billing_gid'],facts['billing_gid_basis']=billing_group(identity,mount,os.getegid(),context,facts,start)
        except ValueError as error:
            facts['billing_gid']=None;facts['billing_gid_basis']='unknown';facts['errors'].append(str(error))
        group_name=grp.getgrgid(facts['billing_gid']).gr_name if facts['billing_gid'] is not None else 'unknown'
        subjects=[('user',facts['user'],facts['uid']),('group',group_name,facts['billing_gid']),('project',str(context.get('project_id')),context.get('project_id'))]
        for scope,name,subject in subjects:
            if fixed and local_xfs_noquota(mount):
                facts['quotas'].append({'scope':scope,'subject':name,'subject_id':subject,
                    'filesystem':facts['quota_domain'],'status':'not_applicable_confirmed','applicable':False,
                    'authority':{'kind':'linux_xfs_noquota','quota_domain':facts['quota_domain'],
                        'subject_id':subject,'mount_identity':mount,
                        'source_url':'https://www.kernel.org/doc/html/latest/admin-guide/xfs.html',
                        'basis':'Observed local XFS mount has noquota: all quota accounting and enforcement disabled'}})
                facts['quota_scope_completeness'][scope]=True
                continue
            entries=[e for e in context.get('quota_applicability',[]) if e.get('scope')==scope and e.get('subject_id')==subject]
            applicable=entries[0] if len(entries)==1 else None;verified=None
            if len(entries)>1:raise ValueError('ambiguous quota applicability')
            if applicable:
                verified=_authority(applicable,context,facts,start)
            status=applicable.get('status') if applicable else 'limited'
            if (scope=='project' and not applicable) or (scope=='group' and subject is None):status='unknown'
            if status in ('not_applicable_confirmed','unlimited_confirmed'):
                # Never erase an observed effective positive limit.
                flags={'user':'-u','group':'-g','project':'-P'}
                query=_command(['quota','-v','-w','-p',flags[scope],name],deadline=deadline)
                parsed=quota_parser(query['stdout'],query['stderr'],query['returncode'],argv=query['argv'],scope=scope,subject=name,zero_limits_confirmed_unlimited=True)
                facts['raw_commands'].append(query)
                if any(any(r.get(k,0)>0 for k in ('byte_soft_limit','byte_hard_limit','inode_soft_limit','inode_hard_limit')) for r in parsed.get('records',[]) if r.get('filesystem')==facts['quota_domain']):
                    raise ValueError('applicability assertion contradicts observed positive quota')
                row={'scope':scope,'subject':name,'subject_id':subject,'filesystem':facts['quota_domain'],'status':status,'applicable':status!='not_applicable_confirmed','authority':verified,'observation':parsed}
            elif status=='limited':
                flags={'user':'-u','group':'-g','project':'-P'}
                query=_command(['quota','-v','-w','-p',flags[scope],name],deadline=deadline);facts['raw_commands'].append(query)
                row=quota_parser(query['stdout'],query['stderr'],query['returncode'],argv=query['argv'],scope=scope,subject=name,
                    zero_limits_confirmed_unlimited=bool(verified and applicable.get('zero_limits_mean_unlimited')))
                row.update(authority=verified,subject_id=subject)
                # Other filesystem records are retained in raw observation but
                # do not apply to this approved single write domain.
                records=[r for r in row.get('records',[]) if r.get('filesystem')==facts['quota_domain']]
                row['records']=records
                if not records:row['status']='unknown'
            else:row={'scope':scope,'subject':name,'subject_id':subject,'status':'unknown','applicable':'unknown'}
            facts['quotas'].append(row);facts['quota_scope_completeness'][scope]=True
        facts['allowed_cpu_ids']=sorted(observed_allowed if observed_allowed is not None else os.sched_getaffinity(0));facts['allocated_cpu_ids']=list(range(8));facts['cpu_topology']=[]
        for cpu in range(8):
            p=Path('/sys/devices/system/cpu/cpu%s/topology'%cpu)
            facts['cpu_topology'].append({'cpu':cpu,'core':(p/'core_id').read_text().strip(),'package':(p/'physical_package_id').read_text().strip()})
        facts['meminfo_raw']=Path('/proc/meminfo').read_text()
        facts['mem_available_bytes']=int(re.search(r'^MemAvailable:\s*(\d+) kB',facts['meminfo_raw'],re.M)[1])*1024
        facts['process_view']=process_view(context if fixed else None)
        complete,pending,observations=_operations(context['managed_roots'],facts['boot_id'],preparing_root=context['canonical_root'] if bootstrap else None,deadline=deadline,view=facts['process_view'],context=context if fixed else None)
        facts.update(operation_observation_complete=complete,pending_operations=pending,operation_observations=observations)
        if process_view(context if fixed else None)!=facts['process_view']:raise ValueError('Process observation identity changed during observation')
        current=os.lstat(anchor)
        if (current.st_dev,current.st_ino)!=(identity['dev'],identity['ino']) or mount_observation_identity(context if fixed else None)!=ns or str(Path(anchor).resolve())!=anchor:
            raise ValueError('anchor identity/namespace changed before decision')
        again,ans,_=observe_mount(fd,anchor,deadline=deadline,**({'context':context} if fixed else {}))
        if again!=mount or ans!=ns:raise ValueError('mount changed before decision')
        if time.monotonic()>deadline:raise ValueError('whole sampler exceeded 25s/owner budget')
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError) as error:
        facts['errors'].append(str(error));facts['observation_complete']=False
    finally:
        if fd is not None:os.close(fd)
    facts['observation_complete']=not facts['errors'];facts['sampling_completed_utc']=time.time();facts['sampling_completed_monotonic']=time.monotonic()
    return facts


def collect_facts(context, quota_parser, *, lock=None):
    """Bound the entire sampler, including file/proc observations, to 25s."""
    import signal
    import threading
    start=time.time();mono=time.monotonic();allowed=os.sched_getaffinity(0)
    seconds=min(25,context['owner_deadline_utc']-start)
    if threading.current_thread() is not threading.main_thread() or seconds<=0 or not {0,1}.issubset(allowed):
        return {'schema':'cadpc_resource_facts_v3','observation_complete':False,
            'errors':['bounded sampler main-thread/CPU0,1/original deadline unavailable'],
            'observed_utc':start,'earliest_observed_monotonic':mono,'sampling_completed_monotonic':time.monotonic()}
    previous=signal.getsignal(signal.SIGALRM);timer=signal.getitimer(signal.ITIMER_REAL)
    def expired(signum,frame):raise TimeoutError('whole sampler original deadline exceeded')
    signal.signal(signal.SIGALRM,expired);signal.setitimer(signal.ITIMER_REAL,min(seconds,timer[0]) if timer[0]>0 else seconds)
    try:
        os.sched_setaffinity(0,{0,1})
        return _collect_facts(context,quota_parser,lock=lock,observed_allowed=allowed)
    except (OSError,ValueError) as error:
        return {'schema':'cadpc_resource_facts_v3','observation_complete':False,'errors':[str(error)],
            'observed_utc':start,'earliest_observed_monotonic':mono,'sampling_completed_monotonic':time.monotonic()}
    finally:
        os.sched_setaffinity(0,allowed)
        signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,previous)
        if timer[0]>0:signal.setitimer(signal.ITIMER_REAL,max(.001,timer[0]-(time.monotonic()-mono)),timer[1])
