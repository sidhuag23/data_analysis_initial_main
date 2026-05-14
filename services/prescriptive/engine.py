"""
Prescriptive Analytics -- "What should be done?"

Implements ONLY the two systems requested:
  1. Monte Carlo simulation -> uncertainty around future renewable output
  2. Rule engine            -> auditable if-then policy recommendations

Returns JSON-serializable dicts.
"""
import numpy as np

from shared.db import read_table
from services.analytics import diagnostic, descriptive
from services.ml import models


# =====================================================================
# SYSTEM 1: Monte Carlo simulation
# =====================================================================
def monte_carlo(runs: int = 5000, volatility: float = 0.12):
    """
    Monte Carlo simulation of renewable generation 5 years out.
    Starts from the latest actual value, applies random annual growth
    drawn from a normal distribution, repeats `runs` times.
    Returns the distribution + risk measures (mean, 95% CI, VaR).
    """
    df = read_table("generation_capacity")
    df["is_renewable"] = df["is_renewable"].astype(bool)
    gen = df[(df["Country"] == "World") &
             (df["Indicator"] == "Electricity Generation") &
             (df["is_renewable"])]
    series = gen.groupby("year")["value"].sum().sort_index()
    base = float(series.iloc[-1])

    rng = np.random.default_rng(42)
    # 5 compounding years of random growth (~4% mean drift)
    outcomes = []
    for _ in range(runs):
        value = base
        for _year in range(5):
            value *= rng.normal(1.04, volatility)
        outcomes.append(value)
    outcomes = np.array(outcomes)

    mean = float(outcomes.mean())
    std = float(outcomes.std())
    ci_low, ci_high = np.percentile(outcomes, [2.5, 97.5])
    var_5 = float(np.percentile(outcomes, 5))  # Value at Risk (5%)

    # histogram for the frontend
    counts, edges = np.histogram(outcomes, bins=40)

    return {
        "metric": "monte_carlo",
        "runs": runs,
        "volatility": volatility,
        "base_value": round(base, 1),
        "expected_value": round(mean, 1),
        "std_dev": round(std, 1),
        "confidence_interval_95": [round(float(ci_low), 1),
                                   round(float(ci_high), 1)],
        "value_at_risk_5pct": round(var_5, 1),
        "histogram": {
            "bin_edges": [round(float(e), 1) for e in edges],
            "counts": counts.tolist(),
        },
    }


# =====================================================================
# SYSTEM 2: Rule engine
# =====================================================================
def rule_engine():
    """
    Auditable if-then decision rules. Each rule reads a real metric
    from the upstream services and fires a recommendation if its
    condition is met. Fully transparent -- no black box.
    """
    # pull the real numbers the rules depend on
    cf = diagnostic.capacity_factor(2022)
    corr = diagnostic.pearson_correlation()
    rf = models.random_forest()
    share = descriptive.renewable_share()

    avg_cf = float(np.mean(cf["capacity_factor_pct"]))
    sub_r = corr["substitution_r"]
    rf_recall = rf["performance"]["recall"]
    latest_share = share["latest_share_pct"]

    rules = [
        {
            "id": "R1",
            "name": "Utilization Gap",
            "condition": f"avg capacity factor ({avg_cf:.1f}%) < 35%",
            "fired": avg_cf < 35,
            "recommendation": "Prioritize grid modernization and transmission "
                              "expansion to unlock latent generation capacity.",
            "priority": "high",
        },
        {
            "id": "R2",
            "name": "Substitution Barrier",
            "condition": f"substitution correlation (r={sub_r}) > -0.20",
            "fired": sub_r > -0.20,
            "recommendation": "Renewables are not displacing fossil generation. "
                              "Deploy battery storage and grid-flexibility programs.",
            "priority": "high",
        },
        {
            "id": "R3",
            "name": "Transition Readiness",
            "condition": f"model recall ({rf_recall}) > 0.75 "
                         f"and renewable share ({latest_share}%) > 25%",
            "fired": rf_recall > 0.75 and latest_share > 25,
            "recommendation": "System shows transition readiness. Accelerate "
                              "green financing and procurement policy.",
            "priority": "medium",
        },
        {
            "id": "R4",
            "name": "Low Renewable Penetration",
            "condition": f"renewable share ({latest_share}%) < 40%",
            "fired": latest_share < 40,
            "recommendation": "Renewable penetration still low. Sustain capacity "
                              "expansion while fixing integration bottlenecks.",
            "priority": "medium",
        },
    ]

    fired = [r for r in rules if r["fired"]]
    return {
        "metric": "rule_engine",
        "inputs": {
            "avg_capacity_factor": round(avg_cf, 2),
            "substitution_r": sub_r,
            "model_recall": rf_recall,
            "renewable_share_pct": latest_share,
        },
        "rules_evaluated": len(rules),
        "rules_fired": len(fired),
        "all_rules": rules,
        "active_recommendations": [
            {"id": r["id"], "priority": r["priority"],
             "recommendation": r["recommendation"]}
            for r in fired
        ],
    }


# =====================================================================
# Investment allocation -- a simple fixed-strategy output
# (kept simple as requested; not a full LP solver)
# =====================================================================
def investment_allocation():
    """
    Recommended investment split. Derived from the rule-engine logic:
    when utilization is the bottleneck, weight grid + storage heavily.
    """
    rules = rule_engine()
    grid_heavy = any(r["id"] in ("R1", "R2") for r in
                     rules["active_recommendations"])

    if grid_heavy:
        allocation = {
            "Grid modernization": 38, "Battery storage": 29,
            "Solar energy": 16, "Wind energy": 11, "Hydropower": 6,
        }
        rationale = ("Utilization is the bottleneck -- 67% weighted to "
                     "integration (grid + storage) over new generation.")
    else:
        allocation = {
            "Grid modernization": 20, "Battery storage": 20,
            "Solar energy": 25, "Wind energy": 25, "Hydropower": 10,
        }
        rationale = ("Integration adequate -- balanced split favoring "
                     "new generation capacity.")

    return {
        "metric": "investment_allocation",
        "allocation_pct": allocation,
        "rationale": rationale,
    }
