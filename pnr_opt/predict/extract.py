#!/usr/bin/env python3
"""Pull per-endpoint timing and run metadata out of the P&R trial archives.

Each trial archive (results/<study>/<trial>/artifacts.tar.gz, written by
run_trial.py) keeps the Innovus timing reports of every stage. This writes
  labels.tsv.gz  trial, report, rank, endpoint, slack_ps for the placement
                 (50 worst), CTS (all endpoints) and final route (1000 worst)
                 setup and hold reports
  runs.tsv       one row per trial: design, knobs, density, metrics and the
                 time each stage finished (from the report timestamps)

usage: extract.py <results_dir> <out_dir> <study> [<study> ...]"""
import gzip, io, json, os, re, sys, tarfile

res, out = sys.argv[1], sys.argv[2]
studies = sys.argv[3:]
os.makedirs(out, exist_ok=True)
path_re = re.compile(r"^Path (\d+): (MET|VIOLATED) \(([-\d.]+) ps\) (Setup|Hold) Check with Pin (\S+)")
REPORTS = {
    "route_setup": "pnr/report/route.time_design.rpt/route_final_all.tarpt.gz",
    "route_hold": "pnr/report/route.time_design.rpt/route_final_all_hold.tarpt.gz",
    "cts_setup": "pnr/report/cts.time_design.rpt/postCTS_all.tarpt.gz",
    "cts_hold": "pnr/report/cts.time_design.rpt/postCTS_all_hold.tarpt.gz",
    "place_setup": "pnr/report/place.time_design.rpt/preCTS_all.tarpt.gz",
}

# A report that each stage writes when it finishes; its mtime is the stage end.
STAGE_MARKERS = {
    "syn": "syn/report/syn_postopt.timing.rpt",
    "place": "pnr/report/place.time_design.rpt/preCTS.summary.gz",
    "cts": "pnr/report/cts.time_design.rpt/postCTS.summary.gz",
    "route": "pnr/report/route.time_design.rpt/route_final.summary.gz",
}


def endpoint(pin):
    # "a/b_reg[3]/CLK->D" -> "a/b_reg[3]/D" ; ports have no "->"
    if "->" in pin:
        inst_clk, dpin = pin.split("->")
        return inst_clk.rsplit("/", 1)[0] + "/" + dpin
    return pin

lab = gzip.open(os.path.join(out, "labels.tsv.gz"), "wt")
lab.write("trial\treport\trank\tendpoint\tslack_ps\n")
runs = open(os.path.join(out, "runs.tsv"), "w")
keys = None
for st in studies:
    for t in sorted(os.listdir(os.path.join(res, st))):
        d = os.path.join(res, st, t)
        info = json.load(open(os.path.join(d, "trial_info.json")))
        if info.get("rc") != 0:
            continue
        m = {}
        for line in open(os.path.join(d, "metrics.txt")):
            p = line.split()
            if len(p) == 2:
                m[p[0]] = p[1]
        stage_end = {}
        with tarfile.open(os.path.join(d, "artifacts.tar.gz")) as tf:
            members = {mi.name: mi for mi in tf.getmembers()}
            names = set(members)
            for stage, path in STAGE_MARKERS.items():
                if path in members:
                    stage_end[stage] = members[path].mtime
            for rep, path in REPORTS.items():
                if path not in names:
                    continue
                txt = gzip.decompress(tf.extractfile(path).read()).decode()
                for line in txt.splitlines():
                    mm = path_re.match(line)
                    if mm:
                        lab.write(f"{t}\t{rep}\t{mm.group(1)}\t{endpoint(mm.group(5))}\t{mm.group(3)}\n")
        row = {"trial": t, "study": st, "design": info["design"], "knobs": info["knobs"],
               "density": info["density"], "wall_s": info.get("wall_s", "")}
        for k in ("syn.design.area", "route.timing.setup.wns", "route.timing.setup.feps", "route.timing.hold.wns",
                  "route.timing.hold.feps", "route.design.area", "route.route.wirelength", "route.power",
                  "route.route.drc", "place.timing.setup.wns", "cts.timing.setup.wns", "cts.timing.hold.wns"):
            row[k] = m.get(k, "")
        # seconds from trial start (end of route minus wall time) to the end of each stage
        if "route" in stage_end and info.get("wall_s"):
            start = stage_end["route"] - info["wall_s"]
            for stage in STAGE_MARKERS:
                row[f"t_{stage}_s"] = stage_end[stage] - start if stage in stage_end else ""
        else:
            for stage in STAGE_MARKERS:
                row[f"t_{stage}_s"] = ""
        if keys is None:
            keys = list(row)
            runs.write("\t".join(keys) + "\n")
        runs.write("\t".join(str(row[k]) for k in keys) + "\n")
lab.close()
runs.close()
