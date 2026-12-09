-- =====================================================================
-- schema.sql  -  Star schema for the Operations Performance Dashboard
-- (SQLite syntax; nearly identical
--  in SQL Server, which is what most Power BI shops use.)
--
--          dim_employee      dim_customer
--                 \                /
--                  fact_order  ----  dim_date
--
-- FACT table  = events you count/sum (one row per order)
-- DIM tables  = descriptions you filter/group by (who, what, when)
-- =====================================================================
DROP TABLE IF EXISTS fact_order;
DROP TABLE IF EXISTS dim_employee;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_employee (
    EmployeeID    TEXT PRIMARY KEY,      -- primary key: unique per employee
    EmployeeName  TEXT NOT NULL,
    Region    TEXT,
    Role     TEXT,
    HireDate  TEXT
);

CREATE TABLE dim_customer (
    CustomerID    TEXT PRIMARY KEY,
    CustomerName  TEXT NOT NULL,
    Segment       TEXT,
    Region        TEXT,
    AccountType TEXT              -- Contract / Non-Contract
);

CREATE TABLE dim_date (
    Date       TEXT PRIMARY KEY,    -- one row per calendar day
    Year       INTEGER,
    Quarter    TEXT,
    MonthNum   INTEGER,
    MonthName  TEXT,
    YearMonth  TEXT,
    IsPeakSeason   TEXT                 -- peak season flag (Oct-Dec)
);

CREATE TABLE fact_order (
    OrderID    TEXT PRIMARY KEY,
    CustomerID     TEXT REFERENCES dim_customer(CustomerID),   -- foreign key
    EmployeeID         TEXT REFERENCES dim_employee(EmployeeID),     -- foreign key
    Region         TEXT,
    OrderType       TEXT,
    Category      TEXT,
    Priority       TEXT,
    OrderDate     TEXT REFERENCES dim_date(Date),
    CompletedDate  TEXT,
    Status         TEXT,
    HandlingHours     REAL,
    MaterialCost      REAL,
    StaffCost      REAL,
    OrderRevenue   REAL,
    ErrorFree   TEXT,
    HoursImputed   TEXT,
    DateIssue      TEXT,
    DaysToComplete REAL,
    SLATargetDays  INTEGER,
    MetSLA         TEXT,
    GrossMargin    REAL
);
