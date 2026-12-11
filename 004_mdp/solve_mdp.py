"""Finite-horizon escalation MDP for ARIA-E: the paper-2 prototype.

The hazard comes from the Hill fit in 011_ARIA_mechanism/003_results/equivalence.json;
no dose-response number here is typed by hand.

Model choices, stated plainly because the model is a prototype:

- The study-level incidence P(d) from the fit is spread over T infusions as a
  per-step hazard q(d) = 1 - (1-P(d))^(1/T).
- A path-dependence term beta raises the per-step hazard multiplicatively with
  cumulative exposure E, relative to E_ref = target dose x T.
- The patient escalates monotonically. Actions are hold at the current dose or
  escalate; there are no untreated steps after the first infusion.
- Each target-dose step gives a benefit B; an event costs c_event and stops the
  course. The policy maximises discounted benefit minus event cost.

The solver is exact tabular backward induction. Fixed schedules are evaluated
analytically. Outputs 005_results/mdp.json.
"""

import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "005_results")
os.makedirs(RES, exist_ok=True)

with open(os.path.join(ROOT, "003_results", "equivalence.json"), encoding="utf-8") as fh:
    eq = json.load(fh)

p0, pmax, K, HEXP = eq["fits"]["hill"]["params"][:4]

T = 12
TARGET = 10.0
DOSES = np.array([2.5, 5.0, 7.5, 10.0])
EBIN = 5.0
EMAX = T * TARGET
NBIN = int(EMAX / EBIN) + 1
C_EVENT = 1.0
BENEFIT = 1.0
GAMMA = 0.98


def study_p(d):
    d = np.asarray(d, float)
    return p0 + (1 - p0) * pmax * d ** HEXP / (K ** HEXP + d ** HEXP)


def step_q(d, E, beta):
    base = 1 - (1 - study_p(d)) ** (1.0 / T)
    er = E / (TARGET * T)
    return float(np.clip(base * (1 + beta * er), 0.0, 0.99))


def solve(beta):
    V = np.zeros((T + 1, len(DOSES), NBIN))
    policy = np.full((T, len(DOSES), NBIN), -1, dtype=int)

    for t in reversed(range(T)):
        for i, d in enumerate(DOSES):
            for e in range(NBIN):
                best, ba = -1e18, -1
                for a, da in enumerate(DOSES):
                    if da < d:
                        continue
                    ea = min(NBIN - 1, int((e * EBIN + da) / EBIN))
                    q = step_q(da, ea * EBIN, beta)
                    benefit = BENEFIT if da == TARGET else 0.0
                    v = (-C_EVENT * q + benefit
                         + GAMMA * (1 - q) * V[t + 1, a, ea])
                    if v > best:
                        best, ba = v, a
                V[t, i, e] = best
                policy[t, i, e] = ba
    return V, policy


def optimal_trace(policy, beta):
    i, e, traj = 0, 0, []
    for t in range(T):
        a = int(policy[t, i, e])
        traj.append(float(DOSES[a]))
        e = min(NBIN - 1, int((e * EBIN + traj[-1]) / EBIN))
        i = a
    return traj


def evaluate(traj, beta):
    E = 0.0
    surv = 1.0
    reward = 0.0
    per_step = []
    for t, da in enumerate(traj):
        q = step_q(da, E, beta)
        surv *= 1 - q
        benefit = BENEFIT if da == TARGET else 0.0
        reward += GAMMA ** t * (benefit - C_EVENT * q)
        per_step.append(q)
        E += da
    return {"event_prob": float(1 - surv),
            "reward": float(reward),
            "steps_to_target": int(next((k for k, x in enumerate(traj) if x >= TARGET), T)),
            "mean_dose": float(np.mean(traj)),
            "per_step_q": per_step}


def fixed_trajectories():
    jump = [10.0] * T
    ramp = [2.5, 5.0, 7.5, 10.0] + [10.0] * (T - 4)
    slow = [2.5, 2.5, 5.0, 5.0, 7.5, 7.5, 10.0] + [10.0] * (T - 7)
    return {"fixed jump to 10": jump, "standard ramp 2.5-5-7.5-10": ramp,
            "slow ramp 2.5-5-7.5-10 over 7 steps": slow}


betas = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.60]
sweep = {}
for beta in betas:
    _, policy = solve(beta)
    trace = optimal_trace(policy, beta)
    sweep[str(beta)] = {
        "optimal_trace": trace,
        "optimal": evaluate(trace, beta),
        "fixed": {name: evaluate(traj, beta) for name, traj in fixed_trajectories().items()},
    }

# PRIME calibration: carriers titrated to 10 8/23 = 0.348; fixed 10 11/20 = 0.550.
target_gap = 0.550 - 0.348
cal = {"observed": {"titration": 8 / 23, "fixed": 11 / 20, "gap": target_gap},
       "beta_hat": None, "gap_at_beta": {}, "achieved_gap": None}
best = None
for beta in np.arange(0.0, 0.61, 0.01):
    ev = evaluate(fixed_trajectories()["standard ramp 2.5-5-7.5-10"], float(beta))
    ej = evaluate(fixed_trajectories()["fixed jump to 10"], float(beta))
    gap = ej["event_prob"] - ev["event_prob"]
    cal["gap_at_beta"][round(float(beta), 2)] = float(gap)
    if best is None or abs(gap - target_gap) < abs(best[1] - target_gap):
        best = (float(beta), gap)
cal["beta_hat"] = best[0]
cal["achieved_gap"] = best[1]
cal["gap_residual"] = float(abs(target_gap - best[1]))
cal["note"] = ("beta_hat is the cumulative-exposure factor that gets closest to "
               "the PRIME titration gap. If the residual stays large, the "
               "missing variable is not cumulative dose but the size of the "
               "escalation step itself.")

report = {
    "hazard_fit": {"p0": p0, "pmax": pmax, "K": K, "exponent": HEXP},
    "horizon_infusions": T,
    "target_dose": TARGET,
    "dose_grid": [float(x) for x in DOSES],
    "reward": {"benefit": BENEFIT, "event_cost": C_EVENT, "discount": GAMMA},
    "calibration": cal,
    "sweep": sweep,
}

path = os.path.join(RES, "mdp.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(report, fh, indent=2, ensure_ascii=False)

print("beta_hat =", cal["beta_hat"], " achieved gap =", round(cal["achieved_gap"], 3),
      " target =", round(target_gap, 3), " residual =", round(cal["gap_residual"], 3))
for beta in betas:
    s = sweep[str(beta)]
    opt = s["optimal"]["event_prob"]
    ramp = s["fixed"]["standard ramp 2.5-5-7.5-10"]["event_prob"]
    jump = s["fixed"]["fixed jump to 10"]["event_prob"]
    print("beta=%.2f  optimal=%.3f  ramp=%.3f  jump=%.3f  trace=%s"
          % (beta, opt, ramp, jump, s["optimal_trace"]))
print("saved", path)