"""
Descriptive Analytics -- "What happened?"

Implements ONLY the four systems requested:
  1. Growth trends
  2. Installed vs Actual (the performance gap)
  3. Renewable share
  4. Regional comparisons

Each function reads from the warehouse and returns plain dicts
(JSON-serializable) so the API layer can hand them straight to the frontend.
"""
import pandas as pd
import numpy as np

from shared.db import read_table


def _generation_capacity():
    df = read_table("generation_capacity")
    # SQLite stores bool as 0/1; coerce back to a proper boolean mask
    df["is_renewable"] = df["is_renewable"].astype(bool)
    return df


def growth_trends():
    """
    System 1: Growth trends.
    Year-over-year growth rate of total electricity generation (World).
    """
    df = _generation_capacity()
    gen = df[(df["Country"] == "World") &
             (df["Indicator"] == "Electricity Generation")]
    yearly = gen.groupby("year")["value"].sum().sort_index()

    growth = yearly.pct_change().fillna(0) * 100
    return {
        "metric": "growth_trends",
        "years": yearly.index.tolist(),
        "total_generation_gwh": yearly.round(2).tolist(),
        "growth_rate_pct": growth.round(2).tolist(),
        "avg_annual_growth_pct": round(growth[1:].mean(), 2),
    }


def installed_vs_actual():
    """
    System 2: Installed vs Actual -- the core "performance gap".
    Compares installed capacity (MW) against actual generation (GWh)
    for the World, across all years.
    """
    df = _generation_capacity()
    world = df[df["Country"] == "World"]

    cap = (world[world["Indicator"] == "Electricity Installed Capacity"]
           .groupby("year")["value"].sum())
    gen = (world[world["Indicator"] == "Electricity Generation"]
           .groupby("year")["value"].sum())

    merged = pd.DataFrame({"capacity_mw": cap, "generation_gwh": gen}).dropna()
    # normalize both to their year-2000 value to show divergence
    merged["capacity_index"] = merged["capacity_mw"] / merged["capacity_mw"].iloc[0] * 100
    merged["generation_index"] = merged["generation_gwh"] / merged["generation_gwh"].iloc[0] * 100
    merged["gap_index"] = merged["capacity_index"] - merged["generation_index"]

    return {
        "metric": "installed_vs_actual",
        "years": merged.index.tolist(),
        "capacity_mw": merged["capacity_mw"].round(1).tolist(),
        "generation_gwh": merged["generation_gwh"].round(1).tolist(),
        "capacity_index": merged["capacity_index"].round(1).tolist(),
        "generation_index": merged["generation_index"].round(1).tolist(),
        "gap_index": merged["gap_index"].round(1).tolist(),
        "latest_gap": round(merged["gap_index"].iloc[-1], 1),
    }


def renewable_share():
    """
    System 3: Renewable share.
    Fraction of total generation that comes from renewable technologies,
    per year (World).
    """
    df = _generation_capacity()
    gen = df[(df["Country"] == "World") &
             (df["Indicator"] == "Electricity Generation")]

    total = gen.groupby("year")["value"].sum()
    renew = gen[gen["is_renewable"]].groupby("year")["value"].sum()

    share = (renew / total * 100).dropna()
    return {
        "metric": "renewable_share",
        "years": share.index.tolist(),
        "renewable_share_pct": share.round(2).tolist(),
        "latest_share_pct": round(share.iloc[-1], 2),
        "change_since_2000_pct": round(share.iloc[-1] - share.iloc[0], 2),
    }


def regional_comparison(year: int = 2022):
    """
    System 4: Regional comparisons.
    Total generation by region/country aggregate for a given year,
    plus each region's renewable share.
    """
    df = _generation_capacity()
    gen = df[(df["Indicator"] == "Electricity Generation") &
             (df["year"] == year)]

    by_region = gen.groupby("Country").agg(
        total_gwh=("value", "sum"),
    )
    renew = (gen[gen["is_renewable"]]
             .groupby("Country")["value"].sum()
             .rename("renewable_gwh"))
    by_region = by_region.join(renew).fillna(0)
    by_region["renewable_share_pct"] = (
        by_region["renewable_gwh"] / by_region["total_gwh"] * 100
    )
    by_region = by_region.sort_values("total_gwh", ascending=False).head(15)

    return {
        "metric": "regional_comparison",
        "year": year,
        "regions": by_region.index.tolist(),
        "total_gwh": by_region["total_gwh"].round(1).tolist(),
        "renewable_share_pct": by_region["renewable_share_pct"].round(2).tolist(),
    }


def summary_metrics():
    """Headline KPIs for the executive overview cards in the frontend."""
    iva = installed_vs_actual()
    rs = renewable_share()
    gt = growth_trends()
    return {
        "renewable_share_pct": rs["latest_share_pct"],
        "performance_gap_index": iva["latest_gap"],
        "avg_annual_growth_pct": gt["avg_annual_growth_pct"],
        "renewable_share_change": rs["change_since_2000_pct"],
    }
