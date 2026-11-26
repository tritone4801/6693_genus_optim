#!/usr/bin/env python3
"""Wall-clock scaling of the batch scheduler versus worker count.

Running the real study at 1, 2, 4, ... workers would take days of cluster time, so
this replays the scheduler as a discrete-event simulation driven by *measured*
Innovus trial durations (start -> done in studies/*/events.csv):

  * async   : the real scheduler. A finished trial is noticed at the next poll
              (every --poll s) and its slot is refilled at once.
  * sync    : batch-synchronous baseline. A new batch of W starts only after the
              whole previous batch has finished.

Durations are bootstrap-resampled (--reps runs per point). The measured wall time
of a real study is printed next to the simulated value for the same (N, W) to check
the model.

  python3 replay.py --trials 24 --workers 1,2,4,6,8,12,24
"""
import argparse, csv, glob, math, os, random, statistics

HERE = os.path.dirname(os.path.abspath(__file__))


def measured(pattern):
    """(durations in s, {study: (n_done, workers, wall_s)}) from events.csv files."""
    durs, studies = [], {}
    for f in sorted(glob.glob(os.path.join(HERE, "studies", pattern, "events.csv"))):
        start, first, last, n, workers = {}, None, None, 0, 0
        for r in csv.DictReader(open(f)):
            t = float(r["t"])
            first = t if first is None else min(first, t)
            workers = max(workers, int(r["workers"] or 0))
            if r["event"] == "start":
                start[r["trial"]] = t
            elif r["event"].startswith("done rc=0") and r["trial"] in start:
                durs.append(t - start[r["trial"]])
                last, n = t, n + 1
        if n:
            studies[os.path.basename(os.path.dirname(f))] = (n, workers, last - first)
    return durs, studies


def poll_ceil(t, poll):
    return math.ceil(t / poll) * poll if poll else t


def sim_async(d, w, poll):
    free = [0.0] * w                       # time each worker slot becomes available
    end = 0.0
    for x in d:
        i = min(range(w), key=free.__getitem__)
        fin = free[i] + x
        free[i] = poll_ceil(fin, poll)     # scheduler notices at the next poll
        end = max(end, fin)
    return poll_ceil(end, poll)


def sim_sync(d, w, poll):
    t = 0.0
    for k in range(0, len(d), w):
        t = poll_ceil(t + max(d[k:k + w]), poll)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=24)
    ap.add_argument("--workers", default="1,2,4,6,8,12,24")
    ap.add_argument("--poll", type=int, default=300)
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--studies", default="*", help="glob over studies/ for durations")
    a = ap.parse_args()
    durs, studies = measured(a.studies)
    if not durs:
        raise SystemExit("no finished trials found")
    print("measured trial durations: n=%d  median %.0f min  min %.0f  max %.0f"
          % (len(durs), statistics.median(durs) / 60, min(durs) / 60, max(durs) / 60))
    rng = random.Random(1)
    samples = [[rng.choice(durs) for _ in range(a.trials)] for _ in range(a.reps)]
    base = statistics.mean(sim_async(d, 1, a.poll) for d in samples)
    print("\n%d trials, poll %d s, %d bootstrap runs" % (a.trials, a.poll, a.reps))
    print("%7s %12s %8s %10s %12s %8s" % ("workers", "async (h)", "speedup", "efficiency", "sync (h)", "speedup"))
    for w in [int(x) for x in a.workers.split(",")]:
        ta = statistics.mean(sim_async(d, w, a.poll) for d in samples)
        ts = statistics.mean(sim_sync(d, w, a.poll) for d in samples)
        print("%7d %12.2f %8.2f %9.0f%% %12.2f %8.2f" % (w, ta / 3600, base / ta, 100 * base / ta / w, ts / 3600, base / ts))
    if studies:
        print("\nreal studies (wall time from first start to last finish):")
        for s, (n, w, wall) in studies.items():
            sim = statistics.mean(sim_async([rng.choice(durs) for _ in range(n)], w, a.poll) for _ in range(500))
            print("  %-10s %2d trials on %2d workers: measured %.2f h, simulated %.2f h" % (s, n, w, wall / 3600, sim / 3600))


if __name__ == "__main__":
    main()
