#!/usr/bin/env python3
"""
Smoke test -- runs every analytics module directly (no HTTP) and prints
the real numbers each one produces from the actual datasets.

This is the fastest way to confirm the backend logic works before
spinning up Docker. Run from the project root:

    python scripts/smoke_test.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

print("=" * 65)
print("SDG 7.2 PLATFORM -- BACKEND SMOKE TEST")
print("=" * 65)

# ---- 1. ETL ----
print("\n[1] ETL PIPELINE")
from services.etl.pipeline import run_pipeline
etl = run_pipeline()
print(f"    status: {etl['status']}")
for t, c in etl["row_counts"].items():
    print(f"      {t:22s} {c:>7,} rows")

# ---- 2. DESCRIPTIVE ----
print("\n[2] DESCRIPTIVE ANALYTICS")
from services.analytics import descriptive
m = descriptive.summary_metrics()
print(f"    renewable share        : {m['renewable_share_pct']}%")
print(f"    performance gap index  : {m['performance_gap_index']}")
print(f"    avg annual growth      : {m['avg_annual_growth_pct']}%")

# ---- 3. DIAGNOSTIC ----
print("\n[3] DIAGNOSTIC ANALYTICS")
from services.analytics import diagnostic
cf = diagnostic.capacity_factor(2022)
print(f"    capacity factor (2022) :")
for t, v in zip(cf["technologies"], cf["capacity_factor_pct"]):
    print(f"      {t:34s} {v:>6.2f}%")
corr = diagnostic.pearson_correlation()
print(f"    substitution r         : {corr['substitution_r']} ({corr['interpretation']})")
km = diagnostic.kmeans_clusters(3, 2022)
print(f"    k-means clusters       : {[(c['cluster'], c['size']) for c in km['cluster_profiles']]}")

# ---- 4. MACHINE LEARNING ----
print("\n[4] MACHINE LEARNING")
from services.ml import models
lr = models.logistic_regression()
print(f"    Logistic Regression    : acc={lr['performance']['accuracy']} "
      f"F1={lr['performance']['f1_score']}")
rf = models.random_forest()
print(f"    Random Forest          : acc={rf['performance']['accuracy']} "
      f"F1={rf['performance']['f1_score']}")
ar = models.arima_forecast(5)
print(f"    {ar['model']:22s} : MAPE={ar['performance']['MAPE_pct']}%")
print(f"      forecast {ar['forecast_years'][0]}-{ar['forecast_years'][-1]}: "
      f"{[round(v) for v in ar['forecast_values']]}")

# ---- 5. PRESCRIPTIVE ----
print("\n[5] PRESCRIPTIVE ANALYTICS")
from services.prescriptive import engine
mc = engine.monte_carlo(5000, 0.12)
print(f"    Monte Carlo expected   : {mc['expected_value']:,.0f} GWh")
print(f"    95% CI                 : {mc['confidence_interval_95']}")
re = engine.rule_engine()
print(f"    rules fired            : {re['rules_fired']}/{re['rules_evaluated']}")
opt = engine.investment_allocation()
print(f"    investment allocation  : {opt['allocation_pct']}")

print("\n" + "=" * 65)
print("ALL MODULES PASSED -- backend logic is working end to end.")
print("=" * 65)
