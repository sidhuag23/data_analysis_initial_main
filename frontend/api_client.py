"""
API client for the Streamlit frontend.
The frontend talks ONLY to the gateway -- never directly to a service
and never computes analytics itself. This mirrors a real system.

Every method maps to one gateway endpoint.
"""
import requests


class PlatformAPI:
    """Thin HTTP client around the API Gateway."""

    def __init__(self, base_url: str):
        self.base = base_url.rstrip("/")

    def _get(self, path: str, params: dict = None):
        try:
            r = requests.get(f"{self.base}{path}", params=params, timeout=60)
            return r.json()
        except Exception as e:
            return {"error": "gateway unreachable", "detail": str(e)}

    def _post(self, path: str, params: dict = None):
        try:
            r = requests.post(f"{self.base}{path}", params=params, timeout=120)
            return r.json()
        except Exception as e:
            return {"error": "gateway unreachable", "detail": str(e)}

    # ---- system ----
    def system_status(self):
        return self._get("/api/v1/system/status")

    # ---- ETL ----
    def etl_status(self):
        return self._get("/api/v1/etl/status")

    def etl_run(self):
        return self._post("/api/v1/etl/run")

    # ---- warehouse ----
    def warehouse_data(self, limit=500):
        return self._get("/api/v1/warehouse/data", {"limit": limit})

    def warehouse_statistics(self):
        return self._get("/api/v1/warehouse/statistics")

    def warehouse_tables(self):
        return self._get("/api/v1/warehouse/tables")

    # ---- descriptive ----
    def descriptive_metrics(self):
        return self._get("/api/v1/analytics/descriptive/metrics")

    def descriptive_trends(self):
        return self._get("/api/v1/analytics/descriptive/trends")

    def installed_vs_actual(self):
        return self._get("/api/v1/analytics/descriptive/installed-vs-actual")

    def renewable_share(self):
        return self._get("/api/v1/analytics/descriptive/renewable-share")

    def regional(self, year=2022):
        return self._get("/api/v1/analytics/descriptive/regional", {"year": year})

    # ---- diagnostic ----
    def capacity_factor(self, year=2022):
        return self._get("/api/v1/analytics/diagnostic/capacity-factor", {"year": year})

    def correlation(self):
        return self._get("/api/v1/analytics/diagnostic/correlation")

    def clusters(self, k=3, year=2022):
        return self._get("/api/v1/analytics/diagnostic/clusters", {"k": k, "year": year})

    # ---- predictive (ML) ----
    def arima(self, steps=5):
        return self._get("/api/v1/analytics/predictive/arima", {"steps": steps})

    def logistic(self):
        return self._get("/api/v1/analytics/predictive/logistic")

    def random_forest(self):
        return self._get("/api/v1/analytics/predictive/random-forest")

    def model_comparison(self):
        return self._get("/api/v1/ml/model-comparison")

    # ---- prescriptive ----
    def monte_carlo(self, runs=5000, volatility=0.12):
        return self._get("/api/v1/analytics/prescriptive/monte-carlo",
                         {"runs": runs, "volatility": volatility})

    def rules(self):
        return self._get("/api/v1/analytics/prescriptive/rules")

    def optimization(self):
        return self._get("/api/v1/analytics/prescriptive/optimization")
