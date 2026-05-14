"""
Machine Learning Microservice -- FastAPI app.
Maps to the "Machine Learning Layer + Inference API" box.
Runs on port 8004.

Endpoints match the frontend's EnergyAnalyticsAPI contract:
  GET /analytics/predictive/arima
  GET /analytics/predictive/logistic
  GET /analytics/predictive/random-forest
  GET /ml/model-comparison
  GET /health
"""
from fastapi import FastAPI

from services.ml import models

app = FastAPI(title="SDG 7.2 Machine Learning Service", version="1.0")


@app.get("/health")
def health():
    return {"service": "ml", "status": "alive"}


@app.get("/analytics/predictive/arima")
def predict_arima(steps: int = 5):
    return models.arima_forecast(steps)


@app.get("/analytics/predictive/logistic")
def predict_logistic():
    return models.logistic_regression()


@app.get("/analytics/predictive/random-forest")
def predict_random_forest():
    return models.random_forest()


@app.get("/ml/model-comparison")
def ml_model_comparison():
    """Side-by-side performance metrics for all models."""
    return models.model_comparison()
