"""
ETL Service -- Extract / Transform / Load.

Maps to the "ETL Layer" box in the architecture diagram.
- EXTRACT: reads the 4 raw CSV files.
- TRANSFORM: cleans, normalizes units, aligns time, builds derived columns.
- LOAD: writes clean tables into the warehouse (staging DB).

Each step is a separate function so it's easy to read and modify.
"""
import pandas as pd
import numpy as np

from shared.config import (
    MAIN_DATASET, SECONDARY_DATASET, INVESTMENT_DATASET, HOUSEHOLD_DATASET,
    RENEWABLE_TECHS, HOURS_PER_YEAR, CLEAN_ENERGY_THRESHOLD,
)
from shared.db import write_table

YEAR_COLS = [f"F{y}" for y in range(2000, 2024)]


# =====================================================================
# EXTRACT
# =====================================================================
def extract():
    """Read all raw source files. Returns a dict of raw dataframes."""
    raw = {
        "main":       pd.read_csv(MAIN_DATASET, encoding="utf-8-sig"),
        "secondary":  pd.read_csv(SECONDARY_DATASET),
        "investment": pd.read_csv(INVESTMENT_DATASET),
        "household":  pd.read_csv(HOUSEHOLD_DATASET),
    }
    return raw


# =====================================================================
# TRANSFORM -- one function per output table, kept small and readable
# =====================================================================
def transform_generation_capacity(main: pd.DataFrame) -> pd.DataFrame:
    """
    Reshape MAIN_DATASET from wide (F2000..F2023) to long format.
    One row per (country, technology, indicator, year).
    """
    keep = ["Country", "ISO3", "Indicator", "Technology", "Energy_Type", "Unit"]
    long = main.melt(
        id_vars=keep, value_vars=YEAR_COLS,
        var_name="year", value_name="value",
    )
    long["year"] = long["year"].str.replace("F", "").astype(int)
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long = long.dropna(subset=["value"])
    long["is_renewable"] = long["Technology"].isin(RENEWABLE_TECHS)
    return long


def transform_capacity_factor(gen_cap: pd.DataFrame) -> pd.DataFrame:
    """
    Build the capacity-factor table -- a key derived metric.
    CF (%) = actual generation (GWh) / (installed capacity (MW) * 8760) * 100
    """
    gen = gen_cap[gen_cap["Indicator"] == "Electricity Generation"]
    cap = gen_cap[gen_cap["Indicator"] == "Electricity Installed Capacity"]

    merged = gen.merge(
        cap, on=["Country", "ISO3", "Technology", "year"],
        suffixes=("_gen", "_cap"),
    )
    # GWh -> MWh is *1000; capacity in MW * hours = MWh potential
    merged["capacity_factor"] = (
        (merged["value_gen"] * 1000)
        / (merged["value_cap"] * HOURS_PER_YEAR)
        * 100
    )
    merged = merged[np.isfinite(merged["capacity_factor"])]
    merged = merged[(merged["capacity_factor"] > 0) & (merged["capacity_factor"] < 100)]
    return merged[[
        "Country", "ISO3", "Technology", "year",
        "value_gen", "value_cap", "capacity_factor",
    ]].rename(columns={"value_gen": "generation_gwh", "value_cap": "capacity_mw"})


def transform_country_panel(secondary: pd.DataFrame) -> pd.DataFrame:
    """
    Clean MAIN_SECONDARY -- the country-year panel with the ML target.
    Fills missing values and ensures the binary target is an int.
    """
    df = secondary.copy()
    df["fossil_fuel_energy_percent"] = df["fossil_fuel_energy_percent"].fillna(0)
    df["renewable_energy_percent"] = df["renewable_energy_percent"].fillna(0)
    df["electricity_from_renewables_percent"] = (
        df["electricity_from_renewables_percent"].fillna(0)
    )
    df["electricity_from_fossil_percent"] = (
        df["electricity_from_fossil_percent"].fillna(100)
    )
    # target: clean_energy_dominant -> 0/1
    df["clean_energy_dominant"] = (
        df["clean_energy_dominant"].astype(str).str.lower().eq("true").astype(int)
    )
    # derived feature: how renewable-heavy relative to fossil
    df["renewable_ratio"] = (
        df["renewable_energy_percent"] / (df["fossil_fuel_energy_percent"] + 1)
    )
    df["region"] = df["region"].astype(str).str.strip()
    return df.dropna(subset=["year"])


def transform_investment(investment: pd.DataFrame) -> pd.DataFrame:
    """Clean the investment dataset -- strip ' tons' from CO2 column etc."""
    df = investment.copy()
    df.columns = [c.strip() for c in df.columns]
    # 'Environmental Impact (CO2 Reduction)' looks like '47419999 tons'
    co2_col = "Environmental Impact (CO2 Reduction)"
    if co2_col in df.columns:
        df["co2_reduction_tons"] = (
            df[co2_col].astype(str).str.replace(" tons", "", regex=False)
        )
        df["co2_reduction_tons"] = pd.to_numeric(df["co2_reduction_tons"], errors="coerce")
    df = df.rename(columns={
        "Country/Region": "country",
        "Year": "year",
        "Energy Source": "energy_source",
        "Energy Production (MWh)": "production_mwh",
        "Investment in Renewable Infrastructure (USD)": "investment_usd",
        "Installed Capacity (MW)": "capacity_mw",
        "Renewable Energy Share (%)": "renewable_share_pct",
        "Jobs Created": "jobs_created",
    })
    return df


def transform_household(household: pd.DataFrame) -> pd.DataFrame:
    """Clean the household survey dataset."""
    df = household.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    df["subsidy_received"] = (
        df["subsidy_received"].astype(str).str.lower().eq("yes").astype(int)
    )
    return df


# =====================================================================
# LOAD
# =====================================================================
def load(tables: dict) -> dict:
    """Write each transformed table into the warehouse. Returns row counts."""
    counts = {}
    for name, df in tables.items():
        counts[name] = write_table(df, name, if_exists="replace")
    return counts


# =====================================================================
# ORCHESTRATOR -- the full pipeline in one call
# =====================================================================
def run_pipeline() -> dict:
    """Run Extract -> Transform -> Load end to end."""
    raw = extract()

    gen_cap = transform_generation_capacity(raw["main"])
    tables = {
        "generation_capacity": gen_cap,
        "capacity_factor":     transform_capacity_factor(gen_cap),
        "country_panel":       transform_country_panel(raw["secondary"]),
        "investment":          transform_investment(raw["investment"]),
        "household":           transform_household(raw["household"]),
    }
    counts = load(tables)
    return {
        "status": "success",
        "tables_loaded": list(counts.keys()),
        "row_counts": counts,
    }
