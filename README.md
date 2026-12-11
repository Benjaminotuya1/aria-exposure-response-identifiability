# Threshold and Smooth ARIA-E Models Are Observationally Equivalent: Pooled Identifiability and Design Analysis

Code, arm-level data and result files for the manuscript

> *Threshold and Smooth Exposure-Response Models Are Observationally Equivalent for
> Antibody-Related ARIA-E: A Pooled Identifiability and Design Analysis*
> Benjamin Goodluck Otuya, Department of Human Physiology, Ahmadu Bello University,
> Zaria, Kaduna State, Nigeria. ORCID 0009-0005-9583-6728.

## What the analysis asks

Anti-amyloid antibody ARIA-E (amyloid-related imaging abnormalities with edema or
effusion) is often described either as a sharp threshold response or as a smooth,
saturating rise. This archive does not claim which mechanism is correct. It asks:

1. Can published arm-level exposure-response data distinguish the two pictures,
   once the model families are compared fairly (same finite ceiling, shared
   background risk)?
2. Which response parameters are identifiable from aggregate arm data, and which
   are not?
3. What design would be required to separate the two mechanisms if the existing
   literature cannot?

## Data

`001_data/aria_arms.csv` holds 26 trial arms assembled from published sources:

- lecanemab Study 201 phase 2 core (van Dyck et al., *N Engl J Med* 2023);
- aducanumab PRIME phase 1b (sponsor phase 1b report; counts to be checked against
  the clinical study report);
- EMERGE/ENGAGE phase 3 (Salloway et al., *JAMA Neurol* 2022).

Columns: `drug, trial, arm, dose_mg_kg, interval_wk, genotype, n, events, source,
note`. The primary pooled fit uses the 13 mixed-genotype (`all`) arms; genotype-
stratified arms and the EMERGE/ENGAGE 3 mg/kg all-carrier arm are excluded from the
primary fit and retained only as sensitivity checks. No individual-level patient
data were accessed.

## Repository layout

```
001_data/
  aria_arms.csv                  arm-level counts and source codes

002_fit/
  fit_families.py                binomial ML fit of the candidate families; fit.json
  equivalence.py                 Hill vs capped percolation equivalence; equivalence.json
  rigor.py                       shared-shape LRT, beta-binomial, leave-one-arm-out; rigor.json
  toptimal.py                    T-optimal design and noncentrality; toptimal.json
  stratum_sensitivity.py         mixed-only vs mixed+all-carrier arm; stratum_sensitivity.json
  power_test.py                  discarded prospective simulation (convergence failure; see SI S3)
  make_equivalence_figure.py     Figure 1 from the fit and equivalence output
  make_toptimal_figure.py        Figure 2 from the design output
  make_figure.py                 legacy first-pass figure (superseded)
  make_findings.py               legacy first-pass findings dump (superseded)
  make_findings_v2.py            legacy findings dump (superseded)

003_results/                     fit/equivalence/rigor/toptimal/stratum JSONs and figures
004_mdp/
  solve_mdp.py                   finite-horizon escalation prototype; reads equivalence.json
005_results/
  mdp.json                       prototype calibration (reported as a negative result)
006_manuscript/
  build_package.py               regenerates the manuscript/SI/highlights/title-page/cover DOCX
```

## Reproduction

Environment: Python 3.10+, with `numpy`, `scipy` and `matplotlib`;
`python-docx` is required only to regenerate the DOCX package.

Run the fitting chain from the `002_fit` directory in this order:

```bash
python fit_families.py
python equivalence.py
python rigor.py
python toptimal.py
python stratum_sensitivity.py
python make_equivalence_figure.py
python make_toptimal_figure.py
python ../004_mdp/solve_mdp.py
```

The scripts read `001_data/aria_arms.csv` and write their JSONs/figures under
`003_results/` and `005_results/`. Numbers in the manuscript are read from these
JSONs; none are typed by hand.

## Key results

- The Hill and finite-ceiling percolation curves differ by at most 1.6 percentage
  points over the studied dose range; neither AIC nor BIC favours one mechanism over
  the other. Transition sharpness is not identifiable from aggregate arm data.
- Identified quantities: background risk, ceiling, midpoint, and a 2.54-fold
  per-mg/kg potency ratio for aducanumab relative to lecanemab.
- A discriminating study must bracket about 17 mg/kg lecanemab-equivalent, on the
  order of 5,600 patients; the published arms carry roughly 15% pairwise power.
- Pooling an ε4-enriched arm without a carrier covariate reverses model selection.
- The escalation MDP prototype could not reproduce the observed titration benefit
  from cumulative exposure alone; the identified missing state variable is the
  escalation step size. This extension is reported as an unimplemented negative
  result, not a validated dosing policy.

## License and reuse

Analysis code and the aggregated arm table are released for reproducibility. Trial
data remain the property of the trial sponsors.
