"""
Prescriptive Microservice -- FastAPI app.
Maps to the "Prescriptive analytics" box (Decision/Rule/Simulation engines).
Runs on port 8005.

Endpoints match the frontend's EnergyAnalyticsAPI contract:
  GET /analytics/prescriptive/monte-carlo
  GET /analytics/prescriptive/rules
  GET /analytics/prescriptive/optimization
  GET /health
"""
from fastapi import FastAPI

from services.prescriptive import engine

app = FastAPI(title="SDG 7.2 Prescriptive Service", version="1.0")


@app.get("/health")
def health():
    return {"service": "prescriptive", "status": "alive"}


@app.get("/analytics/prescriptive/monte-carlo")
def prescriptive_monte_carlo(runs: int = 5000, volatility: float = 0.12):
    return engine.monte_carlo(runs, volatility)


@app.get("/analytics/prescriptive/rules")
def prescriptive_rules():
    return engine.rule_engine()


@app.get("/analytics/prescriptive/optimization")
def prescriptive_optimization():
    """Investment allocation -- kept as a simple strategy, not a full LP."""
    return engine.investment_allocation()
