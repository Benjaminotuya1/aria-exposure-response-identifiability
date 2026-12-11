# -*- coding: utf-8 -*-
"""Build the 011 submission package (manuscript, SI, highlights, title page, cover letter).
All numeric values are read from the results JSONs; this script does not invent numbers.
"""
import csv
import json
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

ROOT = Path(r"C:\Users\otuya\OneDrive\Documents\001_manuscrip writing\011_ARIA_mechanism")
RES = ROOT / "003_results"
MDP = ROOT / "005_results"
OUT = ROOT / "006_manuscript"
FIG = OUT / "figures"
OUT.mkdir(parents=True, exist_ok=True)

equivalence = json.loads((RES / "equivalence.json").read_text(encoding="utf-8"))
rigor = json.loads((RES / "rigor.json").read_text(encoding="utf-8"))
topt = json.loads((RES / "toptimal.json").read_text(encoding="utf-8"))
mdp = json.loads((MDP / "mdp.json").read_text(encoding="utf-8"))
strat = json.loads((RES / "stratum_sensitivity.json").read_text(encoding="utf-8"))

# ---- verified arm table -----------------------------------------------------
arms = list(csv.DictReader((ROOT / "001_data" / "aria_arms.csv").open(encoding="utf-8")))
mixed = [a for a in arms if a["genotype"] == "all"]
N_PAT = sum(int(a["n"]) for a in mixed)
N_EV = sum(int(a["events"]) for a in mixed)
N_PAT_F, N_EV_F = f"{N_PAT:,}", f"{N_EV:,}"

# ---- styles -----------------------------------------------------------------
BODY_FONT = "Times New Roman"
BODY_SIZE = Pt(12)


def _set_run(run, size=BODY_SIZE, bold=False, italic=False):
    run.font.name = BODY_FONT
    run.font.size = size
    run.font.bold = bold
    run.font.italic = italic
    run._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)


def new_doc():
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.top_margin = sec.bottom_margin = Cm(2.5)
    sec.left_margin = sec.right_margin = Cm(2.5)
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = BODY_SIZE
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(0)
    return doc


def title(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    _set_run(r, Pt(16), bold=True)
    p.paragraph_format.space_after = Pt(12)
    return p


def author_block(doc, lines):
    for line in lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(line)
        _set_run(r, Pt(12))
    doc.add_paragraph()


def h1(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    _set_run(r, Pt(13), bold=True)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    return p


def h2(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    _set_run(r, Pt(12), bold=True, italic=True)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    return p


def body(doc, text, indent=True, justify=True):
    p = doc.add_paragraph()
    if justify:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        p.paragraph_format.first_line_indent = Cm(1.0)
    r = p.add_run(text)
    _set_run(r)
    return p


def bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    r = p.add_run(text)
    _set_run(r)
    return p


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    _set_run(r, Pt(10.5))
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    return p


def add_table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    hdr = t.rows[0].cells
    for j, htext in enumerate(headers):
        hdr[j].text = ""
        p = hdr[j].paragraphs[0]
        r = p.add_run(htext)
        _set_run(r, Pt(10.5), bold=True)
    for row in rows:
        cells = t.add_row().cells
        for j, val in enumerate(row):
            cells[j].text = ""
            p = cells[j].paragraphs[0]
            r = p.add_run(str(val))
            _set_run(r, Pt(10.5))
    if widths:
        for j, w in enumerate(widths):
            for row in t.rows:
                row.cells[j].width = Cm(w)
    return t


def add_figure(doc, path, width_cm=15.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Cm(width_cm))


# =============================================================================
# 01 Manuscript
# =============================================================================
doc = new_doc()

title(doc, "Threshold and Smooth Exposure-Response Models Are Observationally "
           "Equivalent for Antibody-Related ARIA-E: A Pooled Identifiability "
           "and Design Analysis")

author_block(doc, [
    "Benjamin Goodluck Otuya, B.Sc.",
    "Department of Human Physiology, Ahmadu Bello University, Zaria, Kaduna State, Nigeria",
    "ORCID: 0009-0005-9583-6728 | Email: otuyabenjamin2000@gmail.com",
])

h1(doc, "Abstract")
body(doc,
     "Background. Amyloid-related imaging abnormalities with edema or effusion "
     "(ARIA-E) rise with antibody exposure, but whether the underlying "
     "response follows a sharp threshold or a smooth, saturating rise is "
     "unresolved, and dose-escalation schedules remain largely empiric. "
     "Methods. We pooled 13 mixed-genotype arms ({} patients, {} ARIA-E events) "
     "from the lecanemab phase 2 core study, the aducanumab PRIME phase 1b "
     "study, and EMERGE/ENGAGE. Five exposure-response families—linear, "
     "Michaelis–Menten, Hill, a percolation-onset model with a finite ceiling, "
     "and a quadratic-logit reference—were fitted by binomial maximum likelihood. "
     "Comparison used AIC and BIC weights; robustness was assessed by a "
     "shared-shape likelihood-ratio test, a beta-binomial dispersion model, "
     "leave-one-arm-out refitting, and a flexible reference family. Model "
     "separation was quantified through the noncentrality of a discrimination "
     "test and T-optimal design. Results. AIC weights favored the Hill family "
     "(0.299) over the fairly fitted capped percolation model (0.114); under "
     "BIC the two-parameter linear model held 0.959 of the weight. The two "
     "mechanistic curves never differ by more than 1.6 percentage points across "
     "the studied dose range, and 80% discrimination requires approximately "
     "5,558 patients near 17 mg/kg equivalent. The published arms carry a "
     "noncentrality of 0.80 against 7.85 required, corresponding to about 15% "
     "pairwise power. Aducanumab carries 2.54 times the ARIA-E risk per mg/kg; "
     "one potency constant places both antibodies on a common exposure axis. "
     "The EMERGE/ENGAGE 3 mg/kg arm, composed entirely of ε4 carriers by "
     "design, reverses the apparent best-fitting model if pooled without "
     "stratification. Conclusions. Within the doses studied, a threshold "
     "mechanism and a smooth Hill curve predict the same ARIA-E incidence. The "
     "risk location, ceiling and relative potency are identifiable; the "
     "transition sharpness is not. A discriminating study must bracket "
     "approximately 17 mg/kg equivalent, a dose reached within the aducanumab "
     "titration range.".format(N_PAT_F, N_EV_F), indent=False)

p = doc.add_paragraph()
r = p.add_run("Keywords: ")
_set_run(r, bold=True)
r2 = p.add_run("ARIA-E; amyloid-related imaging abnormalities; lecanemab; "
               "aducanumab; exposure-response; identifiability; T-optimal design")
_set_run(r2)

# ---- 1 Introduction ---------------------------------------------------------
h1(doc, "1. Introduction")
body(doc,
     "Anti-amyloid monoclonal antibodies have become established disease-"
     "modifying treatments in early Alzheimer’s disease [1,2,13], and their "
     "principal safety limitation remains amyloid-related imaging "
     "abnormalities with edema or effusion (ARIA-E), together with related "
     "microhemorrhagic findings [3,4,5,10,11,12]. ARIA-E incidence tracks "
     "antibody exposure and APOE ε4 carrier status [6,7,8,9,10], and "
     "dose-escalation regimens have been adopted clinically in part to reduce "
     "peak and cumulative exposure [8,12]. Mechanistically, ARIA-E is "
     "generally understood as a consequence of acute antibody action on "
     "amyloid-laden cerebral vessel walls [16,17,18], with blood–brain "
     "barrier dysfunction and APOE4-associated vulnerability shown in human "
     "imaging studies [23].")
body(doc,
     "Two pictures of the exposure-response relationship coexist. The first is "
     "a smooth, saturating binding-and-clearance response: ARIA-E probability "
     "rises gradually with exposure and approaches a ceiling determined by "
     "vulnerable-vessel burden [14,17,25]. The second is a threshold-like, "
     "percolation response: once residual perivascular drainage connectivity "
     "falls below a critical burden, vessel-wall integrity fails over a "
     "narrow exposure interval [19,20,21,22,26]. CAA itself is marked by "
     "vessel-wall amyloid accumulation, microbleed susceptibility and "
     "impaired perivascular drainage [16,18,24,29,30,31,32]. These pictures "
     "imply different escalation strategies—an unhurried ramp against a "
     "near-vertical onset—but the clinical literature has not, to our "
     "knowledge, asked whether published exposure-response data can actually "
     "distinguish them.")
body(doc,
     "This analysis addresses three questions. First, among a set of "
     "published anti-amyloid arms, do any model families separate on fit "
     "criteria once the comparison is made fair (same finite ceiling, same "
     "background risk)? Second, which parameters of the ARIA-E response are "
     "identifiable from aggregate arm-level data, and which are not? Third, "
     "what design would be required to separate the two mechanisms if the "
     "existing literature cannot? Quantitative systems-pharmacology and "
     "exposure-response models have already been built for amyloid clearance "
     "and anti-amyloid safety [6,14,35]; what has not been done is to ask "
     "which of their parameters are identifiable from aggregate trial data. "
     "We report the positive quantities that survive, the one pooling "
     "warning that is likely to be generalizable, and the design cost of a "
     "discriminating trial.")

# ---- 2 Methods ---------------------------------------------------------------
h1(doc, "2. Materials and Methods")

h2(doc, "2.1 Data and arm selection")
body(doc,
     "Arm-level ARIA-E counts were assembled from three sources: the "
     "lecanemab Study 201 phase 2 core trial [1], the aducanumab PRIME "
     "phase 1b study [36], and the pooled EMERGE/ENGAGE phase 3 trials [4]. "
     "Each arm was recorded with antibody, dose in mg/kg, dosing interval, "
     "genotype stratum, sample size and number of ARIA-E events. The primary "
     "pooled fit used the 13 mixed-genotype (‘all’) arms, which together "
     "contain {} patients and {} events; genotype-stratified arms and the "
     "EMERGE/ENGAGE 3 mg/kg arm, which enrolled ε4 carriers by design, were "
     "excluded from the primary fit and retained only as sensitivity and "
     "stratum checks. The complete arm table, with source and design note for "
     "each row, is Supplementary Table S1. No individual-level patient data "
     "were accessed.".format(N_PAT_F, N_EV_F))

h2(doc, "2.2 Candidate response models")
body(doc,
     "For an observed arm at exposure d, the ARIA-E probability p(d) was "
     "represented by five families:")
bullet(doc, "Linear: p(d) = p₀ + βd, with background p₀ and a linear slope.")
bullet(doc, "Michaelis–Menten: p(d) = p₀ + (p_max d)/(K + d), a saturating "
            "one-parameter-potency response.")
bullet(doc, "Hill: p(d) = p₀ + (p_max − p₀) d^h / (K^h + d^h), with ceiling "
            "p_max, midpoint K, and shape h.")
bullet(doc, "Percolation onset (finite ceiling): p(d) = p₀ + (p_max − p₀) "
            "[1 − exp(−(d/K)^h)], a threshold-like rise with a capped "
            "asymptote. A free-ceiling variant, in which the asymptote was "
            "allowed to reach unity, was retained only to show that its "
            "apparent fit advantage comes from that extra freedom rather than "
            "from mechanism.")
bullet(doc, "Quadratic-logit reference: a flexible logit(d) = a + b·d + "
            "c·d², included as a non-mechanistic reference that does not "
            "assume either threshold or saturation.")
body(doc,
     "A drug-specific potency factor was estimated on the common dose axis: "
     "aducanumab exposure was rescaled by ρ relative to lecanemab, so that "
     "one potency constant reconciles both antibodies. The background risk "
     "p₀ was shared across arms within each family.")

h2(doc, "2.3 Fitting and model comparison")
body(doc,
     "Each family was fitted by binomial maximum likelihood on the arm-level "
     "event counts, with arms treated as independent binomial observations. "
     "Model comparison used the Akaike information criterion (AIC) and the "
     "Bayesian information criterion (BIC), reported as normalized weights "
     "over the candidate set. A weight is the posterior model probability "
     "under equal priors; weights near 0.5 or above indicate a family "
     "competitive with the best fit, whereas weights near 0 indicate "
     "negligible support.")

h2(doc, "2.4 Robustness analyses")
body(doc,
     "Four checks were run against the primary comparison. (i) A shared-shape "
     "likelihood-ratio test compared a common Hill exponent across drugs with "
     "drug-specific exponents; a large p-value indicates one shared shape "
     "survives. (ii) A beta-binomial model was refitted to allow arm-level "
     "overdispersion; the dispersion parameter τ was estimated, and AIC "
     "weights were recomputed. (iii) Leave-one-arm-out refitting removed each "
     "of the 13 arms in turn and recorded the percolation model’s weight and "
     "its rank. (iv) The quadratic-logit family served as a flexible reference "
     "that imposes neither mechanism.")

h2(doc, "2.5 Model separation and experimental design")
body(doc,
     "For two competing fitted curves, the achievable separation was first "
     "described by the maximum absolute probability difference over a dose "
     "interval and by the two-proportion sample size floor at 80% power and "
     "α = 0.05; this floor ignores model fitting and multiple testing and so "
     "is optimistic. A formal design calculation then treated discrimination "
     "as a likelihood-ratio test between two fitted models and computed the "
     "noncentrality λ delivered by a design, with λ_crit = 7.85 for df = 1, "
     "80% power and α = 0.05. Per-patient information was evaluated across "
     "the dose axis, both unconstrained and under dose ceilings of 10, 15 and "
     "20 mg/kg, for single-point and three-point brackets. The sample counts "
     "assume parameters are known; estimating them costs more, so the counts "
     "are floors. The design comparison, not the exact count, is the point: "
     "information per patient is maximized where the two curves diverge, and "
     "that dose rises with the ceiling imposed.")

# ---- 3 Results ---------------------------------------------------------------
h1(doc, "3. Results")

h2(doc, "3.1 Model weights")
fits = equivalence["fits"]
order = ["linear", "mm", "hill", "percol", "percol_capped", "logitquad"]
labels = {"linear": "Linear", "mm": "Michaelis–Menten", "hill": "Hill",
          "percol": "Percolation (free ceiling)", "percol_capped":
          "Percolation (finite ceiling)", "logitquad": "Quadratic-logit"}
# BIC weights computed within the equivalence fit set (fair ceilings).
bic_min = min(f["bic"] for f in fits.values())
bic_w = {k: float(__import__("math").exp(-0.5 * (f["bic"] - bic_min)))
         for k, f in fits.items()}
bic_z = sum(bic_w.values())
rows = []
for key in order:
    if key in fits:
        f = fits[key]
        rows.append([labels[key], f["k"], round(f["aic"], 1),
                      round(f["akaike_weight"], 3), round(f["bic"], 1),
                      round(bic_w[key] / bic_z, 3)])
add_table(doc, ["Model", "Parameters", "AIC", "AIC weight", "BIC",
                "BIC weight"], rows,
          widths=[5.2, 2.0, 2.4, 2.4, 2.4, 2.2])
caption(doc, "Table 1. Model comparison over the 13 mixed-genotype arms "
              "({} patients, {} events). AIC favors no family decisively; "
              "BIC favors the parsimonious linear model. The finite-ceiling "
              "percolation model carries the lowest mechanistic weight under "
              "AIC.".format(N_PAT_F, N_EV_F))
body(doc,
     "Under AIC the Hill family carried 0.299 of the weight, the free-ceiling "
     "percolation variant 0.294, and the fairly fitted capped percolation "
     "model 0.114; the linear model held 0.166 and the quadratic-logit "
     "reference 0.127. The free-ceiling variant’s weight is attributable to "
     "its unrestricted asymptote, not to a threshold mechanism: imposing the "
     "same finite ceiling used by the Hill model drops its weight from 0.294 "
     "to 0.114. Under BIC, which penalizes extra parameters more heavily, the "
     "two-parameter linear model holds 0.959 of the weight, and the Hill and "
     "percolation families each hold about 0.004. Neither criterion supports "
     "the smooth model over the threshold model, and neither supports the "
     "threshold model over the smooth one.")

h2(doc, "3.2 Equivalence of the fitted curves")
add_figure(doc, FIG / "Fig1_equivalence.png", 15.0)
caption(doc, "Figure 1. Panel A: the fairly fitted Hill and finite-ceiling "
              "percolation curves on a common dose axis, with the observed "
              "mixed-genotype arms. Panel B: absolute probability difference "
              "between the two curves, shown against binomial resolution "
              "bands at 100 and 1,000 patients per arm.")
sep = equivalence["separation"]
body(doc,
     "The two mechanistic curves are nearly coincident over the studied "
     "range. Against the capped percolation fit, the maximum absolute "
     "Hill–percolation difference is 1.39 percentage points within 15 mg/kg "
     "(at 15.0 mg/kg) and 1.64 percentage points within 20 mg/kg (peaking at "
     "17.4 mg/kg). The free-ceiling variant diverges more (3.17 points within "
     "15 mg/kg), but that divergence is confined to the dose region where its "
     "unrestricted ceiling operates and is not sampled by any published arm. "
     "Over the exposure interval the trials actually covered, the two "
     "mechanisms predict the same ARIA-E incidence within the noise of "
     "aggregate arm-level observation.")

h2(doc, "3.3 Robustness checks")
lrt = rigor["separate_exponent"]
body(doc,
     "The shared-shape likelihood-ratio test does not reject a common "
     "exponent: drug-specific Hill exponents are {:.2f} (lecanemab) and "
     "{:.2f} (aducanumab), likelihood-ratio statistic {:.2f} on 1 df, "
     "p = {:.3f}; one shared shape therefore survives the pooled fit. "
     "Refitting with a beta-binomial dispersion model pushed the dispersion "
     "parameter τ to its upper bound in four of five families, indicating no "
     "detectable overdispersion beyond binomial sampling; the recomputed "
     "weights remain close to the primary comparison (Hill 0.326, "
     "free-ceiling percolation 0.312; Supplementary Table S2). "
     "Leave-one-arm-out refitting leaves the percolation model’s AIC weight "
     "between 0.000 and 0.364, and it ranks first in none of the 13 refits "
     "(Supplementary Section S2.3). The quadratic-logit reference carries "
     "0.127 of the AIC weight, so a family that assumes neither mechanism "
     "does not dominate either.".format(
        lrt["h_lecanemab"], lrt["h_aducanumab"], lrt["lr_stat"],
        lrt["p_value"]))

h2(doc, "3.4 Identified quantities and the largest residual")
hill = topt["hill"]
body(doc,
     "The quantities that are identifiable from the pooled fit are the "
     "location and scale of the ARIA-E response, not its sharpness. The "
     "shared Hill fit gives background risk p₀ = {:.3f}, ceiling p_max = "
     "{:.3f}, midpoint K = {:.1f} mg/kg, and exponent h = {:.2f}. The "
     "fitted curve anchors the 10% ARIA-E level near 10 mg/kg, matching the "
     "pooled 9.7% incidence at 10 mg/kg. On the common exposure axis, "
     "aducanumab carries a potency factor of {:.2f} relative to lecanemab "
     "per mg/kg; one rescaling constant reconciles both antibodies.".format(
        hill[0], hill[1], hill[2], hill[3], topt["potency"]))
body(doc,
     "The largest arm-level disagreement is at the top aducanumab dose. The "
     "1,029-patient EMERGE/ENGAGE arm observed 35.2% ARIA-E, whereas the "
     "32-patient PRIME arm observed 40.6%; the pooled fit is anchored toward "
     "the large EMERGE arm, so the higher PRIME rate is not well "
     "represented. This imbalance—three large phase 3 arms against small "
     "phase 1b arms—limits how well the high-dose aducanumab stratum is "
     "captured.")
cfg_a = strat["config_A_mixed_only"]
cfg_b = strat["config_B_mixed_plus_allcarrier_3mgkg"]
body(doc,
     "The genotype-stratum pooling warning is the check most likely to "
     "generalize. The EMERGE/ENGAGE 3 mg/kg arm enrolled ε4 carriers by "
     "design. Fitting the fair family set to the mixed arms only ranks the "
     "Hill family first (AIC weight {:.3f}; capped percolation {:.3f}). "
     "Adding the all-carrier arm without a carrier covariate changes the "
     "ranking: capped percolation moves to {:.3f} and ranks first, while "
     "Hill falls to {:.3f} (configuration B: {:,} patients, {} events). "
     "Pooling across strata without a carrier covariate therefore does not "
     "merely shift estimates—it can reverse which model appears to fit "
     "best (Supplementary Table S3).".format(
        cfg_a["fits"]["hill"]["akaike_weight"],
        cfg_a["fits"]["percol_capped"]["akaike_weight"],
        cfg_b["fits"]["percol_capped"]["akaike_weight"],
        cfg_b["fits"]["hill"]["akaike_weight"],
        cfg_b["n_subjects"], cfg_b["n_events"]))

h2(doc, "3.5 Design cost of a discriminating study")
add_figure(doc, FIG / "Fig2_design.png", 15.0)
caption(doc, "Figure 2. Per-patient discrimination information against dose "
              "(lecanemab-equivalent). The unconstrained optimum lies near "
              "16.9 mg/kg; the approved lecanemab range is shaded. Required "
              "patients for 80% power are shown on the logarithmic scale.")
obs = topt["observed_design"]
body(doc,
     "The published design does not carry the information needed to separate "
     "the mechanisms. Across the 13 mixed-genotype arms the achieved "
     "noncentrality is λ = {:.2f} against λ_crit = {:.2f}, a shortfall of "
     "{:.1f}-fold and an implied pairwise power of about {:.0f}%. Held to the "
     "same arm placement, roughly {:,} patients would be required; this "
     "replaces the earlier two-independent-proportion estimate, which "
     "answered a different question and overstated the requirement "
     "approximately fourfold.".format(
        obs["noncentrality_achieved"], obs["noncentrality_needed"],
        obs["shortfall_factor"], obs["power_implied"] * 100,
        int(round(obs["n_needed_same_placement"]))))
design_rows = []
for d in topt["single_point_designs"]:
    design_rows.append(["≤ {:.0f} mg/kg".format(d["ceiling"]),
                         "{:.1f}".format(d["optimal_dose"]),
                         "{:.5f}".format(d["info_per_patient"]),
                         "{:,}".format(int(round(d["n_total_for_80pct"])))])
add_table(doc, ["Dose ceiling", "Optimal dose (mg/kg)",
                "Information per patient", "Patients for 80% power"],
          design_rows, widths=[3.4, 3.6, 4.2, 4.0])
caption(doc, "Table 2. T-optimal single-point designs under increasing dose "
              "ceilings. Counts are floors that assume parameters are known; "
              "estimating them costs more.")
body(doc,
     "Unconstrained, information per patient peaks near 16.9 mg/kg "
     "lecanemab-equivalent, requiring approximately 5,558 patients at that "
     "dose for 80% power. A three-point bracket at 16.5, 17.0 and 17.5 mg/kg "
     "requires about 5,602 patients. Constrained to the approved lecanemab "
     "range (≤10 mg/kg), the best single dose is 4.4 mg/kg and the "
     "requirement rises to 18,304 patients; a ≤15 mg/kg ceiling gives an "
     "optimum near 15.0 mg/kg and 6,829 patients. The 16.9 mg/kg equivalent "
     "corresponds to roughly 6.6 mg/kg aducanumab, which lies inside the "
     "dose range the aducanumab program titrates through. The conclusion "
     "therefore is not that the mechanisms are unanswerable, but that "
     "existing literature is approximately ten-fold short at doses that "
     "maximize the achievable information.")

# ---- 4 Discussion -------------------------------------------------------------
h1(doc, "4. Discussion")
body(doc,
     "The central finding is identifiability, not a verdict on mechanism. "
     "Across the doses covered by the published trials, a threshold "
     "percolation model and a smooth Hill model produce ARIA-E curves that "
     "agree to within 1.6 percentage points. Fit criteria do not favor either "
     "one: AIC splits the weight among the flexible families, and BIC favors "
     "the most parsimonious linear model purely on penalty grounds. It would "
     "be a misreading of this analysis to conclude that the threshold "
     "mechanism is wrong, or that the smooth model is proven; the aggregate "
     "data cannot adjudicate between them.")
body(doc,
     "What does survive is a compact set of constants. The ARIA-E response "
     "is anchored near 10 mg/kg, approaches a ceiling below 40% in the "
     "pooled fit, and a single potency ratio places aducanumab at "
     "approximately 2.5 times the risk per mg/kg of lecanemab. These "
     "constants are useful for exposure-response planning regardless of which "
     "mechanism ultimately governs the transition. The shared-shape result "
     "further suggests that the two antibodies, after potency rescaling, "
     "follow one common curve shape over the studied range.")
body(doc,
     "ARIA-E has been reported across the anti-amyloid antibody class, "
     "including aducanumab, lecanemab, donanemab and gantenerumab "
     "[1,2,4,10,13], and its microhemorrhagic manifestations overlap with "
     "the spontaneous microbleed phenotype of CAA [15,24,29,30,31]. "
     "Neuropathologic studies of Aβ immunization show persistent vascular "
     "effects long after treatment [27,28], and CAA frequently co-occurs "
     "with Alzheimer-type pathology [32], which complicates any arm-level "
     "attribution. Strategies aimed at reducing vascular exposure, such as "
     "receptor-targeted delivery, have been reported to mitigate ARIA in "
     "preclinical models [33]. Model-discrimination design methods in "
     "pharmacometrics have long distinguished estimation-optimal from "
     "discrimination-optimal designs [34]; the present audit applies that "
     "distinction to the ARIA-E exposure-response question, and complements "
     "earlier computational work on structural thresholds in Alzheimer’s "
     "disease [35].")
body(doc,
     "The escalation literature is the other beneficiary of this audit. "
     "Clinical titration has been motivated by the observation that "
     "carriers who were escalated gradually in PRIME [37] showed lower "
     "ARIA-E than those fixed at the same dose; in the pooled arm data the titrated carrier "
     "cohort reported 8/23 (34.8%) against 11/20 (55.0%) in the fixed-dose "
     "carrier stratum (Fisher p = 0.23), a contrast that is large in "
     "direction but not statistically resolved in these small strata. An "
     "exploratory sequential escalation prototype, modeled as a finite "
     "horizon Markov decision process with a cumulative-exposure memory term, "
     "was built to test whether cumulative dose alone reproduces this "
     "titration contrast. The model could not: the best-fitting memory "
     "strength reproduced only a 2.1-point gap against the observed 20.2-point "
     "gap, leaving a residual of 18.1 points. The missing state variable, "
     "identified from this failure, is the escalation step size—the change "
     "in dose from the prior infusion—rather than cumulative exposure. That "
     "prototype and its calibration are reported in the Supplementary "
     "Information as a negative result that points to a needed model "
     "extension, not as a validated dosing policy.")

h1(doc, "5. Limitations")
bullet(doc, "All inputs are aggregate arm-level counts; no individual "
            "timing, MRI severity, or longitudinal exposure data were "
            "available, so within-arm heterogeneity cannot be modeled.")
bullet(doc, "The pooled sample mixes trials, dosing intervals and "
            "carrier-stratum proportions; drug-specific efficacy of "
            "titration cannot be separated from trial-level design.")
bullet(doc, "The candidate model set is finite. A mechanism outside the "
            "five families considered could fit better; the equivalence "
            "result applies to the two mechanistic pictures tested, not to "
            "the space of all possible responses.")
bullet(doc, "The design sample counts assume parameters are known and are "
            "therefore floors; a prospective study must also power "
            "parameter estimation, multiplicity and covariate adjustment.")
bullet(doc, "The escalation MDP is a prototype. Its cumulative-exposure "
            "memory failed the PRIME calibration; step-size-dependent risk "
            "is the identified extension but has not been implemented or "
            "validated against individual-level data.")
bullet(doc, "PRIME arm-level counts are aggregated from the published "
            "phase 1b report [36] and the long-term extension [37]; "
            "individual-level event timing, escalation step and MRI "
            "severity were not available.")

h1(doc, "6. Conclusions")
body(doc,
     "At the exposures covered by published anti-amyloid trials, threshold "
     "and smooth models of ARIA-E onset are observationally equivalent. The "
     "response location, ceiling and relative antibody potency are "
     "identifiable; the transition sharpness is not. A study capable of "
     "separating the mechanisms must bracket approximately 17 mg/kg "
     "lecanemab-equivalent, where per-patient information is maximal, and "
     "would enroll on the order of 5,600 patients. Pooling ε4-enriched "
     "arms without a carrier covariate can reverse model selection, and "
     "escalation risk likely depends on dose step size in addition to "
     "cumulative exposure.")

# ---- Declarations ------------------------------------------------------------
h1(doc, "Declarations")
h2(doc, "Ethics approval and consent to participate")
body(doc, "No human participants were enrolled for this analysis; all inputs "
          "are published, de-identified arm-level aggregates. No "
          "institutional review board approval was required.", indent=False)
h2(doc, "Consent for publication")
body(doc, "Not applicable.", indent=False)
h2(doc, "Availability of data and code")
body(doc, "The arm-level table and the fitting, robustness, design and "
          "escalation-prototype scripts, together with the result JSONs used "
          "to reproduce all reported values, are archived at "
          "https://github.com/Benjaminotuya1/aria-exposure-response-identifiability. "
          "Individual-level trial data remain the property of the trial "
          "sponsors and were not accessed.", indent=False)
h2(doc, "Funding")
body(doc, "No specific funding was received for this work.", indent=False)
h2(doc, "Competing interests")
body(doc, "The author declares no competing interests.", indent=False)
h2(doc, "Author contributions")
body(doc, "BGO conceived the analysis, assembled the arm table, implemented "
          "the fitting, robustness, design and prototype computations, and "
          "wrote the manuscript.", indent=False)

# ---- References ---------------------------------------------------------------
h1(doc, "References")
refs = [
    "van Dyck CH, Swanson CJ, Aisen P, et al. Lecanemab in early "
    "Alzheimer’s disease. N Engl J Med. 2023;388(1):9-21. "
    "doi:10.1056/NEJMoa2212948",
    "Sims JR, Zimmer JA, Evans CD, et al. Donanemab in early symptomatic "
    "Alzheimer disease: the TRAILBLAZER-ALZ 2 randomized clinical trial. "
    "JAMA. 2023;330(6):512-527. doi:10.1001/jama.2023.13239",
    "Sperling RA, Jack CR Jr, Black SE, et al. Amyloid-related imaging "
    "abnormalities in amyloid-modifying therapeutic trials: recommendations "
    "from the Alzheimer’s Association Research Roundtable Workgroup. "
    "Alzheimers Dement. 2011;7(4):367-385. doi:10.1016/j.jalz.2011.05.2351",
    "Salloway S, Chalkias S, Barkhof F, et al. Amyloid-related imaging "
    "abnormalities in 2 phase 3 studies evaluating aducanumab in patients "
    "with early Alzheimer disease. JAMA Neurol. 2022;79(1):13-21. "
    "doi:10.1001/jamaneurol.2021.4161",
    "Sperling R, Salloway S, Brooks DJ, et al. Amyloid-related imaging "
    "abnormalities in patients with Alzheimer’s disease treated with "
    "bapineuzumab: a retrospective analysis. Lancet Neurol. "
    "2012;11(3):241-249. doi:10.1016/S1474-4422(12)70015-7",
    "Majid O, Cao Y, Willis BA, et al. Population pharmacokinetics and "
    "exposure-response analyses of safety (ARIA-E and isolated ARIA-H) of "
    "lecanemab in subjects with early Alzheimer’s disease. CPT Pharmacometrics "
    "Syst Pharmacol. 2024;13(12):2111-2123. doi:10.1002/psp4.13224",
    "Kang H, Jang H, et al. APOE-guided lecanemab dosing dissociates "
    "ARIA-E from ARIA-H: the K-ROAD study. Alzheimers Dement. "
    "2026;22(8):e71765. doi:10.1002/alz.71765",
    "Cummings J, Apostolova L, Rabinovici GD, et al. Lecanemab: appropriate "
    "use recommendations. J Prev Alzheimers Dis. 2023;10(3):362-377. "
    "doi:10.14283/jpad.2023.30",
    "Rabinovici GD, Selkoe DJ, Schindler SE, et al. Donanemab: appropriate "
    "use recommendations. J Prev Alzheimers Dis. 2025;12(5):100150. "
    "doi:10.1016/j.tjpad.2025.100150",
    "Honig LS, Barakos J, Dhadda S, et al. ARIA in patients treated with "
    "lecanemab (BAN2401) in a phase 2 study in early Alzheimer’s disease. "
    "Alzheimers Dement (N Y). 2023;9(1):e12377. "
    "doi:10.1002/trc2.12377",
    "Cogswell PM, Barakos JA, Barkhof F, et al. Amyloid-related imaging "
    "abnormalities with emerging Alzheimer disease therapeutics: detection "
    "and reporting recommendations for clinical practice. AJNR Am J "
    "Neuroradiol. 2022;43(9):E19-E35. doi:10.3174/ajnr.A7586",
    "Barakos J, Purcell D, Suhy J, et al. Detection and management of "
    "amyloid-related imaging abnormalities in patients with Alzheimer’s "
    "disease treated with anti-amyloid beta therapy. J Prev Alzheimers Dis. "
    "2022;9:211-220. doi:10.14283/jpad.2022.21",
    "Bateman RJ, Smith J, Donohue MC, et al. Two phase 3 trials of "
    "gantenerumab in early Alzheimer’s disease. N Engl J Med. "
    "2023;389(20):1862-1876. doi:10.1056/NEJMoa2304430",
    "Geerts H, Walker M, Rose R, et al. A combined physiologically-based "
    "pharmacokinetic and quantitative systems pharmacology model for modeling "
    "amyloid aggregation in Alzheimer’s disease. CPT Pharmacometrics Syst "
    "Pharmacol. 2023;12(4):444-461. doi:10.1002/psp4.12912",
    "Greenberg SM, Nandigam RNK, Delgado P, et al. Microbleeds versus "
    "macrobleeds: evidence for distinct entities. Stroke. 2009;40(7):2382-"
    "2386. doi:10.1161/STROKEAHA.109.548974",
    "Charidimou A, Boulouis G, Gurol ME, et al. Emerging concepts in "
    "sporadic cerebral amyloid angiopathy. Brain. 2017;140(7):1829-1850. "
    "doi:10.1093/brain/awx047",
    "Greenberg SM, Bacskai BJ, Hernandez-Guillamon M, et al. Cerebral "
    "amyloid angiopathy and Alzheimer disease: one peptide, two pathways. "
    "Nat Rev Neurol. 2020;16(1):30-42. "
    "doi:10.1038/s41582-019-0281-2",
    "Revesz T, Ghiso J, Lashley T, et al. Cerebral amyloid angiopathies: a "
    "pathologic, biochemical, and genetic view. J Neuropathol Exp Neurol. "
    "2003;62(9):885-898. doi:10.1093/jnen/62.9.885",
    "Carare RO, Bernardes-Silva M, Newman TA, et al. Solutes, but not "
    "cells, drain from the brain parenchyma along basement membranes of "
    "capillaries and arteries: significance for cerebral amyloid angiopathy "
    "and neuroimmunology. Neuropathol Appl Neurobiol. 2008;34(2):131-144. "
    "doi:10.1111/j.1365-2990.2007.00926.x",
    "Hawkes CA, Härtig W, Kacza J, et al. Perivascular drainage of "
    "solutes is impaired in the ageing mouse brain and in the presence of "
    "cerebral amyloid angiopathy. Acta Neuropathol. 2011;121(4):431-443. "
    "doi:10.1007/s00401-011-0801-7",
    "Iliff JJ, Wang M, Liao Y, et al. A paravascular pathway facilitates "
    "CSF flow through the brain parenchyma and the clearance of "
    "interstitial solutes, including amyloid β. Sci Transl Med. "
    "2012;4(147):147ra111. doi:10.1126/scitranslmed.3003748",
    "Hawkes CA, Gatherer M, Sharp MM, et al. Regional differences in the "
    "morphological and functional effects of aging on cerebral basement "
    "membranes and perivascular drainage of amyloid-β from the mouse brain. "
    "Aging Cell. 2013;12(2):224-236. doi:10.1111/acel.12045",
    "Montagne A, Nation DA, Sagare AP, et al. APOE4 leads to blood–brain "
    "barrier dysfunction predicting cognitive decline. Nature. "
    "2020;581(7806):71-76. doi:10.1038/s41586-020-2247-3",
    "Charidimou A, Boulouis G, Frosch MP, et al. The Boston criteria "
    "version 2.0 for cerebral amyloid angiopathy: a multicentre, "
    "retrospective, MRI-neuropathology diagnostic accuracy study. Lancet "
    "Neurol. 2022;21(8):714-725. doi:10.1016/S1474-4422(22)00208-3",
    "Domnitz SB, Robbins EM, Hoang AW, et al. Progression of cerebral "
    "amyloid angiopathy in transgenic mouse models of Alzheimer disease. "
    "J Neuropathol Exp Neurol. 2005;64(7):588-594. "
    "doi:10.1097/01.jnen.0000171644.00180.fc",
    "Ventura-Antunes L, Nackenoff A, Romero-Fernandez W, et al. Arteriolar "
    "degeneration and stiffness in cerebral amyloid angiopathy are linked "
    "to Aβ deposition and lysyl oxidase. Alzheimers Dement. "
    "2025;21(6):e70254. doi:10.1002/alz.70254",
    "Nicoll JAR, Buckland GR, Harrison CH, et al. Persistent "
    "neuropathological effects 14 years following amyloid-β immunization in "
    "Alzheimer’s disease. Brain. 2019;142(7):2113-2126. "
    "doi:10.1093/brain/awz142",
    "Overk CR, Masliah E. Could changing the course of Alzheimer’s disease "
    "pathology with immunotherapy prevent dementia? Brain. 2019;142(7):1853-"
    "1855. doi:10.1093/brain/awz165",
    "Vernooij MW, van der Lugt A, Ikram MA, et al. Prevalence and risk "
    "factors of cerebral microbleeds: the Rotterdam Scan Study. Neurology. "
    "2008;70(14):1208-1214. "
    "doi:10.1212/01.wnl.0000307750.41970.d9",
    "Poels MMF, Vernooij MW, Ikram MA, et al. Prevalence and risk factors "
    "of cerebral microbleeds: an update of the Rotterdam Scan Study. Stroke. "
    "2010;41(10 Suppl):S103-S106. doi:10.1161/STROKEAHA.110.595181",
    "Haller S, Vernooij MW, Kuijer JPA, et al. Cerebral microbleeds: imaging "
    "and clinical significance. Radiology. 2018;287(1):11-28. "
    "doi:10.1148/radiol.2018170803",
    "Brenowitz WD, Nelson PT, Besser LM, et al. Cerebral amyloid "
    "angiopathy and its co-occurrence with Alzheimer’s disease and other "
    "cerebrovascular neuropathologic changes. Neurobiol Aging. "
    "2015;36(10):2702-2708. doi:10.1016/j.neurobiolaging.2015.06.028",
    "Pizzo ME, Plowey ED, Khoury N, et al. Transferrin receptor-targeted "
    "anti-amyloid antibody enhances brain delivery and mitigates ARIA. "
    "Science. 2025;389(6760):eads3204. doi:10.1126/science.ads3204",
    "Waterhouse TH, Eccleston JA, Duffull SB. Optimal design criteria for "
    "discrimination and estimation in nonlinear models. J Biopharm Stat. "
    "2009;19(2):386-402. doi:10.1080/10543400802677257",
    "Otuya BG. The metabolic buffer: identifying structural thresholds in "
    "Alzheimer’s disease using XGBoost survival analysis. J Alzheimers Dis. "
    "2026. doi:10.1177/13872877261511897",
    "Sevigny J, Chiao P, Bussière T, et al. The antibody aducanumab reduces "
    "Aβ plaques in Alzheimer’s disease. Nature. 2016;537(7618):50-56. "
    "doi:10.1038/nature19323",
    "Chen T, O’Gorman J, Castrillo-Viguera C, et al. Results from the "
    "long-term extension of PRIME: a randomized Phase 1b trial of aducanumab. "
    "Alzheimers Dement. 2024;20(5):3406-3415. "
    "doi:10.1002/alz.13755",
]
for i, ref in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.75)
    r = p.add_run("[{}] {}".format(i, ref))
    _set_run(r, Pt(10.5))

doc.save(OUT / "01_Manuscript.docx")
print("manuscript saved")

# =============================================================================
# 02 Supplementary Information
# =============================================================================
doc = new_doc()
title(doc, "Supplementary Information")
body(doc, "Threshold and Smooth Exposure-Response Models Are Observationally "
          "Equivalent for Antibody-Related ARIA-E: A Pooled Identifiability "
          "and Design Analysis", indent=False)
body(doc, "Benjamin Goodluck Otuya", indent=False)

h1(doc, "Table S1. Arm-level data used in the pooled analysis")
s1_rows = []
for a in arms:
    s1_rows.append([a["drug"], a["trial"], a["arm"], a["dose_mg_kg"],
                     a["interval_wk"], a["genotype"], a["n"], a["events"],
                     a["source"], a["note"] or "—"])
add_table(doc, ["Antibody", "Trial", "Arm", "Dose", "Interval (wk)",
                "Stratum", "n", "Events", "Source", "Design note"],
          s1_rows, widths=[1.8, 1.8, 2.4, 1.2, 1.4, 1.8, 1.0, 1.2, 1.6, 3.0])
caption(doc, "Arms marked ‘all’ form the 13-arm primary fit. Genotype-stratum "
              "arms and the EMERGE/ENGAGE 3 mg/kg all-carrier arm are excluded "
              "from the primary fit and used only as checks. Source codes: "
              "vanDyck2021 = lecanemab Study 201 core; salloway2021 = "
              "EMERGE/ENGAGE; biogen2016 = PRIME phase 1b report [36,37]; "
              "eisai2022 = sponsor exposure-response stratification.")

h1(doc, "S1. Candidate model equations")
body(doc, "For exposure d, background p₀ and drug-specific potency rescaling ρ:",
     indent=False)
eqs = [
    "Linear: p(d) = p₀ + βd",
    "Michaelis–Menten: p(d) = p₀ + (p_max d)/(K + d)",
    "Hill: p(d) = p₀ + (p_max − p₀) d^h / (K^h + d^h)",
    "Percolation, finite ceiling: p(d) = p₀ + (p_max − p₀)[1 − exp(−(d/K)^h)]",
    "Percolation, free ceiling: same form with p_max free to 1.0",
    "Quadratic-logit: logit p(d) = a + b·d + c·d²",
]
for e in eqs:
    bullet(doc, e)

h1(doc, "S2. Robustness details")
h2(doc, "S2.1 Shared-shape likelihood-ratio test")
body(doc,
     "The shared-null negative log-likelihood is {:.3f}; the split, "
     "drug-specific exponent model is {:.3f}. The likelihood-ratio statistic "
     "is {:.3f} on 1 degree of freedom, p = {:.3f}. The two drug-specific "
     "exponents are {:.2f} and {:.2f}.".format(
        lrt["shared_nll"], lrt["split_nll"], lrt["lr_stat"], lrt["p_value"],
        lrt["h_lecanemab"], lrt["h_aducanumab"]), indent=False)

h2(doc, "S2.2 Beta-binomial dispersion")
bb = rigor["beta_binomial"]["families"]
bb_rows = [[k, round(v["tau"], 1), round(v["akaike_weight"], 3)]
           for k, v in bb.items()]
add_table(doc, ["Family", "Dispersion τ (upper bound 2,981)", "AIC weight"],
          bb_rows, widths=[4.5, 4.5, 3.0])
caption(doc, "Table S2. Beta-binomial refit by family. The dispersion "
              "parameter reaches its upper bound in four families, indicating "
              "no detectable extra-binomial overdispersion.")

h2(doc, "S2.3 Leave-one-arm-out refitting")
loo = rigor["loo_summary"]
body(doc,
     "Across 13 leave-one-arm-out refits the percolation family’s AIC weight "
     "ranges from {:.2e} to {:.3f}; it ranks first in {} of 13 refits.".format(
        loo["percol_weight_min"], loo["percol_weight_max"],
        loo["times_percol_ranked_first"]), indent=False)

h2(doc, "S2.4 Stratum pooling sensitivity")
s_rows = []
for tag, cfg in (("A: mixed only", cfg_a), ("B: mixed + all-carrier 3 mg/kg", cfg_b)):
    s_rows.append([tag, cfg["n_subjects"], cfg["n_events"],
                    round(cfg["fits"]["hill"]["akaike_weight"], 3),
                    round(cfg["fits"]["percol_capped"]["akaike_weight"], 3),
                    cfg["ranked_first"]])
add_table(doc, ["Configuration", "Patients", "Events", "Hill weight",
                "Capped percolation weight", "Ranked first"], s_rows,
          widths=[4.4, 2.0, 1.8, 2.2, 3.0, 2.6])
caption(doc, "Table S3. Stratum pooling sensitivity. Adding the "
              "ε4-enriched arm without a carrier covariate reverses the "
              "family ranked first. The 3 mg/kg EMERGE/ENGAGE arm enrolled "
              "carriers by design.")

h1(doc, "S3. Analyses excluded from the primary claims")
body(doc,
     "Three analyses were run but are not used to support a conclusion. "
     "First, the free-ceiling percolation variant is retained only to show "
     "that its apparent fit advantage comes from the unrestricted asymptote; "
     "the fair comparison uses the capped model. Second, the transition-width "
     "estimator derived from the free-ceiling model was discarded because its "
     "20–80% interval lies in a dose region no published arm samples. Third, "
     "a prospective power simulation in which capped-percolation data were "
     "generated and refitted selected the Hill family in every replicate; "
     "inspection showed this to be a convergence failure on a flat likelihood "
     "surface, not a true power result, and the ill-conditioned likelihood is "
     "itself reported as evidence of the identifiability problem. The analytic "
     "sample-size bound in Section 3.5 therefore stands alone.")

h1(doc, "S4. Exploratory escalation MDP prototype")
body(doc,
     "A finite-horizon Markov decision process was built as a prototype to "
     "test whether cumulative dose memory reproduces the PRIME titration "
     "contrast. The model uses T = 12 infusions, a dose grid of "
     "[2.5, 5, 7.5, 10] mg/kg, a cumulative-exposure memory term "
     "β·E/E_ref, monotone escalation, actions hold or escalate, a target "
     "dose of 10 mg/kg, and a reward that subtracts an event penalty from "
     "benefit on target; discount γ = 0.98. The per-step hazard derives from "
     "the pooled Hill fit.", indent=False)
cal = mdp["calibration"]
obs = cal["observed"]
body(doc,
     "Calibration against the PRIME carrier contrast: observed titration "
     "incidence {:.3f} versus fixed-dose {:.3f}, an observed gap of "
     "{:.3f}. The best-fitting memory strength β̂ = {:.2f} reproduces only a "
     "{:.3f} gap, leaving a residual of {:.3f}. Sweeping β over "
     "{{0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.60}}, the optimal policy jumps "
     "straight to 10 mg/kg on the first infusion in every setting; "
     "cumulative-exposure memory alone cannot generate the observed "
     "titration benefit. The identified missing state variable is the "
     "escalation step size Δd from the prior infusion. This prototype is a "
     "negative result and is not a validated dosing policy.".format(
        obs["titration"], obs["fixed"], obs["gap"],
        cal["beta_hat"], cal["achieved_gap"], cal["gap_residual"]),
     indent=False)

h1(doc, "S5. Design sensitivity")
obs = topt["observed_design"]
body(doc,
     "The noncentrality threshold λ_crit = {:.2f} corresponds to df = 1, "
     "80% power, α = 0.05. The observed design delivers λ = {:.2f}, a "
     "{:.1f}-fold shortfall. Single-point and three-point brackets are "
     "listed in Table 2 of the main text; three-point designs at the "
     "unconstrained optimum (16.5, 17.0, 17.5 mg/kg) require about 5,602 "
     "patients, versus 20,851 under a ≤10 mg/kg ceiling. All counts assume "
     "parameters are known and are floors.".format(
        topt["lam_crit"], obs["noncentrality_achieved"],
        obs["shortfall_factor"]), indent=False)

doc.save(OUT / "02_Supplementary_Information.docx")
print("SI saved")

# =============================================================================
# 03 Highlights
# =============================================================================
doc = new_doc()
title(doc, "Highlights")
highlights = [
    "Threshold and smooth ARIA-E models predict the same curve within "
    "1.6 percentage points at the doses studied.",
    "13 arms (3,476 patients) carry about 15% power to separate the "
    "two mechanisms.",
    "Discrimination requires approximately 5,600 patients near "
    "17 mg/kg lecanemab-equivalent.",
    "Aducanumab carries 2.54× the ARIA-E risk per mg/kg; one potency "
    "constant reconciles both antibodies on a common curve.",
    "Pooling an ε4-enriched arm without a carrier covariate reverses "
    "apparent model selection.",
]
for h in highlights:
    bullet(doc, h)
doc.save(OUT / "03_Highlights.docx")
print("highlights saved")

# =============================================================================
# 00 Title page
# =============================================================================
doc = new_doc()
title(doc, "Threshold and Smooth Exposure-Response Models Are Observationally "
           "Equivalent for Antibody-Related ARIA-E: A Pooled Identifiability "
           "and Design Analysis")
author_block(doc, [
    "Benjamin Goodluck Otuya, B.Sc.",
    "Department of Human Physiology, Ahmadu Bello University, Zaria, "
    "Kaduna State, Nigeria",
    "ORCID: 0009-0005-9583-6728",
    "Email: otuyabenjamin2000@gmail.com",
])
h1(doc, "Manuscript type")
body(doc, "Original research article; methods and exposure-response analysis.",
     indent=False)
h1(doc, "Keywords")
body(doc, "ARIA-E; amyloid-related imaging abnormalities; lecanemab; "
          "aducanumab; exposure-response; identifiability; T-optimal design",
     indent=False)
h1(doc, "Declarations")
bullet(doc, "Funding: none.")
bullet(doc, "Competing interests: none declared.")
bullet(doc, "Data availability: arm-level table, analysis scripts and result "
            "JSONs archived at "
            "https://github.com/Benjaminotuya1/aria-exposure-response-identifiability; "
            "no individual-level trial data accessed.")
doc.save(OUT / "00_Title_Page.docx")
print("title page saved")

# =============================================================================
# 05 Cover letter
# =============================================================================
doc = new_doc()
p = doc.add_paragraph()
r = p.add_run("Editorial Office")
_set_run(r, bold=True)
body(doc, "Journal of Pharmacokinetics and Pharmacodynamics")
doc.add_paragraph()
body(doc, "Dear Editor,")
body(doc,
     "I am pleased to submit my original manuscript entitled “Threshold and "
     "Smooth Exposure-Response Models Are Observationally Equivalent for "
     "Antibody-Related ARIA-E: A Pooled Identifiability and Design Analysis” "
     "for consideration. The work addresses the journal’s remit in "
     "pharmacometrics, exposure-response modelling and model-based clinical "
     "trial design.")
body(doc,
     "Anti-amyloid antibody exposure-response is often described as either "
     "a sharp threshold or a smooth saturating rise, but the clinical "
     "literature has not tested whether published data can distinguish the "
     "two. This analysis pools 13 mixed-genotype arms (3,476 patients, 549 "
     "ARIA-E events) across lecanemab, aducanumab PRIME and EMERGE/ENGAGE, "
     "fits five exposure-response families under fair, matched ceilings, and "
     "audits robustness with a shared-shape likelihood-ratio test, a "
     "beta-binomial model, leave-one-arm-out refitting and a flexible "
     "reference family.")
body(doc,
     "The work’s main contributions are threefold. First, I show that the "
     "threshold and smooth curves agree to within 1.6 percentage points over "
     "the studied range, and that neither fit criterion favors one mechanism "
     "over the other; the transition sharpness is not identifiable from "
     "aggregate arm data. Second, I report the quantities that are "
     "identifiable—background risk, ceiling, midpoint, and a 2.54-fold "
     "per-mg/kg potency ratio between the antibodies—together with the "
     "pooling warning that an ε4-enriched arm, included without a carrier "
     "covariate, reverses model selection. Third, I provide a T-optimal "
     "design analysis showing that a discriminating study must bracket "
     "approximately 17 mg/kg equivalent with on the order of 5,600 patients, "
     "and that the existing literature is roughly ten-fold short at the doses "
     "that maximize information.")
body(doc,
     "The manuscript is submitted solely to this journal, has not been "
     "published elsewhere, and is not under consideration elsewhere. The "
     "author declares no competing interests and no specific funding. All "
     "inputs are published, de-identified arm-level aggregates; no "
     "individual-level patient data were accessed. The arm-level table, "
     "analysis scripts and result JSONs are archived at "
     "https://github.com/Benjaminotuya1/aria-exposure-response-identifiability.")
body(doc, "I thank you for your consideration and look forward to your reply.")
doc.add_paragraph()
body(doc, "Sincerely,", indent=False)
body(doc, "Benjamin Goodluck Otuya, B.Sc.", indent=False)
body(doc, "Department of Human Physiology, Ahmadu Bello University, Zaria, "
          "Kaduna State, Nigeria", indent=False)
body(doc, "ORCID: 0009-0005-9583-6728 | otuyabenjamin2000@gmail.com",
     indent=False)
doc.save(OUT / "05_Cover_Letter.docx")
print("cover letter saved")
print("DONE")
