# Public-port functional regression

`tb_sha256_public.sv` drives only `sha256` public ports. The four tutorial RTL files and retained Secworks testbench remain unchanged. This harness checks tested RTL algorithm/interface behavior; it supplies no mapped-netlist preservation or at-speed claim.

The prepared suite has 371 message transactions: 186 SHA256 and 185 SHA224, including 128 random messages per mode (64 each for seeds 101/211), the locked nine-block regression, padding/pattern cases, 14 selected official NIST byte vectors, and three reset/restart transactions. Exact message bytes, padded blocks, expected digests and gap schedules are persisted in `vectors.json`. Known answers use fixed zero idle gaps; other gaps use seed 20261023. The SHA224 eighth public word is recorded separately and is not an algorithm-oracle value.

The NIST archive is retained at `references/nist/shabytetestvectors.zip`, with its actual fetch receipt. Its pinned SHA256 is `929ef80b7b3418aca026643f6f248815913b60e01741a44bba9e118067f4c9b8`. Selected `SHA224ShortMsg.rsp` and `SHA256ShortMsg.rsp` bit lengths are 0, 8, 24, 440, 448, 504 and 512. Their official digests are independently crosschecked with Python hashlib on **original message bytes**. Source: [NIST CAVP secure hashing vectors](https://csrc.nist.gov/projects/cryptographic-algorithm-validation-program/secure-hashing). This is informal validation, not NIST certification.

The simulation clock is 10 ns. Reset starts high, asserts at 1 ns, remains asserted for five rising edges and releases on a falling edge. Later resets use the same external pin and verify the digest register clears before another rising edge. Every block must first exhibit ready=0 and valid=0 before a fresh ready=1/valid=1 result can complete it. Bounds are 16 acceptance cycles, 256 completion cycles per block and 10,000 cycles per message. The caller must enforce one central 600-second wall deadline across build, positive run, negative run and receipt parsing, with at most eight cores and one native child at a time.

## Prepare and execute

The complete supervised WSL entry point is:

```sh
python3 verification/run_functional.py --root "$PWD" --output "$PWD/runs/functional_001"
```

It reads the existing admission session from `runs/bootstrap.json` and its authoritative ledger, automatically reads the existing private Verilator's actual version, and executes version/build/positive/negative serially. It never starts a session or advances admission gates. `--phase-deadline <original-or-earlier-UTC>` can shorten the original phase but cannot extend it. A single central deadline is the earlier of start+600 seconds and original phase deadline−60 seconds. Every owned child shares that deadline; cleanup reserve is not repeatedly subtracted. The runner appends budget heartbeats and writes `functional.json`, per-step process evidence and separate positive/negative receipts. Success requires both real receipts and timely final publication. Existing output directories are rejected.

For the one final campaign RTL recheck, the coordinator may select `--phase-id finalize_47`. That exact seed-47 finalization phase must already exist and be active; its original deadline and heartbeat authority are used. This option creates no phase and permits no other search/finalization phase.

For separate preparation under another approved coordinator:

The root coordinator supplies the actual observed simulator version and invokes the following under WSL; output must be a new directory. The existing private Verilator dependency may be read without a global install.

```sh
export VERILATOR_ROOT=/mnt/d/Cadence_projects/6693_PROJECT_R2_20261022/runs/dependencies/verilator-5.050/verilator-5.050
export VERILATOR_BIN="$VERILATOR_ROOT/bin/verilator_bin"
export PYTHONPATH=src
python3 -m genus_random.functional prepare \
  --root "$PWD" --output "$PWD/runs/functional_001" \
  --simulator-family verilator \
  --simulator-executable /mnt/d/Cadence_projects/6693_PROJECT_R2_20261022/runs/dependencies/verilator-5.050/private/extracted/usr/bin/verilator \
  --simulator-version 'Verilator 5.050 (actual version readback retained by coordinator)'
```

Use the resulting JSON argv arrays directly, without shell interpolation:

1. Run `prepared.build_argv` under the project's bounded process runner and original central deadline.
2. Call `genus_random.functional.bind_build(prepared, build_execution)`, then save the returned preparation. This binds the actual generated executable after a normally completed build with the exact prepared argv.
3. Run `positive_argv`, then `negative_argv`, serially using that same executable and deadline. Only the vector file differs. The negative file changes exactly one expected SHA256 `abc` digest bit.
4. Call `parse_receipt(log_path, built_prepared, execution, negative=False/True)` and save both results. `execution` must retain actual `execution_status`, `exit_code`, `elapsed_seconds` and `argv`; normal status is `completed`. The positive requires `passed`, the isolated negative requires `negative_control_detected` with its exact intended nonzero-exit digest mismatch.
5. `verify_receipt(receipt_path, expected_bindings=...)` independently reparses bound raw logs and current input bytes. `path_mappings` supports local copies of native absolute paths. Software parser fixtures are explicitly rejected as native admission evidence.

Preparation captures actual simulator executable/runtime input bytes and relevant environment. Preserve the actual version readback, build logs, generated executable, run logs, process receipts and prepared JSON. A two-state simulator run has a two-state claim; unknown detection in the portable harness does not make it a four-state proof. Do not report native success before both actual run receipts qualify.

The Icarus prepare path is also available with `--simulator-family icarus`, its actual compiler executable/version and `--vvp`. No simulator is launched by the prepare or parser APIs.
