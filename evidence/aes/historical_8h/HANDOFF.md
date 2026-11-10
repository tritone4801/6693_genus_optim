# Completed implementation and experiment handoff

The original eight-hour main is SEALED with 35 attempted actions,
31 eligible records and four conservatively rejected C2 UNKNOWN attempts.
Locked trial 0031 improves whole-top mapped cell area by
7.012909829299699541057219269%. Fresh confirmation is SUPPORTED;
physical confirmation is UNAVAILABLE. The detailed physical
cause is `ContractError: Actual matched physical flow at baseline: state=FAILED, exit=1; **ERROR: (IMPTR-2101):	Layer M10: Pitch=11520x9 is still less than min width=32000 + min spacing=640.; @file 282: puts stderr [list AV_PHYSICAL_ERROR $message]; AV_PHYSICAL_ERROR {Nonnumeric setting readback: cts_target_max_transition_time top 100 trunk 100 leaf 100}`. No optional multi-method experiment was run.

## Clock and scientific scope

Original main start: 2026-11-05T02:34:02.588757+00:00.
Effective deadline: 2026-11-05T10:34:02.588757+00:00.
Seal observation: 28803.312655 s from original start.
The 28,800-second eligibility boundary remains exact; the few seconds of
post-boundary sealing do not make later measurements eligible. The last
accepted trial was consumed at 26,189.553409 s. A declared full evaluation
path no longer fit, so the controller charged 2610.334211 s
of no-admissible-path waiting until the original deadline. It did not stop
when the 3% target was reached. The first strict >3% point was accepted at
2454.9599020269234 s; time-average verified improvement
was 0.051547950341703238301269705 as a fraction.

The original full secworks AES includes 128/256-bit modes, encryption,
decryption, reset/control, key expansion and all 32 read_data output bits.
The fixed 1 ns and interface/electrical constraints are in the frozen protocol.
Baseline C1 uses exact original source/elaboration identity. Modified winners
require complete full-top native C1 and exact fresh mapped-netlist C2.
No UNKNOWN, late, model prediction or cached PPA becomes a winner.

## Fresh locked 2x2

| Corner | Area (library_area) | Setup WNS (ps) | Disposition |
| --- | ---: | ---: | --- |
| A00 | 2207.92230 | 16.9 | ELIGIBLE |
| A01 | 2207.71818 | 16.9 | ELIGIBLE |
| A10 | 2053.08270 | 0.1 | ELIGIBLE |
| A11 | 2053.08270 | 0.1 | ELIGIBLE |

The original/final recipes are MHH/HHE. A00/A01 use original RTL; A10/A11 use
the locked RTL. Each distinct corner received fresh Genus/C2; the successful
modified-RTL C1 was reused only inside this new confirmation context. There
was no winner reselection or main-history backfill. Joint gain is
0.0701290982929969954105721927 as a fraction; RTL gain at the final
recipe is 0.0700431247977493214283355677.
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

Main native CPU: 23879.37014800001 s; supervisor CPU:
1955.2325729999998 s; controller CPU:
828.4544240000001 s. Unique measured work is charged once.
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
.\RERENDER_REPORT.ps1 -Python python
.\EXPAND_RAW.ps1 -Python python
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

Current implementation Git revision: a7d31e6ec3fa2f4b3508f3fcd523caccbc1e6c42. Exact current source hashes
are in source_capsule/current_implementation_manifest.json. Native base
57d238d, applied runtime 828d228, queued post-lock 03 and physical repair
packages 04/05 are distinct immutable artifacts. Public dependency sources,
loader/layer-map inputs and provider/license provenance accompany them.
No earlier SHA area/proof history was imported as AES target history.
Raw source references remain unchanged after transport; relocation is
described by a manifest and is not scientific reacceptance.
