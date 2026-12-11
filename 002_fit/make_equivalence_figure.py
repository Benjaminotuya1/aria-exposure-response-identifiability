"""Figure for the equivalence result: the two mechanism families predict the
same curve, and the gap between them is smaller than binomial noise can see.

Panel A  observed arms on the lecanemab-equivalent dose axis, with the fitted
         Hill and capped-percolation curves overlaid, and the unbounded
         percolation from the first pass shown for contrast.
Panel B  the absolute difference between the two fair fits, against the
         resolution of a 100- and a 1000-patient arm.
"""

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from fit_families import RES

with open(os.path.join(RES, "equivalence.json"), encoding="utf-8") as fh:
    eq = json.load(fh)
with open(os.path.join(RES, "fit.json"), encoding="utf-8") as fh:
    fit = json.load(fh)

POTENCY = float(np.exp(-eq["fits"]["hill"]["params"][-1]))

grid = np.arange(0.05, 26.01, 0.05)


def curve(fam):
    p = eq["fits"][fam]["params"][:-1]
    if fam == "hill":
        p0, pmax, K, h = p
        return p0 + (1 - p0) * pmax * grid ** h / (K ** h + grid ** h)
    if fam == "percol":
        p0, lam, d0, beta = p
        x = np.maximum(grid - d0, 0.0)
        return p0 + (1 - p0) * (1 - np.exp(-lam * x ** beta))
    if fam == "percol_capped":
        p0, pmax, lam, d0, beta = p
        x = np.maximum(grid - d0, 0.0)
        return p0 + (1 - p0) * pmax * (1 - np.exp(-lam * x ** beta))
    raise KeyError(fam)


c_hill, c_cap, c_perc = curve("hill"), curve("percol_capped"), curve("percol")

fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.3),
                         gridspec_kw={"width_ratios": [1.25, 1.0]})

ax = axes[0]
ax.plot(grid, c_hill, color="#1b4f72", lw=2.0, label="Hill (5 parameters)")
ax.plot(grid, c_cap, color="#c0392b", lw=2.0, ls="-",
        label="Percolation, finite ceiling")
ax.plot(grid, c_perc, color="#c0392b", lw=1.2, ls="--", alpha=0.55,
        label="Percolation, ceiling free (first pass)")

for drug, marker, colour in (("lecanemab", "o", "#1b4f72"),
                             ("aducanumab", "s", "#7d3c98")):
    obs = fit["dose_response"][drug]["observed"]
    xs = np.array([o["dose"] for o in obs])
    ys = np.array([o["rate"] for o in obs])
    ns = np.array([o["n"] for o in obs])
    if drug == "aducanumab":
        xs = xs * POTENCY
    se = np.sqrt(np.clip(ys * (1 - ys), 1e-6, None) / ns)
    ax.errorbar(xs, ys, yerr=1.96 * se, fmt=marker, ms=5.5, color=colour,
                ecolor=colour, elinewidth=1.0, capsize=2.5, alpha=0.85,
                label="%s arms" % drug)

ax.set_xlabel("dose per infusion (mg kg$^{-1}$, lecanemab-equivalent)")
ax.set_ylabel("ARIA-E incidence")
ax.set_xlim(0, 26)
ax.set_ylim(0, 0.55)
ax.legend(frameon=False, fontsize=7.5, loc="upper left")
ax.set_title("A  the same curve, two mechanisms", loc="left", fontsize=10)

ax = axes[1]
diff = np.abs(c_hill - c_cap)
ax.plot(grid, diff, color="#1b4f72", lw=2.0, label="|Hill $-$ percolation|")

for n_arm, ls in ((100, ":"), (1000, "--")):
    floor = 2 * 1.96 * np.sqrt(np.clip(c_hill * (1 - c_hill), 1e-6, None) / n_arm)
    ax.plot(grid, floor, color="#7f8c8d", lw=1.0, ls=ls,
            label="binomial resolution, n = %d" % n_arm)

ax.fill_between(grid, 0, diff, color="#1b4f72", alpha=0.15)
peak = float(np.max(diff))
j = int(np.argmax(diff))
ax.annotate("max %.1f points\nat %.0f mg kg$^{-1}$" % (100 * peak, grid[j]),
            xy=(grid[j], peak), xytext=(grid[j] + 1.2, peak + 0.028),
            fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.8, color="k"))
ax.set_xlabel("dose per infusion (mg kg$^{-1}$, lecanemab-equivalent)")
ax.set_ylabel("absolute difference in predicted incidence")
ax.set_xlim(0, 26)
ax.set_ylim(0, 0.10)
ax.legend(frameon=False, fontsize=7.5, loc="upper left")
ax.set_title("B  beneath the noise floor", loc="left", fontsize=10)

for a in axes:
    a.spines[["top", "right"]].set_visible(False)
    a.tick_params(labelsize=8)

fig.tight_layout()
out = os.path.join(RES, "equivalence.png")
fig.savefig(out, dpi=220)
print("saved", out)
