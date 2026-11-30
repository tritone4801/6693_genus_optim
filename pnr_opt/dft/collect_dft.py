#!/usr/bin/env python3
"""DFT cost and ATPG table from results/dft/ (run_trial.py syncrst / syncrst+scan8 runs and
run_modus.sh outputs atpg_<variant>/modus_logs).

Per S-box variant: synthesis area, Genus power (default activity, SS) and WNS of the
synchronous-reset baseline and of the scan version; scan cost in %; Modus stuck-at and
transition-fault (launch-off-capture) test coverage, fault counts and pattern counts.

  python3 collect_dft.py [results/dft]
"""
import glob, os, re, sys

RES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "dft")
VARIANTS = ["original", "winner", "en_cr", "nd_nd", "nd_cr"]


def metrics(d):
    m = {}
    p = os.path.join(d, "metrics.txt")
    if os.path.exists(p):
        for line in open(p):
            f = line.split()
            if len(f) >= 2:
                m[f[0]] = f[-1]
    return m


def atpg(logdir, pattern):
    """(faults, %TCov static, %TCov dynamic, #patterns) from the last matching Modus log."""
    logs = sorted(glob.glob(os.path.join(logdir, pattern)))
    if not logs:
        return None
    t = open(logs[-1], errors="ignore").read()
    g = t[t.rfind("Global Statistics"):]
    st = re.search(r"Total Static\s+(\d+)\s+(\d+)\s+\d+\s+(\d+)\s+(\d+)\s+([\d.]+)", g)
    dy = re.search(r"Total Dynamic\s+(\d+)\s+(\d+)\s+\d+\s+(\d+)\s+(\d+)\s+([\d.]+)", g)
    fp = t[t.rfind("Final Pattern Statistics"):]
    n = sum(int(x) for x in re.findall(r"^\s*(?:Logic|Scan)\s+(\d+)\s*$", fp.split("Test Section Type", 2)[1], re.M)) \
        if "Test Section Type" in fp else None
    return dict(faults=int(st.group(1)), static=float(st.group(5)), dynamic=float(dy.group(5)),
                untested_static=int(st.group(4)), redundant=int(st.group(3)), patterns=n)


print("| S-box | area sync-reset | area scan | Δ area | P sync-reset (mW) | P scan | Δ P | WNS scan (ps) "
      "| faults | stuck-at TCov | stuck-at patterns | transition TCov | transition patterns |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for v in VARIANTS:
    b = metrics(os.path.join(RES, "%s__syncrst__d0.30__p1000" % v))
    s = metrics(os.path.join(RES, "%s__syncrst-scan8__d0.30__p1000" % v))
    if not b or not s:
        continue
    ab, as_ = float(b["syn.design.area"]), float(s["syn.design.area"])
    pb, ps = float(b["syn.power"]) / 1e6, float(s["syn.power"]) / 1e6   # nW -> mW
    logs = os.path.join(RES, "atpg_" + v, "modus_logs")
    sa = atpg(logs, "log_create_logic_tests_*")
    tf = atpg(logs, "log_create_logic_delay_tests_*")
    print("| %s | %.1f | %.1f | %+.1f%% | %.2f | %.2f | %+.1f%% | %s | %s | %s | %s | %s | %s |" % (
        v, ab, as_, 100 * (as_ / ab - 1), pb, ps, 100 * (ps / pb - 1), s.get("syn.timing.setup.wns", "?"),
        sa and sa["faults"], sa and "%.2f%%" % sa["static"], sa and sa["patterns"],
        tf and "%.2f%%" % tf["dynamic"], tf and tf["patterns"]))
