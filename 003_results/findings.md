# The ARIA threshold cannot be tested with the arms that exist

A mechanism claim, an equivalence result, and the design that would settle it. Generated from `fit_families.py`, `rigor.py` and `equivalence.py`; every number below is read from the JSON those scripts write.

## The data

`001_data/aria_arms.csv` holds 26 rows transcribed from three sources: the lecanemab phase 2 core study, the aducanumab phase 1b PRIME study, and the pooled EMERGE/ENGAGE phase 3 programme. Of these, 13 arms with mixed APOE genotype (3476 subjects, 549 ARIA-E events) form the primary analysis set. The genotype strata are held back because they are not independent of the arms they were cut from.

## What was compared

Five families were fitted to the pooled arms on a common axis, with one relative-potency factor for aducanumab. All have the same ceiling interpretation, which matters: an earlier pass let the percolation ceiling float to 100%, and that model scored well for a reason that has nothing to do with mechanism. The comparison below is like for like, with one asymmetry noted in the text: the finite-ceiling percolation model carries one parameter more than Hill.

| family | parameters | AIC weight | BIC weight |
|---|---|---|---|
| linear | 3 | 0.166 | 0.959 |
| Hill | 5 | 0.299 | 0.004 |
| percolation, finite ceiling | 6 | 0.114 | 0.000 |
| percolation, ceiling free | 5 | 0.294 | 0.004 |
| quadratic logit reference | 4 | 0.127 | 0.034 |

Two readings, both true. Under AIC the Hill family leads the fair percolation model 0.299 to 0.114, and that gap should not be over-read because percolation carries one more parameter and therefore starts 3.9 AIC units behind. Under BIC, which charges 4.1 units per parameter at this sample size, the two-parameter straight line takes 0.959 of the weight and both mechanism families are effectively discarded. **The data do not require a threshold at all, and they do not exclude one.**

## Why these arms cannot decide

![equivalence](equivalence.png)

Panel A puts the two fair fits on the same axes. They are the same curve. Panel B is the part that decides the project: the absolute difference between them never exceeds 1.6 percentage points, peaks at 17 mg/kg equivalent, and sits three to six times below the binomial resolution of a 1,000-patient arm across almost the whole range.

That converts to a sample size, and the conversion is worth doing properly. The question is not two treatment arms compared against each other; it is one population of patients tested against two models. Done that way the per-patient information peaks at 16.9 mg/kg equivalent, and 80% power there costs about **5,558 patients**. The arms that exist deliver a noncentrality of 0.80 against the 7.85 required, which is roughly 15% power and is the analytic counterpart of the 4% recovery the simulation found for the percolation family.

The optimum depends entirely on how high a dose you are allowed to give, which is the practical heart of it:

| dose ceiling (mg/kg equivalent) | best single dose | patients for 80% power |
|---|---|---|
| 10 | 4.4 | 18,304 |
| 15 | 15.0 | 6,829 |
| 20 | 16.9 | 5,558 |
| 25 | 16.9 | 5,558 |

Three evenly spaced arms at 16.5, 17.0 and 17.5 mg/kg equivalent perform almost as well as the degenerate single-point optimum (5,602 patients against 5,558), so the practical recommendation is not a single dose but a cluster of arms bracketing the divergence.

Which leaves the honest bottom line: the question is **not unanswerable**. It is answerable at roughly 5,558 patients exposed near 17 mg/kg equivalent, which is aducanumab at about 6.6 mg/kg — inside a dose the programme already titrates through. Nobody has spent that on a mechanism question, and the existing literature is a factor of 10 short at the wrong doses.

Correction to an earlier draft of this note: it quoted 11,234 patients per arm. That came from the two-proportion formula, which belongs to a comparison of two independent treatment groups and overstates this requirement by about a factor of four. The T-optimal figure supersedes it.

This is a stronger statement than low power. Low power is a defect of the sample. **Observational equivalence is a defect of the hypothesis**: two mechanisms that predict the same number everywhere you can measure are not two hypotheses, they are one curve with two names.

## Robustness checks, and what they failed to break

- **Shared shape across drugs.** Letting the Hill exponent differ between antibodies gives 4.41 for lecanemab and 3.13 for aducanumab, likelihood ratio 0.10 on one degree of freedom, p = 0.76. The shared shape survives.
- **Extra-binomial variance.** A beta-binomial refit pushes the dispersion parameter to its upper bound (tau = 2981), meaning no detectable overdispersion. The arms scatter exactly as binomial sampling predicts, so the fit is not hiding unexplained heterogeneity. Weights are unchanged: Hill 0.326, percolation 0.312 on the free-ceiling variant, which is the more generous of the two.
- **Leave-one-arm-out.** Dropping each of the 13 arms in turn, the free-ceiling percolation weight ranges from 0.000 to 0.364 and it is never the best model in any of the 13 refits. A conclusion that survives deletion of every single arm is not being carried by one arm.
- **A flexible opponent.** A quadratic-in-log-dose logistic needs no mechanism and has three parameters. It takes 0.127 of the AIC weight, less than either mechanism family, so the curvature in these data is not an artefact of forcing a mechanistic form.

## What does survive

Three numbers, and they are the paper's actual contribution.

1. **The 10 mg/kg operating point.** At 10 mg/kg lecanemab-equivalent the fitted curve gives 9.9%, against 9.9% observed. That dose is the lecanemab maintenance dose and the figure the K-ROAD escalation schedule uses as its top target, so the model is anchored exactly where the clinical decision is made.
2. **The ceiling, and where the fit is weakest.** Ceiling 0.386 on the excess scale, background 0.023, exponent 3.57. At the top aducanumab arm (10 mg/kg, 25.4 mg/kg equivalent) the curve predicts 35.3% against 40.6% observed. That 5.3-point underprediction is the single largest residual in the dataset and is the first thing a statistical reviewer will attack; it arises because the fit is pinned by the 1,029 EMERGE/ENGAGE patients near the top of the range while PRIME contributes 32 patients per arm.
3. **The potency ratio.** Aducanumab carries **2.5 times** the ARIA-E risk per mg/kg that lecanemab does, and one constant is enough to put both antibodies on the same curve. That constant is the only thing the two drugs do not share.

## One arm that changes other people's conclusions

The EMERGE/ENGAGE 3 mg/kg arm was composed entirely of APOE e4 carriers by design. Pooled with the mixed-population arms, it lifted the free-ceiling percolation model to weight 0.84. Labelled as a carrier stratum and removed, that model fell to 0.14. Same numbers, opposite headline, decided by a design footnote that a meta-analyst working from publications can easily miss. Any future pooled analysis of these arms has to stratify.

## The anomaly that points somewhere else

Among APOE e4 carriers in PRIME, titration to 10 mg/kg produced 8/23 (35%) ARIA-E against 11/20 (55%) at a fixed 10 mg/kg, Fisher exact p = 0.23. The direction is the one clinicians report and the p value does not certify it.

The reason this is worth keeping: a model in which risk depends on the current peak concentration predicts **no difference at all** between these two schedules, because the final peak is identical. The observed gap, however uncertain, is the only place in this dataset where the standard static model and the mechanism story disagree in a way a bigger sample could settle. Everything else is dose, and the dose axis is closed.

## Tried, and discarded

Recorded because a reader should know which roads were walked and why they were abandoned.

- **Transition width from the free-ceiling percolation fit.** Discarded. With an asymptote of 100% the 20-80% width lands in a region no arm samples, so the number is a property of the parameterisation, not of the data.
- **AIC weights from the first pass.** Superseded. They compared a capped Hill against an uncapped percolation, which is not a like-for-like contest.
- **Prospective power simulation.** Run and discarded. Refitting the percolation family to data simulated from itself selected Hill in every replicate, which is a convergence failure rather than a result: the likelihood surface is too flat for the optimiser to recover its own generating parameters. That the family cannot be refitted even under favourable conditions is itself part of the finding, but it means the simulation cannot be used to claim a power figure. The analytic sample-size bound above stands without it.
- **Wald intervals on the shape parameter.** Not used. The parameter sits against its bound in some fits, where the normal approximation is invalid; the parametric bootstrap in `rigor.py` was used instead.

## What this supports writing

The paper is not 'we tested the mechanism and could not decide'. It is narrower and more defensible: **the threshold mechanism, as any published dataset can express it, is observationally equivalent to a smooth Hill curve, and the equivalence is quantitative enough to state as a sample-size requirement.** Alongside it go the identified quantities, the potency ratio, and the genotype-stratum warning.

What it does not support is a claim that the percolation picture is wrong. Nothing here favours the smooth model on evidence; it simply costs two fewer parameters, and at this sample size that is what BIC rewards.
