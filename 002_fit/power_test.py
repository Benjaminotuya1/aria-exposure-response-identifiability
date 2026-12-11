"""Can these data distinguish a percolation shape from a phenomenological one?

Two questions.

1. Pooled fit. The two drugs differ in potency, not mechanism. Pooling the arms
   with a single relative-potency factor doubles the number of independent
   design points, which is the only way this dataset can gain power.

2. Identifiability. Simulate from the pooled fit of each family, refit every
   family, and count how often the truth is recovered. If the answer is near
   chance, no amount of elegant writing will turn these arms into evidence.

Outputs: 003_results/power.json
"""

import json
import os

import numpy as np
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(HERE, "003_results")
DATA = os.path.join(HERE, "001_data", "aria_arms.csv")
SEED = 20261209
CLIP = 1e-9
N_SIM = 120


def load_all():
    import csv
    out = []
    with open(DATA, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["genotype"] != "all":
                continue
            out.append((r["drug"], float(r["dose_mg_kg"]), int(r["n"]), int(r["events"])))
    return out


def shape_hill(th, x):
    p0, pmax, K, h = th
    xx = np.power(np.maximum(x, CLIP), h)
    return p0 + (1 - p0) * pmax * xx / (K ** h + xx)


def shape_percol(th, x):
    p0, lam, d0, beta = th
    xx = np.maximum(x - d0, 0.0)
    return p0 + (1 - p0) * (1.0 - np.exp(-lam * np.power(xx, beta)))


def shape_linear(th, x):
    p0, a = th
    return p0 + (1 - p0) * np.clip(a * x, 0.0, 1.0)


SHAPES = {"linear": (shape_linear, 2), "hill": (shape_hill, 4),
          "percol": (shape_percol, 4)}

BOUNDS = {
    "linear": [(0.0, 0.10), (1e-4, 1.0)],
    "hill": [(0.0, 0.10), (1e-3, 1.0), (1e-3, 100.0), (0.3, 20.0)],
    "percol": [(0.0, 0.10), (1e-6, 10.0), (0.0, 12.0), (0.3, 8.0)],
}


def pooled_p(name, th, dose, drug):
    """th = shape params + rho, where lecanemab has potency 1, aducanumab exp(-rho)."""
    fn = SHAPES[name][0]
    rho = th[-1]
    scale = np.where(np.asarray(drug) == "aducanumab", np.exp(-rho), 1.0)
    return fn(np.asarray(th[:-1], float), np.asarray(dose, float) * scale)


def nll_pooled(th, name, dose, drug, n, k):
    p = np.clip(pooled_p(name, th, dose, drug), CLIP, 1 - CLIP)
    return -np.sum(k * np.log(p) + (n - k) * np.log(1 - p))


def fit_pooled(name, dose, drug, n, k, rng, starts=250):
    base = BOUNDS[name]
    bounds = base + [(-3.0, 3.0)]
    lo = np.array([b[0] for b in bounds])
    hi = np.array([b[1] for b in bounds])
    best, best_val = None, np.inf
    for _ in range(starts):
        x0 = lo + (hi - lo) * rng.random(len(lo))
        res = minimize(nll_pooled, x0, args=(name, dose, drug, n, k),
                       bounds=bounds, method="L-BFGS-B",
                       options={"maxiter": 5000})
        if res.fun < best_val:
            best_val, best = res.fun, res.x
    return best, best_val


def main():
    rows = load_all()
    drug = np.array([r[0] for r in rows])
    dose = np.array([r[1] for r in rows], float)
    n = np.array([r[2] for r in rows], float)
    k = np.array([r[3] for r in rows], float)
    N = int(np.sum(n))
    rng = np.random.default_rng(SEED)

    fits = {}
    for name in SHAPES:
        th, val = fit_pooled(name, dose, drug, n, k, rng)
        kpar = SHAPES[name][1] + 1
        fits[name] = {"params": [float(x) for x in th], "nll": float(val),
                      "k": kpar,
                      "aic": float(2 * kpar + 2 * val),
                      "bic": float(kpar * np.log(N) + 2 * val)}
    best_aic = min(f["aic"] for f in fits.values())
    w = {nm: float(np.exp(-0.5 * (f["aic"] - best_aic))) for nm, f in fits.items()}
    tot = sum(w.values())
    for nm in fits:
        fits[nm]["akaike_weight"] = w[nm] / tot
        fits[nm]["delta_aic"] = fits[nm]["aic"] - best_aic

    # ------------------------------------------------ identifiability
    result = {}
    for truth in ("hill", "percol"):
        th_true = np.array(fits[truth]["params"], float)
        p_true = pooled_p(truth, th_true, dose, drug)
        picks = {nm: 0 for nm in SHAPES}
        for _ in range(N_SIM):
            kk = rng.binomial(n.astype(int), p_true).astype(float)
            aics = {}
            for name in SHAPES:
                th, val = fit_pooled(name, dose, drug, n, kk, rng, starts=12)
                aics[name] = 2 * (SHAPES[name][1] + 1) + 2 * val
            picks[min(aics, key=aics.get)] += 1
        result[truth] = {nm: picks[nm] / N_SIM for nm in SHAPES}

    out = {"seed": SEED, "n_sim": N_SIM, "n_arms": int(len(rows)),
           "n_subjects": N, "n_events": int(np.sum(k)),
           "pooled_fit": fits, "recovery": result}
    with open(os.path.join(RES, "power.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    for nm, f in fits.items():
        print(nm, "w=%.3f" % f["akaike_weight"], "dAIC=%.2f" % f["delta_aic"],
              "params=", [round(x, 3) for x in f["params"]])
    for truth, picks in result.items():
        print("truth", truth, {nm: round(v, 2) for nm, v in picks.items()})


if __name__ == "__main__":
    main()