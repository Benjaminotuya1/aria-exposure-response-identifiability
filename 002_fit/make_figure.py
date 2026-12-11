"""Figure: published ARIA-E arms with Wilson intervals, and the fitted families."""

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(HERE, "003_results")


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def main():
    with open(os.path.join(RES, "fit.json"), encoding="utf-8") as fh:
        rep = json.load(fh)

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.6), sharey=True)
    colours = {"hill": "#1f4e79", "percol": "#b03a2e", "mm": "#7f8c8d",
               "linear": "#a6acaf"}

    for ax, drug in zip(axes, ["lecanemab", "aducanumab"]):
        blk = rep["dose_response"][drug]
        obs = blk["observed"]
        for o in obs:
            lo, hi = wilson(o["k"], o["n"])
            ax.errorbar(o["dose"], o["rate"], yerr=[[o["rate"] - lo], [hi - o["rate"]]],
                        fmt="o", ms=4.5, color="black", capsize=2.5,
                        elinewidth=0.8, zorder=5)
        grid = np.array(blk["grid"])
        for name in ("linear", "mm", "hill", "percol"):
            ax.plot(grid, blk["curves"][name], color=colours[name],
                    lw=1.6 if name in ("hill", "percol") else 1.0,
                    ls="-" if name in ("hill", "percol") else "--",
                    label=name)
        ax.set_xlim(0, 12.5)
        ax.set_ylim(0, 1.0)
        ax.set_xlabel("dose per infusion (mg kg$^{-1}$)")
        ax.set_title("lecanemab" if drug == "lecanemab" else "aducanumab",
                     fontsize=10)
        ax.grid(alpha=0.25, lw=0.5)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("ARIA-E incidence")
    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    out = os.path.join(RES, "dose_response.png")
    fig.savefig(out, dpi=300)
    print("saved", out)


if __name__ == "__main__":
    main()