# Actual-result analysis snapshots

Run `python3 -B analysis/build_results.py` from R9 in the established WSL environment. The builder reads the current frozen epoch, actual receipts, lifecycle and owner records. It creates a new immutable directory under `results/epoch2/analysis/`; it does not launch native tools or decide campaign completion. Existing snapshot directories are never overwritten.

Each snapshot contains `trial_results.csv`, `baseline_and_confirmations.csv`, `mapping_classes.csv`, `cost_breakdown.csv` and `evidence_index.json`. Historical qualification failures remain distinct from current eligible trials. Unknown values stay blank. Main owner wall is counted once; phase rows and historical rows are its components or nested disclosures. The physical owner is independent and must not be added into the main budget.

When an actual physical projection exists, `physical_snapshot.py` also creates `physical_results.json`. It retains the exact projected measurements and binds them to the frozen physical contract, original physical receipts, owner return and final disposition. The corresponding input synthesis receipt is read for each physical run, so a synthesis/postroute plot uses the actual input netlist's area. A global minimum or unrelated synthesis observation cannot replace that input. Failed physical attempts remain visible; missing native time/CPU values keep the totals unknown while known subtotals are shown.

Source mismatches, explicit synthetic contracts/receipts, missing independent raw replay, unresolved closure, or absent accepted main inputs prevent a physical comparison from qualifying for reporting. The native physical admission gate and final disposition remain the scientific authorities; this copy/association check is not an additional EDA run or independent sign-off.

`--plots` is optional and uses Matplotlib if present. CSV evidence remains available when it is absent. The course report renderer under `docs/report_package/` consumes a named saved snapshot and supplies the required measured-coverage, elapsed-area, confirmed cell-change and conditional physical figures. No physical plot is generated from synthesis estimates.

Local reporting verification: `python3 -B -m unittest discover -s analysis/tests -v`. The tests use isolated synthetic records to check failure retention, source binding, current/historical separation, pending records and unknown costs. They are not native qualification or PPA evidence. The 2026-10-28 reporting run passed 18 tests; the log is `validation/analysis_cost_projection_tests_20261028.log`. The measured pre-native development interval is a subtotal; later/parallel local development remains untimed, so the total stays unknown.

For an eventual relocated terminal package, regenerate a new local snapshot
from its copied `project/R9` with `--root . --output
results/epoch2/analysis/LOCAL_REPLAY_01`; use a new output name each time.
Retain old snapshots' absolute `source_root` and all native bindings unchanged.
Pass the new local snapshot to the report renderer so plot source lookups use
the copy. See the relocation section of
`../docs/README_REPRODUCIBILITY_R9_1.md` for the exact sequence. No active
owner may be restarted from a copy.
