"""
Shared database helper.

The warehouse is PostgreSQL in Docker. For local development / testing
without SQLAlchemy installed, this transparently falls back to a local
SQLite file using only the Python standard library.

Services call write_table / read_table / query -- they never care which
backend is active.
"""
import os
import sqlite3
import pandas as pd

from shared.config import DATABASE_URL, DATA_DIR

_BACKEND = None
_ENGINE = None
_SQLITE_PATH = os.path.join(DATA_DIR, "warehouse.db")

try:
    from sqlalchemy import create_engine, text

    def _try_sqlalchemy():
        try:
            eng = create_engine(DATABASE_URL, pool_pre_ping=True)
            with eng.connect() as c:
                c.execute(text("SELECT 1"))
            print("[db] backend = PostgreSQL (SQLAlchemy)")
            return eng
        except Exception as e:
            eng = create_engine(f"sqlite:///{_SQLITE_PATH}")
            print(f"[db] PostgreSQL unavailable ({e}); SQLAlchemy+SQLite at {_SQLITE_PATH}")
            return eng

    _ENGINE = _try_sqlalchemy()
    _BACKEND = "sqlalchemy"

except ImportError:
    print(f"[db] backend = stdlib sqlite3 at {_SQLITE_PATH}")
    _BACKEND = "sqlite3"


def _sqlite_conn():
    return sqlite3.connect(_SQLITE_PATH)


def write_table(df, table_name, if_exists="replace"):
    """Write a dataframe into the warehouse."""
    if _BACKEND == "sqlalchemy":
        df.to_sql(table_name, _ENGINE, if_exists=if_exists, index=False)
    else:
        conn = _sqlite_conn()
        df.to_sql(table_name, conn, if_exists=if_exists, index=False)
        conn.close()
    return len(df)


def read_table(table_name):
    """Read a whole table from the warehouse."""
    if _BACKEND == "sqlalchemy":
        return pd.read_sql_table(table_name, _ENGINE)
    conn = _sqlite_conn()
    df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
    conn.close()
    return df


def query(sql):
    """Run an arbitrary SQL query and return a dataframe."""
    if _BACKEND == "sqlalchemy":
        from sqlalchemy import text
        return pd.read_sql_query(text(sql), _ENGINE)
    conn = _sqlite_conn()
    df = pd.read_sql_query(sql, conn)
    conn.close()
    return df


def table_exists(table_name):
    """Check if a table is present in the warehouse."""
    try:
        return table_name in list_tables()
    except Exception:
        return False


def list_tables():
    """List all tables in the warehouse."""
    try:
        if _BACKEND == "sqlalchemy":
            from sqlalchemy import inspect
            return inspect(_ENGINE).get_table_names()
        conn = _sqlite_conn()
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        conn.close()
        return [r[0] for r in rows]
    except Exception:
        return []
