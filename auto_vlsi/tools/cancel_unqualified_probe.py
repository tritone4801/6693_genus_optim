"""Request cancellation of a specific still-running unqualified probe stage."""
import json
import os
from pathlib import Path
import sys

root = Path(sys.argv[1])
stage_id = sys.argv[2]
if root.parent != Path("/workdir/sh4801_codex_EECS6693_DA1_20261016_R2") or not root.name.startswith("AUTO_VLSI_NATIVE_"):
    raise RuntimeError("Unexpected qualification root")
os.sched_setaffinity(0, {0, 1, 2, 3})
sys.path.insert(0, str(root))
from auto_vlsi.common import read_json
from auto_vlsi.runtime import NativeStageRunner, same_process
status = read_json(root/"qualification/status.json")
dispatch = read_json(root/"dispatch.json")
stage = root/"qualification/stages"/stage_id
if status["pending_stage"] != stage_id or not same_process(dispatch["controller"]):
    raise RuntimeError("The observed qualification owner/stage has changed; no request written")
if (stage/"receipt.json").is_file():
    print(json.dumps({"state": "ALREADY_TERMINAL", "stage_id": stage_id}))
else:
    log = (stage/"stdout.log").read_text(errors="strict")
    if "Revised has 160 unmapped key points" not in log or stage_id != "c1_original_clone":
        raise RuntimeError("The specific unqualified X-modeling condition is not present")
    NativeStageRunner(root/"qualification", None).cancel(stage_id,
        "DEFAULT_AES_X_MODEL_HAS_160_UNRESOLVED_E_POINTS_REQUIRES_QUALIFIED_MODELING_PROFILE")
    print(json.dumps({"state": "CANCEL_REQUESTED", "stage_id": stage_id,
        "reason": "Unresolved native X-modeling scope in original-versus-identical-clone qualification"}))
docs = Path("/tools/cadence/CONFRML/21.20/doc")
print(json.dumps({"installed_documentation": [{"name": p.name, "directory": p.is_dir()} for p in docs.iterdir()
    if any(s in p.name.lower() for s in ("lec", "conformal", "ref", "cmd"))]}))
