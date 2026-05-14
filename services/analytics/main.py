"""
Analytics Microservice -- FastAPI app.
Maps to the "Data Analytics Compute Engine" box (Descriptive + Diagnostic).
Runs on port 8003.

Endpoints match the frontend's EnergyAnalyticsAPI contract:
  GET /analytics/descriptive/metrics
  GET /analytics/descriptive/trends
  GET /analytics/descriptive/installed-vs-actual
  GET /analytics/descriptive/renewable-share
  GET /analytics/descriptive/regional
  GET /analytics/diagnostic/capacity-factor
  GET /analytics/diagnostic/correlation
  GET /analytics/diagnostic/clusters
  GET /health
"""
from fastapi import FastAPI

from services.analytics import descriptive, diagnostic

app = FastAPI(title="SDG 7.2 Analytics Service", version="1.0")


@app.get("/health")
def health():
    return {"service": "analytics", "status": "alive"}


# ---------------- DESCRIPTIVE ----------------
@app.get("/analytics/descriptive/metrics")
def descriptive_metrics():
    return descriptive.summary_metrics()


@app.get("/analytics/descriptive/trends")
def descriptive_trends():
    return descriptive.growth_trends()


@app.get("/analytics/descriptive/installed-vs-actual")
def descriptive_installed_vs_actual():
    return descriptive.installed_vs_actual()


@app.get("/analytics/descriptive/renewable-share")
def descriptive_renewable_share():
    return descriptive.renewable_share()


@app.get("/analytics/descriptive/regional")
def descriptive_regional(year: int = 2022):
    return descriptive.regional_comparison(year)


# ---------------- DIAGNOSTIC ----------------
@app.get("/analytics/diagnostic/capacity-factor")
def diagnostic_capacity_factor(year: int = 2022):
    return diagnostic.capacity_factor(year)


@app.get("/analytics/diagnostic/correlation")
def diagnostic_correlation():
    return diagnostic.pearson_correlation()


@app.get("/analytics/diagnostic/clusters")
def diagnostic_clusters(k: int = 3, year: int = 2022):
    return diagnostic.kmeans_clusters(k, year)
