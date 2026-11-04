# Implementation mapping

Status: implementation in progress; no formal AES campaign has started.

The active source is the isolated `work/auto-vlsi-20261104` worktree, created from
commit `e10bbac5a906d441af138636969feaef1ccb706e`. The inspected R9.3 R14 worktree
has 121 changed/untracked status entries; those changes and its historical owners
are preserved. This document is an implementation map, not an extra audit.

| Package | Implementation location | Current evidence / remaining work |
|---|---|---|
| WP0 | This map, task pack, repository state | Current R9.3 sources inspected; isolation created |
| WP1 | `contracts.py`, `common.py` | Generic source/elaboration contracts, exclusive byte snapshots, MHH/HHH and 12 recipes implemented; native qualification pending |
| WP2 | `frontend.py`, `providers.py`, `catalog.py`, `leaf_check.py`, `vendor/` | Typed recognition and 18 deterministic full-design materializations pass; seven public nonidentity leaves pass actual-HDL 256-vector checks; finish static purity and emitted-target C0 before entry |
| WP3 | `proof.py`; pending `acceptance.py` | Complete generic source/model/script binding and identity C1 implemented; native AES proof fixtures and independent durable acceptance pending |
| WP4 | `technology_store.py` | Content-bound Liberty/LEF reuse and exact decimal area adapter implemented; cache/mutation tests pass; native replay/performance evidence pending |
| WP5 | `state.py`, `runtime.py` | Durable writer, clocks, C1 single-flight and Linux supervisor implemented/tested; integrate global shared lease, resource/license admission and two-lane controller |
| WP6 | `search.py` | Rolling anchors, actual pairs, fixed ridge, training filters, exploration floor and decision replay implemented; complete useful recipe-contrast preference and runtime integration |
| WP7 | Planned qualification CLI and tests | Native proof/settings/resource profiles must be measured before freezing |
| WP8 | Planned campaign CLI | Exactly one new cold 18,000-second campaign; not launched |
| WP9 | Planned reporter/confirmation CLI | Fresh 2x2 and matched physical confirmation after sealing |

Verified source findings in R9.3 R14:

- `R9/native/worker.py::decode_libraries` already parses Liberty and LEF, but
  returns only Liberty tables. `r9_3_worker.py` omits `source_tables` and
  `source_areas`, repeating expensive parsing.
- `R9/native/scientific/metrics.py` already accepts both optional arguments;
  precise decimal leaf-area accounting and final constraint exports are useful.
- `R9/runtime/src/genus_random/remote.py` uses one active operation and hardcoded
  cadpc12 identity. Its supervisor/ownership intent remains useful, while the
  successor needs one controller with resumable stages and two bounded lanes.
- `R8/flow/synthesize.tcl` has effective-setting and high-precision exports but
  fixes eight CPUs and contains SHA environment/default-source assumptions.
- The existing flat full-top Conformal script supplies verified command syntax;
  its thread count and SHA-specific negative controls need new qualification.

Current environment discovery:

- MobaXterm SSH/X11 login to cadpc15 was observed successful before this goal.
- Read-only WSL/OpenSSH discovery also reached the task's explicit compute host
  cadpc12 as sh4801, with strict existing known-host verification. No connection
  pointer was changed and no Virtuoso session was launched for RTL synthesis.
- cadpc12 has eight physical cores/sixteen logical CPUs; IDs 0,1,2,3 are distinct
  physical cores. Native Python is 3.11.4. Genus/Conformal/Innovus executable paths
  exist, but existence is not capability/license qualification.
- `/workdir` is local XFS with about 410 GB free in the observation. MemAvailable
  was 17,444,924 KiB, only about 0.64 GiB above the mandatory 16 GiB reserve.
  Admission must reobserve and include qualified stage future growth.
- The initial read-only discovery failed on system Python 3.6's older subprocess
  API. The corrected observation succeeded without remote writes or EDA starts.
- Discovery receipt: `D:/PICO/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/CODEX_CADENCE_SSH_BRIDGE_GUIDE_R1/runs/auto_vlsi_discovery_20261104_01/native_discovery.json`.

All seven original AES source Git-blob SHA-1 values match the specified upstream
commit. Raw SHA-256 identities, not SHA-1 or module names, bind experiments.
Current unknowns include concurrent seats, two-core proof command readbacks,
AES timing/area, stage memory/time bounds, and the Innovus physical contract.

## Current qualification checkpoint

The full local suite passed 26 tests in 46.96 seconds. After adding the explicit
native-launch guard, the focused runtime suite passed five tests in 0.85 seconds.
These are software/actual-Icarus qualification observations, not native AES C1,
C2, PPA, resource-capability qualification, or a formal campaign.

Generic catalog: `work/catalog_q03/catalog.json`, SHA-256 identity
`6ecf99b1f3aaf8d33ba49902914ff6f1b810b87cb55b6b54af47489ed1a97eb3`.
It contains six forward and three inverse entries, including both identities.
All seven nonidentity emitted library leaves passed complete 256-input checks.
The 18 complete AES variants are distinct and deterministic. Original/original
materialization retains the original source and elaboration identities.

The runtime now uses a fresh native child session and keeps its direct leader
unreaped until every descendant is drained. The inherited seccomp filter blocks
affinity widening and session/group escape. This avoids PID-reuse races without
requiring pidfd, which the actual cadpc12 kernel lacks. Local fixtures prove the
mechanism; remote qualification is still required. Native launch is explicitly
disabled until admission integration is complete.

Updated native observations (read-only; no EDA starts or remote workload writes):

- cadpc12 kernel: `4.18.0-553.179.1.el8_10.x86_64`.
- The native Python has no pidfd wrappers; a direct self pidfd syscall returned
  ENOSYS. No signal was sent to another process.
- Latest MemAvailable: 16,640,404 KiB, about 15.87 GiB, below the required 16 GiB
  system reserve even before a new stage's growth reservation.
- Home quota observation: 85,616,404 blocks versus 83,886,080 soft, and 150,081
  files versus 138,000 soft. Do not infer that renaming/moving on NFS fixes this.
  `/workdir` is a separate local noquota filesystem, but all write domains and
  current admission still need explicit qualification.
- The existing shared expensive-job lock path and inode were located in the old
  native request. The successor must hold that same existing exclusion inode;
  never unlink, recreate, rewrite or bypass it to obtain two internal lanes.

## Next implementation sequence

1. Complete static combinational checks and actual emitted-target C0, retaining
   binary/four-state scope limitations honestly.
2. Integrate current topology/storage/quota/license checks and the existing
   shared lock into a versioned host owner; qualify the supervisor on RHEL using
   harmless processes before any EDA. Use isolated `/workdir` destinations.
3. Implement producer-independent native evidence acceptance and deadline
   commit/overrun/recovery tests, then the stage-aware two-lane coordinator.
4. Finish exact policy details, CLI, independent readiness/freeze checks, reports
   and bounded read-only-parent confirmation contexts.
5. Run real full-top AES positive/negative C1/C2 and effort/readback/resource
   qualification when the actual host admits it. Resolve stage caps from that
   evidence. No target proof/PPA warm-start enters the main campaign.
6. Only after every required entry gate passes, start the single shared
   18,000-second cold campaign, seal its actual result and perform scoped replay.

The full objective is retained. No >3% improvement, completed implementation,
native proof qualification, formal campaign, or physical result is claimed.
