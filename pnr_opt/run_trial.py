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
  syncrst   rewrite every `always @(posedge clk or negedge reset_n)` to a synchronous
            reset.  ASAP7 has no scan flop with an asynchronous reset, so this is the
            scan-ready baseline that the scan knob's cost is measured against.
  scanN     muxed-scan insertion in Genus with N chains (needs syncrst): the SDFH scan
            flops get a liberty test_cell in a rundir-local copy of the SEQ libraries
            (the ASAP7 liberty has none), flops are mapped to scan cells, chains are
            stitched after syn_opt, and Modus ATPG inputs are written to syn/output/modus.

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
EFFORTS.update({d + "_pipe": EFFORTS[d] for d in ("original", "winner", "en_cr", "nd_nd", "nd_cr")})
# <design>_jtag: the AXI4-Lite wrapper plus debug monitor, JTAG TAP/access port, APB arbiter and
# cross-trigger (rtl_ext/aes_axi4l_jtag.v, top aes_axi4l_jtag): two asynchronous clocks, aclk 1 GHz
# and tck 50 MHz, constrained by mclk/aes_axi4l_jtag.sdc (crossings bounded by set_max_delay).
EFFORTS.update({d + "_jtag": EFFORTS[d] for d in ("original", "winner")})
JTAG_EXT = ["aes_axi4l.v", "aes_dbg_mon.v", "aes_jtag_dap.v", "aes_apb_arb.v", "aes_cti.v", "aes_axi4l_jtag.v"]

# Synchronizer flops (*sync_reg*: CDC toggles, CTI input, reset synchronizers) stay plain flop
# pairs: dont_touch after elaboration in Genus and before placement in Innovus (no sizing, cloning
# or logic between the stages).  The Innovus readback counts them.
SYNC_GENUS_PLUG = [   # unmapped after elaboration: set_dont_touch, not the .dont_touch attribute
    "set aes_syncs [get_cells -hierarchical -filter {is_sequential == true} *sync_reg*]",
    "set_dont_touch $aes_syncs",
    'puts "AES_KNOB sync_dont_touch_genus=[sizeof_collection $aes_syncs]"',
]
SYNC_INNOVUS_PLUG = [
    "set aes_syncs [get_db insts -if {.name == *sync_reg*}]",
    "foreach i $aes_syncs { set_dont_touch [get_db $i .name] true }",
    'puts "AES_KNOB sync_dont_touch=[llength $aes_syncs] [lsort [get_db $aes_syncs .name]]"',
]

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


PDK_DIGITAL = os.environ.get("PDK_DIGITAL", "/courses/ee6693/tech/asap7/asap7sc7p5t_28")
COURSE_LIBS = 'set gn::NLDMLIB\t\t"[glob $PDK_DIGITAL/LIB/NLDM/*VT_SS*]"'

# Liberty test_cell for the positive-edge scan flops SDFHx*: the non-scan function written exactly
# as the DFFHQN cells write it (state IQN, next_state "!D", QN = IQN), so Genus matches DFFHQN ->
# SDFH; SI/SE are the scan pins and QN carries the inverted scan data.
TEST_CELL = """    test_cell () {
      pin (D) { direction : input; }
      pin (CLK) { direction : input; }
      pin (SI) { direction : input; signal_type : test_scan_in; }
      pin (SE) { direction : input; signal_type : test_scan_enable; }
      ff (IQN, IQNN) { clocked_on : "CLK"; next_state : "!D"; }
      pin (QN) { direction : output; function : "IQN"; signal_type : test_scan_out_inverted; }
    }
"""


def write_scan_libs(dst):
    """Copies of the SS SEQ libraries with a test_cell in every SDFHx* cell."""
    import glob, gzip
    os.makedirs(dst, exist_ok=True)
    srcs = sorted(glob.glob(os.path.join(PDK_DIGITAL, "LIB", "NLDM", "*SEQ_*VT_SS*")))
    assert srcs, "no SEQ SS libraries under " + PDK_DIGITAL
    for src in srcs:
        t, n = re.subn(r"(?m)^(\s*cell \(SDFHx\d+_ASAP7_75t_\w+\) \{\n)", lambda m: m.group(1) + TEST_CELL,
                       gzip.open(src, "rt").read())
        assert n >= 4, "%s: %d SDFH cells" % (src, n)
        with gzip.open(os.path.join(dst, os.path.basename(src)), "wt") as f:
            f.write(t)


def SCAN_MAP_PLUG():   # Genus syn_map_pre: map DFT-clean flops to scan cells
    return [
        "set_db dft_scan_style muxed_scan",
        "set_db dft_prefix DFT_",
        "define_shift_enable -name SE -active high -create_port scan_en",
        "define_test_clock -name scan_clk -period 20000 clk",
        "check_dft_rules > $::gn::reportDir/dft_rules_premap.rpt",
        "set_db [current_design] .dft_scan_map_mode tdrc_pass",
        "set_db [current_design] .dft_connect_shift_enable_during_mapping tie_off",
        "set_db [current_design] .dft_connect_scan_data_pins_during_mapping loopback",
        'puts "AES_KNOB dft_scan_map_mode=[get_db [current_design] .dft_scan_map_mode]"',
    ]


def SCAN_STITCH_PLUG(n):   # Genus syn_opt_post: stitch N chains, re-optimize, write ATPG inputs
    vlibs = " ".join(os.path.join(PDK_DIGITAL, "Verilog", "asap7sc7p5t_%s_%s_TT_*.v" % (g, vt))
                     for g in ("AO", "INVBUF", "OA", "SEQ", "SIMPLE") for vt in ("LVT", "RVT", "SLVT"))
    return [
        "set_db [current_design] .dft_min_number_of_scan_chains %d" % n,
        "connect_scan_chains -auto_create_chains",
        "syn_opt -incremental",
        "report_scan_chains > $::gn::reportDir/dft_chains.rpt",
        "report_scan_registers > $::gn::reportDir/dft_registers.rpt",
        "check_dft_rules > $::gn::reportDir/dft_rules_final.rpt",
        "set aes_top [get_db current_design .name]",
        "write_scandef > $::gn::OutDir/$aes_top.scandef",
        "set aes_vlibs {}",
        "foreach p {%s} { set aes_vlibs [concat $aes_vlibs [glob $p]] }" % vlibs,
        "write_dft_atpg -library $aes_vlibs -directory $::gn::OutDir/modus",
        # chain count and lengths: report_scan_chains (dft_chains.rpt)
        'puts "AES_KNOB scan_flops=[llength [get_db insts -if {.base_cell.name == SDFH*}]]'
        ' flops=[llength [get_db insts -if {.base_cell.is_flop}]]"',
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
    if knob == "noreorder":   # place_global_reorder_scan off (in these runs Innovus's reorder changed nothing even when on)
        return [("3_place.tcl", "set_db place_global_reorder_scan 1",
                 "set_db place_global_reorder_scan 0\n" + READBACK % ("place_global_reorder_scan", "place_global_reorder_scan"))]
    if knob == "tdr":
        return [("5_route.tcl", "set_db route_design_with_timing_driven false",
                 "set_db route_design_with_timing_driven true\n"
                 + READBACK % ("route_design_with_timing_driven", "route_design_with_timing_driven")),
                ("5_route.tcl", "set_db route_design_with_si_driven false", "set_db route_design_with_si_driven true")]
    raise SystemExit("unknown knob " + knob)


def apply_knobs(rundir, spec):
    """Returns {"innovus.<step>" | "genus.<step>": [plug lines]}."""
    plugs = {}
    knobs = [x for x in spec.split("+") if x and x != "base"]
    for k in knobs:
        if k == "syncrst":
            rtl, hits = os.path.join(rundir, "input", "RTL"), 0
            for f in sorted(os.listdir(rtl)):
                if f.endswith((".v", ".sv")):
                    p = os.path.join(rtl, f)
                    t, n = re.subn(r"always\s*@\s*\(\s*posedge\s+(\w+)\s+or\s+negedge\s+\w+\s*\)",
                                   r"always @ (posedge \1)", open(p).read())
                    hits += n
                    open(p, "w").write(t)
            assert hits > 0, "syncrst: no async-reset always blocks found"
            plugs.setdefault("genus.syn_opt_post", []).append('puts "AES_KNOB syncrst_blocks=%d"' % hits)
            continue
        if re.fullmatch(r"scan\d+", k):
            assert "syncrst" in knobs, "scan needs syncrst (ASAP7 has no async-reset scan flop)"
            write_scan_libs(os.path.join(rundir, "tech", "dftlib"))
            ts = os.path.join(rundir, "tech", "tech_setup.tcl")
            t = open(ts).read()
            assert t.count(COURSE_LIBS) == 1, "tech_setup.tcl NLDMLIB line not found"
            open(ts, "w").write(t.replace(COURSE_LIBS, "# AES knob scan: " + COURSE_LIBS + "\n"
                                          "set gn::NLDMLIB [concat [lsearch -all -inline -not [glob $PDK_DIGITAL/LIB/NLDM/*VT_SS*] *SEQ_*]"
                                          " [glob %s/*.lib.gz]]" % os.path.join(rundir, "tech", "dftlib")))
            plugs.setdefault("genus.syn_map_pre", []).extend(["# knob " + k] + SCAN_MAP_PLUG())
            plugs.setdefault("genus.syn_opt_post", []).extend(["# knob " + k] + SCAN_STITCH_PLUG(int(k[4:])))
            # P&R: the course 3_place.tcl sets place_global_reorder_scan, which needs the scan DEF
            plugs.setdefault("place_pre", []).extend([
                "# knob %s: scan DEF from Genus, for place_global_reorder_scan" % k,
                "read_def ../../syn/output/[get_db current_design .name].scandef",
                "report_scan_chain > ../report/scan_chains_preplace.rpt"])
            plugs.setdefault("route_post", []).append("report_scan_chain > ../report/scan_chains_route.rpt")
            continue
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


def setup(rundir, design, knobs, density, period, efforts=None):
    if os.path.exists(rundir):
        shutil.rmtree(rundir)
    assert sh("git clone -q -c advice.detachedHead=false --single-branch --branch %s %s %s"
              % (FLOW_TAG, FLOW_REPO, rundir)) == 0
    assert sh("git submodule update --init --recursive --remote -q", cwd=rundir) == 0
    inp = os.path.join(rundir, "input")
    assert sh("git fetch -q --tags && git -c advice.detachedHead=false checkout -q %s" % TEMPLATE_DESIGN_TAG, cwd=inp) == 0

    # RTL + SDC (the course reads SDC/$TOPCELL.sdc)
    axi, pipe, jtag = design.endswith("_axi"), design.endswith("_pipe"), design.endswith("_jtag")
    base, top = ((design[:-4], "aes_axi4l") if axi else (design[:-5], "aes128_pipe") if pipe
                 else (design[:-5], "aes_axi4l_jtag") if jtag else (design, "aes"))
    rtl = os.path.join(inp, "RTL")
    shutil.rmtree(rtl)
    shutil.copytree(os.path.join(HERE, "rtl", base), rtl)
    files = open(os.path.join(rtl, "filelist.txt")).read().split()
    if axi:
        shutil.copy(os.path.join(HERE, "rtl_ext", "aes_axi4l.v"), rtl)
        files.append("aes_axi4l.v")
    if pipe:   # forward S-box sources only, plus the pipeline
        files = [f for f in files if f == "aes_sbox.v" or f.startswith(("av_explorer", "av_forward"))] + ["aes128_pipe.v"]
        shutil.copy(os.path.join(HERE, "rtl_ext", "aes128_pipe.v"), rtl)
    if jtag:
        for f in JTAG_EXT:
            shutil.copy(os.path.join(HERE, "rtl_ext", f), rtl)
        files += JTAG_EXT
    for f in os.listdir(os.path.join(inp, "SDC")):
        if f.endswith(".sdc"):
            os.remove(os.path.join(inp, "SDC", f))
    sdc = open(os.path.join(HERE, "design", "aes.sdc")).read()
    if axi:
        assert sdc.count("[get_ports reset_n]") == 1
        sdc = sdc.replace("[get_ports reset_n]", "[get_ports {aresetn core_rst_n}]")
    if jtag:   # the two-clock SDC of the standalone flow, in the course's ps/fF units
        sdc = ("# from pnr_opt/mclk/aes_axi4l_jtag.sdc\nset_asap7_units\n"
               + open(os.path.join(HERE, "mclk", "aes_axi4l_jtag.sdc")).read())
    open(os.path.join(inp, "SDC", top + ".sdc"), "w").write(sdc)

    # project_setup.tcl: same file as salsa20, with top/RTL/clock/efforts/density changed
    ps = os.path.join(inp, "project_setup.tcl")
    t = open(ps).read()
    gen, mapp, opt = efforts or EFFORTS[design]
    subs = [(r"(?m)^set TOPCELL\s+\S+", "set TOPCELL " + top),
            (r"(?m)^set clk_name\s+.*$", 'set clk_name "%s"' % ("aclk" if axi or jtag else "clk")),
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

    # Knobs: course-script patches + Innovus and Genus plugs (<top>.<step>.tcl)
    pdir = os.path.join(inp, "plugs", "innovus")
    os.makedirs(pdir, exist_ok=True)
    plugs = apply_knobs(rundir, knobs)
    if jtag:
        plugs.setdefault("genus.elab_post", []).extend(["# synchronizers"] + SYNC_GENUS_PLUG)
        plugs.setdefault("place_pre", []).extend(["# synchronizers"] + SYNC_INNOVUS_PLUG)
    for step, lines in plugs.items():
        if step.startswith("genus."):
            gdir = os.path.join(inp, "plugs", "genus")
            os.makedirs(gdir, exist_ok=True)
            path = os.path.join(gdir, "%s.%s.tcl" % (top, step[6:]))
        else:
            # the course sources $iv::PLUG_DIR/$TOPCELL.<step>.tcl: named after the top, or the plug
            # is silently skipped (it was, before this fix, for the _axi and _pipe tops)
            path = os.path.join(pdir, "%s.%s.tcl" % (top, step))
        with open(path, "w") as f:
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
                        "input/plugs/innovus", "input/plugs/genus", "pnr/scripts", "pnr/report", "syn/report",
                        "syn/output/modus/logs", "syn/output/modus/coverage.rpt"]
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


def read_metric(rundir, key):
    """Value of one course-flow metric (metrics/metrics.txt), or None."""
    try:
        for line in open(os.path.join(rundir, "metrics", "metrics.txt")):
            p = line.split()
            if len(p) >= 2 and p[0] == key:
                return float(p[-1])
    except (OSError, ValueError):
        pass
    return None


# Activity-based power of the routed DB, in its own Innovus session so the flow's reports and
# metrics stay as they were.  The SAIF comes from a gate-level run of the synthesized netlist
# (power/run_glitch.sh): flops, ports and synthesis nets keep their names through P&R; Innovus
# propagates activity to the nets P&R added (buffers, clock tree).
ACT_TCL = """source ../../input/project_setup.tcl
source ../../code/tcl/adam_flow_procs.tcl
set_asap7_units
read_db ../output/dbs/route.db
set_db power_handle_glitch true
foreach tag {sdf zero} {
    read_activity_file -reset -format SAIF -scope tb_top/dut ../../input/act_$tag.saif
    eval_legacy "set_power_analysis_mode -analysis_view av_normal_typ"
    report_power -out_file ../report/aes_power_act_${tag}_typ.rpt
}
puts "AES_ACT done"
exit
"""


def activity_power(rundir, saif_dir, log):
    """TT power (mW) with simulated activity: with delays (functional + glitches) and zero delay."""
    out = {}
    for tag in ("sdf", "zero"):
        sh("gzip -dc %s > %s" % (os.path.join(os.path.expanduser(saif_dir), tag + ".saif.gz"),
                                 os.path.join(rundir, "input", "act_%s.saif" % tag)))
    work = os.path.join(rundir, "pnr", "work")
    open(os.path.join(work, "aes_act.tcl"), "w").write(ACT_TCL)
    sh(". ../../set_paths.sh > /dev/null && innovus -stylus -no_gui -files aes_act.tcl -log aes_act.log",
       cwd=work, log=log)
    for tag in ("sdf", "zero"):
        try:
            txt = open(os.path.join(rundir, "pnr", "report", "aes_power_act_%s_typ.rpt" % tag)).read()
            parts = [float(re.search(r"Total %s Power:\s+([\d.eE+-]+)" % k, txt).group(1))
                     for k in ("Internal", "Switching", "Leakage")]
            out["power_act_%s" % tag] = round(sum(parts), 6)
        except (OSError, AttributeError, ValueError):
            out["power_act_%s" % tag] = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True, choices=EFFORTS)
    ap.add_argument("--knobs", default="base")
    ap.add_argument("--density", type=float, default=0.30)
    ap.add_argument("--period", type=int, default=1000)
    ap.add_argument("--stop", default="route", choices=["syn", "cts", "route"])
    ap.add_argument("--efforts", help="Genus generic/map/opt efforts as 3 letters M/H/E (default: the design's"
                    " best recipe from the area search); added to the trial name")
    ap.add_argument("--trial_root", default="/workdir/kl3755/aes_pnr/trials")
    ap.add_argument("--result_root", default=os.path.join(HERE, "results"))
    ap.add_argument("--setup_only", action="store_true")
    ap.add_argument("--fake", type=int, default=0, help="scheduler dry run: sleep N s, write synthetic metrics")
    ap.add_argument("--cts_gate", type=float, help="stop after CTS if the CTS hold WNS (ps) is below this")
    ap.add_argument("--act_saif", help="dir with sdf.saif.gz / zero.saif.gz of a gate-level run of the synthesized"
                    " netlist: after route, report TT power with that switching activity")
    a = ap.parse_args()
    name = "%s__%s__d%.2f__p%d" % (a.design, a.knobs.replace("+", "-"), a.density, a.period)
    eff = None
    if a.efforts:
        assert re.fullmatch(r"[MH][MH][MHE]", a.efforts), "efforts: generic M|H, map M|H, opt M|H|E"
        eff = tuple({"M": M, "H": H, "E": E}[c] for c in a.efforts)
        name += "__e" + a.efforts
    rundir = os.path.join(a.trial_root, name)
    if a.fake:
        return fake_trial(a, name)
    os.makedirs(a.trial_root, exist_ok=True)
    setup(rundir, a.design, a.knobs, a.density, a.period, eff)
    if a.setup_only:
        return
    t0 = time.time()
    log = os.path.join(rundir, "run_make.log")
    extra, stopped = {}, None
    if a.cts_gate is not None and a.stop == "route":
        # Stop-after-CTS rule: run to CTS, then route only if the CTS hold WNS clears the gate.
        rc = sh(". ./set_paths.sh && make run_pnr-cts", cwd=rundir, log=log)
        hold = read_metric(rundir, "cts.timing.hold.wns")
        extra["cts_hold_ps"] = None if hold is None else round(hold * 1000, 1)
        if rc == 0 and (hold is None or hold * 1000 < a.cts_gate):
            stopped = "cts"
        elif rc == 0:   # CTS left its make stamp (pnr/make/cts), so this runs only the route step
            rc = sh(". ./set_paths.sh && make run_pnr-route", cwd=rundir, log=log)
    else:
        target = "run_syn" if a.stop == "syn" else "run_pnr-%s" % a.stop
        rc = sh(". ./set_paths.sh && make %s" % target, cwd=rundir, log=log)
    if a.act_saif and rc == 0 and stopped is None and a.stop == "route":
        extra.update(activity_power(rundir, a.act_saif, log))
    info = dict(name=name, design=a.design, knobs=a.knobs, density=a.density, period=a.period, stop=a.stop,
                rc=rc, wall_s=round(time.time() - t0), host=socket.gethostname(), rundir=rundir,
                stopped=stopped, **extra)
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
    cts_hold = -0.002 * ("hm5" not in k and "hm10" not in k) - 0.04 * max(0, a.density - 0.6)
    stopped = "cts" if a.cts_gate is not None and cts_hold * 1000 < a.cts_gate else None
    power = 8.5 + 0.6 * next(i for i, d in enumerate(["original", "winner", "en_cr", "nd_nd", "nd_cr"]) if a.design.startswith(d)) \
        + 0.004 * (100 - sk) + random.gauss(0, 0.1)
    resdir = os.path.join(a.result_root, name)
    os.makedirs(resdir, exist_ok=True)
    rows = [("syn.design.area", 2053), ("cts.timing.hold.wns", cts_hold)]
    if not stopped:
        rows += [("route.timing.setup.wns", wns), ("route.timing.setup.tns", min(0, wns)),
                 ("route.timing.hold.wns", 0.0), ("route.design.area", area), ("route.route.drc", drc),
                 ("route.check.drc", drc), ("route.power", 8.0)]
    with open(os.path.join(resdir, "metrics.txt"), "w") as f:
        for key, v in rows:
            f.write("%-40s %s\n" % (key, v))
    json.dump(dict(name=name, design=a.design, knobs=a.knobs, density=a.density, period=a.period, stop=a.stop,
                   rc=0, wall_s=a.fake // (2 if stopped else 1), host=socket.gethostname(), rundir="fake",
                   stopped=stopped, cts_hold_ps=round(cts_hold * 1000, 1),
                   power_act_sdf=None if stopped or not a.act_saif else round(power, 4)),
              open(os.path.join(resdir, "trial_info.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
