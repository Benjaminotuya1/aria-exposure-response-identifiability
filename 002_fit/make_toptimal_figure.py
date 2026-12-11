"""Single-panel design figure: where the information lives, and what it costs.

Left axis  per-patient noncentrality contributed by an arm at that dose.
Right axis the total number of patients needed for 80% power if every arm sat
           at that dose, which is just lambda_crit divided by the left axis.
"""

import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from fit_families import RES

with open(os.path.join(RES, "toptimal.json"), encoding="utf-8") as fh:
    T = json.load(fh)

H = T["hill"]
C = T["percol_capped"]
LAM = T["lam_crit"]
POT = T["potency"]

grid = np.arange(0.2, 30.0, 0.05)


def p_hill(d):
    p0, pmax, K, h = H[0], H[1], H[2], H[3]
    return p0 + (1 - p0) * pmax * d ** h / (K ** h + d ** h)


def p_perc(d):
    p0, pmax, lam, d0, beta = C[0], C[1], C[2], C[3], C[4]
    x = np.maximum(d - d0, 0.0)
    return p0 + (1 - p0) * pmax * (1 - np.exp(-lam * x ** beta))


p1, p2 = p_hill(grid), p_perc(grid)
pbar = 0.5 * (p1 + p2)
info = (p1 - p2) ** 2 / np.clip(pbar * (1 - pbar), 1e-12, None)

fig, ax = plt.subplots(figsize=(7.4, 4.2))
ax.plot(grid, info, color="#1b4f72", lw=2.0)

ax.axvspan(0, 10, color="#bdc3c7", alpha=0.30, lw=0)
ax.text(5.0, 0.88 * info.max(), "lecanemab\napproved range", ha="center",
        va="top", fontsize=8, color="#34495e")

best = T["single_point_designs"][3]
ax.axvline(best["optimal_dose"], color="#c0392b", lw=1.2, ls="--")
ax.text(best["optimal_dose"] + 0.5, 0.55 * info.max(),
        "optimum %.1f mg kg$^{-1}$\n%s patients" % (
            best["optimal_dose"],
            "{:,.0f}".format(best["n_total_for_80pct"])),
        fontsize=8, color="#c0392b", va="top")

ax.set_xlabel("dose per infusion (mg kg$^{-1}$, lecanemab-equivalent)")
ax.set_ylabel("information per patient  $\\lambda$")
ax.set_xlim(0, 30)
ax.set_ylim(0, 1.05 * info.max())

ax2 = ax.twinx()
with np.errstate(divide="ignore", invalid="ignore"):
    need = np.clip(np.where(info > 1e-9, LAM / info, np.nan), 3e3, 5e5)
ax2.plot(grid, need, color="#7f8c8d", lw=1.0, ls=":")
ax2.set_yscale("log")
ax2.set_ylim(3e3, 5e5)
ax2.set_ylabel("patients for 80% power", color="#7f8c8d", fontsize=9)
ax2.tick_params(axis="y", colors="#7f8c8d", labelsize=8)

ax.spines[["top"]].set_visible(False)
ax.tick_params(labelsize=8)
fig.tight_layout()
out = os.path.join(RES, "toptimal.png")
fig.savefig(out, dpi=220)
print("saved", out)
