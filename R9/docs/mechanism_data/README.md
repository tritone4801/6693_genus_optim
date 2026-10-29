# Descriptive mapped observations

These files derive from accepted retained native results. They are neither native receipts nor campaign-completion decisions. `B01_B02_*` records the original MMM/MME controls. `B02_E01/` records original/MME against the first bool_factored/MME pilot; its area is 0.77274 library_area larger, with both observed worst slacks zero.

`B02_E02/` records the accepted t1_balanced/MME pilot: total area is 0.18954 larger, composed of core area −0.23328 and constants area +0.42282, with unchanged wrapper and DFF totals. `arithmetic_examples.json` retains the directly traced low-bit h/Σ1 versus h/Ch connections and relevant synthesis-log lines. These partial cones do not prove equality of complete 32-bit adder topologies.

`B02_E03/` records accepted w_balanced/MME from snapshot `20261028T205851.936347Z`: total area is 0.40824 larger (core +0.30618, constants +0.10206), with unchanged wrapper and DFF totals. `arithmetic_examples.json` retains the actual W bit-0 grouping and the beginning of the message-memory-to-a[31] worst path. This bounded local trace does not reconstruct the complete W-adder topology. The same comparison command below applies with E03's snapshot, run ID and output directory.

`B02_E04/` records accepted w_decoded/MME from snapshot `20261028T210816.631961Z`: area is 0.58320 smaller, with 0.2 ps reported slack and unchanged DFF count. `selector_examples.json` records the exact two bit-0 selection networks and word-0 decoders. The selected ten-gate data network is 0.04374 larger in E04, so the net design saving is not attributed to that slice. This is a screening observation, not a confirmed gain or target attainment.

`B02_E06/` records accepted all_same_state/MME from snapshot
`20261028T211827.219117Z`: area is 0.65610 larger (core +0.33534,
constants +0.32076), with unchanged DFF total and identical wrapper instance
types/ports. The worst reported path ends at a[31] with zero slack. This
combined pilot does not improve the selected baseline or the decoded-read
single-factor pilot. Its comparison uses the same entrypoint below with E06's
snapshot, run ID and new output directory.

`B02_E07/` records the first same-state refinement, adds_balanced/MME, from
snapshot `20261028T212738.911049Z`: area +1.03518 (core +0.81648,
constants +0.21870), 8301 leaves, unchanged DFF/wrapper, and +0.3 ps reported
worst slack. Its source-bound full comparison and signed cell-area table use
the same entrypoint below with E07's identifiers and new directory.

`B02_E08/` records bool_decoded/MME from snapshot
`20261028T213639.702986Z`: area −0.21870 (core −0.72900, constants +0.51030),
8314 leaves and zero reported slack, with unchanged DFFs and wrapper. It is
a smaller screening reduction than E04, without independent confirmation.

`B02_E09/` records bool_t1/MME from snapshot `20261028T214548.711129Z`:
area +12.67002 (core +12.39300, constants +0.27702), 8537 leaves, unchanged
DFF/wrapper, and +0.4 ps reported slack. The FAx1 count falls by 81 while
other gate types increase, so the larger total cannot be diagnosed from
full-adder count alone.

`B02_E10/` records bool_w/MME from snapshot `20261028T215451.023199Z`:
area −0.42282 (core −0.21870, constants −0.20412), 8293 leaves, unchanged
DFF/wrapper, and +0.1 ps reported slack. The constants bucket has one more
cell but less area. This screening reduction is smaller than E04's and is
not independently confirmed.

`B02_E11/` records combo_t0_w1_b0_d1/MME from snapshot
`20261028T220419.454405Z`: area +0.72900 (core +0.67068, constants +0.05832),
8339 leaves, unchanged DFF/wrapper, and zero reported slack. It does not
retain the decoded-only pilot's screening reduction.

`B02_E12/` records combo_t0_w1_b1_d1/MME from snapshot
`20261028T221331.534760Z`: area +0.84564 (core +0.39366, constants +0.45198),
8309 leaves, unchanged DFF/wrapper, and zero reported slack. Its three
source rewrites do not improve the selected baseline in this observation.

`B02_E13/` records combo_t1_w0_b1_d1/MME from snapshot
`20261028T222235.161291Z`: area −0.68526 (core −0.58320, constants −0.10206),
8305 leaves, unchanged DFF/wrapper, and +0.3 ps reported slack. It is the
screening minimum at that snapshot, without independent confirmation.
`path_examples.json` retains four actual named-port cells from the
W-memory-to-a[31] path, including a sum-only FA whose inputs use the source
bit positions of sigma0[1]. No pin-polarity or complete-topology claim is
inferred from cell names.

`B02_E14/` records combo_t1_w1_b0_d1/MME from snapshot
`20261028T223201.087533Z`: area −0.42282 (core 0, constants −0.42282),
8326 leaves, unchanged DFF/wrapper, and +0.1 ps reported slack. E10 has
the same total area but 8293 leaves and different cell histogram/path;
equal area is not evidence of the same implementation.

`B02_E15/` records combo_t1_w1_b1_d0/MME from snapshot
`20261028T224053.297167Z`: area +0.74358 (core +0.58320, constants +0.16038),
8303 leaves, unchanged DFF/wrapper, and zero reported slack. Its core has
two fewer leaves but more area, without an overall improvement.

`B02_E16/` records decoded_t1/MME from snapshot
`20261028T225017.072338Z`: area +1.31220 (core +1.06434, constants +0.24786),
8320 leaves, unchanged DFF/wrapper, and zero reported slack.

`MME_factorial_20261028_225017/` contains the complete measured four-bit
MME table, with three original repeats and one observation per non-original
cell. The table retains F/I/X/P counts and suppresses numerical summaries
when a cell contains a nonfeasible attempt. Its 16 cells are currently all
feasible; five non-original cells are smaller and ten larger than original.
It does not select or confirm a winner. Rebuild it from the saved snapshot
into a new output directory:

```sh
python docs/mechanism_data/summarize_factorial.py \
  --snapshot results/epoch2/analysis/20261028T225017.072338Z \
  --output docs/mechanism_data/NEW_MME_FACTORIAL_TABLE
```

`B02_E17/` records the candidate's MMM crossing from snapshot
`20261028T230057.791350Z`, against original/MME: area −0.45198, 8310 leaves,
unchanged DFF/wrapper, and zero reported slack. `E13_E17/` compares the same
RTL under MME and MMM: MMM is 0.23328 larger with five more leaves, while
all 410 constant-module instance types/ports remain identical. These are
descriptive recipe observations; the final comparison and attribution still
require the actual winner lock and confirmation.

Reproduce the B02/E01 area and module-connection comparison from the R9 root:

```sh
python docs/mechanism_data/compare_mapped.py \
  --snapshot results/epoch2/analysis/20261028T204057.266673Z \
  --baseline r9_8e264167d86f_B_02 --candidate r9_8e264167d86f_E_01 \
  --output docs/mechanism_data/B02_E01
```

The script requires accepted feasible same-epoch observations and matching retained artifact bytes. It parses the emitted Genus named-port format only, requires all leaf cells and every named port to be covered, and refuses unsupported connection syntax. Same-named instances and identical histograms do not prove equivalence or causal optimization edits. The independent actual full-top proofs remain the correctness evidence.

`B02_E01/boolean_bit_examples.json` preserves the directly inspected named-port examples and their source-Liberty areas. In particular, bit 9 uses the same AO22/majority cell forms, with different inverter drive variants of equal area. Its arrays distinguish the 32 cells directly joining the named bit inputs from the subset for which a simple local inverter pattern was traced; an untraced complement path is not silently declared identical.

The report helper `../report_package/mechanism_notes.py` includes a mechanism only if the requested snapshot itself contains all relevant accepted observations and exact native source bindings. Earlier snapshots cannot acquire E01 conclusions merely because these later derived files exist. The full interpretation and limits are in [the mechanism memo](../OBSERVED_MECHANISMS_R9_1.md).

The helper also explains the settled rotate16 precheck failure only when that
snapshot contains the terminal failed row and the exact bound precheck log.
It checks the reported 576 internal failures and retains the 59.098-second
cost; the 33 conditional PO comparisons are not reported as full-top success.
The longer state-relation interpretation remains in
`../../validation/rotate16_native_precheck_failure_20261028.md`.
