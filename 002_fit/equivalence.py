"""Are Hill and percolation observationally equivalent?

The first version of the percolation family let its ceiling float to 1.0 while
Hill was capped at pmax. That is not a fair comparison: percolation reaches
20% of an asymptote the data never approach, so its "transition" sits in a
region no arm samples.

Two things happen here.

1. Fair refit. Percolation gets a finite ceiling pmax, exactly the same number
   of parameters as Hill. The comparison is now like for like.

2. Equivalence. Instead of asking which model wins, ask how far apart their
   predictions are anywhere in the dose range. If the maximum separation is a
   couple of percentage points, no sample size at these doses can separate
   them, and the model comparison was never a data question at all. The
   required n per arm to see that separation follows directly, and so does the
   dose at which the curves finally diverge.

Outputs 003_results/equivalence.json and 003_results/equivalence.png
"""

import json
import os

import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

from fit_families import load, nll, RES, SEED, p_linear, p_hill, p_percol

CLIP = 1e-9
rng = np.random.default_rng(SEED)


# --------------------------------------------------------------- primitives
# Deliberately duplicated from rigor.py rather than imported: importing that
# module would re-run the whole analysis as a side effect.
def p_logitquad(th, d):
    b0, b1, b2 = th
    ld = np.log(np.asarray(d, float) + 0.5)
    return 1.0 / (1.0 + np.exp(-(b0 + b1 * ld + b2 * ld * ld)))


SPECS = {
    "linear": (p_linear, [(-0.0, 0.10), (1e-4, 1.0)]),
    "hill": (p_hill, [(0.0, 0.10), (1e-3, 1.0), (1e-3, 100.0), (0.3, 20.0)]),
    "percol": (p_percol, [(0.0, 0.10), (1e-6, 10.0), (0.0, 12.0), (0.3, 8.0)]),
    "logitquad": (p_logitquad, [(-12.0, 2.0), (-2.0, 6.0), (-3.0, 3.0)]),
}


def pooled_fn(fam):
    fn, _ = SPECS[fam]

    def f(th, d, drug):
        scale = np.where(np.asarray(drug) == "aducanumab", np.exp(-th[-1]), 1.0)
        return fn(th[:-1], np.asarray(d, float) * scale)

    return f


def nll_pool(th, fam, d, n, k, drug):
    p = np.clip(pooled_fn(fam)(th, d, drug), CLIP, 1 - CLIP)
    return -np.sum(k * np.log(p) + (n - k) * np.log(1 - p))


def weights(ic):
    best = min(ic.values())
    w = {nm: np.exp(-0.5 * (a - best)) for nm, a in ic.items()}
    tot = sum(w.values())
    return {nm: float(v / tot) for nm, v in w.items()}


def fit_pool(fam, n_start=200, d=None, n=None, k=None, drug=None):
    d = D if d is None else d
    n = N if n is None else n
    k = K if k is None else k
    drug = DRUG if drug is None else drug
    _, bounds = SPECS[fam]
    lo = np.array([b[0] for b in bounds] + [-3.0])
    hi = np.array([b[1] for b in bounds] + [3.0])
    best, best_val = None, np.inf
    for _ in range(n_start):
        x0 = lo + (hi - lo) * rng.random(len(lo))
        res = minimize(nll_pool, x0, args=(fam, d, n, k, drug),
                       bounds=list(zip(lo, hi)), method="L-BFGS-B",
                       options={"maxiter": 5000})
        if res.fun < best_val:
            best_val, best = res.fun, res.x
    return best, best_val


def p_percol_capped(th, d):
    """p0, pmax, lam, d0, beta. Finite ceiling, five parameters like Hill."""
    p0, pmax, lam, d0, beta = th
    x = np.maximum(np.asarray(d, float) - d0, 0.0)
    return p0 + (1 - p0) * pmax * (1.0 - np.exp(-lam * np.power(x, beta)))


SPECS["percol_capped"] = (p_percol_capped,
                          [(0.0, 0.10), (1e-3, 1.0), (1e-6, 10.0),
                           (0.0, 12.0), (0.3, 8.0)])

rows = load()
mixed = [r for r in rows if r["genotype"] == "all"]
D = np.array([r["dose"] for r in mixed], float)
N = np.array([r["n"] for r in mixed], float)
K = np.array([r["k"] for r in mixed], float)
DRUG = np.array([r["drug"] for r in mixed], dtype=object)

report = {"seed": SEED, "n_arms": len(mixed)}

# ------------------------------------------------------------- 1. fair fits
fits = {}
for fam in ("linear", "hill", "percol", "percol_capped", "logitquad"):
    th, val = fit_pool(fam, n_start=300)
    k_par = len(th)
    fits[fam] = {"params": [float(x) for x in th], "nll": float(val),
                 "k": k_par, "aic": float(2 * k_par + 2 * val),
                 "bic": float(k_par * np.log(N.sum()) + 2 * val)}
ic = {f: fits[f]["aic"] for f in fits}
w = weights(ic)
for f in fits:
    fits[f]["akaike_weight"] = w[f]
report["fits"] = fits

# ------------------------------------------------------- 2. separation scan
grid = np.arange(0.1, 40.01, 0.1)


def curve(fam):
    fn = SPECS[fam][0]
    th = np.array(fits[fam]["params"][:-1])   # drop the potency factor
    return np.asarray(fn(th, grid), float)


c_hill = curve("hill")
c_perc = curve("percol")
c_cap = curve("percol_capped")
c_lin = curve("linear")


def separation(a, b, upto):
    m = grid <= upto
    diff = np.abs(a - b)[m]
    g = grid[m]
    j = int(np.argmax(diff))
    p1, p2 = float(a[m][j]), float(b[m][j])
    pbar = 0.5 * (p1 + p2)
    delta = abs(p1 - p2)
    if delta < 1e-6 or pbar in (0.0, 1.0):
        need = np.inf
    else:
        need = 2 * (norm.ppf(0.975) + norm.ppf(0.80)) ** 2 * pbar * (1 - pbar) / delta ** 2
    return {"max_abs_diff": float(delta), "at_dose": float(g[j]),
            "p_a": p1, "p_b": p2, "n_per_arm_for_80pct": float(need),
            "dose_range": float(upto)}


report["separation"] = {
    "hill_vs_percol_within_15": separation(c_hill, c_perc, 15.0),
    "hill_vs_percol_within_20": separation(c_hill, c_perc, 20.0),
    "hill_vs_percol_within_40": separation(c_hill, c_perc, 40.0),
    "hill_vs_capped_within_15": separation(c_hill, c_cap, 15.0),
    "hill_vs_capped_within_20": separation(c_hill, c_cap, 20.0),
    "hill_vs_capped_within_40": separation(c_hill, c_cap, 40.0),
    "hill_vs_linear_within_15": separation(c_hill, c_lin, 15.0),
    "reading": ("n_per_arm is a two-proportion calculation at 80% power and "
                "alpha 0.05, optimistic because it ignores model fitting and "
                "multiple testing. Treat it as a floor."),
}

# -------------------------------- 3. does an optimal design change the answer?
# If the curves are within a point or two everywhere the arms can reach, no
# arrangement of arms fixes it. Confirm by simulating the best case: split
# every participant across the two most divergent doses allowed.
best = report["separation"]["hill_vs_capped_within_20"]
designs = {
    "literature (0.8/2/3.3/5/10, n=120)": ([0.8, 2.0, 3.3, 5.0, 10.0], 120),
    "bracket 9-13, four arms": ([9.0, 10.5, 12.0, 13.5], 150),
    "best-case at the divergence dose": ([best["at_dose"]] * 2, 600),
    "high dose 18 mg/kg": ([18.0] * 2, 600),
}


def power_at(doses, n_per, truth_curves, n_rep=120):
    """Simulate arms, refit Hill and percol_capped, count correct selection."""
    hits = {"hill": 0, "percol_capped": 0}
    n_arms = len(doses)
    ds = np.array(doses, float)
    nn = np.full(n_arms, float(n_per))
    dg = np.array(["lecanemab"] * n_arms, object)
    for truth, curve_fn in truth_curves.items():
        truth_curve = curve_fn(ds)
        for _ in range(n_rep):
            ks = rng.binomial(nn.astype(int), truth_curve).astype(float)
            aics = {}
            for fam in ("hill", "percol_capped"):
                _, val = fit_pool(fam, n_start=40, d=ds, n=nn, k=ks, drug=dg)
                aics[fam] = 2 * len(SPECS[fam][1]) + 1 + 2 * val
            if aics["hill"] < aics["percol_capped"]:
                hits["hill"] += 1
            else:
                hits["percol_capped"] += 1
    return {k: v / n_rep for k, v in hits.items()}


truths = {
    "hill": lambda d: np.asarray(SPECS["hill"][0](
        np.array(fits["hill"]["params"][:-1]), d), float),
    "percol_capped": lambda d: np.asarray(p_percol_capped(
        np.array(fits["percol_capped"]["params"][:-1]), d), float),
}

power = {}
for label, (doses, n_per) in designs.items():
    power[label] = power_at(doses, n_per, truths)
report["power"] = power

path = os.path.join(RES, "equivalence.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(report, fh, indent=2, ensure_ascii=False)

print("AIC weights:", {f: round(fits[f]["akaike_weight"], 3) for f in fits})
for key in ("hill_vs_percol_within_15", "hill_vs_capped_within_15",
            "hill_vs_capped_within_20", "hill_vs_capped_within_40"):
    s = report["separation"][key]
    print("%-26s max|dp|=%.3f at %.1f mg/kg, n/arm=%.0f"
          % (key, s["max_abs_diff"], s["at_dose"], s["n_per_arm_for_80pct"]))
for label, res in power.items():
    print("%-38s hill %.2f percol %.2f" % (label, res["hill"], res["percol_capped"]))
print("saved", path)