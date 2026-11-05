"""English reading guide and bounded reproduction entries for this delivery."""
from datetime import datetime,timezone
import importlib.metadata
import json
from pathlib import Path


def create_text(out,summary,physical,revision,receipt):
    out=Path(out)
    main=json.loads((out/'data/main/sealed_result.json').read_text())
    statistics=json.loads((out/'data/main/anytime_statistics.json').read_text())
    accounting=json.loads((out/'data/main/core/resource_accounting.json').read_text())
    confirmation=json.loads((out/'data/confirmation_report.json').read_text())
    fresh=json.loads((out/'data/confirmation/sealed_result.json').read_text())
    utc=lambda epoch:datetime.fromtimestamp(epoch,timezone.utc).isoformat()
    readme=f'''AUTO_VLSI AES — completed eight-hour experiment delivery

Implementation: {summary['implementation']}
Native qualification: {summary['native_qualification']}
Campaign: {summary['campaign']} (one original-start 28,800-second main)
Main target: {summary['main_target']}
Exact whole-top synthesis area gain: {summary['exact_gain_percent']}%
Fresh fixed 2x2: {summary['fresh_confirmation']}
Physical confirmation: {summary['physical_confirmation']}
Optional multi-method comparison: NOT_RUN

Start with report/REPORT.txt or report/REPORT.md and HANDOFF.md.
RESULT_SUMMARY.json records the independent completion dimensions.
DELIVERABLES.md maps every required output role to actual supplied files.

Original MHH baseline: 2207.92230 library_area; setup WNS 16.9 ps.
Locked trial 0031: explorer_normal forward / NIST low-depth inverse; HHE;
2053.08270 library_area; setup WNS 0.1 ps; TNS 0; complete C1/C2 PASS_PROVEN.
Fresh diagonal replay reproduced both areas and retained strict >3% gain.
These are one cold optimization history and one fixed replay set. They do not
establish statistical confidence or comparative optimizer superiority.

Actual native resources: cadpc12, one serial two-CPU lane (10,11), helper pool
(10,11,12,13), one representative per selected distinct physical core; shared
host and SMT siblings. Main aggregate soft memory 12 GiB, MemAvailable reserve
3 GiB, helper bound 1 GiB. Native tools read back two CPUs, nice at least 10.
Main sampled peak stage RSS sum: {accounting['memory_sampled_peak_rss_sum_bytes']} bytes.
Actual resource/CPU/wall costs and failed attempts are reported separately.

Code revision: {revision}
The exact qualified native base, applied eight-hour runtime, queued follow-up
and physical repair packages remain separate in source_capsule/. Current
implementation source and tests are provided plainly under implementation/.

Raw evidence: {receipt['regular_files']} regular files, {receipt['logical_bytes']} logical bytes.
raw/native_evidence.tar.gz preserves task-owned raw inputs, state databases,
events, decisions, RTL, netlists, logs, settings, proof evidence and reports.
Run EXPAND_RAW.ps1 with Python to expand and verify every raw file. Raw
references retain original remote paths; raw/local_receipt.json gives the
source-to-local path mapping. Runtime caches, native binary databases and
protected technology contents are omitted with explicit reasons in the export
manifest. Licensed Cadence binaries and protected PDK/RC files remain external.

The original task pack is preserved under task_pack_original/. Its historical
five-hour wording is superseded by USER_AMENDMENT_20261104.md and the explicit
runtime amendment. The original main clock was never restarted. The physical
repairs also retained their original six-hour start and deadline.
'''
    (out/'00_README.txt').write_text(readme,encoding='utf-8',newline='\n')
    rows=[]
    for corner in ('A00','A01','A10','A11'):
        trial=next(t for t in fresh['trials'] if t['trial_id']==confirmation['corners'][corner]['trial_id'])
        measurement=trial['record']['measurement']
        rows.append(f"| {corner} | {measurement['area_decimal']} | {measurement['setup_wns_ps']} | {trial['acceptance']['disposition']} |")
    handoff=f'''# Completed implementation and experiment handoff

The original eight-hour main is SEALED with {len(main['trials'])} attempted actions,
31 eligible records and four conservatively rejected C2 UNKNOWN attempts.
Locked trial 0031 improves whole-top mapped cell area by
{summary['exact_gain_percent']}%. Fresh confirmation is {summary['fresh_confirmation']};
physical confirmation is {summary['physical_confirmation']}. The detailed physical
cause is `{physical.get('cause')}`. No optional multi-method experiment was run.

## Clock and scientific scope

Original main start: {utc(main['clock']['started_utc'])}.
Effective deadline: {utc(main['clock']['deadline_utc'])}.
Seal observation: {main['clock']['last_elapsed_s']:.6f} s from original start.
The 28,800-second eligibility boundary remains exact; the few seconds of
post-boundary sealing do not make later measurements eligible. The last
accepted trial was consumed at 26,189.553409 s. A declared full evaluation
path no longer fit, so the controller charged {accounting['serial_wall_costs_s']['no_admissible_path_wait']:.6f} s
of no-admissible-path waiting until the original deadline. It did not stop
when the 3% target was reached. The first strict >3% point was accepted at
{statistics['time_to_strict_3_percent_s']} s; time-average verified improvement
was {statistics['average_verified_improvement_fraction']} as a fraction.

The original full secworks AES includes 128/256-bit modes, encryption,
decryption, reset/control, key expansion and all 32 read_data output bits.
The fixed 1 ns and interface/electrical constraints are in the frozen protocol.
Baseline C1 uses exact original source/elaboration identity. Modified winners
require complete full-top native C1 and exact fresh mapped-netlist C2.
No UNKNOWN, late, model prediction or cached PPA becomes a winner.

## Fresh locked 2x2

| Corner | Area (library_area) | Setup WNS (ps) | Disposition |
| --- | ---: | ---: | --- |
{chr(10).join(rows)}

The original/final recipes are MHH/HHE. A00/A01 use original RTL; A10/A11 use
the locked RTL. Each distinct corner received fresh Genus/C2; the successful
modified-RTL C1 was reused only inside this new confirmation context. There
was no winner reselection or main-history backfill. Joint gain is
{confirmation['attribution']['joint_gain']} as a fraction; RTL gain at the final
recipe is {confirmation['attribution']['RTL_gain_at_final_recipe']}.
This supports replay persistence in the fixed setup, without a statistical
confidence interval or a multi-seed/multi-method superiority claim.

## Physical execution

Read data/physical/physical_outcome.json and physical_attempts.json alongside
the original sealed attempt files in raw evidence. All attempted repairs kept
the first physical UTC/boottime start and deadline; previous sealed databases
and source packages remain unchanged. The program-marker parser repair and
documented floorplan no-snap option are implementation corrections. Native
program/version and two-CPU checks remain strict. Final proof, setup/hold,
coverage, electrical, connectivity, DRC and congestion gates are required for
a COMPLETE matched result. No routed gain is inferred from synthesis.
The baseline-derived die and pins are identical between physical roles.
Predictive scaled ASAP7/uncalibrated RC does not establish foundry signoff,
multicorner closure, fill/antenna closure, die shrink or power improvement.

## Qualification, resources and costs

qualification/entry/ preserves the actual qualification summary, per-test CSV
and source/evidence references: 96 core software checks, 24 remote budget
checks plus the corresponding local run, 40 physical-parser fixtures, 15
post-lock fixtures and 14 archived SHA regression checks. Native qualification
has three complete positive cases, six deliberate complete NEQ cases and three
conservative UNKNOWN setup/coverage cases. Qualified native entry is base 15.
The new focused physical repair run has 13 passing Linux checks; its retained
earlier Windows collection failed because Linux resource is unavailable there.
The final diagnostic regression passed 3 checks; structured CTS getter handling
passed 6 further software checks. Prepared repair 06 was not executed natively.
These software fixtures do not substitute for native physical measurements.

Native host: eight physical cores/sixteen hardware threads. Selected pool
10-13 contains one hardware thread from each of four distinct physical cores;
one serial tool lane uses 10,11. There is no exclusive-host reservation.
The WSL software-test parent allowed 24 logical CPUs; that is a different
environment and is not evidence of 24 concurrent CPUs used.

Main native CPU: {accounting['native_cpu_seconds']} s; supervisor CPU:
{accounting['supervisor_cpu_seconds']} s; controller CPU:
{accounting['controller_cpu_seconds']} s. Unique measured work is charged once.
The separate retained implementation-qualification ledger includes 68 terminal
receipts, including failures, with missing counters kept unknown. Stage sums
are not total project elapsed time. Development, dependency installation and
other administrative/transport/query CPU are not a complete measured total.
Physical costs aggregate unique stage/owner work across all retained attempts;
their overlapping cumulative elapsed clocks are never summed.

## Reproduce the report or observe the sealed original

With a suitable Python and the recorded public plotting dependencies:

```powershell
python -m pip install -r requirements-reporting.txt
.\\RERENDER_REPORT.ps1 -Python python
.\\EXPAND_RAW.ps1 -Python python
```

Both supplied entries create a new destination and refuse to overwrite one.
They run no EDA and do not modify the sealed scientific history. The renderer
checks its supplied report-data hashes and complete matching sealed-policy
replay. The extractor checks every raw archive file against its source hash.

The established current-machine read-only observation entry is:

```powershell
wsl --exec bash /mnt/d/Cadence_projects/6693_genus_optim_AUTO_VLSI/auto_vlsi_amendment/observe.sh
```

The only original-budget recovery entry is
`auto_vlsi_amendment/resume_existing.sh`; it correctly refuses this already
sealed main and cannot renew its budget. A bare historical five-hour run CLI
is not an eight-hour recovery entry. Replaying native measurements requires
the recorded licensed remote tools, original protected technology paths and
a new explicitly declared replay context. No native execution is triggered by
opening or expanding this delivery.

MobaXterm SSH/X11 is the human-facing cadpc15 entry; the task pack's headless
RTL-native compute host is cadpc12. VPN and MobaXterm login were restored.
The separate Virtuoso bridge tunnel, daemon/window and Spectre channels were
not needed or qualified by this task. No OpenAccess or site/PDK/library edits
were performed.

## Source identities and omissions

Current implementation Git revision: {revision}. Exact current source hashes
are in source_capsule/current_implementation_manifest.json. Native base
57d238d, applied runtime 828d228, queued post-lock 03 and physical repair
packages 04/05 are distinct immutable artifacts. Public dependency sources,
loader/layer-map inputs and provider/license provenance accompany them.
No earlier SHA area/proof history was imported as AES target history.
Raw source references remain unchanged after transport; relocation is
described by a manifest and is not scientific reacceptance.
'''
    (out/'HANDOFF.md').write_text(handoff,encoding='utf-8',newline='\n')
    mapping='''# Required output mapping

| Required role | Delivered location |
| --- | --- |
| Implementation and work-package map | implementation/; implementation_mapping.md; source_capsule/current_implementation_manifest.json |
| Resolved design/platform/resources and original protocol | configuration/; data/main/metadata.json |
| Effective eight-hour authority | configuration/eight_hour_amendment/; source_capsule/applied_eight_hour_runtime.tar.gz |
| Catalog, generic providers and license/source pins | catalog/; raw native 15 generic_catalog/; original provider source headers |
| Qualification gates and deliberate cases | qualification/entry/; raw native 13/15 qualification_checks/ |
| Main state database, ordered events and decisions | raw native 15 AUTO_VLSI_MAIN_20261104_01/; data/main/events.json |
| Actual RTL/netlists/scripts/logs/settings/proofs | raw/native_evidence.tar.gz; readily readable baseline/ and winner/ |
| Interpretable trial and stage ledgers | data/main/trials.csv; data/main/core/stages.csv; data/confirmation/ |
| Eligible best-so-far and exact winner | data/main/core/best_so_far.csv; winner/winner_manifest.json |
| Final scientific report and standalone figures | report/REPORT.md; report/REPORT.txt; report/*.png; report/*.svg |
| Fixed fresh 2x2 and additional costs | data/confirmation_report.json; data/confirmation/; report/ |
| Actual physical attempts and additional costs | data/physical/; raw post-lock physical* roots |
| Deterministic full-history proposal replay | data/sealed_policy_replay.json |
| Public dependencies and exact task-owned loaders | source_capsule/native_dependencies_02/; source_capsule/model_loading_inputs/ |
| Read-only local reproduction | RERENDER_REPORT.ps1; EXPAND_RAW.ps1; requirements-reporting.txt |
| Transport and complete file inventory | DELIVERY_MANIFEST.json; raw/export_manifest.json; sibling *_RECEIPT.json |

The original task_pack_original/CHECKLIST.md remains an unchanged planning
artifact. The final states and actual evidence above supersede its unchecked
boxes and historical five-hour horizon. Physical UNAVAILABLE/FAILED_CONSTRAINTS
is reported explicitly and cannot be represented as routed improvement.
'''
    (out/'DELIVERABLES.md').write_text(mapping,encoding='utf-8',newline='\n')
    packages=('matplotlib','numpy','contourpy','cycler','fonttools','kiwisolver','packaging',
              'pillow','pyparsing','python-dateutil','six')
    (out/'requirements-reporting.txt').write_text('\n'.join(name+'=='+importlib.metadata.version(name)
        for name in packages)+'\n',encoding='utf-8')
    (out/'EXPAND_RAW.ps1').write_text('''param([string]$Python='python', [string]$OutputDirectory='')
$ErrorActionPreference='Stop'
if(-not $OutputDirectory){$OutputDirectory=Join-Path $PSScriptRoot 'raw_expanded'}
& $Python (Join-Path $PSScriptRoot 'tools/unpack_evidence.py') --archive (Join-Path $PSScriptRoot 'raw/native_evidence.tar.gz') --out $OutputDirectory
if($LASTEXITCODE -ne 0){throw 'Raw evidence extraction failed; retain the failed destination and choose a new one'}
''',encoding='utf-8',newline='\n')
    (out/'RERENDER_REPORT.ps1').write_text('''param([string]$Python='python', [string]$OutputDirectory='')
$ErrorActionPreference='Stop'
if(-not $OutputDirectory){$OutputDirectory=Join-Path $PSScriptRoot 'report_reproduced'}
$deliveryRoot=$PSScriptRoot
$reportArguments=@('-m','auto_vlsi_postlock.render_report','--data',(Join-Path $deliveryRoot 'data/main'),'--contract',(Join-Path $deliveryRoot 'configuration/contract_description.json'),'--confirmation',(Join-Path $deliveryRoot 'data/confirmation_report.json'),'--confirmation-data',(Join-Path $deliveryRoot 'data/confirmation'),'--physical',(Join-Path $deliveryRoot 'data/physical/physical_outcome.json'),'--policy-replay',(Join-Path $deliveryRoot 'data/sealed_policy_replay.json'),'--qualification-costs',(Join-Path $deliveryRoot 'report/qualification_costs.json'),'--excluded-diagnostics',(Join-Path $deliveryRoot 'report/main_exclusions.json'),'--out',$OutputDirectory)
Push-Location (Join-Path $deliveryRoot 'implementation')
try{& $Python @reportArguments; if($LASTEXITCODE -ne 0){throw 'Report reproduction failed'}}finally{Pop-Location}
''',encoding='utf-8',newline='\n')
    (out/'source_capsule/README.md').write_text('''# Delivered source and public dependencies

The current source files are under ../implementation/, with exact hashes and
the captured Git revision in current_implementation_manifest.json. The exact
qualified native base, applied eight-hour runtime, queued post-lock 03 and
physical repair source packages 04/05 are retained independently. Prepared
CTS getter repair 06 is explicitly NOT_NATIVE_EXECUTED; the actual M10
track-generation error remains a native profile qualification blocker. Their
deployment manifests and runtime invocation references remain in raw evidence.
Public native dependencies, provider provenance and task-owned loading inputs
are included; licensed tool binaries and protected technology stay external.
The original main and its physical recovery clock were never renewed.
''',encoding='utf-8',newline='\n')
