# R9.1 native adapter

`adapter.py --dry-run REQUEST.json --output new-preview.json` builds an offline
payload without SSH, Cadence, owner creation or admission. `build_payload` takes
independent `golden_dir` and `candidate_dir` containing the four ordered RTL files.
Generated candidate sources live under the generator output's `sources/`.

The root campaign alone creates a new registered owner and invokes the existing
versioned `RemoteRunner` with operation class `r9_trial` (3000 s) or
`r9_proof_fixture` (900 s). A trial operation ends `_trial`; a fixture ends
`_fixture`. Its command is the configured Python followed by
`-B {run_dir}/worker.py {run_dir}`. Native work remains serial on cadpc12 CPUs 0–7.

The worker separately transfers `golden/` and `candidate/`, verifies their exact
manifests and all technology/tool/producer references before and after work.
Candidate RTL alone feeds synthesis. Original bytes discharge the RTL precheck
by identity only for ordinary trials; qualification fixtures always invoke
Conformal. Other candidates first receive a full-top RTL proof. Every complete
trial independently proves original golden against its actual final mapped
netlist. No final-proof caching or automatic retry is implemented.

Both proofs share 900 s, synthesis has 1800 s, and the complete operation has
3000 s including a 60 s cleanup reservation. Each child records its PID, Linux
start ticks, boot ID, argv, bound inputs, raw log hash, wall/CPU costs, status and
deadline. The enclosing supervisor retains independent process ownership and
resource enforcement. Unresolved execution must be reconciled under the same
operation identity.

`consume_trial(execution, job, control_dir)` authenticates the request, terminal
state, host, eight-CPU affinity, before/after identities and stage evidence,
then independently reparses actual source-Liberty area/constraint reports and
full-output Conformal reports. `normalize_receipt` publishes only that verified
result and receives full start/end timestamps from the owner so transfer and
local parsing remain charged. Native-stage walls are nested, never added to the
already complete wall. Complete and native intervals are retained separately.

`scientific/` is an explicit versioned copy of the historical metrics,
technology and proof parser. The only interface extensions are optional
source-area tables and exact external decoded-library identities for local
replay. There is no global monkey patch of R7/R8 modules. Private library files
stay remote; generated numeric facts and source identities support local replay.

`identity.py` is the single serialization authority for source identities and
proof cache keys. Canonical JSON is sorted compact UTF-8 with a trailing newline.
Source identity includes fixed-order names, byte counts and raw SHA256 values;
absolute source directories are provenance only. `producer_manifest()` and
`technology_manifest()` must supply the frozen contract's corresponding hashes.
Producer changes invalidate qualification; unchanged model names cannot conceal
technology-content changes.

Local tests include changed golden/candidate/model/producer rejection, stale
netlist and external-golden bypass rejection, actual archived R8 parser replay,
and harmless subprocess lifecycle tests on Linux. Archived tests establish
parser compatibility only; they are not fresh R9 PPA or native qualification.
