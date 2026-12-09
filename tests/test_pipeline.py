"""
Tests: prove the cleaning rules work and the KPIs are consistent.
Run:  python -m pytest -q      (from the project folder, after run_all.py)
"""
import importlib.util
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def load(module_file):
    spec = importlib.util.spec_from_file_location("m", ROOT / "scripts" / module_file)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


clean_mod = load("02_clean_validate.py")
STAFF = pd.DataFrame({"EmployeeID": ["E001", "E002"]})


def tiny_raw():
    """A tiny hand-made dataset with one example of every problem."""
    return pd.DataFrame([
        # id, cust, employee, region, type, category, prio, ordered, completed, status, hrs, materials, handlingcost, revenue_amt, err_free
        ["WO1", "C1", "E001", "North", "Express", "Electronics", "Medium", "2025-01-05", "2025-01-06", "Completed", 4.0, 100.0, 300.0, 705.0, "Y"],
        ["WO1", "C1", "E001", "North", "Express", "Electronics", "Medium", "2025-01-05", "2025-01-06", "Completed", 4.0, 100.0, 300.0, 705.0, "Y"],  # duplicate
        ["WO2", "C1", "",     "NORTH", "Express", "Boiler", "Low", "01/10/2025", "2025-01-15", "completed ", -2.0, 0.0, 150.0, None, "N"],    # many problems
        ["WO3", "C1", "E002", "North", "Express", "Boiler", "Low", "2025-02-10", "2025-02-01", "Completed", 99.0, 0.0, 150.0, 400.0, "Y"],  # bad date + outlier
    ], columns=["OrderID", "CustomerID", "EmployeeID", "Region", "OrderType", "Category", "Priority",
                "OrderDate", "CompletedDate", "Status", "HandlingHours", "MaterialCost", "StaffCost",
                "OrderRevenue", "ErrorFree"])


def test_duplicates_removed():
    df, _ = clean_mod.clean_orders(tiny_raw(), STAFF)
    assert len(df) == 3 and df["OrderID"].is_unique


def test_text_and_missing_employee_fixed():
    df, _ = clean_mod.clean_orders(tiny_raw(), STAFF)
    wo2 = df.set_index("OrderID").loc["WO2"]
    assert wo2["Status"] == "Completed" and wo2["Region"] == "North" and wo2["EmployeeID"] == "UNASSIGNED"


def test_numbers_fixed():
    df, _ = clean_mod.clean_orders(tiny_raw(), STAFF)
    d = df.set_index("OrderID")
    assert d.loc["WO2", "HandlingHours"] == 2.0                       # negative -> positive
    assert d.loc["WO2", "OrderRevenue"] == 2.0 * 145               # recomputed
    assert d.loc["WO3", "HandlingHours"] < 40 and d.loc["WO3", "HoursImputed"] == "Y"


def test_bad_completion_date_cleared():
    df, _ = clean_mod.clean_orders(tiny_raw(), STAFF)
    d = df.set_index("OrderID")
    assert pd.isna(d.loc["WO3", "CompletedDate"]) and d.loc["WO3", "DateIssue"] == "Y"
    assert d.loc["WO2", "DaysToComplete"] == 5 and d.loc["WO2", "MetSLA"] == "N"   # Express SLA is 2 days


def test_sql_matches_pandas():
    """Reconciliation: the SQL revenue must equal the pandas revenue (a habit worth mentioning!)."""
    con = sqlite3.connect(ROOT / "output" / "operations.db")
    sql_rev = con.execute("SELECT SUM(OrderRevenue) FROM fact_order").fetchone()[0]
    sql_rows = con.execute("SELECT COUNT(*) FROM fact_order").fetchone()[0]
    con.close()
    clean = pd.read_csv(ROOT / "data" / "clean" / "orders_clean.csv")
    assert sql_rows == len(clean)
    assert abs(sql_rev - clean["OrderRevenue"].sum()) < 0.01


def test_no_orphan_keys():
    con = sqlite3.connect(ROOT / "output" / "operations.db")
    orphans = con.execute("""SELECT COUNT(*) FROM fact_order f
                             LEFT JOIN dim_employee t ON f.EmployeeID = t.EmployeeID
                             WHERE t.EmployeeID IS NULL""").fetchone()[0]
    con.close()
    assert orphans == 0
