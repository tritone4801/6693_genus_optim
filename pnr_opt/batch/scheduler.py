#!/usr/bin/env python3
"""Parallel batch runner for AES course-flow trials across cadpc hosts.

Runs on the laptop.  Each trial is started over ssh inside a detached tmux session
on a cadpc host (so it survives laptop sleep or VPN loss).  Results land in the
shared NFS home (~/ee6693/aes_pnr_code/results/<trial>/); trial_info.json there is
the completion marker.  State is kept in a local JSON file, so the scheduler can
be stopped and restarted at any time.

  python3 scheduler.py --study pnr1 --hosts cadpc08:2,cadpc09:2 --budget 24
  python3 scheduler.py --study dry --hosts cadpc08:2 --budget 6 --fake 30 --poll 10
  python3 scheduler.py --study rank --hosts cadpc01,cadpc08 --grid winner:tie+skew30@0.5,nd_nd:tie+skew30@0.5

--grid runs a fixed list of design:knobs@density trials (any design) instead of the
Bayesian optimizer; --budget defaults to the list length.
--random runs uniform random search over the same knob space (the BO baseline):

  python3 scheduler.py --study orig_rand --design original --random --hosts ... --budget 24

Every event is appended to <study>/events.csv (time, trial, event, host), which is
what the speedup-vs-workers analysis uses.
"""
import argparse, csv, json, os, shlex, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import policy  # noqa: E402

REMOTE_CODE = "ee6693/aes_pnr_code"           # relative to the NFS home
REMOTE_ENV = "source /courses/ee6693/code/python/miniconda3/bin/activate adam_env"
USER = "kl3755"
DOMAIN = ".ee.columbia.edu"


def ssh(host, cmd, timeout=60):
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "-x",
                        "%s@%s%s" % (USER, host, DOMAIN), cmd],
                       capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout


def trial_name(design, knobs, density, period):
    return "%s__%s__d%.2f__p%d" % (design, knobs.replace("+", "-"), density, period)


class Study:
    def __init__(self, a):
        self.a = a
        self.dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "studies", a.study)
        os.makedirs(self.dir, exist_ok=True)
        self.state_path = os.path.join(self.dir, "state.json")
        self.result_root = "%s/results/%s" % (REMOTE_CODE, a.study)
        self.slots = {}
        for item in a.hosts.split(","):
            h, n = item.split(":") if ":" in item else (item, "1")
            self.slots[h] = int(n)
        self.jobs = json.load(open(self.state_path))["jobs"] if os.path.exists(self.state_path) else []
        self.grid = None
        if a.grid:
            self.grid = []
            for item in a.grid.split(","):
                dk, dens = item.split("@")
                design, knobs = dk.split(":")
                self.grid.append(dict(design=design, knobs=knobs, density=float(dens)))
            if a.budget is None:
                a.budget = len(self.grid)

    # -- bookkeeping ------------------------------------------------------------
    def save(self):
        tmp = self.state_path + ".tmp"
        json.dump({"study": self.a.study, "jobs": self.jobs}, open(tmp, "w"), indent=1)
        os.replace(tmp, self.state_path)

    def event(self, job, what):
        new = not os.path.exists(os.path.join(self.dir, "events.csv"))
        with open(os.path.join(self.dir, "events.csv"), "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["t", "trial", "event", "host", "workers"])
            w.writerow([round(time.time(), 1), job["name"], what, job.get("host", ""), sum(self.slots.values())])
        print(time.strftime("%H:%M:%S"), what, job["name"], job.get("host", ""), flush=True)

    def running(self):
        return [j for j in self.jobs if j["status"] == "running"]

    # -- refresh: which running jobs finished or died ---------------------------
    def refresh(self):
        run = self.running()
        if not run:
            return
        gateway = next(iter(self.slots))
        names = " ".join(shlex.quote(j["name"]) for j in run)
        # One NFS read for every running trial: print metrics + info for finished ones.
        rc, out = ssh(gateway, "mkdir -p %s && cd %s && for n in %s; do if [ -f $n/trial_info.json ]; then "
                               "echo \"@@ $n\"; cat $n/trial_info.json; echo '@@M'; cat $n/metrics.txt 2>/dev/null; fi; done"
                      % (self.result_root, self.result_root, names), timeout=120)
        if rc != 0:
            print("refresh: gateway %s unreachable, retry later" % gateway, flush=True)
            return
        done = {}
        for block in out.split("@@ ")[1:]:
            name, rest = block.split("\n", 1)
            info_txt, met_txt = rest.split("@@M", 1)
            m = {}
            for line in met_txt.splitlines():
                p = line.split()
                if len(p) >= 2:
                    m[p[0]] = p[-1]
            done[name.strip()] = (json.loads(info_txt), m)
        for j in run:
            if j["name"] in done:
                info, m = done[j["name"]]
                area, margin = policy.observation_from_metrics(info, m)
                j.update(status="done", end=time.time(), rc=info.get("rc"), area=area, margin=margin,
                         wall_s=info.get("wall_s"))
                self.event(j, "done rc=%s area=%s margin=%.1f" % (info.get("rc"), area and round(area, 1), margin))
            elif time.time() - j["start"] > 300:   # alive? (grace period for tmux start)
                rc, out = ssh(j["host"], "tmux has-session -t %s 2>/dev/null && echo ALIVE" % j["session"])
                if rc == 0 and "ALIVE" not in out:
                    j.update(status="died", end=time.time())
                    self.event(j, "died")
        self.save()

    # -- dispatch -----------------------------------------------------------------
    def free_slots(self):
        used = {}
        for j in self.running():
            used[j["host"]] = used.get(j["host"], 0) + 1
        free = []
        for h, n in self.slots.items():
            free += [h] * (n - used.get(h, 0))
        return free

    def launch(self, point, host):
        knobs = point.get("knobs") or policy.knob_string(point)
        design = point.get("design", self.a.design)
        name = trial_name(design, knobs, point["density"], self.a.period)
        session = "aes_" + name.replace(".", "p")[:80]
        cmd = ("cd %s && %s && python run_trial.py --design %s --knobs %s --density %.2f --period %d "
               "--stop %s --result_root ~/%s --trial_root /workdir/%s/aes_pnr/%s%s > /workdir/%s/aes_pnr/%s.log 2>&1"
               % (REMOTE_CODE, REMOTE_ENV, design, knobs, point["density"], self.a.period, self.a.stop,
                  self.result_root, USER, self.a.study, " --fake %d" % self.a.fake if self.a.fake else "", USER, name))
        remote = "mkdir -p /workdir/%s/aes_pnr/%s && tmux new-session -d -s %s %s" % (
            USER, self.a.study, session, shlex.quote("bash -c " + shlex.quote(cmd)))
        rc, _ = ssh(host, remote)
        job = dict(name=name, point=point, host=host, session=session, start=time.time(),
                   status="running" if rc == 0 else "launch_failed")
        self.jobs.append(job)
        self.save()
        self.event(job, "start" if rc == 0 else "launch_failed")

    def fill(self):
        free = self.free_slots()
        launched = sum(1 for j in self.jobs if j["status"] in ("running", "done", "died"))
        k = min(len(free), self.a.budget - launched)
        if k <= 0:
            return
        obs = [(j["point"], j.get("area"), j["margin"]) for j in self.jobs if j["status"] == "done"]
        obs += [(j["point"], None, -200.0) for j in self.jobs if j["status"] == "died"]
        pending = [j["point"] for j in self.running()]
        if self.a.random:
            started = {policy.point_key(j["point"]) for j in self.jobs}
            todo = [p for p in policy.random_order(self.a.seed) if policy.point_key(p) not in started][:k]
        elif self.grid is not None:
            started = {json.dumps(j["point"], sort_keys=True) for j in self.jobs}
            todo = [p for p in self.grid if json.dumps(p, sort_keys=True) not in started][:k]
        else:
            todo = policy.propose(obs, pending, k, seed=self.a.seed)
        for point, host in zip(todo, free):
            self.launch(point, host)

    def report(self):
        done = [j for j in self.jobs if j["status"] == "done"]
        feas = [j for j in done if j["margin"] >= 0 and j["area"] is not None]
        best = min(feas, key=lambda j: j["area"]) if feas else None
        print("done %d  running %d  died %d  feasible %d  best %s" % (
            len(done), len(self.running()), sum(j["status"] == "died" for j in self.jobs), len(feas),
            best and "%s area=%.1f margin=%.1f" % (best["name"], best["area"], best["margin"])), flush=True)

    def loop(self):
        while True:
            self.refresh()
            self.fill()
            self.report()
            launched = sum(1 for j in self.jobs if j["status"] in ("running", "done", "died"))
            if not self.running() and launched >= self.a.budget:
                print("budget reached, all trials finished", flush=True)
                return
            time.sleep(self.a.poll)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--study", required=True)
    ap.add_argument("--hosts", required=True, help="host:slots,host:slots (cadpc names)")
    ap.add_argument("--budget", type=int, help="total trials to launch (required without --grid)")
    ap.add_argument("--design", default="winner", choices=["original", "winner", "en_cr", "nd_nd", "nd_cr"])
    ap.add_argument("--period", type=int, default=1000)
    ap.add_argument("--stop", default="route", choices=["cts", "route"])
    ap.add_argument("--poll", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261123)
    ap.add_argument("--fake", type=int, default=0, help="dry run: trials sleep N s and return synthetic metrics")
    ap.add_argument("--grid", help="fixed trials design:knobs@density,... instead of the optimizer")
    ap.add_argument("--random", action="store_true", help="uniform random search (BO baseline) instead of BO")
    a = ap.parse_args()
    if a.random and a.grid:
        ap.error("--random and --grid are exclusive")
    if a.budget is None and not a.grid:
        ap.error("--budget is required without --grid")
    Study(a).loop()


if __name__ == "__main__":
    main()
