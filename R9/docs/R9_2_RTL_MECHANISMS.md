# R9.2 combinational RTL mechanisms

This implementation was reconstructed from `CODEX_R9_2_EXECUTION_GUIDE_ZH.md` in
an independent R9.2 Git worktree. No pre-existing R9.2 overlay or claimed
262-test evidence was present locally. The original R9.1 worktree, its closed
owners, frozen sources and result records remain historical authorities.

## Fixed behavior and source identity

`rtl_tools/generate.py` still accepts only the independently pinned four golden
Verilog files. It checks their complete byte identities, exact source anchors,
candidate specification and final output file set. It imports
`rtl_tools/r9_2_transforms.py` and binds that complete helper's bytes under
`r9_2_transforms_sha256` in each generated manifest; verification rejects a
different helper identity. Native defaults leave the four original files
byte-identical. The incumbent `combo_t1_w0_b1_d1` also remains byte-identical to
the frozen R9.1 incumbent sources, although its new generation manifest has a
new producer identity and cannot substitute for a historical trial.

The new controls are `round_impl` = `native`, `csa_t1` or `csa_fused`, and
`wrapper_impl` = `native`, `flat`, `banked` or `onehot`. Both default to native.
A non-native round implementation cannot be combined with `t1_add=balanced`;
the two would rewrite the same T1 expression. All nine production candidates
retain the original W storage and state-update behavior. No register, pipeline
stage, retiming, gating, macro, interface trim or latency change is introduced.

The full `sha256` wrapper, both SHA224/SHA256 modes, asynchronous active-low
reset, busy block preload, mode/control writes, digest snapshots and all 33
public output bits remain in scope. Invalid binary addresses still read zero
and do not introduce an error response. The bounded simulator checks are not
claims of arbitrary four-state/X equivalence or native formal qualification.

## Shared carry-save round representation

For unsigned 32-bit operands, each compressor computes

```
s = x XOR y XOR z
c = ((x AND y) OR (x AND z) OR (y AND z)) << 1
x + y + z = s + c  (modulo 2^32)
```

The shifted carry intentionally discards bit 31's carry-out, as required by
SHA-2's modulo-2^32 addition. The implementation uses 32-bit continuous wires,
so the arithmetic variables are combinational signals rather than new state.

`round_csa_t1` compresses `(h, Sigma1(e), Ch(e,f,g))`, then includes W and K in
two further compressors. Its shared `round_t1_sum` / `round_t1_carry` pair is
finally added to form T1. The original `a_new = T1 + T2` and
`e_new = d + T1` endpoint expressions remain. This candidate tests a five-input
T1 compressor tree without changing the state-transition boundaries.

`round_csa_fused` keeps that T1 pair unpropagated until the a/e endpoints. The
a branch compresses it with `Sigma0(a)` and `Maj(a,b,c)`; the e branch compresses
it with d. Only each branch's final sum/carry pair goes through its final `+`.
The original init/update priorities, a–h registers, digest accumulation,
round counter, W state and FSM assignments are retained. The original T1/T2
diagnostic combinational definitions may become unused and are left for normal
synthesis pruning; they are not assumed to create or save any mapped cells.

For independent arithmetic testing, module-level continuous wires are named
`round_sum1`, `round_ch`, `round_sum0`, `round_maj`, `round_t1_sum` and
`round_t1_carry`. Fused implementations additionally expose
`round_a_sum`, `round_a_carry`, `round_e_sum` and `round_e_carry`. The test bench
can force the actual generated source operands and check T1/a/e against an
independent modular-add model. The uniquely identified wrong-shift negative
control changes the final T1 carry from one-bit to two-bit shifting; a compile
failure or timeout is not evidence that this arithmetic defect was detected.

Explicit CSA can be normalized by Genus or worsen fanout/carry propagation under
the unchanged 1 ns constraint. Its appearance in source is not evidence of
mapped-area or timing improvement.

## Wrapper representations

| Implementation | Read representation | Write representation |
|---|---|---|
| `flat` | One complete address case; explicit 16 block words and eight fixed digest slices, plus name/version/control/status. | One explicit case enables the original selected block word; control semantics unchanged. |
| `banked` | High-nibble bank selection; bank 0 holds scalar registers, bank 1 selects block words, bank 2 permits only digest offsets 0–7 with fixed slices. | Block write uses the exact `0x1x` address bank; control keeps its full-address test. |
| `onehot` | OR of one-hot selected data sources across all implemented addresses. | One shared 16-bit block-address decode drives per-word write enables and block read terms. |

The onehot implementation rewrites only the combinational enable structure and
the equivalent per-word block write form. It uses the existing 16 block
registers, reset loop and data input; mode/ready/digest/control registers are
unchanged. Writes remain enabled during compression as in the original
wrapper. Reads are still gated by `cs && !we`; writes never expose read data.
No decoder assumes software accesses only valid addresses.

The two registered interaction probes are `round_fused_wrapper_banked` and
`round_fused_wrapper_onehot`. Their purpose is to observe actual cross-mechanism
mapping under the same contract, rather than infer interaction from the
individual candidates' area or textual differences.

## Local implementation checks

The focused generator tests check native byte identity, exact incumbent
preservation, the nine-candidate set, unchanged W source for new mechanisms,
overlap/option rejection, helper binding, tampered/extra source rejection and
missing source anchors. Eight tests passed when first implemented.

All nine generated candidates were compiled with the existing local Icarus
12.0 installation and passed the existing full-wrapper differential test:
6,742 cycles, 13 known-answer checks, 1,261 reads and 644 writes per candidate.
Those preliminary results are retained in
`work/test_tmp/r9_2_rtl_compile_20261029/`; they do not satisfy the expanded
R9.2 coverage by themselves. The authoritative expanded R9.2 regression and
qualification consumer record their own actual counts and source bindings in
the separately generated `evidence/r9_2_local/` report.

Neither compilation, simulation nor these source checks establish Conformal
equivalence, Genus PPA, physical qualification, a 1% target gain, or production
sign-off. Every non-original native candidate still needs the complete original
top → candidate RTL precheck, and every measured mapped netlist needs fresh
original top → final netlist proof under the frozen native contract.
