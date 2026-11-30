#!/usr/bin/env python3
"""Run one AES trial through the EECS E6693 course flow (cu-adam, tag adam-flow-da2).

Runs on a cadpc host.  A trial = design (original|winner) x Genus efforts x a set
of place-and-route knobs, plus the floorplan density in project_setup.tcl.

Knobs.  The course scripts set CTS skew, useful skew and routing mode *after* the
`<step>_pre` plug hooks, so a plug cannot change them (checked: a plug
`cts_target_skew 30ps` was overridden by 4_cts.tcl:77).  Those knobs therefore patch
the exact course lines (each pattern must match exactly once) and add a readback
`puts "AES_KNOB ..."` so the log proves the value the tool used.

  tie       insert TIEHI/TIELO cells after placement (course leaves add_tieoffs
            commented out and wires constant pins straight to the supply)
  skewN     CTS target skew N ps (course: 100 ps)
  nousk     useful skew off (course: on in CTS and post-route)
  tdr       timing- and SI-driven routing (course: off)
  export    write the routed netlist, SDF (min/typ/max) and SPEF per RC corner after
            route; harvest keeps them gzipped in the result directory and the run
            directory (routed DB) is kept, for gate-level simulation, STA and power
  cg        Genus clock-gating insertion with the library ICG cells (course: off)
  hmN       hold target slack N ps for post-CTS/post-route hold fixing (course: 0).
            With 0 the final route ECO leaves sub-ps reg2reg hold violations.

  python run_trial.py --design winner --knobs tie+skew30+tdr --density 0.5
"""
import argparse, json, os, re, shutil, socket, subprocess, time

FLOW_REPO, FLOW_TAG = "git@github.com:cu-adam/cu-adam-flow.git", "adam-flow-da2"
TEMPLATE_DESIGN_TAG = "design-salsa20-da2"   # only used for its input/ skeleton
HERE = os.path.dirname(os.path.abspath(__file__))

# Genus (generic, map, opt) efforts of each design's best auto_vlsi trial: baseline MHH,
# winner trial_0016 MHE, runners-up as listed in make_rtl.py VARIANTS.
M, H, E = "medium", "high", "extreme"
EFFORTS = {"original": (M, H, H), "winner": (M, H, E), "en_cr": (M, H, H), "nd_nd": (M, H, H), "nd_cr": (H, H, E)}
# <design>_axi: the same core inside the AXI4-Lite wrapper rtl_ext/aes_axi4l.v (top aes_axi4l,
# clock aclk, reset aresetn), same efforts as the bare core.
# <design>_pipe: fully unrolled AES-128 encryptor rtl_ext/aes128_pipe.v (top aes128_pipe) built
# from the design tree's forward S-box (200 instances).
EFFORTS.update({d + "_axi": EFFORTS[d] for d in ("original", "winner")})
EFFORTS.update({d + "_pipe": EFFORTS[d] for d in ("original", "winner")})

READBACK = 'puts "AES_KNOB %s=[get_db %s]"'

# place_post plug: real tie cells.  connect_global_net -type tiehi (course import)
# must stay: add_tieoffs uses it to find the constant pins.
TIE_PLUG = [
    "set tie_cells {}",
    "foreach pat {TIEHIx1_ASAP7_75t_* TIELOx1_ASAP7_75t_*} {"
    " lappend tie_cells [get_db [lindex [lsort [get_db base_cells $pat]] 0] .name] }",
    "set_db add_tieoffs_cells $tie_cells",
    "add_tieoffs",
    'puts "AES_KNOB tie_cells=$tie_cells inserted=[llength [get_db insts -if {.base_cell.name == TIE*}]]"',
    "place_detail",
]


# route_post plug: routed netlist + SDF for gate-level simulation (course 7_export.tcl
# is never reached: 5_route.tcl exits after route).  Min/typ/max = FF/TT/SS corners.
# Plugs run in a proc scope where $TOPCELL is not visible: take the name from the design.
EXPORT_PLUG = [
    "set aes_top [get_db current_design .name]",
    "write_netlist $iv::OutDir/$aes_top.funct.v",
    "write_sdf -edges check_edge -min_view av_normal_min -typical_view av_normal_typ"
    " -max_view av_normal_max -recompute_delaycal $iv::OutDir/$aes_top.funct.sdf",
    'puts "AES_KNOB export=[file exists $iv::OutDir/$aes_top.funct.sdf]"',
    # SPEF per RC corner, for signoff STA (Tempus / PrimeTime) outside Innovus.
    "foreach rc {RC_BEST RC_TYP RC_WORST} {"
    " write_parasitics -rc_corner $rc -spef_file $iv::OutDir/$aes_top.$rc.spef }",
]


# place_pre plug: right-side padding (in sites) on the pin-dense complex gates, whose M1/M2
# pin access caused the remaining route shorts (original + clock gating).
PAD_CELLS = "AOI322* AOI221* AOI222* OAI322* OAI221* OAI222*"


def PAD_PLUG(n):
    return [
        "set pad_cells {}",
        "foreach pat {%s} { foreach c [get_db base_cells $pat] { lappend pad_cells [get_db $c .name] } }" % PAD_CELLS,
        "foreach c $pad_cells { set_cell_padding -cells $c -right_side %d }" % n,
        'puts "AES_KNOB cell_padding=%d cells=[llength $pad_cells]"' % n,
    ]


def script_patches(knob):
    """knob -> [(script, old line, new text)] applied to the course pnr scripts."""
    if re.fullmatch(r"skew\d+", knob):
        ps = int(knob[4:])
        return [("4_cts.tcl", "set_db cts_target_skew 100ps",
                 "set_db cts_target_skew %dps\n" % ps + READBACK % ("cts_target_skew", "cts_target_skew"))]
    if knob == "nousk":
        return [("4_cts.tcl", "set_db opt_useful_skew true", "set_db opt_useful_skew false"),
                ("4_cts.tcl", "set_db opt_useful_skew_ccopt extreme",
                 "set_db opt_useful_skew_ccopt none\n" + READBACK % ("opt_useful_skew", "opt_useful_skew")),
                ("4_cts.tcl", "set_db opt_useful_skew_post_route true", "set_db opt_useful_skew_post_route false"),
                ("4_cts.tcl", "set_db opt_useful_skew_pre_cts true", "set_db opt_useful_skew_pre_cts false"),
                ("5_route.tcl", "set_db opt_useful_skew true", "set_db opt_useful_skew false")]
    if knob == "tdr":
        return [("5_route.tcl", "set_db route_design_with_timing_driven false",
                 "set_db route_design_with_timing_driven true\n"
                 + READBACK % ("route_design_with_timing_driven", "route_design_with_timing_driven")),
                ("5_route.tcl", "set_db route_design_with_si_driven false", "set_db route_design_with_si_driven true")]
    raise SystemExit("unknown knob " + knob)


def apply_knobs(rundir, spec):
    plugs = {}
    for k in [x for x in spec.split("+") if x and x != "base"]:
        if re.fullmatch(r"hm\d+", k):
            ps = os.path.join(rundir, "input", "project_setup.tcl")
            t, n = re.subn(r"(?m)^set iv::hold_target_slack\s+\S+$",
                           "set iv::hold_target_slack          %.3f" % (int(k[2:]) / 1000.0), open(ps).read())
            assert n == 1, "hold_target_slack not found in project_setup.tcl"
            open(ps, "w").write(t)
            plugs.setdefault("route_post", []).append(READBACK % ("opt_hold_target_slack", "opt_hold_target_slack"))
            continue
        if k == "export":
            plugs.setdefault("route_post", []).extend(["# knob export"] + EXPORT_PLUG)
            continue
        if k == "tie":
            plugs.setdefault("place_post", []).extend(["# knob tie"] + TIE_PLUG)
            continue
        if re.fullmatch(r"pad\d+", k):   # N sites of right-side padding on pin-dense AOI/OAI cells
            plugs.setdefault("place_pre", []).extend(["# knob " + k] + PAD_PLUG(int(k[3:])))
            continue
        if k == "cg":   # Genus clock-gating insertion (course 1_elaborate.tcl turns it off)
            el = os.path.join(rundir, "syn", "scripts", "1_elaborate.tcl")
            t = open(el).read()
            old = "set_db lp_insert_clock_gating false"
            assert t.count(old) == 1, "lp_insert_clock_gating line not found"
            open(el, "w").write(t.replace(old, "# AES knob cg: " + old + "\nset_db lp_insert_clock_gating true\n"
                                          'puts "AES_KNOB lp_insert_clock_gating=[get_db lp_insert_clock_gating]"'))
            plugs.setdefault("route_post", []).append(
                'puts "AES_KNOB icg_cells=[llength [get_db insts -if {.base_cell.name == ICG*}]]"')
            continue
        for script, old, new in script_patches(k):
            path = os.path.join(rundir, "pnr", "scripts", script)
            lines = open(path).read().split("\n")
            hits = [i for i, l in enumerate(lines) if l.strip() == old]
            assert len(hits) == 1, "%s: %r matched %d lines" % (script, old, len(hits))
            lines[hits[0]] = "# AES knob %s: %s\n%s" % (k, old, new)
            open(path, "w").write("\n".join(lines))
    return plugs


def sh(cmd, cwd=None, log=None):
    print("+ " + cmd, flush=True)
    out = open(log, "a") if log else None
    r = subprocess.run(["bash", "-c", cmd], cwd=cwd, stdout=out, stderr=subprocess.STDOUT if out else None)
    if out:
        out.close()
    return r.returncode


def setup(rundir, design, knobs, density, period):
    if os.path.exists(rundir):
        shutil.rmtree(rundir)
    assert sh("git clone -q -c advice.detachedHead=false --single-branch --branch %s %s %s"
              % (FLOW_TAG, FLOW_REPO, rundir)) == 0
    assert sh("git submodule update --init --recursive --remote -q", cwd=rundir) == 0
    inp = os.path.join(rundir, "input")
    assert sh("git fetch -q --tags && git -c advice.detachedHead=false checkout -q %s" % TEMPLATE_DESIGN_TAG, cwd=inp) == 0

    # RTL + SDC (the course reads SDC/$TOPCELL.sdc)
    axi, pipe = design.endswith("_axi"), design.endswith("_pipe")
    base, top = (design[:-4], "aes_axi4l") if axi else (design[:-5], "aes128_pipe") if pipe else (design, "aes")
    rtl = os.path.join(inp, "RTL")
    shutil.rmtree(rtl)
    shutil.copytree(os.path.join(HERE, "rtl", base), rtl)
    files = open(os.path.join(rtl, "filelist.txt")).read().split()
    if axi:
        shutil.copy(os.path.join(HERE, "rtl_ext", "aes_axi4l.v"), rtl)
        files.append("aes_axi4l.v")
    if pipe:   # forward S-box sources only, plus the pipeline
        files = [f for f in files if f == "aes_sbox.v" or f.startswith("av_explorer")] + ["aes128_pipe.v"]
        shutil.copy(os.path.join(HERE, "rtl_ext", "aes128_pipe.v"), rtl)
    for f in os.listdir(os.path.join(inp, "SDC")):
        if f.endswith(".sdc"):
            os.remove(os.path.join(inp, "SDC", f))
    sdc = open(os.path.join(HERE, "design", "aes.sdc")).read()
    if axi:
        assert sdc.count("[get_ports reset_n]") == 1
        sdc = sdc.replace("[get_ports reset_n]", "[get_ports {aresetn core_rst_n}]")
    open(os.path.join(inp, "SDC", top + ".sdc"), "w").write(sdc)

    # project_setup.tcl: same file as salsa20, with top/RTL/clock/efforts/density changed
    ps = os.path.join(inp, "project_setup.tcl")
    t = open(ps).read()
    gen, mapp, opt = EFFORTS[design]
    subs = [(r"(?m)^set TOPCELL\s+\S+", "set TOPCELL " + top),
            (r"(?m)^set clk_name\s+.*$", 'set clk_name "%s"' % ("aclk" if axi else "clk")),
            (r"(?m)^set gn::VERILOG_LIST .*$", "set gn::VERILOG_LIST [list %s]" % " ".join(files)),
            (r"(?m)^set clk_period\s+\S+", "set clk_period %d" % period),
            (r"(?m)^set vars\(fp,density\)\s+\S+", "set vars(fp,density) %.2f" % density),
            (r"(?m)^set gn::GEN_EFFORT\s+\S+", "set gn::GEN_EFFORT " + gen),
            (r"(?m)^set gn::MAP_EFFORT\s+\S+", "set gn::MAP_EFFORT " + mapp),
            (r"(?m)^set gn::OPT_EFFORT\s+\S+", "set gn::OPT_EFFORT " + opt)]
    for pat, rep in subs:
        t, n = re.subn(pat, rep, t)
        assert n == 1, pat
    open(ps, "w").write(t)

    # SystemVerilog sources (Canright packages): the course elaborate step reads plain Verilog.
    if any(f.endswith(".sv") for f in files):
        el = os.path.join(rundir, "syn", "scripts", "1_elaborate.tcl")
        t = open(el).read()
        assert t.count("read_hdl $gn::VERILOG_LIST") == 1
        open(el, "w").write(t.replace("read_hdl $gn::VERILOG_LIST", "read_hdl -sv $gn::VERILOG_LIST"))

    # Knobs: course-script patches + Innovus plugs
    pdir = os.path.join(inp, "plugs", "innovus")
    os.makedirs(pdir, exist_ok=True)
    for step, lines in apply_knobs(rundir, knobs).items():
        with open(os.path.join(pdir, "aes.%s.tcl" % step), "w") as f:
            f.write("# aes_pnr knobs: %s\n" % knobs + "\n".join(lines) + "\n")


def harvest(rundir, resdir, info):
    """Few files per trial (home is near its inode quota): metrics + one archive.
    trial_info.json is written last; the batch scheduler treats it as 'done'."""
    os.makedirs(resdir, exist_ok=True)
    for f in ["metrics/metrics.csv", "metrics/metrics.txt"]:
        p = os.path.join(rundir, f)
        if os.path.exists(p):
            shutil.copy(p, resdir)
    keep = [p for p in ["run_make.log", "metrics/metrics_all.txt", "input/project_setup.tcl",
                        "input/plugs/innovus", "pnr/scripts", "pnr/report", "syn/report"]
            if os.path.exists(os.path.join(rundir, p))]
    out = os.path.join(rundir, "pnr", "output")   # knob export: <top>.funct.v/.sdf, <top>.RC_*.spef
    for f in sorted(os.listdir(out)) if os.path.isdir(out) else []:
        if re.search(r"\.(funct\.v|funct\.sdf|RC_\w+\.spef)$", f):
            sh("gzip -c %s > %s" % (os.path.join(out, f), os.path.join(resdir, f + ".gz")))
    if keep:
        sh("tar czf %s %s" % (os.path.join(resdir, "artifacts.tar.gz"), " ".join(keep)), cwd=rundir)
    tmp = os.path.join(resdir, "trial_info.json.tmp")
    json.dump(info, open(tmp, "w"), indent=2)
    os.replace(tmp, os.path.join(resdir, "trial_info.json"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True, choices=EFFORTS)
    ap.add_argument("--knobs", default="base")
    ap.add_argument("--density", type=float, default=0.30)
    ap.add_argument("--period", type=int, default=1000)
    ap.add_argument("--stop", default="route", choices=["syn", "cts", "route"])
    ap.add_argument("--trial_root", default="/workdir/kl3755/aes_pnr/trials")
    ap.add_argument("--result_root", default=os.path.join(HERE, "results"))
    ap.add_argument("--setup_only", action="store_true")
    ap.add_argument("--fake", type=int, default=0, help="scheduler dry run: sleep N s, write synthetic metrics")
    a = ap.parse_args()
    name = "%s__%s__d%.2f__p%d" % (a.design, a.knobs.replace("+", "-"), a.density, a.period)
    rundir = os.path.join(a.trial_root, name)
    if a.fake:
        return fake_trial(a, name)
    os.makedirs(a.trial_root, exist_ok=True)
    setup(rundir, a.design, a.knobs, a.density, a.period)
    if a.setup_only:
        return
    t0 = time.time()
    target = "run_syn" if a.stop == "syn" else "run_pnr-%s" % a.stop
    rc = sh(". ./set_paths.sh && make %s" % target, cwd=rundir, log=os.path.join(rundir, "run_make.log"))
    info = dict(name=name, design=a.design, knobs=a.knobs, density=a.density, period=a.period, stop=a.stop,
                rc=rc, wall_s=round(time.time() - t0), host=socket.gethostname(), rundir=rundir)
    harvest(rundir, os.path.join(a.result_root, name), info)
    print(json.dumps(info))
    # Keep synthesis-only runs (netlist for LEC) and export runs (routed DB for STA/power).
    if rc == 0 and a.stop != "syn" and "export" not in a.knobs.split("+"):
        shutil.rmtree(rundir, ignore_errors=True)


def fake_trial(a, name):
    """Synthetic response surface for testing the scheduler without EDA tools."""
    import random
    time.sleep(a.fake)
    k = set(a.knobs.split("+"))
    sk = next((int(x[4:]) for x in k if x.startswith("skew")), 100)
    wns = 0.02 - 0.0004 * sk + 0.015 * ("nousk" not in k) + 0.005 * ("tdr" in k) - 0.08 * max(0, a.density - 0.5)
    drc = 0 if a.density <= 0.6 else 40
    area = 40000 * (1 + 0.05 * ("nousk" not in k)) + random.gauss(0, 200)
    resdir = os.path.join(a.result_root, name)
    os.makedirs(resdir, exist_ok=True)
    with open(os.path.join(resdir, "metrics.txt"), "w") as f:
        for key, v in [("syn.design.area", 2053), ("route.timing.setup.wns", wns), ("route.timing.setup.tns", min(0, wns)),
                       ("route.timing.hold.wns", 0.0), ("route.design.area", area), ("route.route.drc", drc),
                       ("route.check.drc", drc), ("route.power", 8.0)]:
            f.write("%-40s %s\n" % (key, v))
    json.dump(dict(name=name, design=a.design, knobs=a.knobs, density=a.density, period=a.period, stop=a.stop,
                   rc=0, wall_s=a.fake, host=socket.gethostname(), rundir="fake"),
              open(os.path.join(resdir, "trial_info.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
