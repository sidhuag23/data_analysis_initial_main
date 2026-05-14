"""
Shared configuration for all SDG 7.2 microservices.
Every service imports from here so settings live in ONE place.
Environment variables override defaults (Docker sets these).
"""
import os

# ---------------------------------------------------------------------
# Database (the Data Warehouse) -- PostgreSQL
# ---------------------------------------------------------------------
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "sdg_warehouse")
DB_USER = os.getenv("DB_USER", "sdg_user")
DB_PASS = os.getenv("DB_PASS", "sdg_pass")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# ---------------------------------------------------------------------
# Service URLs -- how microservices find each other.
# In Docker these resolve to container names; locally to localhost.
# ---------------------------------------------------------------------
ETL_URL          = os.getenv("ETL_URL",          "http://localhost:8001")
WAREHOUSE_URL    = os.getenv("WAREHOUSE_URL",    "http://localhost:8002")
ANALYTICS_URL    = os.getenv("ANALYTICS_URL",    "http://localhost:8003")
ML_URL           = os.getenv("ML_URL",           "http://localhost:8004")
PRESCRIPTIVE_URL = os.getenv("PRESCRIPTIVE_URL", "http://localhost:8005")
GATEWAY_URL      = os.getenv("GATEWAY_URL",      "http://localhost:8000")

# ---------------------------------------------------------------------
# Raw data location (mounted as a volume in Docker)
# ---------------------------------------------------------------------
DATA_DIR = os.getenv("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))

# Source files
MAIN_DATASET      = os.path.join(DATA_DIR, "MAIN_DATASET.csv")
SECONDARY_DATASET = os.path.join(DATA_DIR, "MAIN_SECONDARY.csv")
INVESTMENT_DATASET= os.path.join(DATA_DIR, "Demosecondary_dataset.csv")
HOUSEHOLD_DATASET = os.path.join(DATA_DIR, "DemoHoushold.csv")

# ---------------------------------------------------------------------
# Analytics constants
# ---------------------------------------------------------------------
HOURS_PER_YEAR = 8760          # used in capacity-factor formula
RENEWABLE_TECHS = [
    "Solar energy", "Wind energy",
    "Hydropower (excl. Pumped Storage)", "Bioenergy",
]
CLEAN_ENERGY_THRESHOLD = 45.0  # % renewable share to be "clean energy dominant"
