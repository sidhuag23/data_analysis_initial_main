"""
API Gateway -- FastAPI app.
The single front door for the whole platform. The Streamlit frontend
talks ONLY to this gateway (http://localhost:8000/api/v1/...).
The gateway forwards each request to the right microservice.

This is the "API aggregation gateway" the frontend template describes.
Runs on port 8000.

Why a gateway?
  - frontend needs one URL, not six
  - one place for health checks, CORS, error handling
  - services can move / scale without the frontend caring
"""
import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared.config import (
    ETL_URL, WAREHOUSE_URL, ANALYTICS_URL, ML_URL, PRESCRIPTIVE_URL,
)

app = FastAPI(title="SDG 7.2 API Gateway", version="1.0")

# allow the Streamlit frontend (different port) to call us
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

# routing table: which service owns which path prefix
ROUTES = {
    "etl":          ETL_URL,
    "warehouse":    WAREHOUSE_URL,
    "analytics":    ANALYTICS_URL,
    "ml":           ML_URL,
    "prescriptive": PRESCRIPTIVE_URL,
}


# ---------------------------------------------------------------------
# Generic proxy helper
# ---------------------------------------------------------------------
async def _proxy(service: str, path: str, method: str = "GET", params=None):
    """Forward a request to a downstream microservice."""
    base = ROUTES[service]
    url = f"{base}{path}"
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            if method == "GET":
                r = await client.get(url, params=params)
            else:
                r = await client.post(url, params=params)
        return r.json()
    except Exception as e:
        return {"error": f"{service} service unreachable", "detail": str(e)}


# ---------------------------------------------------------------------
# Health / system status -- aggregates every service
# ---------------------------------------------------------------------
@app.get("/health")
def health():
    return {"service": "gateway", "status": "alive"}


@app.get("/api/v1/system/status")
async def system_status():
    """Ping every microservice and report who's alive."""
    statuses = {}
    for name, base in ROUTES.items():
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(f"{base}/health")
            statuses[name] = r.json()
        except Exception as e:
            statuses[name] = {"service": name, "status": "down", "detail": str(e)}
    healthy = sum(1 for s in statuses.values() if s.get("status") == "alive")
    return {
        "gateway": "alive",
        "services_healthy": f"{healthy}/{len(ROUTES)}",
        "services": statuses,
    }


# ---------------------------------------------------------------------
# ETL routes
# ---------------------------------------------------------------------
@app.get("/api/v1/etl/status")
async def etl_status():
    return await _proxy("etl", "/etl/status")


@app.post("/api/v1/etl/run")
async def etl_run():
    return await _proxy("etl", "/etl/run", method="POST")


# ---------------------------------------------------------------------
# Warehouse routes
# ---------------------------------------------------------------------
@app.get("/api/v1/warehouse/data")
async def warehouse_data(limit: int = 500):
    return await _proxy("warehouse", "/warehouse/data", params={"limit": limit})


@app.get("/api/v1/warehouse/statistics")
async def warehouse_statistics():
    return await _proxy("warehouse", "/warehouse/statistics")


@app.get("/api/v1/warehouse/tables")
async def warehouse_tables():
    return await _proxy("warehouse", "/warehouse/tables")


# ---------------------------------------------------------------------
# Descriptive analytics routes
# ---------------------------------------------------------------------
@app.get("/api/v1/analytics/descriptive/metrics")
async def descriptive_metrics():
    return await _proxy("analytics", "/analytics/descriptive/metrics")


@app.get("/api/v1/analytics/descriptive/trends")
async def descriptive_trends():
    return await _proxy("analytics", "/analytics/descriptive/trends")


@app.get("/api/v1/analytics/descriptive/installed-vs-actual")
async def descriptive_installed_vs_actual():
    return await _proxy("analytics", "/analytics/descriptive/installed-vs-actual")


@app.get("/api/v1/analytics/descriptive/renewable-share")
async def descriptive_renewable_share():
    return await _proxy("analytics", "/analytics/descriptive/renewable-share")


@app.get("/api/v1/analytics/descriptive/regional")
async def descriptive_regional(year: int = 2022):
    return await _proxy("analytics", "/analytics/descriptive/regional",
                        params={"year": year})


# ---------------------------------------------------------------------
# Diagnostic analytics routes
# ---------------------------------------------------------------------
@app.get("/api/v1/analytics/diagnostic/capacity-factor")
async def diagnostic_capacity_factor(year: int = 2022):
    return await _proxy("analytics", "/analytics/diagnostic/capacity-factor",
                        params={"year": year})


@app.get("/api/v1/analytics/diagnostic/correlation")
async def diagnostic_correlation():
    return await _proxy("analytics", "/analytics/diagnostic/correlation")


@app.get("/api/v1/analytics/diagnostic/clusters")
async def diagnostic_clusters(k: int = 3, year: int = 2022):
    return await _proxy("analytics", "/analytics/diagnostic/clusters",
                        params={"k": k, "year": year})


# ---------------------------------------------------------------------
# Predictive (ML) routes
# ---------------------------------------------------------------------
@app.get("/api/v1/analytics/predictive/arima")
async def predictive_arima(steps: int = 5):
    return await _proxy("ml", "/analytics/predictive/arima",
                        params={"steps": steps})


@app.get("/api/v1/analytics/predictive/logistic")
async def predictive_logistic():
    return await _proxy("ml", "/analytics/predictive/logistic")


@app.get("/api/v1/analytics/predictive/random-forest")
async def predictive_random_forest():
    return await _proxy("ml", "/analytics/predictive/random-forest")


@app.get("/api/v1/ml/model-comparison")
async def ml_model_comparison():
    return await _proxy("ml", "/ml/model-comparison")


# ---------------------------------------------------------------------
# Prescriptive routes
# ---------------------------------------------------------------------
@app.get("/api/v1/analytics/prescriptive/monte-carlo")
async def prescriptive_monte_carlo(runs: int = 5000, volatility: float = 0.12):
    return await _proxy("prescriptive", "/analytics/prescriptive/monte-carlo",
                        params={"runs": runs, "volatility": volatility})


@app.get("/api/v1/analytics/prescriptive/rules")
async def prescriptive_rules():
    return await _proxy("prescriptive", "/analytics/prescriptive/rules")


@app.get("/api/v1/analytics/prescriptive/optimization")
async def prescriptive_optimization():
    return await _proxy("prescriptive", "/analytics/prescriptive/optimization")
