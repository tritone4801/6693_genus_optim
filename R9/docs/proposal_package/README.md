# Current revised proposal

`R9_1_Revised_Proposal.pdf` is the two-page, two-column, 10-point proposal for the authorized epoch-2 method and qualification recovery. `proposal.md` is its editable source; `../PROPOSAL_R9_1.md` contains the same prose with links adjusted for its location. `generate_proposal.py` renders the local PDF and checks two-page length and required scope/recovery statements.

The previous PDF, generator, proposal sources, documentation index and reproducibility guide are preserved under `versions/20261028_before_epoch2_doc_amendment/`. They describe an earlier document state and are not the current operator instructions.

From the R9 root, with the bundled Python dependencies (`reportlab`, `pypdf`):

```powershell
& 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' docs/proposal_package/generate_proposal.py
```

Render the resulting PDF with the bundled Poppler `pdftoppm.exe` and inspect both pages after changes. Windows Times fonts are embedded when available. The current artifact was rendered and both pages visually inspected. Editing these documentation files does not change the frozen main producer or authorize native execution, new qualification attempts, owner restart, or course submission.

Current execution paths, exact inherited UTC/monotonic clock semantics and the two-replacement-Q limit are in [the operator guide](../README_REPRODUCIBILITY_R9_1.md). The proposal now records the closed method and outcome: 0.0525404% confirmed synthesis gain below target, with physical baseline qualification failed at import. It does not claim instructor approval or native physical qualification. The pre-terminal sources, generator and PDF are preserved under `versions/20261029_before_terminal_sync/`; the updated two pages were rendered and visually reviewed.
