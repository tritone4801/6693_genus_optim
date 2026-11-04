# AUTO_VLSI implementation

This successor flow implements the AES task pack dated 2026-11-04. Its code is
isolated from historical R9 owners. Native qualification and the formal five-hour
campaign are distinct; no AES area improvement is currently claimed.

The specification is `D:/Cadence_projects/6693_PROJECT/AUTO_VLSI_CODEX_TASK_PACK`.
The implementation mapping and machine-readable state record actual progress.
Reports and source comments use English. No additional audit workflow is added.

Development environment: `.venv-auto-vlsi/Scripts/python.exe` on Windows.
Native execution uses the existing WSL/OpenSSH route after MobaXterm login,
the explicitly specified cadpc12 compute host, and at most four physical cores.

Public source inputs and licenses are retained in `vendor/`. Proprietary
technology files remain remote. Baseline RTL is never frontend-re-emitted.
