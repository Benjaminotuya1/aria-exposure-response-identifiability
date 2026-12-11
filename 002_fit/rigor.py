"""Rigor pass on the 011 model comparison.

Six objections a reviewer will raise, each answered by a computation:

1. "You assumed one shape for two drugs."      -> separate-shape LRT
2. "Arms are not independent; there is extra-binomial variance."
                                                -> beta-binomial refit
3. "AIC is unreliable here."                    -> BIC table + model-averaged view
4. "Four families is an arbitrary menu."        -> add a flexible quadratic-logit
                                                   reference; does the ordering hold?
5. "One arm may be driving everything."         -> leave-one-arm-out
6. "Is the transition even bracketed by the doses studied?"
                                                -> transition width d20-d80 with
                                                   parametric-bootstrap intervals

Everything is written to 003_results/rigor.json. No number is typed by hand.
"""

import json
import os

import numpy as np
from scipy.optimize import minimize
from scipy.special import betaln
from scipy.stats import chi2

from fit_families import load, nll, RES, SEED, p_linear, p_mm, p_hill, p_percol

CLIP = 1e-9
rng = np.random.default_rng(SEED)


# ------------------------------------------------------------------ helpers
def p_logitquad(th, d):
    """Flexible reference: logit(p) quadratic in log dose. Three parameters.

    If the quadratic term vanishes the curve is smooth on the logit scale; if
    it bites, the data are asking for curvature. Either way it is a fair
    opponent for the mechanistic families and it is not on either side of the
    threshold argument.
    """
    b0, b1, b2 = th
    ld = np.log(np.asarray(d, float) + 0.5)
    return 1.0 / (1.0 + np.exp(-(b0 + b1 * ld + b2 * ld * ld)))


SPECS = {
    "linear": (p_linear, [(-0.0, 0.10), (1e-4, 1.0)]),
    "mm": (p_mm, [(0.0, 0.10), (1e-3, 1.0), (1e-3, 100.0)]),
    "hill": (p_hill, [(0.0, 0.10), (1e-3, 1.0), (1e-3, 100.0), (0.3, 20.0)]),
    "percol": (p_percol, [(0.0, 0.10), (1e-6, 10.0), (0.0, 12.0), (0.3, 8.0)]),
    "logitquad": (p_logitquad, [(-12.0, 2.0), (-2.0, 6.0), (-3.0, 3.0)]),
}


def fit(fn, bounds, d, n, k, n_start=120, drug=None):
    lo = np.array([b[0] for b in bounds])
    hi = np.array([b[1] for b in bounds])
    best, best_val = None, np.inf
    for _ in range(n_start):
        x0 = lo + (hi - lo) * rng.random(len(lo))
        res = minimize(nll, x0, args=(fn, d, n, k),
                       bounds=list(zip(lo, hi)), method="L-BFGS-B",
                       options={"maxiter": 5000})
        if res.fun < best_val:
            best_val, best = res.fun, res.x
    return best, best_val


def weights(ic):
    best = min(ic.values())
    w = {nm: np.exp(-0.5 * (a - best)) for nm, a in ic.items()}
    tot = sum(w.values())
    return {nm: float(v / tot) for nm, v in w.items()}


# ------------------------------------------------------------ 1. pooled data
rows = load()
mixed = [r for r in rows if r["genotype"] == "all"]
D = np.array([r["dose"] for r in mixed], float)
N = np.array([r["n"] for r in mixed], float)
K = np.array([r["k"] for r in mixed], float)
DRUG = np.array([r["drug"] for r in mixed], dtype=object)
TAGS = ["%s %s %.1f" % (r["drug"][:4], r["trial"][:6], r["dose"]) for r in mixed]
report = {"seed": SEED, "n_arms": len(mixed), "arms": TAGS}


def pooled_fn(fam):
    fn, _ = SPECS[fam]

    def f(th, d, drug):
        scale = np.where(np.asarray(drug) == "aducanumab", np.exp(-th[-1]), 1.0)
        return fn(th[:-1], np.asarray(d, float) * scale)

    return f


def nll_pool(th, fam, d, n, k, drug):
    p = np.clip(pooled_fn(fam)(th, d, drug), CLIP, 1 - CLIP)
    return -np.sum(k * np.log(p) + (n - k) * np.log(1 - p))


def fit_pool(fam, n_start=200, d=D, n=N, k=K, drug=DRUG):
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


# ------------------------------------------------- 1. separate-shape LRT
primary = {}
for fam in ("linear", "mm", "hill", "percol", "logitquad"):
    th, val = fit_pool(fam)
    k_par = len(th)
    primary[fam] = {"params": [float(x) for x in th], "nll": float(val),
                    "k": k_par,
                    "aic": float(2 * k_par + 2 * val),
                    "bic": float(k_par * np.log(np.sum(N)) + 2 * val)}
aic = {f: primary[f]["aic"] for f in primary}
bic = {f: primary[f]["bic"] for f in primary}
for f in primary:
    primary[f]["akaike_weight"] = weights(aic)[f]
    primary[f]["bic_weight"] = weights(bic)[f]
report["extended_primary"] = primary

# Hill with a separate exponent per drug
def p_hill_split(th, d, drug):
    p0, pmax, Kk, h_lec, h_adu, rho = th
    scale = np.where(np.asarray(drug) == "aducanumab", np.exp(-rho), 1.0)
    dd = np.asarray(d, float) * scale
    h = np.where(np.asarray(drug) == "aducanumab", h_adu, h_lec)
    q = np.power(np.maximum(dd, CLIP), h) / (Kk ** h + np.power(np.maximum(dd, CLIP), h))
    return p0 + (1 - p0) * pmax * q


def nll_split(th, d, n, k, drug):
    p = np.clip(p_hill_split(th, d, drug), CLIP, 1 - CLIP)
    return -np.sum(k * np.log(p) + (n - k) * np.log(1 - p))


bounds_split = [(0.0, 0.10), (1e-3, 1.0), (1e-3, 100.0),
                (0.3, 20.0), (0.3, 20.0), (-3.0, 3.0)]
lo = np.array([b[0] for b in bounds_split])
hi = np.array([b[1] for b in bounds_split])
best_split, val_split = None, np.inf
for _ in range(250):
    x0 = lo + (hi - lo) * rng.random(len(lo))
    res = minimize(nll_split, x0, args=(D, N, K, DRUG),
                   bounds=bounds_split, method="L-BFGS-B",
                   options={"maxiter": 5000})
    if res.fun < val_split:
        val_split, best_split = res.fun, res.x

lr = 2 * (primary["hill"]["nll"] - val_split)
report["separate_exponent"] = {
    "shared_nll": primary["hill"]["nll"],
    "split_nll": float(val_split),
    "lr_stat": float(lr),
    "df": 1,
    "p_value": float(chi2.sf(lr, 1)),
    "h_lecanemab": float(best_split[3]),
    "h_aducanumab": float(best_split[4]),
    "reading": "A small p means the two drugs need different exponents and the "
               "shared-shape pooling is wrong. A large p means one shape survives.",
}


# ------------------------------------------- 2. beta-binomial (extra variance)
def fit_bb(fam, n_start=150):
    _, bounds = SPECS[fam]
    lo = np.array([b[0] for b in bounds] + [-3.0, -6.0])
    hi = np.array([b[1] for b in bounds] + [3.0, 8.0])

    def f(th):
        p = np.clip(pooled_fn(fam)(th[:-1], D, DRUG), CLIP, 1 - CLIP)
        tau = np.exp(th[-1])
        a, b = p * tau, (1 - p) * tau
        return -np.sum(betaln(K + a, N - K + b) - betaln(a, b))

    best, best_val = None, np.inf
    for _ in range(n_start):
        x0 = lo + (hi - lo) * rng.random(len(lo))
        res = minimize(f, x0, bounds=list(zip(lo, hi)), method="L-BFGS-B",
                       options={"maxiter": 6000})
        if res.fun < best_val:
            best_val, best = res.fun, res.x
    return best, best_val


bb, bb_ic = {}, {}
for fam in ("linear", "mm", "hill", "percol", "logitquad"):
    th, val = fit_bb(fam)
    k_par = len(th)
    bb[fam] = {"params": [float(x) for x in th], "nll": float(val),
               "k": k_par, "aic": float(2 * k_par + 2 * val),
               "tau": float(np.exp(th[-1]))}
    bb_ic[fam] = bb[fam]["aic"]
w_bb = weights(bb_ic)
for fam in bb:
    bb[fam]["akaike_weight"] = w_bb[fam]
report["beta_binomial"] = {
    "families": bb,
    "overdispersion_tau": {f: bb[f]["tau"] for f in bb},
    "reading": "tau near 1e3 means no extra-binomial variance; a small tau means "
               "arms scatter more than binomial sampling explains.",
}


# --------------------------------------------- 3. leave-one-arm-out stability
loo = []
for i in range(len(D)):
    keep = np.ones(len(D), bool)
    keep[i] = False
    ic = {}
    for fam in ("linear", "hill", "percol", "logitquad"):
        _, val = fit_pool(fam, n_start=70, d=D[keep], n=N[keep], k=K[keep],
                          drug=DRUG[keep])
        ic[fam] = 2 * len(SPECS[fam][1]) + 1 + 2 * val
    w = weights(ic)
    w["dropped"] = TAGS[i]
    loo.append(w)
report["leave_one_out"] = loo
report["loo_summary"] = {
    "percol_weight_min": float(min(x["percol"] for x in loo)),
    "percol_weight_max": float(max(x["percol"] for x in loo)),
    "times_percol_ranked_first": int(sum(
        1 for x in loo if x["percol"] >= max(x["hill"], x["linear"], x["logitquad"]))),
}


# ------------------------------------ 4. is the transition inside the range?
def d_at(th, fam, q):
    """Dose at which the excess risk reaches fraction q of its fitted ceiling."""
    if fam == "hill":
        p0, pmax, Kk, h = th
        return Kk * (q / (1 - q)) ** (1.0 / h)
    if fam == "percol":
        p0, lam, d0, beta = th
        return d0 + (-np.log(1 - q) / lam) ** (1.0 / beta)
    return None


def boot_quantiles(fam, n_rep=150):
    th = np.array(primary[fam]["params"][:-1])
    fn = SPECS[fam][0]
    rows_out = []
    for _ in range(n_rep):
        p = np.clip(fn(th, D), CLIP, 1 - CLIP)
        ks = rng.binomial(N.astype(int), p).astype(float)
        best, bv = None, np.inf
        lo = np.array([b[0] for b in SPECS[fam][1]])
        hi = np.array([b[1] for b in SPECS[fam][1]])
        for _s in range(40):
            x0 = lo + (hi - lo) * rng.random(len(lo))
            res = minimize(nll, x0, args=(fn, D, N, ks),
                           bounds=list(zip(lo, hi)), method="L-BFGS-B",
                           options={"maxiter": 4000})
            if res.fun < bv:
                bv, best = res.fun, res.x
        rows_out.append([d_at(best, fam, 0.2), d_at(best, fam, 0.8),
                         best[-1]])
    arr = np.array(rows_out, float)
    out = {}
    for j, nm in enumerate(("d20", "d80", "shape")):
        col = arr[:, j]
        out[nm] = {"median": float(np.nanmedian(col)),
                   "lo": float(np.nanpercentile(col, 2.5)),
                   "hi": float(np.nanpercentile(col, 97.5))}
    out["width_median"] = float(np.nanmedian(arr[:, 1] - arr[:, 0]))
    out["width_lo"] = float(np.nanpercentile(arr[:, 1] - arr[:, 0], 2.5))
    out["width_hi"] = float(np.nanpercentile(arr[:, 1] - arr[:, 0], 97.5))
    return out


transition = {}
for fam in ("hill", "percol"):
    th = np.array(primary[fam]["params"][:-1])
    point = {"d20": float(d_at(th, fam, 0.2)), "d80": float(d_at(th, fam, 0.8)),
             "width": float(d_at(th, fam, 0.8) - d_at(th, fam, 0.2))}
    point.update(boot_quantiles(fam))
    transition[fam] = point
transition["max_dose_studied"] = float(np.max(D))
transition["reading"] = (
    "A mechanism is testable only if its transition lies inside the studied "
    "dose range. If d20 sits beyond the top dose, the arms cannot see the rise "
    "that distinguishes the family.")
report["transition_geometry"] = transition


# ------------------------------------------------------------------ output
path = os.path.join(RES, "rigor.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(report, fh, indent=2, ensure_ascii=False)

print("AIC weights:", {f: round(primary[f]["akaike_weight"], 3) for f in primary})
print("BIC weights:", {f: round(primary[f]["bic_weight"], 3) for f in primary})
print("split-exponent LRT p =", round(report["separate_exponent"]["p_value"], 3),
      "h:", round(best_split[3], 2), "vs", round(best_split[4], 2))
print("beta-binomial tau:", {f: round(bb[f]["tau"], 1) for f in bb})
print("beta-binomial weights:", {f: round(bb[f]["akaike_weight"], 3) for f in bb})
print("LOO percol weight range:", round(report["loo_summary"]["percol_weight_min"], 3),
      "-", round(report["loo_summary"]["percol_weight_max"], 3),
      "| percol first in", report["loo_summary"]["times_percol_ranked_first"], "of", len(loo))
for fam in ("hill", "percol"):
    t = transition[fam]
    print(fam, "d20=%.1f [%.1f, %.1f] d80=%.1f [%.1f, %.1f] width=%.1f [%.1f, %.1f]" %
          (t["d20"]["median"], t["d20"]["lo"], t["d20"]["hi"],
           t["d80"]["median"], t["d80"]["lo"], t["d80"]["hi"],
           t["width_median"], t["width_lo"], t["width_hi"]))
print("saved", path)