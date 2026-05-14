"""
ETL Microservice -- FastAPI app.
Exposes the ETL pipeline as HTTP endpoints. Runs on port 8001.

Endpoints (match the frontend's EnergyAnalyticsAPI contract):
  GET  /etl/status  -> is the warehouse populated?
  POST /etl/run     -> trigger the full Extract-Transform-Load pipeline
  GET  /health      -> liveness probe (used by Docker / gateway)
"""
from fastapi import FastAPI
from services.etl.pipeline import run_pipeline
from shared.db import list_tables, table_exists

app = FastAPI(title="SDG 7.2 ETL Service", version="1.0")


@app.get("/health")
def health():
    return {"service": "etl", "status": "alive"}


@app.get("/etl/status")
def etl_status():
    """Report whether the warehouse tables exist yet."""
    expected = ["generation_capacity", "capacity_factor",
                "country_panel", "investment", "household"]
    present = list_tables()
    ready = all(table_exists(t) for t in expected)
    return {
        "service": "etl",
        "warehouse_ready": ready,
        "expected_tables": expected,
        "tables_present": present,
    }


@app.post("/etl/run")
def etl_run():
    """Trigger the full ETL pipeline. This is the 'INGESTION SERVICE' box."""
    try:
        result = run_pipeline()
        return result
    except Exception as e:
        return {"status": "error", "detail": str(e)}
