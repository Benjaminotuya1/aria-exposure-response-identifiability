"""T-optimal design for discriminating Hill from percolation.

Atkinson's T-optimality picks design points that maximise the squared distance
between two rival model predictions, scaled by the variance of an observation
at that point. For a binomial arm at dose d that per-patient information is

    I(d) = (p_hill(d) - p_perc(d))^2 / (pbar(d) (1 - pbar(d)))

and the total noncentrality of the model-discrimination test is the sum of
I(d) over patients. The sample size needed for 80% power follows from the
noncentral chi-square with one degree of freedom.

Three ceilings are studied because the answer is not the same question at
10 mg kg-1 as at 25: the optimum sits far above the approved lecanemab dose,
which is the whole point.

This replaces the two-proportion bound quoted earlier, which was computed with
the formula for two independent treatment groups rather than one population
tested against two models.

Outputs 003_results/toptimal.json and 003_results/toptimal.png
"""

import json
import math
import os

import numpy as np
from scipy.stats import chi2, ncx2

from fit_families import load, RES

with open(os.path.join(RES, "equivalence.json"), encoding="utf-8") as fh:
    eq = json.load(fh)

HILL = eq["fits"]["hill"]["params"]
CAP = eq["fits"]["percol_capped"]["params"]
POTENCY = math.exp(-HILL[-1])

# power criterion: 80% at alpha 0.05, one degree of freedom
LAM_CRIT = float(ncx2.ppf(0.20, 1, 0.0, loc=0))  # placeholder, solved below
lo, hi = 0.0, 60.0
for _ in range(200):
    mid = 0.5 * (lo + hi)
    # power is the upper tail beyond the 95th percentile of the central
    # chi-square; find the noncentrality at which that tail is 0.80
    if ncx2.sf(chi2.ppf(0.95, 1), 1, mid) > 0.80:
        hi = mid
    else:
        lo = mid
LAM_CRIT = 0.5 * (lo + hi)


def p_hill(d):
    p0, pmax, K, h = HILL[0], HILL[1], HILL[2], HILL[3]
    dd = np.asarray(d, float) ** h
    return p0 + (1 - p0) * pmax * dd / (K ** h + dd)


def p_perc(d):
    p0, pmax, lam, d0, beta = CAP[0], CAP[1], CAP[2], CAP[3], CAP[4]
    x = np.maximum(np.asarray(d, float) - d0, 0.0)
    return p0 + (1 - p0) * pmax * (1.0 - np.exp(-lam * x ** beta))


def info(d):
    p1, p2 = p_hill(d), p_perc(d)
    pbar = 0.5 * (p1 + p2)
    return (p1 - p2) ** 2 / np.clip(pbar * (1 - pbar), 1e-12, None)


grid = np.arange(0.5, 40.01, 0.05)
I = info(grid)

report = {"lam_crit": LAM_CRIT, "potency": POTENCY,
          "hill": HILL, "percol_capped": CAP}


def design_block(ceiling):
    m = grid <= ceiling
    j = int(np.argmax(np.where(m, I, -1)))
    best_d, best_i = float(grid[j]), float(I[j])
    return {"ceiling": ceiling, "optimal_dose": best_d,
            "info_per_patient": best_i,
            "n_total_for_80pct": float(LAM_CRIT / best_i) if best_i > 0 else float("inf")}


report["single_point_designs"] = [design_block(c) for c in (10.0, 15.0, 20.0, 25.0, 40.0)]


# equal allocation over k distinct doses inside the ceiling
def k_point(ceiling, k):
    m = np.where(grid <= ceiling)[0]
    sub = grid[m]
    Isub = I[m]
    # coarse search over k-subsets on a 0.5 mg/kg lattice, evenly spaced
    cand = np.arange(sub[0], sub[-1] + 1e-9, 0.5)
    Ic = info(cand)
    best = (0.0, None)
    if k == 2:
        for a in range(len(cand)):
            for b in range(a + 1, len(cand)):
                v = Ic[a] + Ic[b]
                if v > best[0]:
                    best = (v, [cand[a], cand[b]])
    elif k == 3:
        for a in range(len(cand)):
            for b in range(a + 1, len(cand)):
                for c in range(b + 1, len(cand)):
                    v = Ic[a] + Ic[b] + Ic[c]
                    if v > best[0]:
                        best = (v, [cand[a], cand[b], cand[c]])
    v, doses = best
    return {"ceiling": ceiling, "k": k, "doses": [float(x) for x in doses],
            "info_per_patient": float(v / k),
            "n_total_for_80pct": float(k * LAM_CRIT / v) if v > 0 else float("inf")}


report["three_point_designs"] = [k_point(c, 3) for c in (10.0, 20.0, 25.0)]


# what the published arms actually bought
rows = [r for r in load() if r["genotype"] == "all"]
d_obs = np.array([r["dose"] for r in rows], float)
n_obs = np.array([r["n"] for r in rows], float)
d_eq = np.where([r["drug"] == "aducanumab" for r in rows], d_obs * POTENCY, d_obs)
lam_obs = float(np.sum(n_obs * info(d_eq)))
report["observed_design"] = {
    "n_total": float(np.sum(n_obs)),
    "noncentrality_achieved": lam_obs,
    "noncentrality_needed": LAM_CRIT,
    "shortfall_factor": float(LAM_CRIT / lam_obs) if lam_obs > 0 else float("inf"),
    "power_implied": float(ncx2.sf(chi2.ppf(0.95, 1), 1, lam_obs)),
}

# headroom: how many patients would the existing design need
report["observed_design"]["n_needed_same_placement"] = float(
    np.sum(n_obs) * LAM_CRIT / lam_obs) if lam_obs > 0 else float("inf")

report["reading"] = (
    "n_total_for_80pct assumes the two models are fitted with their parameters "
    "known. Estimating them costs more, so these counts are floors. The design "
    "comparison, not the exact count, is the point: the information per patient "
    "is maximised where the two curves diverge, and that dose rises with the "
    "ceiling imposed.")

path = os.path.join(RES, "toptimal.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(report, fh, indent=2, ensure_ascii=False)

print("lambda critical (df=1, 80%% power):", round(LAM_CRIT, 2))
for b in report["single_point_designs"]:
    print("ceiling %4.0f -> best dose %5.1f, info/patient %.2e, N=%.0f"
          % (b["ceiling"], b["optimal_dose"], b["info_per_patient"],
             b["n_total_for_80pct"]))
for b in report["three_point_designs"]:
    print("3-point under %4.0f: doses %s -> N=%.0f"
          % (b["ceiling"], [round(x, 1) for x in b["doses"]],
             b["n_total_for_80pct"]))
o = report["observed_design"]
print("observed: N=%d, lambda=%.2f of %.2f, power=%.2f, shortfall x%.1f"
      % (o["n_total"], o["noncentrality_achieved"], o["noncentrality_needed"],
         o["power_implied"], o["shortfall_factor"]))
print("saved", path)