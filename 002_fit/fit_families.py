"""Which mechanism family generates the published ARIA-E dose-response?

Four families are fitted to the same binomial data, one drug at a time, with a
shared background rate p0:

  linear     p = p0 + (1-p0) * min(1, a d)
  mm         p = p0 + (1-p0) * pmax d / (K + d)
  hill       p = p0 + (1-p0) * pmax d^h / (K^h + d^h)
  percol     p = p0 + (1-p0) * (1 - exp(-lam (d - d0)^beta)),  d > d0

The percolation family is the shape a lattice gives when the residual matrix
loses connectivity near a critical occupancy: an onset, then a steep rise.

Fitted by maximum binomial likelihood, multi-start, fixed seed. Comparison by
AIC, BIC and Akaike weights. Nothing is asserted about a family until the
weights are seen.

Outputs: 003_results/fit.json, 003_results/dose_response.png,
         003_results/findings.md
"""

import csv
import json
import os

import numpy as np
from scipy.optimize import minimize
from scipy.stats import fisher_exact

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "001_data", "aria_arms.csv")
RES = os.path.join(HERE, "003_results")
os.makedirs(RES, exist_ok=True)

SEED = 20261209
CLIP = 1e-9


def load():
    rows = []
    with open(DATA, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append({
                "drug": r["drug"], "trial": r["trial"], "arm": r["arm"],
                "dose": float(r["dose_mg_kg"]),
                "genotype": r["genotype"],
                "n": int(r["n"]), "k": int(r["events"]),
            })
    return rows


# ---------------------------------------------------------------- families
def p_linear(th, d):
    p0, a = th
    return p0 + (1 - p0) * np.clip(a * d, 0.0, 1.0)


def p_mm(th, d):
    p0, pmax, K = th
    return p0 + (1 - p0) * pmax * d / (K + d)


def p_hill(th, d):
    p0, pmax, K, h = th
    dd = np.power(np.maximum(d, CLIP), h)
    return p0 + (1 - p0) * pmax * dd / (K ** h + dd)


def p_percol(th, d):
    p0, lam, d0, beta = th
    x = np.maximum(d - d0, 0.0)
    return p0 + (1 - p0) * (1.0 - np.exp(-lam * np.power(x, beta)))


FAMILIES = {
    "linear": dict(fn=p_linear, k=2,
                   bounds=[(0.0, 0.10), (1e-4, 1.0)]),
    "mm": dict(fn=p_mm, k=3,
               bounds=[(0.0, 0.10), (1e-3, 1.0), (1e-3, 100.0)]),
    "hill": dict(fn=p_hill, k=4,
                 bounds=[(0.0, 0.10), (1e-3, 1.0), (1e-3, 100.0), (0.3, 20.0)]),
    "percol": dict(fn=p_percol, k=4,
                   bounds=[(0.0, 0.10), (1e-6, 10.0), (0.0, 12.0), (0.3, 8.0)]),
}


def nll(th, fn, d, n, k):
    p = np.clip(fn(th, d), CLIP, 1 - CLIP)
    return -np.sum(k * np.log(p) + (n - k) * np.log(1 - p))


def fit_family(name, d, n, k, n_start=200, rng=None):
    spec = FAMILIES[name]
    lo = np.array([b[0] for b in spec["bounds"]])
    hi = np.array([b[1] for b in spec["bounds"]])
    best, best_val = None, np.inf
    for _ in range(n_start):
        x0 = lo + (hi - lo) * rng.random(len(lo))
        res = minimize(nll, x0, args=(spec["fn"], d, n, k),
                       bounds=spec["bounds"], method="L-BFGS-B",
                       options={"maxiter": 4000})
        if res.fun < best_val:
            best_val, best = res.fun, res.x
    return best, best_val


def compare(d, n, k, rng):
    N = int(np.sum(n))
    out, aic_all = {}, {}
    for name, spec in FAMILIES.items():
        th, val = fit_family(name, d, n, k, rng=rng)
        aic = 2 * spec["k"] + 2 * val
        bic = spec["k"] * np.log(N) + 2 * val
        out[name] = {"params": [float(x) for x in th], "nll": float(val),
                     "k": spec["k"], "aic": float(aic), "bic": float(bic)}
        aic_all[name] = aic
    best = min(aic_all.values())
    w = {nm: float(np.exp(-0.5 * (a - best))) for nm, a in aic_all.items()}
    tot = sum(w.values())
    for nm in w:
        out[nm]["akaike_weight"] = w[nm] / tot
        out[nm]["delta_aic"] = aic_all[nm] - best
    return out


def main():
    rows = load()
    rng = np.random.default_rng(SEED)
    report = {"seed": SEED, "by_drug": {}, "dose_response": {}}

    for drug in ["lecanemab", "aducanumab"]:
        sel = [r for r in rows if r["drug"] == drug and r["genotype"] == "all"]
        d = np.array([r["dose"] for r in sel])
        n = np.array([r["n"] for r in sel], float)
        k = np.array([r["k"] for r in sel], float)
        res = compare(d, n, k, rng)
        res["n_arms"] = len(sel)
        res["n_subjects"] = int(np.sum(n))
        res["n_events"] = int(np.sum(k))
        report["by_drug"][drug] = res
        # fitted curve, sampled
        grid = np.linspace(0, 15, 61)
        curves = {}
        for name, spec in FAMILIES.items():
            th = np.array(res[name]["params"])
            curves[name] = [float(x) for x in spec["fn"](th, grid)]
        report["dose_response"][drug] = {
            "grid": [float(x) for x in grid],
            "curves": curves,
            "observed": [{"dose": float(dd), "rate": float(kk / nn),
                          "n": float(nn), "k": float(kk)}
                         for dd, nn, kk in zip(d, n, k)],
        }

    # ------------------------------------------------ titration contrast
    prime = {r["arm"]: r for r in rows if r["trial"] == "PRIME"
             and r["genotype"] in ("carrier",)}
    tit, fixed10, fixed6 = prime["titration to 10"], prime["10 mg/kg"], prime["6 mg/kg"]
    _, p_tit = fisher_exact([[tit["k"], tit["n"] - tit["k"]],
                             [fixed10["k"], fixed10["n"] - fixed10["k"]]])
    _, p_tit6 = fisher_exact([[tit["k"], tit["n"] - tit["k"]],
                              [fixed6["k"], fixed6["n"] - fixed6["k"]]])
    report["titration"] = {
        "carrier_titration_to_10": {"k": tit["k"], "n": tit["n"],
                                    "rate": tit["k"] / tit["n"]},
        "carrier_fixed_10": {"k": fixed10["k"], "n": fixed10["n"],
                             "rate": fixed10["k"] / fixed10["n"]},
        "carrier_fixed_6": {"k": fixed6["k"], "n": fixed6["n"],
                            "rate": fixed6["k"] / fixed6["n"]},
        "fisher_tit_vs_fixed10_p": float(p_tit),
        "fisher_tit_vs_fixed6_p": float(p_tit6),
        "static_peak_model_prediction": "titration equals fixed 10 mg/kg, because the "
                                        "final peak concentration is identical",
    }

    with open(os.path.join(RES, "fit.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    for drug in report["by_drug"]:
        print(drug, {nm: round(v["akaike_weight"], 3)
                     for nm, v in report["by_drug"][drug].items()
                     if isinstance(v, dict)})
    print("titration p =", round(p_tit, 4))


if __name__ == "__main__":
    main()