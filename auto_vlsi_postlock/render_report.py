"""Render standalone plots and an English handoff from sealed report data."""
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def timestamp(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat()


def recipe(value):
    return ''.join({'medium': 'M', 'high': 'H', 'extreme': 'E'}[value[key]] for key in ('generic', 'map', 'opt'))


def render(data, contract_path, destination, *, confirmation=None, physical=None, confirmation_data=None,
           policy_replay=None, qualification_costs=None,excluded_diagnostics=None):
    data, destination = Path(data).resolve(), Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    os.environ['MPLCONFIGDIR']=str(destination.parent/'matplotlib_cache')
    for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
        os.environ[name]='1'
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    result, metadata = read(data/'sealed_result.json'), read(data/'metadata.json')
    if (metadata.get('sealed') is not True or metadata['campaign_id'] != result['campaign_id']
            or metadata['context_kind'] != 'MAIN'):
        raise ValueError('A final report requires the matching sealed campaign')
    from auto_vlsi.common import check_ref
    for reference in read(data/'data_manifest.json')['outputs']:
        check_ref(data, reference)
    statistics, accounting = read(data/'anytime_statistics.json'), read(data/'core/resource_accounting.json')
    if policy_replay is None:
        raise ValueError('Final reporting needs the completed deterministic sealed-policy replay')
    replay=read(policy_replay)
    protocol_reference=next(reference for reference in read(data/'data_manifest.json')['parent_references']
        if Path(reference['path']).name=='protocol.json')
    if (replay['status']!='PASS_SEALED_HISTORY' or replay['campaign_id']!=result['campaign_id']
            or replay['budget_s']!=result['clock']['budget_s'] or replay['source_protocol']!=protocol_reference
            or replay['matched_proposal_count']!=len(result['trials'])
            or replay['new_eda_started'] is not False or replay['parent_history_modified'] is not False):
        raise ValueError('The supplied policy replay does not match the complete sealed campaign')
    contract = read(contract_path)['protocol']
    if confirmation is None or physical is None:
        raise ValueError('Final reporting needs explicit fresh-confirmation and physical outcome records')
    confirmed, routed = read(confirmation), read(physical)
    fresh_result=fresh_accounting=None
    if confirmed['status'] in ('SUPPORTED','DISCREPANT'):
        if confirmation_data is None:
            raise ValueError('Completed confirmation needs its sealed replay data and scoped costs')
        confirmation_data=Path(confirmation_data).resolve()
        for reference in read(confirmation_data/'data_manifest.json')['outputs']:
            check_ref(confirmation_data,reference)
        fresh_result=read(confirmation_data/'sealed_result.json')
        fresh_metadata=read(confirmation_data/'metadata.json')
        if (fresh_metadata.get('sealed') is not True or fresh_metadata['context_kind']!='CONFIRMATION'
                or fresh_result['campaign_id']!=confirmed['confirmation_run_id']):
            raise ValueError('Fresh confirmation data does not match the recorded fixed replay')
        fresh_accounting=read(confirmation_data/'core/resource_accounting.json')
    trials = {trial['trial_id']: trial for trial in result['trials']}
    baseline = trials.get(result['baseline_trial_id'])
    winner = trials.get(result['winner_trial_id'])
    horizon = result['clock']['budget_s']
    # Only the official sealed eligible set supplies the best-so-far curve.
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.5))
    best = statistics['best_so_far']
    if best:
        x = [float(row['accepted_elapsed_s'])/60 for row in best]
        y = [float(Decimal(row['area_decimal'])) for row in best]
        axes[0].step(x+[horizon/60], y+[y[-1]], where='post', color='#155d77', lw=2)
        axes[0].scatter(x, y, color='#155d77', s=22)
    baseline_time = baseline['acceptance'].get('accepted_elapsed_s') if baseline else None
    if baseline_time is not None:
        axes[0].axvspan(0, baseline_time/60, color='#eeeeee', label='Before accepted baseline')
    axes[0].set(xlim=(0, horizon/60), xlabel='Elapsed from original campaign start (min)',
        ylabel='Whole-top mapped cell area (library_area)', title='Independently accepted best so far')
    for disposition, color, marker, label in [('ELIGIBLE', '#155d77', 'o', 'Eligible'),
            ('VERIFIED_INFEASIBLE', '#bb6438', 'x', 'Verified constraint miss')]:
        selected = [trial for trial in result['trials'] if trial['acceptance']['disposition'] == disposition
            and trial['acceptance'].get('accepted_elapsed_s', horizon+1) <= horizon and trial['record']]
        axes[1].scatter([trial['record']['measurement']['setup_wns_ps'] for trial in selected],
            [float(Decimal(trial['record']['measurement']['area_decimal'])) for trial in selected],
            color=color, marker=marker, label=label, s=34)
    axes[1].axvline(0, color='#777777', lw=.8)
    axes[1].set(xlabel='Setup WNS (ps)', ylabel='Whole-top mapped cell area (library_area)',
        title='Valid in-budget independent measurements')
    axes[1].legend(fontsize=8)
    for axis in axes:
        axis.grid(alpha=.2)
    fig.tight_layout()
    for suffix in ('png', 'svg'):
        fig.savefig(destination/('synthesis_results.'+suffix), dpi=200)
    plt.close(fig)
    costs = accounting['serial_wall_costs_s']
    fig, axis = plt.subplots(figsize=(10, 5.3))
    rows = [(key, seconds/60) for key, seconds in costs.items() if seconds > 0]
    axis.barh([key.replace('_', ' ') for key, value in rows], [value for key, value in rows], color='#155d77')
    axis.set(xlabel='Charged serial wall time (min)', title='Main campaign wall cost accounting')
    axis.grid(axis='x', alpha=.2)
    fig.tight_layout()
    for suffix in ('png', 'svg'):
        fig.savefig(destination/('wall_costs.'+suffix), dpi=200)
    plt.close(fig)
    profile = contract['resource_profile']
    stages = profile['stage_profiles']
    text = ['# AUTO_VLSI AES: final experiment report', '',
        f"Campaign: **{result['campaign_status']}**. Main target: **{result['main_target']}**. "
        f"Fresh confirmation: **{confirmed['status']}**. Physical confirmation: **{routed['status']}**. "
        'Optional method comparison: **NOT_RUN**.', '',
        'The native serial implementation passed entry qualification. This is one cold optimization-history '
        'experiment after separately charged target integration qualification. It does not establish comparative '
        'algorithm superiority or a statistical confidence interval.', '',
        '## Baseline and locked result', '',
        '| Role | Trial | Forward / inverse | Recipe | Area (library_area) | Setup WNS / TNS (ps) | C1 / C2 |',
        '| --- | --- | --- | --- | ---: | ---: | --- |']
    for role, trial in [('Original baseline', baseline), ('Locked winner', winner)]:
        if not trial or not trial['record']:
            text.append(f'| {role} | UNAVAILABLE | | | | | |'); continue
        measurement, proof = trial['record']['measurement'], trial['record']['proofs']
        request = trial['request']
        text.append(f"| {role} | {trial['trial_id']} | {request['forward_id']} / {request['inverse_id']} | "
            f"{recipe(request['recipe'])} | {measurement.get('area_decimal')} | "
            f"{measurement.get('setup_wns_ps')} / {measurement.get('setup_tns_ps')} | "
            f"{proof['c1']['status']} / {proof['c2']['status']} |")
    text += ['', f"Exact displayed synthesis gain (%): `{result['exact_gain_percent']}`. "
        'The strict decision uses unrounded source-library decimals: `100*A_best < 97*A0`.', '',
        f"Time to first strict gain above 3%: `{statistics['time_to_strict_3_percent_s']}` seconds from original start. "
        f"Time-average verified improvement fraction: `{statistics['average_verified_improvement_fraction']}`. "
        'Normalization is unavailable before baseline acceptance and contributes zero during that interval.', '',
        '![Verified synthesis results](synthesis_results.png)', '',
        '## Clock, resources and costs', '',
        f"Original start: `{timestamp(result['clock']['started_utc'])}`. Effective deadline: "
        f"`{timestamp(result['clock']['deadline_utc'])}`. Budget: `{horizon}` seconds. "
        f"Elapsed at seal: `{result['clock']['last_elapsed_s']}` seconds.", '',
        'The user changed the running main from five to eight hours. A recorded writer-generation fence '
        'allowed the current native tool to finish, retained its immutable inputs, and preserved the original '
        'UTC/boottime start, accepted baseline, pending action, database and same-campaign cache. Budget-specific '
        'software checks and the unchanged full native-entry evidence verification passed before resumption. '
        'The original protocol/context and old receipt clocks remain intact beside the explicit runtime amendment. '
        'All amendment preparation and waiting time is charged from the same original start.', '',
        f"Execution host: `{profile['host']}`; one serial native lane `{profile['lane_masks'][0]}`; "
        f"controller/helper pool `{profile['cpu_pool']}`, one hardware thread from each selected distinct physical core. "
        'Native tools request and read back two CPUs. Every confined native process retains nice at least 10. '
        'The shared host and its SMT siblings are not exclusively reserved.', '',
        f"Aggregate soft memory budget: {profile['memory_soft_bytes']/1024**3:g} GiB; "
        f"MemAvailable reserve: {profile['system_reserve_bytes']/1024**3:g} GiB; "
        f"helper bound: {profile['helper_memory_bound_bytes']/1024**3:g} GiB. "
        f"Actual peak sampled stage RSS sum: `{accounting['memory_sampled_peak_rss_sum_bytes']}` bytes. "
        'Sampled process RSS sums may count shared pages twice or miss short transients. Retained campaign '
        'storage is measured separately in storage_footprint.json; it is not inferred from changing free space '
        'on the shared filesystem.', '',
        '| Stage | Stop cap (s) | RSS-sum stop bound (bytes) |', '| --- | ---: | ---: |']
    text += [f"| {name} | {value['cap_s']} | {value['memory_bound_bytes']} |" for name, value in stages.items()]
    text += ['', f"Measured native CPU: `{accounting['native_cpu_seconds']}` s; supervisor CPU: "
        f"`{accounting['supervisor_cpu_seconds']}` s; controller CPU: `{accounting['controller_cpu_seconds']}` s; "
        f"reserved stage core-seconds: `{accounting['reserved_core_seconds']}`. These are measured subtotals "
        'with the scopes in resource_accounting.json; the administrative amendment/recheck helpers and advisory '
        'query subprocess CPU were not separately measured. Their elapsed work remains within the charged main clock.', '',
        '![Main wall costs](wall_costs.png)', '',
        '## Search and evidence', '',
        f"Attempted joint actions: `{len(result['trials'])}`; unique proposed RTLs: "
        f"`{statistics['unique_proposed_rtls']}`. Dispositions: `{statistics['dispositions']}`. "
        f"C1 dependency events: `{statistics['c1_dependencies']}`. "
        f"Decision classes: `{statistics['decision_classes']}`.", '',
        f"Deterministic sealed-history replay: `{replay['status']}`; all `{replay['matched_proposal_count']}` "
        'proposals matched their recorded actions and full decision records using only preceding observations '
        'and the recorded remaining-time inputs. Replay launched no EDA and changed no parent history.', '',
        f"Actual native process starts by stage: `{statistics['actual_started_native_processes']}`. "
        f"Registered stage terminal states: `{statistics['registered_stage_terminal_states']}`. "
        f"In-budget verified measurements: `{statistics['in_budget_verified_measurements']}`. "
        'A native start count requires the supervisor\'s actual native_started_utc; an admission rejection '
        'without a child is not counted as a tool execution.', '',
        'The frozen catalog contains six forward and three inverse implementations, yielding 18 distinct RTLs. '
        'Twelve qualified Genus effort recipes create 216 joint actions. Generic circuit sources and structural '
        'ranks are fixed before main search; qualification target PPA/proof history is not imported. C0 enumerates '
        'actual emitted binary byte functions and typed lane bindings. Complete native whole-top C1 and exact '
        'candidate-to-fresh-netlist C2 remain independent obligations. Same-campaign C1 has a single cost origin; '
        'each Genus measurement and its C2 are fresh.', '',
        'The four initial anchors are original MHH, the first nonidentity forward under MHH, the first nonidentity '
        'inverse under MHH, and original HHH. Rolling contrasts use actual RTL/recipe pairs. Ridge assistance '
        'requires at least eight verified measurements, four distinct RTLs and two recipes; it uses fixed '
        'reference-factor coding and mean-loss lambda 0.10, with an unpenalized intercept. Two cached-RTL recipe '
        'starts trigger an admissible new-RTL exploration opportunity. Cost bounds are declared engineering '
        'limits, not calibrated finish probabilities. There is no three-hour cutoff or early stop at 3%.', '',
        'The original DUT is complete secworks AES revision `80dc4718e1dcbbdb4b0dd1bdb393d8f7b98981dc`, '
        'including AES-128/256, encrypt/decrypt, control/reset, key expansion and all 32 read_data output bits. '
        'The fixed period is 1 ns; IO max/min delays are 200/0 ps, setup/hold uncertainty 50/20 ps, clock/input '
        'transition 20/50 ps and max transition 200 ps. The nominal output load is 2.5727120000000004 fF; native '
        'report quantization to 2.573 fF is recorded separately. No retiming, clock gating, source-library writes '
        'or cross-run incremental synthesis is used.', '',
        f"Installed native builds: Genus `{contract['genus_profile']['tool']['build']}` and Conformal "
        f"`{contract['proof_profile']['tool']['build']}`. Python: `{contract['python']['version']}`; "
        f"pinned analysis packages: `{contract['python']['packages']}`. Fixed source/tool/library identities "
        'are retained in the resolved protocol and every native stage binding.', '',
        'C1 uses existing-X E/E correspondence; C2 uses standard defined-RTL DC/E refinement. C2 sequential '
        'constant normalization is on with X_TO NONE. A classified SEQCONST state is accepted only with exact '
        'native inventory/count/type correspondence and zero true not-mapped points; no state pathname is '
        'whitelisted and no cut, black box, skipped cone or unproved required point is accepted.', '',
        'Native qualification covered three complete positives; wrong leaf, swapped byte, reset, decrypt-only, '
        'AES-256-only and mapped corruption produced complete NEQ. Extra latency, missing module and missing '
        'models were rejected conservatively as coverage/setup UNKNOWN. The latter are rejection evidence, '
        'not complete NEQ claims. The core software snapshot passed 96 checks; the budget supplement passed '
        '24 checks, and its real handoff retained the original baseline and completed the pending mixed-clock trial.', '',
        '## Fresh replay and physical confirmation', '',
        f"Fresh confirmation: `{confirmed['status']}`. Attribution: `{confirmed.get('attribution')}`. "
        f"Distinct fresh configurations in the supplied record: `{confirmed.get('distinct_fresh_configurations')}`. "
        'The confirmation contract evaluates each distinct A00/A01/A10/A11 configuration with fresh Genus and C2, '
        'aliases identical corners explicitly and never selects another winner. It cannot backfill the main curve.', '',
        f"Physical confirmation: `{routed['status']}`. Cause, when unavailable: `{routed.get('cause')}`. "
        f"Matched routed cell-area gain (%), when qualified: `{routed.get('area_gain_percent')}`. "
        'The declared matched physical contract uses the same baseline-derived floorplan/pins, SDC, original LVT TT libraries, '
        'extraction, settings, CPU limits and installed default seed policy. Fixed die area is not a cell-area '
        'saving. Predictive scaled ASAP7 and uncalibrated RC do not establish foundry signoff, antenna/fill '
        'closure, multicorner closure, die shrink or power improvement.', '',
        '## Reproduction and scope', '',
        'Use the source revision, frozen protocol, catalog/provider manifests, raw trial/stage evidence and '
        'amendment manifest in the delivery. The current eight-hour campaign is observed or recovered with:', '',
        '```powershell',
        'wsl --exec bash /mnt/d/Cadence_projects/6693_genus_optim_AUTO_VLSI/auto_vlsi_amendment/observe.sh',
        'wsl --exec bash /mnt/d/Cadence_projects/6693_genus_optim_AUTO_VLSI/auto_vlsi_amendment/resume_existing.sh',
        '```', '',
        'Recovery refuses a live owner and a sealed parent and never renews the budget. The bare historical '
        'five-hour CLI is not the recovery entry for this amendment. Native replay requires the licensed '
        'remote tools and the original protected technology paths; those technology contents, credentials and '
        'runtime caches are not distributed. MobaXterm remains the human-facing SSH entry at cadpc15; '
        'headless RTL-native computation uses the explicitly requested cadpc12. Virtuoso/CIW/daemon and Spectre '
        'were not required or qualified for this task.', '']
    excluded=[trial for trial in result['trials'] if trial['acceptance']['disposition'] not in ('ELIGIBLE','VERIFIED_INFEASIBLE')]
    exclusion_by_id={}
    if excluded_diagnostics is not None:
        diagnostics=read(excluded_diagnostics)
        if (diagnostics['campaign_id']!=result['campaign_id'] or diagnostics['new_eda_started'] is not False
                or {r['trial_id'] for r in diagnostics['rows']}!={r['trial_id'] for r in excluded}):
            raise ValueError('Excluded native diagnostics differ from the sealed campaign')
        exclusion_by_id={row['trial_id']:row for row in diagnostics['rows']}
        (destination/'main_exclusions.json').write_text(json.dumps(diagnostics,indent=2)+'\n',encoding='utf-8')
    if excluded:
        detail=['## Excluded attempts','',
            '| Trial | Disposition | C1 | C2 | Independent validation reasons |',
            '| --- | --- | --- | --- | --- |']
        for trial in excluded:
            record=trial['record'] or {}
            proofs=record.get('proofs',{})
            reasons='; '.join(record.get('validation_reasons',[])).replace('|','\\|').replace('\n',' ')
            if not reasons:
                reasons=exclusion_by_id.get(trial['trial_id'],{}).get('reason_text','Proof incomplete; raw certificate retained').replace('|','\\|').replace('\n',' ')
            detail.append(f"| {trial['trial_id']} | {trial['acceptance']['disposition']} | "
                f"{proofs.get('c1',{}).get('status','NOT_RUN')} | {proofs.get('c2',{}).get('status','NOT_RUN')} | {reasons} |")
        detail+=['','UNKNOWN, aborted, failed and late attempts retain their costs and raw evidence. '
            'They cannot train area/slack quality or update the winner. An UNKNOWN certificate is not a NEQ claim. '
            'Native receipt/log details are retained under the original stage and consumption paths.','']
        text[text.index('## Reproduction and scope'):text.index('## Reproduction and scope')]=detail
    if qualification_costs is not None:
        costs=read(qualification_costs)
        if costs['schema_version']!='auto_vlsi.qualification_cost_ledger.v1':
            raise ValueError('Unsupported qualification cost ledger')
        detail=['## Additional implementation qualification costs','',
            f"The retained qualification ledger contains `{len(costs['stages'])}` terminal stages. "
            f"Terminal states: `{costs['terminal_state_counts']}`. These are outside the cold eight-hour main.",'',
            '| Counter | Measured subtotal (s) | Rows without counter |', '| --- | ---: | ---: |']
        for name,value in costs['totals'].items():
            detail.append(f"| {name} | {value['measured_sum']:.6f} | {value['missing_counter_rows']} |")
        detail+=['','These are retained supervised-stage subtotals, including unsuccessful attempts. '
            'Service sums are not elapsed project time. Missing counters remain unknown. Software development, '
            'dependency installation, setup, administrative/transport helpers and advisory-query CPU are not '
            'a complete measured project total. Full receipt records and source identities are supplied in '
            '[qualification_costs.json](qualification_costs.json).','']
        text[text.index('## Reproduction and scope'):text.index('## Reproduction and scope')]=detail
        (destination/'qualification_costs.json').write_text(json.dumps(costs,indent=2)+'\n',encoding='utf-8')
    if fresh_result is not None:
        fresh_by_id={trial['trial_id']:trial for trial in fresh_result['trials']}
        detail=['## Fresh corner measurements and additional cost','',
            '| Corner | Fresh trial / alias | Forward / inverse | Recipe | Area | Setup WNS / TNS (ps) | Disposition |',
            '| --- | --- | --- | --- | ---: | ---: | --- |']
        for corner in ('A00','A01','A10','A11'):
            trial=fresh_by_id[confirmed['corners'][corner]['trial_id']]
            measurement=trial['record']['measurement'] if trial['record'] else {}
            request=trial['request']
            detail.append(f"| {corner} | {trial['trial_id']} | {request['forward_id']} / {request['inverse_id']} | "
                f"{recipe(request['recipe'])} | {measurement.get('area_decimal')} | "
                f"{measurement.get('setup_wns_ps')} / {measurement.get('setup_tns_ps')} | {trial['acceptance']['disposition']} |")
        detail+=['',f"Fresh context budget: `{fresh_result['clock']['budget_s']}` s; "
            f"actual elapsed: `{fresh_result['clock']['last_elapsed_s']}` s. Measured native CPU: "
            f"`{fresh_accounting['native_cpu_seconds']}` s; reserved stage core-seconds: "
            f"`{fresh_accounting['reserved_core_seconds']}`. This work is additional to the sealed eight-hour search.",'']
        insertion=text.index('## Reproduction and scope')
        text[insertion:insertion]=detail
    if routed.get('clock'):
        insertion=text.index('## Reproduction and scope')
        text[insertion:insertion]=[f"Physical context budget: `{routed['clock']['budget_s']}` s; "
            f"actual elapsed: `{routed['clock']['last_elapsed_s']}` s. Physical cost record: "
            f"`{routed.get('accounting')}`.",'']
    if routed.get('physical_attempts'):
        insertion=text.index('## Reproduction and scope')
        detail=['## Physical attempt history','',
            '| Context | Native outcome | Cause |','| --- | --- | --- |']
        for attempt in routed['physical_attempts']:
            cause=(attempt.get('cause') or '').replace('|','\\|').replace('\n',' ')
            detail.append(f"| {attempt['context']} | {attempt['status']} | {cause} |")
        detail+=['','The first startup succeeded but its braced multiword program name was misparsed by the consumer. '
            'The first repair then exposed default metal-pitch snapping of the fixed floorplan. '
            'The documented no_snap_to_grid option preserves the planned boxes and the same M2-M7 routing range. '
            'Each repair has its own immutable source, invocation, native receipts and sealed outcome. '
            'All attempts retain the initial physical UTC/boottime start and deadline; the outage and repair '
            'interval remain charged. The physical cost subtotal sums unique measured work, while elapsed '
            'clock intervals are never added together. Full attempt records are retained in the supplied '
            'physical outcome and raw evidence.','']
        text[insertion:insertion]=detail
    if routed.get('native_profile_qualification'):
        insertion=text.index('## Reproduction and scope')
        text[insertion:insertion]=['The unchanged independent native clean-report gate also rejects '
            'the actual baseline M10 track-generation diagnostic (IMPTR-2101). The installed Innovus '
            'program and two-CPU readback passed; the physical profile did not qualify. The subsequent '
            'structured CTS getter correction passed six software checks, but prepared source 06 was '
            'not executed natively and does not establish a qualified baseline or routed gain. No '
            'protected technology data was edited to suppress the diagnostic.','']
    markdown = '\n'.join(text)
    (destination/'REPORT.md').write_text(markdown, encoding='utf-8')
    # The text view remains available without a Markdown renderer; standalone
    # plots are separate shareable PNG/SVG scientific artifacts.
    (destination/'REPORT.txt').write_text(markdown, encoding='utf-8')
    summary = {'implementation': 'COMPLETE', 'native_qualification': 'QUALIFIED',
        'campaign': result['campaign_status'], 'main_target': result['main_target'],
        'exact_gain_percent': result['exact_gain_percent'], 'fresh_confirmation': confirmed['status'],
        'physical_confirmation': routed['status'], 'method_comparison': 'NOT_RUN',
        'winner_trial_id': result['winner_trial_id'], 'budget_s': horizon,'sealed_policy_replay':replay['status']}
    (destination/'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    from auto_vlsi.common import file_ref
    inputs=[data/'data_manifest.json',Path(contract_path),Path(confirmation),Path(physical),Path(policy_replay)]
    if confirmation_data is not None:inputs.append(Path(confirmation_data)/'data_manifest.json')
    if qualification_costs is not None:inputs.append(Path(qualification_costs))
    if excluded_diagnostics is not None:inputs.append(Path(excluded_diagnostics))
    (destination/'render_manifest.json').write_text(json.dumps({
        'schema_version':'auto_vlsi.final_render.v1','renderer':file_ref(__file__),
        'matplotlib_version':matplotlib.__version__,'inputs':[file_ref(path) for path in inputs],
        'outputs':[file_ref(path,logical_path=path.name) for path in sorted(destination.iterdir()) if path.is_file()],
        'native_tools_run':0,'sealed_parent_modified':False},indent=2)+'\n',encoding='utf-8')
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True); parser.add_argument('--contract', required=True)
    parser.add_argument('--out', required=True); parser.add_argument('--confirmation', required=True); parser.add_argument('--physical', required=True)
    parser.add_argument('--confirmation-data')
    parser.add_argument('--policy-replay',required=True);parser.add_argument('--qualification-costs')
    parser.add_argument('--excluded-diagnostics')
    arguments = parser.parse_args()
    print(json.dumps(render(arguments.data, arguments.contract, arguments.out,
        confirmation=arguments.confirmation, physical=arguments.physical, confirmation_data=arguments.confirmation_data,
        policy_replay=arguments.policy_replay,qualification_costs=arguments.qualification_costs,
        excluded_diagnostics=arguments.excluded_diagnostics), sort_keys=True))
