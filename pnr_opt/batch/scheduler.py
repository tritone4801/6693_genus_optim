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

Area and power together (--mo): the S-box design is a knob, power is TT power with the activity
of a gate-level run of each design's synthesized netlist (--act_saif_root/<design>/sdf.saif.gz),
and the budget can be trial-hours (--budget_h).  Optional budget savers, both calibrated on the
earlier studies and tightened by this study's own feasible trials:
  --screen scores.tsv --hpwl_min UM   skip a point whose placed HPWL (placer, per design and
                                      density) is below every feasible trial's
  --cts_gate PS                       stop a trial after CTS if its CTS hold WNS is below every
                                      feasible trial's

  python3 scheduler.py --study mo_plain --mo --budget_h 60 --hosts ... --act_saif_root ~/ee6693/aes_pnr_code/results/pwr_saif
  python3 scheduler.py --study mo_rules --mo --budget_h 60 --hosts ... --act_saif_root ... \
      --screen ../predict/results/placer_scores.tsv --hpwl_min 174783 --cts_gate -25

Every event is appended to <study>/events.csv (time, trial, event, host), which is
what the speedup-vs-workers analysis uses.
"""
import argparse, csv, json, os, shlex, subprocess, sys, time, warnings

warnings.filterwarnings("ignore", module="sklearn")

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
        self.scores = {}
        if a.screen:
            for r in csv.DictReader(open(a.screen), delimiter="\t"):
                self.scores[(r["design"], round(float(r["density"]), 2))] = float(r["hpwl"])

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
                power = info.get("power_act_sdf")
                try:
                    cts_hold = float(m["cts.timing.hold.wns"]) * 1000
                except (KeyError, ValueError):
                    cts_hold = info.get("cts_hold_ps")
                if info.get("stopped") == "cts":   # stop-after-CTS rule: no route result
                    area, power = None, None
                    margin = min(cts_hold if cts_hold is not None else -200.0, -0.5)
                j.update(status="done", end=time.time(), rc=info.get("rc"), area=area, margin=margin,
                         power=power, cts_hold=cts_hold, stopped=info.get("stopped"), wall_s=info.get("wall_s"))
                self.event(j, "done rc=%s area=%s power=%s margin=%.1f%s" % (
                    info.get("rc"), area and round(area, 1), power and round(power, 3), margin,
                    " stopped after CTS" if info.get("stopped") else ""))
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
        extra = ""
        if self.a.act_saif_root:
            extra += " --act_saif %s/%s" % (self.a.act_saif_root, design)
        gate = self.cts_gate()
        if gate is not None:
            extra += " --cts_gate %.1f" % gate
        name = trial_name(design, knobs, point["density"], self.a.period)
        session = ("aes_%s_%s" % (self.a.study, name)).replace(".", "p")[:90]
        cmd = ("cd %s && %s && python run_trial.py --design %s --knobs %s --density %.2f --period %d "
               "--stop %s --result_root ~/%s --trial_root /workdir/%s/aes_pnr/%s%s > /workdir/%s/aes_pnr/%s/%s.log 2>&1"
               % (REMOTE_CODE, REMOTE_ENV, design, knobs, point["density"], self.a.period, self.a.stop,
                  self.result_root, USER, self.a.study,
                  extra + (" --fake %d" % self.a.fake if self.a.fake else ""), USER, self.a.study, name))
        remote = "mkdir -p /workdir/%s/aes_pnr/%s && tmux new-session -d -s %s %s" % (
            USER, self.a.study, session, shlex.quote("bash -c " + shlex.quote(cmd)))
        rc, _ = ssh(host, remote)
        job = dict(name=name, point=point, host=host, session=session, start=time.time(),
                   status="running" if rc == 0 else "launch_failed")
        self.jobs.append(job)
        self.save()
        self.event(job, "start" if rc == 0 else "launch_failed")

    # -- budget savers ------------------------------------------------------------
    SKIP_COST_S = 30   # one placer run per (design, density)

    def feasible(self):
        return [j for j in self.jobs if j["status"] == "done" and j["margin"] >= 0 and j.get("area") is not None]

    def cts_gate(self):
        if self.a.cts_gate is None:
            return None
        own = [j["cts_hold"] for j in self.feasible() if j.get("cts_hold") is not None]
        return min([self.a.cts_gate] + own)

    def hpwl_floor(self):
        own = [self.scores.get((j["point"].get("design", self.a.design), round(j["point"]["density"], 2)))
               for j in self.feasible()]
        return min([self.a.hpwl_min] + [v for v in own if v is not None])

    def screened_out(self, point):
        if not self.scores:
            return False
        v = self.scores.get((point.get("design", self.a.design), round(point["density"], 2)))
        return v is not None and v < self.hpwl_floor()   # no score for the pair: run it

    def hours_used(self):
        t = time.time()
        s = 0.0
        for j in self.jobs:
            if j["status"] == "done":
                s += j.get("wall_s") or 0
            elif j["status"] == "running":
                s += t - j["start"]
            elif j["status"] == "died":
                s += j.get("end", t) - j["start"]
            elif j["status"] == "skipped":
                s += self.SKIP_COST_S
        return s / 3600.0

    def budget_left(self):
        if self.a.budget_h is not None:
            return self.hours_used() < self.a.budget_h
        return sum(1 for j in self.jobs if j["status"] in ("running", "done", "died")) < self.a.budget

    def fill_mo(self, free):
        obs = [(j["point"], j.get("area"), j.get("power"), j["margin"]) for j in self.jobs if j["status"] == "done"]
        obs += [(j["point"], None, None, -200.0) for j in self.jobs if j["status"] == "died"]
        obs += [(j["point"], None, None, -20.0) for j in self.jobs if j["status"] == "skipped"]
        pending = [j["point"] for j in self.running()]
        designs = self.a.designs.split(",")
        while free and self.budget_left():
            todo = policy.propose_mo(obs, pending, 1, seed=self.a.seed, designs=designs)
            if not todo:
                return
            p = todo[0]
            if self.screened_out(p):
                name = trial_name(p["design"], policy.knob_string(p), p["density"], self.a.period)
                job = dict(name=name, point=p, host="", session="", start=time.time(), end=time.time(),
                           status="skipped", margin=-20.0, hpwl=self.scores.get((p["design"], round(p["density"], 2))))
                self.jobs.append(job)
                self.save()
                self.event(job, "skipped (placed HPWL %.0f < %.0f)" % (job["hpwl"], self.hpwl_floor()))
                obs.append((p, None, None, -20.0))
                continue
            self.launch(p, free.pop(0))
            pending.append(p)

    def fill(self):
        free = self.free_slots()
        if self.a.mo:
            return self.fill_mo(free)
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
        if self.a.mo:
            feas = self.feasible()
            front = policy.pareto_front([(j["area"], j["power"], j["name"]) for j in feas if j.get("power") is not None])
            print("%.1f h used  done %d  running %d  skipped %d  stopped %d  feasible %d  front %s" % (
                self.hours_used(), sum(j["status"] == "done" for j in self.jobs), len(self.running()),
                sum(j["status"] == "skipped" for j in self.jobs), sum(bool(j.get("stopped")) for j in self.jobs),
                len(feas), " ".join("%.0f/%.2f" % (a, p) for a, p, _ in front)), flush=True)
            return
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
            if not self.running() and not self.budget_left():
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
    ap.add_argument("--mo", action="store_true", help="BO on area and activity-based power, design as a knob")
    ap.add_argument("--designs", default=",".join(policy.DESIGNS))
    ap.add_argument("--budget_h", type=float, help="budget in trial-hours instead of trials")
    ap.add_argument("--act_saif_root", help="remote dir with <design>/{sdf,zero}.saif.gz")
    ap.add_argument("--screen", help="placer scores (design, density, hpwl) for the placement screen")
    ap.add_argument("--hpwl_min", type=float, default=0.0, help="screen threshold from earlier studies (um)")
    ap.add_argument("--cts_gate", type=float, help="stop-after-CTS threshold from earlier studies (CTS hold WNS, ps)")
    a = ap.parse_args()
    if a.random and a.grid:
        ap.error("--random and --grid are exclusive")
    if a.budget is None and a.budget_h is None and not a.grid:
        ap.error("--budget or --budget_h is required without --grid")
    if a.mo and (a.random or a.grid):
        ap.error("--mo runs BO only")
    Study(a).loop()


if __name__ == "__main__":
    main()
