"""
STEP 2 - Clean and validate the raw order data with Python + pandas.

Simple idea: raw exports are messy. Before anyone builds a chart, we must
make sure the numbers can be trusted. Each rule below fixes or flags one
kind of problem, and we write a "data quality log" so every change is
documented (the order asks for someone who takes thorough notes!).

Input : data/raw/*.csv
Output: data/clean/*.csv  +  output/data_quality_log.csv
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW, CLEAN, OUT = ROOT / "data" / "raw", ROOT / "data" / "clean", ROOT / "output"
CLEAN.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

SLA_DAYS = {"Same-Day": 1, "Express": 2, "Standard": 5,
            "Custom": 5, "Bulk": 10}
VALID_STATUS = {"Completed", "Open", "On Hold", "Cancelled"}
MAX_REASONABLE_HOURS = 40   # one order should not take 99 hours of handling


def clean_orders(df: pd.DataFrame, staff: pd.DataFrame):
    """Return (clean_df, log_df). Kept as a function so tests can order it."""
    log = []

    def note(rule, count, action):
        log.append({"Rule": rule, "RowsAffected": int(count), "Action": action})

    start_rows = len(df)

    # 1) Exact duplicate rows (same record exported twice)
    dups = df.duplicated().sum()
    df = df.drop_duplicates().copy()
    note("Exact duplicate rows", dups, "Removed")

    # 2) Text standardisation: strip spaces, consistent capitalisation
    for col in ["Status", "Region", "OrderType", "Category", "Priority", "ErrorFree"]:
        df[col] = df[col].astype("string").str.strip()
    bad_case = (~df["Status"].isin(VALID_STATUS)).sum()
    df["Status"] = df["Status"].str.title()               # "completed" -> "Completed"
    df["Region"] = df["Region"].str.title()                # "NORTH" -> "North"
    note("Inconsistent text (case/spaces) in Status/Region", bad_case, "Standardised with strip + title case")

    # 3) Dates: accept both 2025-08-22 and 08/22/2025
    us_style = df["OrderDate"].astype("string").str.contains("/", na=False).sum()
    for col in ["OrderDate", "CompletedDate"]:
        df[col] = pd.to_datetime(df[col], format="mixed", errors="coerce")
    note("US-style dates (MM/DD/YYYY) mixed with ISO dates", us_style, "Parsed to one Date type (YYYY-MM-DD)")

    # 4) Missing employee -> look up is impossible, so label it instead of deleting revenue
    missing_employee = df["EmployeeID"].isna() | (df["EmployeeID"].astype("string").str.strip() == "")
    df.loc[missing_employee, "EmployeeID"] = "UNASSIGNED"
    note("Missing EmployeeID", missing_employee.sum(), "Set to 'UNASSIGNED' (kept row, flagged)")

    # 5) Negative handling hours are typos -> take absolute value
    neg = df["HandlingHours"] < 0
    df.loc[neg, "HandlingHours"] = df.loc[neg, "HandlingHours"].abs()
    note("Negative HandlingHours", neg.sum(), "Converted to positive (sign typo)")

    # 6) Outlier hours -> flag, replace with median of same order type
    outlier = df["HandlingHours"] > MAX_REASONABLE_HOURS
    medians = df.loc[~outlier].groupby("OrderType")["HandlingHours"].median()
    df.loc[outlier, "HandlingHours"] = df.loc[outlier, "OrderType"].map(medians)
    df["HoursImputed"] = outlier.map({True: "Y", False: "N"})
    note(f"HandlingHours > {MAX_REASONABLE_HOURS}", outlier.sum(), "Replaced with order-type median, flagged HoursImputed=Y")

    # 7) Completed before ordered is impossible -> blank the completion date and flag
    bad_dates = df["CompletedDate"].notna() & (df["CompletedDate"] < df["OrderDate"])
    df.loc[bad_dates, "CompletedDate"] = pd.NaT
    df["DateIssue"] = bad_dates.map({True: "Y", False: "N"})
    note("CompletedDate earlier than OrderDate", bad_dates.sum(), "Completion date cleared, flagged DateIssue=Y")

    # 8) Missing revenue_amt amount -> recompute from the pricing rule (hours * rate + materials markup)
    miss_charge = df["OrderRevenue"].isna()
    df.loc[miss_charge, "OrderRevenue"] = (df.loc[miss_charge, "HandlingHours"] * 145 +
                                         df.loc[miss_charge, "MaterialCost"] * 1.25).round(2)
    note("Missing OrderRevenue", miss_charge.sum(), "Recalculated with pricing rule (hours*145 + materials*1.25)")

    # 9) Derived columns that the dashboard needs
    df["DaysToComplete"] = (df["CompletedDate"] - df["OrderDate"]).dt.days
    df["SLATargetDays"] = df["OrderType"].map(SLA_DAYS)
    df["MetSLA"] = None
    done = df["DaysToComplete"].notna()
    df.loc[done, "MetSLA"] = (df.loc[done, "DaysToComplete"] <= df.loc[done, "SLATargetDays"]).map({True: "Y", False: "N"})
    df["GrossMargin"] = (df["OrderRevenue"] - df["StaffCost"] - df["MaterialCost"]).round(2)

    # 10) Validation checks (these should all pass after cleaning)
    assert df["OrderID"].is_unique, "OrderID must be unique"
    assert (df["HandlingHours"] >= 0).all()
    assert df["Status"].isin(VALID_STATUS).all(), df["Status"].unique()
    unknown_employee = ~df["EmployeeID"].isin(set(staff["EmployeeID"]) | {"UNASSIGNED"})
    assert not unknown_employee.any(), "Every EmployeeID must exist in employees table"
    note("Row count", start_rows, f"{start_rows} raw rows -> {len(df)} clean rows")
    return df, pd.DataFrame(log)


def main():
    df = pd.read_csv(RAW / "orders.csv")
    staff = pd.read_csv(RAW / "employees.csv")
    custs = pd.read_csv(RAW / "customers.csv")
    clean, log = clean_orders(df, staff)
    # add an UNASSIGNED row so every order has a matching employee (keeps relationships valid)
    staff = pd.concat([staff, pd.DataFrame([{"EmployeeID": "UNASSIGNED", "EmployeeName": "Unassigned",
                                             "Region": "Unknown", "Role": "Unknown", "HireDate": None}])])
    clean.to_csv(CLEAN / "orders_clean.csv", index=False, date_format="%Y-%m-%d")
    staff.to_csv(CLEAN / "employees.csv", index=False)
    custs.to_csv(CLEAN / "customers.csv", index=False)
    log.to_csv(OUT / "data_quality_log.csv", index=False)
    print(log.to_string(index=False))


if __name__ == "__main__":
    main()
