"""Read-only observation of one dispatched native controller and its stages."""
import json
import os
from pathlib import Path
import sys
import time

root = Path(sys.argv[1])
if root.parent != Path("/workdir/sh4801_codex_EECS6693_DA1_20261016_R2") or not root.name.startswith("AUTO_VLSI_NATIVE_"):
    raise RuntimeError("Unexpected native observation root")
os.sched_setaffinity(0, {0, 1, 2, 3})
dispatch = json.loads((root/"dispatch.json").read_text())
bound = dispatch["controller"]
try:
    fields = (Path("/proc")/str(bound["pid"])/"stat").read_text().rsplit(")", 1)[1].split()
    alive = (int(fields[19]) == bound["start_ticks"] and int(fields[2]) == bound["pgid"] and fields[0] != "Z" and
             Path("/proc/sys/kernel/random/boot_id").read_text().strip() == bound["boot_id"])
    state = fields[0]
except FileNotFoundError:
    alive, state = False, "MISSING"
context_root = root/'qualification'
if (root/'observation_context.json').is_file():
    selected = Path(json.loads((root/'observation_context.json').read_text())['campaign_root']).resolve()
    if not selected.is_relative_to(root.resolve()):
        raise RuntimeError('Observation context escaped its dispatched task')
    context_root = selected
status = json.loads((context_root/"status.json").read_text()) if (context_root/"status.json").is_file() else None
controller_runtime = {}
if alive:
    process = Path("/proc")/str(bound["pid"])
    controller_runtime = {"wchan": (process/"wchan").read_text().strip(),
        "status": [line for line in (process/"status").read_text().splitlines()
                   if line.startswith(("VmRSS:", "VmHWM:", "Threads:", "Cpus_allowed_list:"))],
        "io": (process/"io").read_text(), "open_task_or_model_files": []}
    for fd in (process/"fd").iterdir():
        try:
            target = str(fd.readlink())
            if target.startswith((str(root), "/courses/ee6693/tech/asap7/")):
                controller_runtime["open_task_or_model_files"].append(target)
        except OSError:
            pass
stages = []
for path in sorted((context_root/"stages").glob("*/specification.json")):
    directory = path.parent
    started = json.loads((directory/"started.json").read_text()) if (directory/"started.json").is_file() else None
    child = json.loads((directory/"child.json").read_text()) if (directory/"child.json").is_file() else None
    receipt = json.loads((directory/"receipt.json").read_text()) if (directory/"receipt.json").is_file() else None
    members = []
    if child:
        for p in Path("/proc").iterdir():
            if not p.name.isdigit():
                continue
            try:
                f = (p/"stat").read_text().rsplit(")", 1)[1].split()
                if int(f[2]) == child["leader"]["pgid"] and f[0] != "Z":
                    members.append({"pid": int(p.name), "start_ticks": int(f[19]), "state": f[0],
                        "nice": int(f[16]),
                        "cpu_seconds": (int(f[11])+int(f[12]))/os.sysconf("SC_CLK_TCK"),
                        "rss_bytes": int(f[21])*os.sysconf("SC_PAGE_SIZE"), "comm": (p/"comm").read_text().strip(),
                        "affinity": sorted(os.sched_getaffinity(int(p.name)))})
            except (OSError, ValueError):
                pass
    stages.append({"stage_id": directory.name, "started": started, "child": child,
        "receipt": receipt, "currently_observed_members": members,
        "supervisor_log_tail": (directory/"supervisor.log").read_text(errors="replace")[-3000:] if (directory/"supervisor.log").is_file() else None,
        "stdout_tail": (directory/"stdout.log").read_text(errors="replace")[-3000:] if (directory/"stdout.log").is_file() else None})
print(json.dumps({"observed_utc": time.time(), "dispatch": dispatch, "controller_identity_live": alive,
    "controller_runtime": controller_runtime,
    "controller_process_state": state, "status": status, "stages": stages,
    "controller_log_tail": (root/"controller.log").read_text(errors="replace")[-5000:]}, sort_keys=True))
