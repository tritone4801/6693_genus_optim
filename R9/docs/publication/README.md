# Private delivery packaging

`../package_delivery.py` builds a versioned local sibling package from actual saved files. It does not run EDA, upload, submit coursework, or decide scientific validity. All historical failures and raw result directories are included; protected technology inputs and rebuildable tools remain external.

Run with the bundled Windows Python because `PROJECT_STATE.json` stores Windows source paths. The default is a dry plan. `--plan-output NEW.json` saves file names, sizes and intentional exclusions without copying the package. The first saved plan, `private_delivery_dry_plan_20261028_01.json`, described an active experiment and is only a preparation snapshot.

After the actual main keeper has closed and the physical work has a terminal disposition, use a **new**, nonexistent sibling destination:

```powershell
$deliveryPython = 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $deliveryPython docs/package_delivery.py --create D:\Cadence_projects\SHA256_R9_1_PROJECT_20261028_R1 --physical-disposition physical/final_disposition.json --zip
```

The final physical disposition must contain `terminal: true`, `unresolved_operations: []`, its actual `status`, and `basis` pointing to the actual evidence. A blocked physical result can be packaged; it cannot become a physical pass. Main closure is read from the frozen contract's owner's `keeper_return.json`.

The script preserves the repository layout under `project/` and the supplied guidance under `guidance/`. It includes R9 implementation, adapted physical scripts, R8/R7 baseline dependencies, saved native reports/netlists, local validation, editable reports/deck, and any final PDFs/PPTX actually present. It intentionally excludes Git metadata, caches, local tool installations, temporary tests, presentation drafts, protected library files, and the separately pinned restricted course reference checkouts. Those checkouts are not loaded by the adapted physical runtime; their exact identities and source acknowledgments are retained.

A source change during copying leaves an explicitly incomplete destination for inspection. Do not delete or overwrite it to hide the failure; choose a fresh version after resolving the change. ZIP creation is synchronous and must finish successfully before reporting that the archive exists. This is a content delivery step, not a checksum audit or a new scientific validation.
