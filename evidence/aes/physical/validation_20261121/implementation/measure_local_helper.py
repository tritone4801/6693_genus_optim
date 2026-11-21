"""Run a local Python packaging step under its inherited, observed Windows resource profile."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import runpy
import sys
import time

import psutil


def main():
    receipt=Path(sys.argv[1])
    script=Path(sys.argv[2]).resolve(strict=True)
    helper=psutil.Process()
    affinity=helper.cpu_affinity()
    priority=helper.nice()
    if affinity != [0,2] or priority != psutil.BELOW_NORMAL_PRIORITY_CLASS:
        raise ValueError("Start the helper under Windows CPUs 0,2 and BelowNormal priority")
    if receipt.exists():
        raise FileExistsError(receipt)
    started=datetime.now(timezone.utc)
    wall=time.monotonic()
    before=helper.cpu_times()
    arguments=sys.argv[3:]
    sys.argv=[str(script),*arguments]
    outcome="SUCCEEDED"
    try:
        runpy.run_path(str(script),run_name="__main__")
    except BaseException:
        outcome="FAILED"
        raise
    finally:
        after=helper.cpu_times()
        memory=helper.memory_info()
        result={"scope":"Single local review/packaging Python process on the Windows workstation",
            "script":script.name,"script_sha256":hashlib.sha256(script.read_bytes()).hexdigest(),
            "arguments":arguments,"outcome":outcome,"affinity":affinity,"priority":"BelowNormal",
            "started_utc":started.isoformat(),"ended_utc":datetime.now(timezone.utc).isoformat(),
            "user_cpu_s":after.user-before.user,"system_cpu_s":after.system-before.system,
            "wall_s":time.monotonic()-wall,"sampled_end_rss_bytes":memory.rss,
            "native_peak_working_set_bytes":memory.peak_wset,"reserved_core_s":None}
        receipt.parent.mkdir(parents=True,exist_ok=True)
        with receipt.open("x",encoding="utf-8",newline="\n") as stream:
            json.dump(result,stream,indent=2,sort_keys=True)
            stream.write("\n")


if __name__=="__main__":
    main()
