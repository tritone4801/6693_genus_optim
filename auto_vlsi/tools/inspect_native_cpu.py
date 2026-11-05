"""Read-only CPU load observation, without user identities or command lines."""
import json
from pathlib import Path
import subprocess
import time


def snapshot():
    result = {}
    for line in Path('/proc/stat').read_text().splitlines():
        parts = line.split()
        if parts[0].startswith('cpu') and parts[0][3:].isdigit():
            values = [int(v) for v in parts[1:9]]
            result[parts[0]] = (sum(values), values[3]+values[4])
    return result


before = snapshot()
time.sleep(2)
after = snapshot()
busy = {name: 1-(after[name][1]-v[1])/(after[name][0]-v[0]) for name, v in before.items()}
observed = subprocess.run(['ps', '-eo', 'psr,ni,pcpu', '--no-headers'], stdout=subprocess.PIPE, text=True, check=True)
counts = {}
for line in observed.stdout.splitlines():
    cpu, nice, usage = line.split()
    if float(usage) >= 10:
        key = cpu+':nice'+nice
        counts[key] = counts.get(key, 0)+1
print(json.dumps({'observed_utc':time.time(), 'cpu_busy_fraction_2s':busy, 'cpu_load_ge_10_percent_count':counts,
                  'loadavg':Path('/proc/loadavg').read_text().strip()}, sort_keys=True))
