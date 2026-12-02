#!/usr/bin/env python3
"""Run power/run_glitch.sh over designs x Genus recipes, one job per cluster host at a time.

Runs on the laptop. Each job starts in a detached tmux session on a host (it survives VPN
drops); a job is finished when its tmux session is gone. Restartable: jobs whose results
already exist (results/pwr/<design>__e<efforts>/power_sdf.rpt) are skipped.

  python3 run_grid.py --hosts cadpc01,cadpc02 --designs original_pipe,winner_pipe,nd_cr_pipe
Recipes: the 12 of the area search (auto_vlsi/contracts.py): generic {M,H} x map {M,H} x opt {M,H,E}.
"""
import argparse, itertools, subprocess, time

USER, DOMAIN, CODE = "kl3755", ".ee.columbia.edu", "ee6693/aes_pnr_code"
RECIPES = ["".join(p) for p in itertools.product("MH", "MH", "MHE")]


def ssh(host, cmd, timeout=60):
    try:
        r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "%s@%s%s" % (USER, host, DOMAIN), cmd],
                           capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout
    except subprocess.TimeoutExpired:
        return 255, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hosts", required=True)
    ap.add_argument("--designs", required=True)
    ap.add_argument("--recipes", default=",".join(RECIPES))
    ap.add_argument("--poll", type=int, default=120)
    a = ap.parse_args()
    hosts = a.hosts.split(",")
    jobs = ["%s:%s" % (d, r) for d in a.designs.split(",") for r in a.recipes.split(",")]
    rc, out = ssh(hosts[0], "ls ~/%s/results/pwr/*/power_sdf.rpt 2>/dev/null" % CODE)
    done = {line.split("/")[-2] for line in out.split()}
    todo = [j for j in jobs if "%s__e%s" % tuple(j.split(":")) not in done]
    print("%d jobs, %d already done, %d to run on %d hosts" % (len(jobs), len(jobs) - len(todo), len(todo), len(hosts)), flush=True)
    busy = {}   # host -> (job, session)
    while todo or busy:
        for h, (job, sess) in list(busy.items()):
            # tmux has-session exits 1 when the session is gone: print a state word so that an
            # ssh failure (rc 255, host unreachable) is not mistaken for a finished job
            rc, out = ssh(h, "tmux has-session -t %s 2>/dev/null && echo RUN || echo GONE" % sess)
            if rc == 0 and "GONE" in out:
                d, r = job.split(":")
                _, tail = ssh(h, "tail -1 /workdir/%s/aes_pwr/%s.log" % (USER, sess))
                print(time.strftime("%H:%M"), "done", job, h, tail.strip(), flush=True)
                del busy[h]
        for h in [h for h in hosts if h not in busy]:
            if not todo:
                break
            job = todo.pop(0)
            d, r = job.split(":")
            sess = "grid_%s_e%s" % (d, r)
            cmd = ("mkdir -p /workdir/%s/aes_pwr && tmux new-session -d -s %s \"bash -c 'bash ~/%s/power/run_glitch.sh %s %s"
                   " > /workdir/%s/aes_pwr/%s.log 2>&1'\"" % (USER, sess, CODE, d, r, USER, sess))
            rc, _ = ssh(h, cmd)
            if rc == 0:
                busy[h] = (job, sess)
                print(time.strftime("%H:%M"), "start", job, h, flush=True)
            else:
                todo.insert(0, job)   # host unreachable: retry later
        time.sleep(a.poll)
    print("grid finished", flush=True)


if __name__ == "__main__":
    main()
