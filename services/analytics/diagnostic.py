"""
Diagnostic Analytics -- "Why did it happen?"

Implements ONLY the three systems requested:
  1. Capacity factor
  2. Pearson correlation
  3. K-Means clustering

Returns JSON-serializable dicts for the API layer.
"""
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from shared.db import read_table


def capacity_factor(year: int = 2022):
    """
    System 1: Capacity factor.
    How much of installed capacity actually gets used, per technology.
    Reads the pre-computed capacity_factor table built during ETL.
    """
    df = read_table("capacity_factor")
    world = df[(df["Country"] == "World") & (df["year"] == year)]

    by_tech = world.groupby("Technology")["capacity_factor"].mean().sort_values()
    return {
        "metric": "capacity_factor",
        "year": year,
        "technologies": by_tech.index.tolist(),
        "capacity_factor_pct": by_tech.round(2).tolist(),
        "lowest": {"tech": by_tech.index[0],
                   "value": round(by_tech.iloc[0], 2)},
        "highest": {"tech": by_tech.index[-1],
                    "value": round(by_tech.iloc[-1], 2)},
    }


def pearson_correlation():
    """
    System 2: Pearson correlation.
    Tests whether renewable growth actually displaces fossil generation.
    Computes correlation between year-over-year changes in renewable %
    and fossil % across the whole country panel.
    """
    df = read_table("country_panel").sort_values(["country", "year"])

    df["d_renew"] = df.groupby("country")["renewable_energy_percent"].diff()
    df["d_fossil"] = df.groupby("country")["fossil_fuel_energy_percent"].diff()
    pairs = df[["d_renew", "d_fossil"]].dropna()

    r = float(pairs["d_renew"].corr(pairs["d_fossil"]))

    # also build a small correlation matrix of key numeric columns
    cols = ["renewable_energy_percent", "fossil_fuel_energy_percent",
            "electricity_from_renewables_percent", "renewable_ratio"]
    corr_matrix = df[cols].corr().round(3)

    return {
        "metric": "pearson_correlation",
        "substitution_r": round(r, 4),
        "interpretation": (
            "weak / no substitution effect" if abs(r) < 0.3
            else "moderate substitution" if abs(r) < 0.6
            else "strong substitution"
        ),
        "correlation_matrix": {
            "labels": cols,
            "values": corr_matrix.values.tolist(),
        },
    }


def kmeans_clusters(k: int = 3, year: int = 2022):
    """
    System 3: K-Means clustering.
    Groups countries into archetypes by their energy-system profile.
    Features: renewable %, fossil %, electricity-from-renewables %.
    """
    df = read_table("country_panel")
    snapshot = df[df["year"] == year].copy()
    snapshot = snapshot.dropna(subset=[
        "renewable_energy_percent", "fossil_fuel_energy_percent",
        "electricity_from_renewables_percent",
    ])

    features = snapshot[[
        "renewable_energy_percent",
        "fossil_fuel_energy_percent",
        "electricity_from_renewables_percent",
    ]].values

    scaled = StandardScaler().fit_transform(features)
    model = KMeans(n_clusters=k, random_state=42, n_init=10)
    labels = model.fit_predict(scaled)
    snapshot["cluster"] = labels

    # describe each cluster so the frontend can label archetypes
    cluster_profiles = []
    for c in range(k):
        grp = snapshot[snapshot["cluster"] == c]
        cluster_profiles.append({
            "cluster": c,
            "size": int(len(grp)),
            "avg_renewable_pct": round(grp["renewable_energy_percent"].mean(), 2),
            "avg_fossil_pct": round(grp["fossil_fuel_energy_percent"].mean(), 2),
            "avg_elec_renewable_pct": round(
                grp["electricity_from_renewables_percent"].mean(), 2),
            "sample_countries": grp["country"].head(5).tolist(),
        })

    return {
        "metric": "kmeans_clusters",
        "k": k,
        "year": year,
        "total_countries": int(len(snapshot)),
        "cluster_profiles": cluster_profiles,
        # scatter points for the frontend plot
        "points": {
            "country": snapshot["country"].tolist(),
            "renewable_pct": snapshot["renewable_energy_percent"].round(2).tolist(),
            "elec_renewable_pct": snapshot["electricity_from_renewables_percent"].round(2).tolist(),
            "cluster": snapshot["cluster"].tolist(),
        },
    }
