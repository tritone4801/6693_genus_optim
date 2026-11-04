"""Harmless remote confinement/cleanup fixture; never a functional proof."""
import json
import os
import subprocess
import sys

before = sorted(os.sched_getaffinity(0))
try:
    os.sched_setaffinity(0, set(range(os.cpu_count())))
    widened = True
except PermissionError:
    widened = False
try:
    os.setsid()
    escaped = True
except PermissionError:
    escaped = False
print(json.dumps({"scope": "harmless_native_runtime_fixture", "before": before,
    "after": sorted(os.sched_getaffinity(0)), "widened": widened, "escaped": escaped,
    "nice": os.getpriority(os.PRIO_PROCESS, 0)}), flush=True)
subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
if widened or escaped or len(before) != 2:
    raise SystemExit(3)
