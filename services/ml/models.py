"""
Machine Learning models -- "What is likely to happen?"

Implements ONLY the three models requested:
  1. ARIMA              -> time-series forecast of renewable generation
  2. Logistic Regression-> classify clean_energy_dominant
  3. Random Forest      -> classify clean_energy_dominant (non-linear baseline)

Every model returns BOTH predictions AND performance metrics
(accuracy, precision, recall, F1, MAPE) so the frontend can show
model performance exactly like the presentation does.

Models are trained on first call and cached in memory.
"""
import pandas as pd
import numpy as np
import warnings

from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, mean_absolute_percentage_error,
)

from shared.db import read_table

warnings.filterwarnings("ignore")

# simple in-memory cache so we don't retrain on every request
_CACHE = {}


# =====================================================================
# Shared feature prep for the two classifiers
# =====================================================================
def _classification_data():
    """Build X, y for the clean_energy_dominant classification task."""
    df = read_table("country_panel").copy()
    df = df.dropna(subset=[
        "renewable_energy_percent", "electricity_from_renewables_percent",
        "clean_energy_dominant",
    ])
    df["log_renewable"] = np.log1p(df["renewable_energy_percent"])

    features = ["year", "renewable_ratio", "log_renewable",
                "electricity_from_renewables_percent"]
    X = df[features].fillna(0).values
    y = df["clean_energy_dominant"].astype(int).values
    return X, y, features


# =====================================================================
# MODEL 1: ARIMA -- time-series forecast
# =====================================================================
def arima_forecast(steps: int = 5):
    """
    ARIMA(2,1,1) forecast of total World renewable generation.
    Holds out the last 3 years to measure MAPE, then forecasts forward.
    """
    if "arima" in _CACHE:
        return _CACHE["arima"]

    df = read_table("generation_capacity")
    df["is_renewable"] = df["is_renewable"].astype(bool)
    gen = df[(df["Country"] == "World") &
             (df["Indicator"] == "Electricity Generation") &
             (df["is_renewable"])]
    series = gen.groupby("year")["value"].sum().sort_index()

    # walk-forward validation: train on all but last 3, test on last 3
    train, test = series[:-3], series[-3:]

    try:
        from statsmodels.tsa.arima.model import ARIMA
        model = ARIMA(train.values, order=(2, 1, 1)).fit()
        test_pred = model.predict(start=len(train), end=len(train) + len(test) - 1)
        mape = float(mean_absolute_percentage_error(test.values, test_pred) * 100)

        # refit on full series and forecast forward
        full = ARIMA(series.values, order=(2, 1, 1)).fit()
        forecast = full.forecast(steps=steps)
        model_name = "ARIMA(2,1,1)"
    except ImportError:
        # fallback: exponential trend if statsmodels missing
        log_train = np.log(train.values)
        years_train = np.arange(len(train)).reshape(-1, 1)
        lr = LinearRegression().fit(years_train, log_train)
        test_pred = np.exp(lr.predict(
            np.arange(len(train), len(train) + len(test)).reshape(-1, 1)))
        mape = float(mean_absolute_percentage_error(test.values, test_pred) * 100)
        forecast = np.exp(lr.predict(
            np.arange(len(series), len(series) + steps).reshape(-1, 1)))
        model_name = "Exponential Trend (ARIMA fallback)"

    future_years = list(range(int(series.index[-1]) + 1,
                              int(series.index[-1]) + 1 + steps))
    result = {
        "model": model_name,
        "history_years": series.index.tolist(),
        "history_values": series.round(1).tolist(),
        "forecast_years": future_years,
        "forecast_values": [round(float(v), 1) for v in forecast],
        "performance": {
            "MAPE_pct": round(mape, 2),
            "validation": "3-year walk-forward holdout",
        },
    }
    _CACHE["arima"] = result
    return result


# =====================================================================
# MODEL 2: Logistic Regression -- classification
# =====================================================================
def logistic_regression():
    """
    Logistic Regression classifier for clean_energy_dominant.
    Returns class probabilities + full performance metrics.
    """
    if "logistic" in _CACHE:
        return _CACHE["logistic"]

    X, y, features = _classification_data()
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y)

    scaler = StandardScaler().fit(X_tr)
    clf = LogisticRegression(C=1.0, max_iter=1000, random_state=42)
    clf.fit(scaler.transform(X_tr), y_tr)
    y_pred = clf.predict(scaler.transform(X_te))

    cm = confusion_matrix(y_te, y_pred)
    result = {
        "model": "Logistic Regression",
        "features": features,
        "performance": {
            "accuracy":  round(accuracy_score(y_te, y_pred), 4),
            "precision": round(precision_score(y_te, y_pred, zero_division=0), 4),
            "recall":    round(recall_score(y_te, y_pred, zero_division=0), 4),
            "f1_score":  round(f1_score(y_te, y_pred, zero_division=0), 4),
        },
        "confusion_matrix": {
            "labels": ["Not Clean", "Clean Dominant"],
            "matrix": cm.tolist(),
        },
        "test_size": int(len(y_te)),
        "positive_rate": round(float(y.mean()), 3),
    }
    _CACHE["logistic"] = result
    return result


# =====================================================================
# MODEL 3: Random Forest -- classification
# =====================================================================
def random_forest():
    """
    Random Forest classifier for clean_energy_dominant.
    Returns predictions, performance metrics, and feature importance.
    """
    if "random_forest" in _CACHE:
        return _CACHE["random_forest"]

    X, y, features = _classification_data()
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y)

    clf = RandomForestClassifier(
        n_estimators=200, max_depth=8, random_state=42)
    clf.fit(X_tr, y_tr)
    y_pred = clf.predict(X_te)

    cm = confusion_matrix(y_te, y_pred)
    importance = sorted(
        zip(features, clf.feature_importances_),
        key=lambda t: t[1], reverse=True,
    )
    result = {
        "model": "Random Forest (200 trees, depth 8)",
        "features": features,
        "performance": {
            "accuracy":  round(accuracy_score(y_te, y_pred), 4),
            "precision": round(precision_score(y_te, y_pred, zero_division=0), 4),
            "recall":    round(recall_score(y_te, y_pred, zero_division=0), 4),
            "f1_score":  round(f1_score(y_te, y_pred, zero_division=0), 4),
        },
        "confusion_matrix": {
            "labels": ["Not Clean", "Clean Dominant"],
            "matrix": cm.tolist(),
        },
        "feature_importance": [
            {"feature": f, "importance": round(float(i), 4)}
            for f, i in importance
        ],
        "test_size": int(len(y_te)),
    }
    _CACHE["random_forest"] = result
    return result


# =====================================================================
# Combined model comparison -- powers the "performance" page
# =====================================================================
def model_comparison():
    """Side-by-side metrics for all classifiers (like the presentation)."""
    lr = logistic_regression()
    rf = random_forest()
    return {
        "comparison": [
            {"model": lr["model"], **lr["performance"]},
            {"model": rf["model"], **rf["performance"]},
        ],
        "winner": rf["model"] if rf["performance"]["f1_score"]
                  > lr["performance"]["f1_score"] else lr["model"],
    }
