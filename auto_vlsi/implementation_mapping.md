# Implementation mapping

Status: implementation in progress; no formal AES campaign has started.
The isolated `work/auto-vlsi-20261104` worktree is based on
`e10bbac5a906d441af138636969feaef1ccb706e`. The unrelated dirty R9.3 R14
checkout remains preserved. This is the requested implementation map.

| Package | Actual implementation | Current evidence / remaining work |
| --- | --- | --- |
| WP0 | This map and `IMPLEMENTATION_STATE.json` | Repository reuse and connection routes resolved; no additional audit |
| WP1 | `contracts.py`, `native.py`, `native/synthesize.tcl` | Untouched AES source identity, MHH/HHH contracts, two-CPU producer; complete recipe getter qualification pending |
| WP2 | `frontend.py`, `combinational.py`, `catalog.py`, `providers.py`, `emitted_check.py`, `vendor/` | Six forward and three inverse entries; all 18 actual AES emissions passed producer and independent C0 |
| WP3 | `proof.py`, `acceptance.py`, `commit.py`, `c0_job.py` | Native original-clone and Canright complete C1 passed; independent evidence rederivation and deadline-aware durable commit implemented; mapped C2 and integrated negative qualification pending |
| WP4 | `technology_store.py`, existing `R9/native/scientific` | Content-bound source tables reused through both parser APIs; precise Decimal area; cache/mutation fixtures passed; native measurement pending |
| WP5 | `state.py`, `runtime.py`, `resources.py`, `authority.py` | Existing exclusion inode held across controller, supervisor and child; live admission integrated; actual RHEL guard passed; serial controller implemented and recovery tested; full native integration pending |
| WP6 | `search.py` | Rolling anchors, actual RTL/recipe contrasts, gated reference-factor ridge, exploration floor and deterministic decisions implemented/tested; controller integration pending |
| WP7 | `tools/qualify_native_smoke.py`, `tools/install_native_dependencies.py`, tests | 67 local tests passed; controlled native qualification underway; independent entry/freeze implemented; actual qualification and freezing pending |
| WP8 | `controller.py`, `__main__.py` | One cold 18,000-second campaign; not launched |
| WP9 | `report.py`, `confirmation.py` | Fresh replay/2x2 and physical qualification after sealed campaign |

## Reused infrastructure

`R9/native/scientific/metrics.py` and `technology.py` already support reusable
source tables and precise exports. Their typed APIs remain authoritative.
`preservation_merge.py` supplies strict full-top proof parsing. Its historical
SHA wire labels do not select AES sources or observables: generic adapters bind
the actual top, sources, output inventory, scripts, models and invocation.
No SHA state relation is imported. The native producer derives from R8's exact
exporter; `native/synthesize.derivation.json` records that derivation.

## Environment and authorization

MobaXterm SSH/X11 login to `sh4801@cadpc15.ee.columbia.edu:22` was observed with
Columbia VPN connected. The pointer and launcher remain unchanged. RTL jobs
use the task pack's explicit `cadpc12` compute host via strict existing
OpenSSH known-host verification. No Virtuoso/CIW, bridge daemon or Spectre
capability is claimed. No OpenAccess library or site/PDK/license file changed.

cadpc12 has eight physical cores/sixteen logical CPUs. Qualification uses one
serial native lane on CPUs 0 and 1, with helpers inside physical cores 0,1,2,3.
Native Python is 3.11.4; actual LEC is 21.20-s200. Genus build and metrics still
require the completed native run. The shared expensive-job exclusion inode is
never recreated or unlinked. New work remains in the task-owned local XFS
noquota `/workdir` domain; home is over its soft byte/inode quota.

The user's explicit actual-resource amendment is
`user_actual_resources_20261104_v1`: serial execution is authorized and actual
resources must be reported. Controlled qualification currently uses a 12 GiB
aggregate soft limit, 6 GiB available-memory reserve, 8 GiB native-stage stop
budget and 1 GiB helper stop budget. These are declared stop limits, not
calibrated predictions. Main entry remains closed until actual qualification
supports a frozen profile. Five-hour and complete correctness gates persist.

## Current qualification checkpoint

`evidence/software_qualification_07/`: 67 tests passed in 47.87 seconds, with actual command, XML, console and portable source identities.
`work/catalog_q06/catalog.json`: catalog identity
`6b2c61f8ecf197927622270ecb12d4d4911d1846e091a59a58881e6443cb5578`.
`work/target_c0_q03/result.json`: all 18 emitted variants passed both producer
C0 and independent raw-HDL C0 consumption. Each nonidentity byte function
covers all 256 binary inputs. Typed lane separability supports use-site
checks; this is not full whole-AES C1.

An AST wrapper lifetime issue found in the earlier full matrix was fixed by
replacing recursive local closures with iterative traversals. The full matrix
was rerun successfully; partial earlier runs are retained.

Native deployment `AUTO_VLSI_NATIVE_20261104_05` passed the actual RHEL runtime
guard and original-clone/Canright complete C1: 3020 EQ points each, zero failed,
aborted or uncompared points, zero disabled-clock skipped data cones, and all
five strict diagnostic categories zero. Proof explicitly preserves DFF
feedback/zero obligations. C1 uses E/E existing-X correspondence; C2 uses DC/E
defined-RTL refinement with revised-X error checking. No state, reset or input
constraints were added. MHH reached its 2400-second controlled stop limit before completion; no PPA or C2 was accepted. All owned descendants were observed absent after terminal cleanup. Offline setup deployment 06 is now running on CPU representatives 10,11,12,13 with serial lane 10,11; these are one hardware thread per distinct physical core, selected after actual load observation.
All qualification data is excluded from formal target history.

## Remaining work

Finish mapped proof, native negative fixtures and all-effort getter
qualification. Install and qualify task-owned offline Python/Icarus. Complete native integration qualification of the implemented serial controller, independent entry/freeze, resume/reconciliation, costs, reports and separately bounded confirmation. Run exactly one cold
five-hour campaign, seal the result, confirm and deliver English artifacts.
No eligible AES baseline, improvement or physical result is claimed yet.
