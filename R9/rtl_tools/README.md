# R9 bounded RTL transformation interface

This directory generates candidates from the **original archived SHA256 RTL**.
The four files in `golden/` are byte-identical copies of the R8 archive sources;
their Secworks BSD copyright and license notices are preserved. `generate.py`
embeds and verifies the exact SHA256 hashes of all four inputs before writing.
The original archive is not modified.

## Generate a candidate

Example specification:

```json
{
  "candidate_id": "arithmetic_boolean_decode",
  "transforms": {
    "t1_add": "balanced",
    "w_add": "balanced",
    "boolean": "factored",
    "w_read": "decoded",
    "w_schedule": "original"
  }
}
```

```bash
python3 rtl_tools/generate.py --spec candidate.json --output-dir trial_inputs/example
```

Omit `--source-dir` to use `rtl_tools/golden/`, or explicitly point it at the
same pinned four source files. A different revision is rejected. Existing
output directories are rejected. Every output contains `sources/` with all four
RTL files, `spec.json`, and `manifest.json`. Module names remain unchanged and
the synthesis top remains `sha256`.

| Transform | Default | Other admitted value | State correspondence |
|---|---|---|---|
| `t1_add` | `native` | `balanced` | Same registers |
| `w_add` | `native` | `balanced` | Same registers |
| `boolean` | `native` | `factored` | Same registers |
| `w_read` | `indexed` | `decoded` | Same registers |
| `w_schedule` | `original` | `queue`, only with `w_read=head` | Changed W state relation |

There are 16 legal same-state combinations and 8 optional queue combinations.
This is the generator's capability set, not a commitment to spend native EDA
budget on every combination. The experiment protocol controls which candidates
are actually admitted and evaluated.

All arithmetic remains unsigned modulo 2^32. No changes are made to register
reset, clocking, top-level ports, mode support, cycle latency, throughput, or
wrapper buffers. The transformations claim binary functional behavior after
reset; four-state X-propagation equivalence is not claimed.

## Golden and candidate must remain separate

The manifest records separate `golden` and `candidate` roles and source hashes.
The synthesis input is the candidate source set. **The final acceptance golden
must remain the immutable original**, even if the existing R8 trial runner
normally uses its synthesis input as its LEC golden.

Required formal evidence is:

1. Immutable original RTL versus candidate RTL.
2. Immutable original RTL versus the final candidate mapped netlist.

Candidate RTL versus its own mapped netlist can be useful diagnostic evidence;
it cannot establish that a source transformation preserved the original design.
`formal_status` and `native_ppa_status` are initialized to `not_run` and simulation
reports do not change them.

For portable revalidation, import `generate.py` and call
`verify_manifest(output_dir, golden_dir)`. The verifier checks the original
identity, exact derived candidate bytes, transformation specification, generator
revision, role bindings, and proof-scope flags. Trial directories are immutable:
regenerate into a new directory when inputs or generator code change.

## Queue candidate: experimental proof scope

Select `w_schedule=queue` and `w_read=head` together. The generated W memory
consumes its oldest word, generates the word needed 16 rounds later, and shifts
on each active round. This changes intermediate W-register contents and can
eliminate the indexed read mux. It has passed the included complete-top
simulation regressions, but that is not a formal result or an area result.

The archived core ensures that W initialization and round advancement do not
occur simultaneously. That relationship belongs to the complete design.
The queue variant is therefore **not claimed equivalent to a standalone W
module under arbitrary input sequences**, nor should a formal flow force
unchanged correspondences on its internal W registers. A complete-top
sequential proof under the unchanged reset and input contract is required.
If the installed Conformal configuration cannot discharge that obligation
within the protocol's proof budget, this candidate remains unqualified.

## Local validation

```bash
python3 tests/test_generator.py
python3 tests/run_rtl_regression.py --report validation/rtl_full_regression.json
```

The second command requires Icarus Verilog and `vvp`. Alternate installations
can be supplied with `--iverilog-bin`, `--iverilog-base`, and `--vvp-bin`.
`--spec path.json` tests one candidate; `--quick` is a three-candidate debugging
smoke check, not the full portfolio.

The full regression independently renames golden and candidate modules in
temporary build files; it never renames the delivered synthesis sources. It
compares top-level outputs cycle by cycle and checks SHA224/SHA256 digests
against Python `hashlib`, including message padding and multiple blocks.
The tested scenarios include loading the next block while busy, retaining the
previous digest snapshot, resetting during compression, overlapping controls,
all bus addresses, and deterministic randomized traffic. A deliberately wrong
SHA constant is required to fail as a negative control.

These tests establish bounded simulation evidence. Full Conformal equivalence,
fixed-constraint Genus metrics, source-Liberty area recomputation, and selective
Innovus physical confirmation are separate acceptance gates.
# R9.1 production integration

`w_schedule=rotate16` paired with `w_read=head` applies the reviewed three-anchor
rotation rewrite to the independently pinned original. Its standalone W module
is not claimed equivalent. The manifest requires `full_top_sequential` proof,
retains both original-to-candidate and original-to-final requirements, and binds
ordered source identities using the shared `native/identity.py` implementation.
Changing the generator or that identity producer invalidates old manifests.

The legacy `config/action_catalog.json` remains unchanged. The separate
`config/action_catalog_r9_1.json` describes 16 same-state variants and three
structural variants (rotate16, queue, queue_balanced), each with MMM/MME/HHE.
These 57 nominal actions do not imply 57 different circuits or native admission.
`config/candidate_qualifications_r9_1.json` is derived from current production
finite-regression reports; all native proof/admission fields remain false.

The new finite evidence is kept separate from archived seed results:
`validation/rtl_r9_1_shared_identity_20261028.json` contains 16 same-state, eight
queue and eight rotate16 combinations. `validation/rotate16_production_20261028/`
contains generated inputs, compiled testbenches, output logs in its report,
sampled state-relation checks and an intentionally incorrect boundary control.
The earlier `validation/rtl_r9_1_full_20261028.json` predates the added shared
identity fields and remains a development attempt, not current qualification.

Reproduce with Icarus Verilog 12.0 (or separately qualify another version):

```sh
python3 tests/run_rtl_regression.py --source-dir golden --report NEW_REPORT.json
python3 tests/run_rotate16_regression.py --source-dir golden --output-dir NEW_OUTPUT
python3 tools/build_catalog.py --output NEW_CATALOG.json --local-regression NEW_REPORT.json --rotate16-regression NEW_OUTPUT/production_report.json --qualification-output NEW_QUALIFICATIONS.json
```

All output paths must be fresh. For the task-local Ubuntu package extraction,
use `--iverilog-bin work/tooling/iverilog/extracted/usr/bin/iverilog`,
`--iverilog-base work/tooling/iverilog/extracted/usr/lib/x86_64-linux-gnu/ivl`,
and `--vvp-bin work/tooling/iverilog/extracted/usr/bin/vvp` for both regression
commands. This package is a local development dependency, not project source.
Sampled reset-after-binary simulation is not formal equivalence or PPA evidence.

