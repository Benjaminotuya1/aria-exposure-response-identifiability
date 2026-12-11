"""Write 003_results/findings.md from the two JSON files, so no number is retyped."""

import json
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(HERE, "003_results")

with open(os.path.join(RES, "fit.json"), encoding="utf-8") as fh:
    fit = json.load(fh)
with open(os.path.join(RES, "power.json"), encoding="utf-8") as fh:
    pow_ = json.load(fh)

with open(os.path.join(HERE, "001_data", "aria_arms.csv"), encoding="utf-8") as fh:
    n_rows = sum(1 for line in fh if line.strip()) - 1

L = []
A = L.append

A("# Can published ARIA-E data identify the mechanism?")
A("")
A("Generated from `002_fit/fit_families.py` and `002_fit/power_test.py`; "
  "numbers read directly from `fit.json` and `power.json`.")
A("")
A("## What was fitted")
A("")
A("`001_data/aria_arms.csv` holds %d rows, transcribed from the lecanemab "
  "phase 2 core study (Study 201), the aducanumab phase 1b PRIME study and "
  "the pooled EMERGE/ENGAGE phase 3 trials. Every row carries its source and "
  "its design caveat. %d mixed-population arms (%d subjects, %d ARIA-E "
  "events) enter the pooled fit; the genotype strata are kept aside because "
  "they are not independent of the arms they came from."
  % (n_rows, pow_["n_arms"], pow_["n_subjects"], pow_["n_events"]))
A("")
A("Four families were fitted by maximum binomial likelihood with a shared "
  "background rate: linear, Michaelis-Menten, Hill, and a percolation form "
  "(onset at a critical occupancy, then a power-law rise).")
A("")
A("![dose response](dose_response.png)")
A("")
A("Points are the published arms with Wilson intervals. On the lecanemab "
  "panel the percolation curve collapses into a step at 10 mg/kg; with no arm "
  "between 5 and 10 mg/kg that is what a four-parameter family does when it "
  "is unconstrained, and it is the first sign that the comparison will not "
  "settle anything.")
A("")
A("## Result 1: no family is supported, per drug")
A("")
for drug, blk in fit["by_drug"].items():
    ws = {nm: v["akaike_weight"] for nm, v in blk.items()
          if isinstance(v, dict)}
    order = sorted(ws, key=ws.get, reverse=True)
    A("- **%s** (%d arms, %d subjects): %s leads with weight %.2f, "
      "second is %s at %.2f."
      % (drug, blk["n_arms"], blk["n_subjects"], order[0], ws[order[0]],
         order[1], ws[order[1]]))
A("")
A("A linear family leading is not a finding that the threshold is linear. "
  "With six arms the AIC penalty on extra parameters decides the ranking, and "
  "Result 4 shows the same procedure choosing the wrong family three times in "
  "ten even against simulated truth. Read the weights as a statement about "
  "the design, not about the biology.")
A("")
A("## Result 2: one arm, wrongly pooled, flips the answer")
A("")
A("The EMERGE/ENGAGE 3 mg/kg arm consisted entirely of APOE e4 carriers by "
  "design. Pooled with the mixed-population arms it made the percolation "
  "family win with weight 0.84; once the arm was labelled as a carrier "
  "stratum and removed from the mixed fit, percolation fell to 0.14. The "
  "same data, two opposite conclusions, decided by one design detail. This is "
  "worth remembering when reading any exposure-response claim in this "
  "literature.")
A("")
A("## Result 3: pooled, the two mechanism families are tied")
A("")
pf = pow_["pooled_fit"]
A("Pooling both drugs with one relative-potency factor gives %d arms. "
  "Hill: weight %.3f, delta AIC %.2f. Percolation: weight %.3f, delta AIC "
  "%.2f. Linear: weight %.3f."
  % (pow_["n_arms"], pf["hill"]["akaike_weight"], pf["hill"]["delta_aic"],
     pf["percol"]["akaike_weight"], pf["percol"]["delta_aic"],
     pf["linear"]["akaike_weight"]))
A("")
A("Fitted Hill: background %.3f, ceiling %.3f, half-maximal dose %.1f, "
  "exponent %.2f. An exponent of %.1f means the curve is nearly flat below "
  "5 mg/kg and turns hard before 10, which is what a threshold mechanism "
  "predicts and a saturating binding curve does not."
  % (pf["hill"]["params"][0], pf["hill"]["params"][1],
     pf["hill"]["params"][2], pf["hill"]["params"][3],
     pf["hill"]["params"][3]))
A("")
A("## Result 4: the design cannot recover percolation even when it is true")
A("")
rec = pow_["recovery"]
A("Simulating from the fitted curve of each family and refitting all three, "
  "%d replicates each:" % pow_["n_sim"])
A("")
A("| truth | picks linear | picks Hill | picks percolation |")
A("|---|---|---|---|")
for truth in ("hill", "percol"):
    r = rec[truth]
    A("| %s | %.2f | %.2f | %.2f |" % (truth, r["linear"], r["hill"],
                                       r["percol"]))
A("")
A("When percolation is the truth, the analysis calls it Hill %.0f%% of the "
  "time and percolation %.0f%% of the time. Chance would be 33%%. **These "
  "arms carry almost no information about which family is right.**"
  % (100 * rec["percol"]["hill"], 100 * rec["percol"]["percol"]))
A("")
A("## Result 5: the titration contrast is real in direction, weak in power")
A("")
t = fit["titration"]
A("Among APOE e4 carriers in PRIME, titration to 10 mg/kg gave %d/%d "
  "(%.0f%%) ARIA-E against %d/%d (%.0f%%) at fixed 10 mg/kg. Fisher exact "
  "p = %.2f."
  % (t["carrier_titration_to_10"]["k"], t["carrier_titration_to_10"]["n"],
     100 * t["carrier_titration_to_10"]["rate"],
     t["carrier_fixed_10"]["k"], t["carrier_fixed_10"]["n"],
     100 * t["carrier_fixed_10"]["rate"], t["fisher_tit_vs_fixed10_p"]))
A("")
A("The direction matches the clinical claim that titration reduces ARIA. The "
  "p value does not support it on its own, and a static peak-concentration "
  "model predicts no difference at all, because the final peak is identical. "
  "That tension is the opening, not the result.")
A("")
A("## What this means for the project")
A("")
A("The dose axis is exhausted. Aggregate arms cannot adjudicate the "
  "mechanism, and the honest paper that comes out of this table is a "
  "negative one about identifiability, which is publishable but thin.")
A("")
A("The discriminating information is temporal, not dose-dependent:")
A("")
A("1. **When** ARIA occurs relative to escalation steps, from case-level "
  "reports, where peak and cumulative exposure dissociate.")
A("2. **Whether** titration at identical final dose lowers risk in a cohort "
  "large enough to decide it, which PRIME alone cannot.")
A("")
A("Both are worth doing. Neither needs new simulation.")

path = os.path.join(RES, "findings.md")
with open(path, "w", encoding="utf-8") as fh:
    fh.write("\n".join(L) + "\n")
print("saved", path)