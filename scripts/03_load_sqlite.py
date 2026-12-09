"""
STEP 3 - Load clean data into a SQL database (SQLite) and run KPI queries.

Why SQLite? It is a real SQL database that lives in ONE file and needs no
server, so anyone can run this project. At a real company the same
SQL would run on SQL Server / a data warehouse, and Power BI would connect to it.

Output: output/operations.db  (the database)
        output/kpi_*.csv      (one result file per query)
"""
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN, OUT, SQL = ROOT / "data" / "clean", ROOT / "output", ROOT / "sql"
DB = OUT / "operations.db"


def build_date_table(start="2025-01-01", end="2026-12-31") -> pd.DataFrame:
    """A dedicated calendar table: one row per day. Power BI needs this for time intelligence."""
    d = pd.DataFrame({"Date": pd.date_range(start, end, freq="D")})
    d["Year"] = d["Date"].dt.year
    d["Quarter"] = "Q" + d["Date"].dt.quarter.astype(str)
    d["MonthNum"] = d["Date"].dt.month
    d["MonthName"] = d["Date"].dt.strftime("%b")
    d["YearMonth"] = d["Date"].dt.strftime("%Y-%m")
    d["IsPeakSeason"] = d["MonthNum"].isin([10, 11, 12]).map({True: "Y", False: "N"})
    d["Date"] = d["Date"].dt.strftime("%Y-%m-%d")
    return d


def split_queries(text: str) -> dict:
    """Split kpi_queries.sql into {name: sql} using the '-- @name:' markers."""
    queries, name, buf = {}, None, []
    for line in text.splitlines():
        if line.startswith("-- @name:"):
            if name:
                queries[name] = "\n".join(buf)
            name, buf = line.split(":", 1)[1].strip(), []
        elif name:
            buf.append(line)
    if name:
        queries[name] = "\n".join(buf)
    return queries


def main():
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((SQL / "schema.sql").read_text())
    # load each table (append into the tables the schema created, so keys/types are kept)
    pd.read_csv(CLEAN / "employees.csv").to_sql("dim_employee", con, if_exists="append", index=False)
    pd.read_csv(CLEAN / "customers.csv").to_sql("dim_customer", con, if_exists="append", index=False)
    build_date_table().to_sql("dim_date", con, if_exists="append", index=False)
    pd.read_csv(CLEAN / "orders_clean.csv").to_sql("fact_order", con, if_exists="append", index=False)

    for name, q in split_queries((SQL / "kpi_queries.sql").read_text()).items():
        df = pd.read_sql_query(q, con)
        df.to_csv(OUT / f"kpi_{name}.csv", index=False)
        print(f"\n=== {name} ===\n{df.head(12).to_string(index=False)}")
    con.close()
    print(f"\nDatabase saved to {DB}")


if __name__ == "__main__":
    main()
