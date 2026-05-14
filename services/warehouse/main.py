"""
Warehouse Microservice -- FastAPI app.
Maps to the "Data Warehouse + Query Engine" boxes in the architecture.
Runs on port 8002.

This service owns READ access to the warehouse. Analytics and ML
services could read directly, but routing through here keeps a single
"data access control" point (as drawn in the diagram).

Endpoints:
  GET /warehouse/data        -> sample of the main generation/capacity table
  GET /warehouse/statistics  -> summary statistics across key tables
  GET /warehouse/table/{name}-> fetch a full table as JSON
  GET /health
"""
from fastapi import FastAPI
from shared.db import read_table, list_tables, table_exists

app = FastAPI(title="SDG 7.2 Warehouse Service", version="1.0")


@app.get("/health")
def health():
    return {"service": "warehouse", "status": "alive"}


@app.get("/warehouse/data")
def warehouse_data(limit: int = 500):
    """Return a sample of the country panel for the dashboard's data view."""
    if not table_exists("country_panel"):
        return {"error": "warehouse empty -- run ETL first"}
    df = read_table("country_panel").head(limit)
    return {
        "table": "country_panel",
        "rows": len(df),
        "columns": list(df.columns),
        "data": df.to_dict(orient="records"),
    }


@app.get("/warehouse/statistics")
def warehouse_statistics():
    """Summary statistics -- powers the warehouse page in the frontend."""
    stats = {}
    for tbl in ["generation_capacity", "capacity_factor", "country_panel"]:
        if table_exists(tbl):
            df = read_table(tbl)
            num = df.select_dtypes("number")
            stats[tbl] = {
                "row_count": len(df),
                "columns": list(df.columns),
                "describe": num.describe().round(3).to_dict(),
            }
    return {"service": "warehouse", "statistics": stats}


@app.get("/warehouse/table/{name}")
def warehouse_table(name: str, limit: int = 5000):
    """Fetch any warehouse table by name (used internally by other services)."""
    if not table_exists(name):
        return {"error": f"table '{name}' not found", "available": list_tables()}
    df = read_table(name).head(limit)
    return {
        "table": name,
        "rows": len(df),
        "columns": list(df.columns),
        "data": df.to_dict(orient="records"),
    }


@app.get("/warehouse/tables")
def warehouse_tables():
    """List all tables present in the warehouse."""
    return {"service": "warehouse", "tables": list_tables()}
