# -*- coding: utf-8 -*-
"""Does pooling an e4-enriched arm without a carrier covariate change model selection?

Two configurations are compared on the same fair family set used in equivalence.py:
  A. mixed-genotype arms only (the primary 13-arm fit)
  B. mixed arms + the EMERGE/ENGAGE 3 mg/kg arm, which enrolled e4 carriers by design

For each configuration we refit every family by binomial MLE and report AIC,
AIC weight and the family ranked first. Output: 003_results/stratum_sensitivity.json.
"""
import json
import os

import numpy as np
from scipy.optimize import minimize

from fit_families import load, RES, SEED, p_linear, p_hill, p_percol

CLIP = 1e-9
rng = np.random.default_rng(SEED)


def p_logitquad(th, d):
    b0, b1, b2 = th
    ld = np.log(np.asarray(d, float) + 0.5)
    return 1.0 / (1.0 + np.exp(-(b0 + b1 * ld + b2 * ld * ld)))


def p_percol_capped(th, d):
    p0, pmax, lam, d0, beta = th
    x = np.maximum(np.asarray(d, float) - d0, 0.0)
    return p0 + (1 - p0) * pmax * (1.0 - np.exp(-lam * np.power(x, beta)))


SPECS = {
    "linear": (p_linear, [(-0.0, 0.10), (1e-4, 1.0)]),
    "hill": (p_hill, [(0.0, 0.10), (1e-3, 1.0), (1e-3, 100.0), (0.3, 20.0)]),
    "percol": (p_percol, [(0.0, 0.10), (1e-6, 10.0), (0.0, 12.0), (0.3, 8.0)]),
    "percol_capped": (p_percol_capped,
                      [(0.0, 0.10), (1e-3, 1.0), (1e-6, 10.0),
                       (0.0, 12.0), (0.3, 8.0)]),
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


def fit_pool(fam, d, n, k, drug, n_start=300):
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


def fit_config(rows):
    d = np.array([r["dose"] for r in rows], float)
    n = np.array([r["n"] for r in rows], float)
    k = np.array([r["k"] for r in rows], float)
    drug = np.array([r["drug"] for r in rows], dtype=object)
    fits = {}
    for fam in SPECS:
        th, val = fit_pool(fam, d, n, k, drug)
        k_par = len(th)
        fits[fam] = {"nll": float(val), "k": k_par,
                     "aic": float(2 * k_par + 2 * val)}
    aic = {f: v["aic"] for f, v in fits.items()}
    best = min(aic.values())
    w = {f: float(np.exp(-0.5 * (a - best))) for f, a in aic.items()}
    tot = sum(w.values())
    for f in fits:
        fits[f]["akaike_weight"] = w[f] / tot
    ranked = sorted(fits, key=lambda f: -fits[f]["akaike_weight"])
    return {"n_arms": len(rows), "n_subjects": int(n.sum()),
            "n_events": int(k.sum()), "fits": fits,
            "ranked_first": ranked[0]}


def main():
    rows = load()
    mixed = [r for r in rows if r["genotype"] == "all"]
    carrier_arm = [r for r in rows if r["trial"] == "EMERGE_ENGAGE"
                   and r["arm"] == "3 mg/kg" and r["genotype"] == "carrier"]
    assert len(carrier_arm) == 1, carrier_arm

    config_a = fit_config(mixed)
    config_b = fit_config(mixed + carrier_arm)

    report = {
        "seed": SEED,
        "config_A_mixed_only": config_a,
        "config_B_mixed_plus_allcarrier_3mgkg": config_b,
        "note": ("Configuration B adds the EMERGE/ENGAGE 3 mg/kg arm, which "
                 "enrolled e4 carriers by design. Weight changes are reported "
                 "for the same fair family set; no carrier covariate is "
                 "modelled in either configuration."),
    }
    out = os.path.join(RES, "stratum_sensitivity.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    for tag, cfg in (("A", config_a), ("B", config_b)):
        print(tag, "n", cfg["n_subjects"], "events", cfg["n_events"],
              "first", cfg["ranked_first"],
              {f: round(v["akaike_weight"], 3) for f, v in cfg["fits"].items()})
    print("saved", out)


if __name__ == "__main__":
    main()
