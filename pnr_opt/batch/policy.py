"""Asynchronous batch Bayesian optimization over the discrete P&R knob space.

Goal (same as the project's): the smallest timing-feasible implementation, now
measured after routing.  Objective = core area = placed cell area / density
(higher density -> smaller die, harder timing/routing).  Feasible = 0 failing
setup and hold endpoints, 0 routing DRC, flow rc == 0.

Two Gaussian processes on the encoded knobs:
  * area model   (fit on feasible-or-not runs that produced metrics)
  * margin model (min(setup, hold) slack in ps; DRC or crashes -> strongly negative)
Acquisition = expected improvement of area x P(margin >= 0).
Batch / asynchronous: running and already-chosen points are added as
"Kriging believer" fantasies (their predicted mean), so a batch spreads out.
"""
import itertools, math, random
import numpy as np
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

SPACE = {  # knob -> values; order defines the encoding
    "tie": [0, 1],
    "usk": [0, 1],
    "tdr": [0, 1],
    "skew": [20, 30, 50, 100],
    "density": [0.30, 0.40, 0.50, 0.60, 0.70],
    "hm": [0, 5, 10],          # hold target slack, ps (course default 0)
}


def all_points():
    keys = list(SPACE)
    return [dict(zip(keys, v)) for v in itertools.product(*SPACE.values())]


def knob_string(p):
    """usk=1 is the course default (useful skew on); the knob token is 'nousk' when off."""
    parts = (["tie"] if p["tie"] else []) + ([] if p["usk"] else ["nousk"]) \
        + (["tdr"] if p["tdr"] else []) + ["skew%d" % p["skew"]] \
        + (["hm%d" % p["hm"]] if p.get("hm") else [])
    return "+".join(parts)


def point_key(p):
    return (knob_string(p), round(p["density"], 2))


def encode(p):
    """Each knob scaled to [0, 1] by its position in the value list."""
    return [SPACE[k].index(p[k]) / max(1, len(SPACE[k]) - 1) for k in SPACE]


def _fit(X, y):
    """GP fit, or None when the data cannot support one: fewer than two points,
    non-finite values, or (nearly) constant targets.  normalize_y divides by the
    target std, so two identical margins (e.g. both 0 ps) used to give NaN and
    crash the whole study."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    keep = np.isfinite(y)
    X, y = X[keep], y[keep]
    if len(y) < 2 or np.ptp(y) < 1e-6:
        return None
    try:
        return _gp().fit(X, y)
    except (ValueError, np.linalg.LinAlgError):
        return None


def _const_pfeas(margins, n):
    """Feasibility guess when no margin model exists: share of feasible runs (smoothed)."""
    m = [v for v in margins if np.isfinite(v)]
    return np.full(n, (sum(v >= 0 for v in m) + 1) / (len(m) + 2))


def _gp():
    k = ConstantKernel(1.0, (1e-2, 1e2)) * Matern(length_scale=[0.5] * len(SPACE), length_scale_bounds=(0.05, 20), nu=2.5) \
        + WhiteKernel(1e-2, (1e-6, 1.0))
    return GaussianProcessRegressor(kernel=k, normalize_y=True, n_restarts_optimizer=3, random_state=0)


def _norm_cdf(z):
    return 0.5 * (1 + np.vectorize(math.erf)(z / math.sqrt(2)))


def _norm_pdf(z):
    return np.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)


def propose(observations, pending, k, seed=0, n_init=6):
    """observations: list of (point, area or None, margin_ps); pending: list of points.
    Returns up to k new points (never repeats an observed or pending point)."""
    rng = random.Random(seed + len(observations) + len(pending))
    taken = {point_key(p) for p, _, _ in observations} | {point_key(p) for p in pending}
    cands = [p for p in all_points() if point_key(p) not in taken]
    if not cands:
        return []
    chosen = []
    # Space-filling start: course defaults first, then random until n_init points exist.
    while len(observations) + len(pending) + len(chosen) < n_init and cands and len(chosen) < k:
        base = [p for p in cands if p == dict(tie=0, usk=1, tdr=0, skew=100, density=0.30, hm=0)]
        p = base[0] if base else cands[rng.randrange(len(cands))]
        chosen.append(p)
        cands.remove(p)
    if len(chosen) >= k or not cands:
        return chosen

    X = [encode(p) for p, _, _ in observations]
    margin = [m for _, _, m in observations]
    area_obs = [(encode(p), a) for p, a, _ in observations if a is not None]
    fant_X = [encode(p) for p in pending] + [encode(p) for p in chosen]
    while len(chosen) < k and cands:
        gm = _fit(X, margin)
        ga = _fit([x for x, _ in area_obs], [a for _, a in area_obs])
        # Kriging believer: refit with fantasies at their predicted means.
        if gm is not None and fant_X:
            gm = _fit(X + fant_X, np.concatenate([margin, gm.predict(np.array(fant_X))])) or gm
        if ga is not None and fant_X:
            ga = _fit([x for x, _ in area_obs] + fant_X,
                      np.concatenate([[a for _, a in area_obs], ga.predict(np.array(fant_X))])) or ga
        C = np.array([encode(p) for p in cands])
        if gm is not None:
            mu_m, sd_m = gm.predict(C, return_std=True)
            pfeas = _norm_cdf(mu_m / np.maximum(sd_m, 1e-9))
        else:
            pfeas = _const_pfeas(margin, len(cands))
        feas_areas = [a for (p, a, m) in observations if a is not None and m >= 0]
        if ga is not None:
            mu_a, sd_a = ga.predict(C, return_std=True)
            if feas_areas:
                best = min(feas_areas)
                z = (best - mu_a) / np.maximum(sd_a, 1e-9)
                ei = (best - mu_a) * _norm_cdf(z) + sd_a * _norm_pdf(z)
            else:  # nothing feasible yet: find feasibility first
                ei = np.ones(len(cands))
        else:
            ei = np.ones(len(cands))
        score = np.maximum(ei, 1e-12) * pfeas
        i = int(np.argmax(score))
        p = cands.pop(i)
        chosen.append(p)
        fant_X.append(encode(p))
    return chosen


def random_order(seed):
    """Baseline for the BO studies: every point of SPACE in a seeded random order.
    A random-search study takes the next point not started yet, so it never repeats
    a point and a restart continues the same sequence."""
    pts = all_points()
    random.Random(seed).shuffle(pts)
    return pts


def observation_from_metrics(info, m):
    """Turn a finished trial into (area or None, margin_ps)."""
    try:
        area = float(m["route.design.area"]) / float(info["density"])
    except (KeyError, ValueError, ZeroDivisionError):
        area = None
    if info.get("rc", 1) != 0 or area is None:
        return None, -200.0
    try:
        setup = float(m["route.timing.setup.wns"]) * 1000
        hold = float(m.get("route.timing.hold.wns", 0)) * 1000
        drc = float(m.get("route.route.drc", 0)) + float(m.get("route.check.drc", 0))
    except ValueError:
        return area, -200.0
    margin = min(setup, hold)
    # WNS is reported to 1 ps, so "-0.000" can hide sub-ps violations: any failing
    # endpoint makes the run infeasible.
    feps = sum(float(m.get(k, 0) or 0) for k in ("route.timing.setup.feps", "route.timing.hold.feps"))
    if feps > 0:
        margin = min(margin, -0.5)
    if drc > 0:
        margin = min(margin, -20.0 - 10.0 * math.log10(drc))
    return area, margin


# ---------------------------------------------------------------------------------------------
# Area and power together (ParEGO): the S-box design is a knob too, because power differs most
# between designs (glitches).  Each proposal draws a weight w and scalarizes the two normalized
# objectives with the augmented Tchebycheff function
#     s = max(w*a, (1-w)*p) + 0.05*(w*a + (1-w)*p),   a, p in [0, 1] over the runs so far,
# then maximizes EI(s) x P(feasible) as the single-objective policy does.
DESIGNS = ["original", "winner", "en_cr", "nd_nd", "nd_cr"]


def all_points_mo(designs=DESIGNS):
    return [dict(p, design=d) for d in designs for p in all_points()]


def point_key_mo(p):
    return (p["design"],) + point_key(p)


def encode_mo(p, designs=DESIGNS):
    return [1.0 if p["design"] == d else 0.0 for d in designs] + encode(p)


def _gp_dim(n):
    k = ConstantKernel(1.0, (1e-2, 1e2)) * Matern(length_scale=[0.5] * n, length_scale_bounds=(0.05, 20), nu=2.5) \
        + WhiteKernel(1e-2, (1e-6, 1.0))
    return GaussianProcessRegressor(kernel=k, normalize_y=True, n_restarts_optimizer=3, random_state=0)


def _fit_dim(X, y):
    X, y = np.asarray(X, float), np.asarray(y, float)
    keep = np.isfinite(y)
    X, y = X[keep], y[keep]
    if len(y) < 2 or np.ptp(y) < 1e-6:
        return None
    try:
        return _gp_dim(X.shape[1]).fit(X, y)
    except (ValueError, np.linalg.LinAlgError):
        return None


def tcheby(a, p, w, rho=0.05):
    return np.maximum(w * a, (1 - w) * p) + rho * (w * a + (1 - w) * p)


def propose_mo(observations, pending, k, seed=0, n_init=8, designs=DESIGNS, exclude=()):
    """observations: list of (point, area or None, power or None, margin_ps); pending: points.
    exclude: point keys never to propose (e.g. skipped by a screen).  Returns up to k points."""
    rng = random.Random(seed + len(observations) + len(pending))
    taken = {point_key_mo(p) for p, *_ in observations} | {point_key_mo(p) for p in pending} | set(exclude)
    cands = [p for p in all_points_mo(designs) if point_key_mo(p) not in taken]
    chosen = []
    # Space-filling start: the course default of every design, then random points.
    while len(observations) + len(pending) + len(chosen) < n_init and cands and len(chosen) < k:
        base = [p for p in cands if dict((kk, p[kk]) for kk in SPACE) ==
                dict(tie=0, usk=1, tdr=0, skew=100, density=0.30, hm=0)]
        p = base[0] if base else cands[rng.randrange(len(cands))]
        chosen.append(p)
        cands.remove(p)
    if len(chosen) >= k or not cands:
        return chosen

    X = [encode_mo(p, designs) for p, *_ in observations]
    margin = [m for *_, m in observations]
    obj = [(encode_mo(p, designs), a, pw, m) for p, a, pw, m in observations if a is not None and pw is not None]
    fant_X = [encode_mo(p, designs) for p in pending] + [encode_mo(p, designs) for p in chosen]
    while len(chosen) < k and cands:
        w = rng.random()
        C = np.array([encode_mo(p, designs) for p in cands])
        gm = _fit_dim(X, margin)
        if gm is not None and fant_X:
            gm = _fit_dim(X + fant_X, np.concatenate([margin, gm.predict(np.array(fant_X))])) or gm
        if gm is not None:
            mu_m, sd_m = gm.predict(C, return_std=True)
            pfeas = _norm_cdf(mu_m / np.maximum(sd_m, 1e-9))
        else:
            pfeas = _const_pfeas(margin, len(cands))
        ei = np.ones(len(cands))
        if len(obj) >= 2:
            A = np.array([a for _, a, _, _ in obj]); P = np.array([pw for _, _, pw, _ in obj])
            an = (A - A.min()) / max(np.ptp(A), 1e-9); pn = (P - P.min()) / max(np.ptp(P), 1e-9)
            s = tcheby(an, pn, w)
            gs = _fit_dim([x for x, *_ in obj], s)
            feas = [i for i, (_, _, _, m) in enumerate(obj) if m >= 0]
            if gs is not None and feas:
                if fant_X:
                    gs = _fit_dim([x for x, *_ in obj] + fant_X,
                                  np.concatenate([s, gs.predict(np.array(fant_X))])) or gs
                mu, sd = gs.predict(C, return_std=True)
                best = min(s[i] for i in feas)
                z = (best - mu) / np.maximum(sd, 1e-9)
                ei = (best - mu) * _norm_cdf(z) + sd * _norm_pdf(z)
        score = np.maximum(ei, 1e-12) * pfeas
        i = int(np.argmax(score))
        p = cands.pop(i)
        chosen.append(p)
        fant_X.append(encode_mo(p, designs))
    return chosen


def pareto_front(rows):
    """rows: (area, power, ...) of feasible runs -> the non-dominated ones, by area."""
    front, best_p = [], math.inf
    for r in sorted(rows, key=lambda r: (r[0], r[1])):
        if r[1] < best_p:
            front.append(r)
            best_p = r[1]
    return front


def hypervolume(rows, ref):
    """Area dominated by the feasible (area, power) points, bounded by ref = (area, power)."""
    hv, prev_p = 0.0, ref[1]
    for a, p, *_ in pareto_front([r for r in rows if r[0] < ref[0] and r[1] < ref[1]]):
        hv += (ref[0] - a) * (prev_p - p)
        prev_p = p
    return hv
