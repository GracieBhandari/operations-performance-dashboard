-- =====================================================================
-- kpi_queries.sql  -  The questions managers ask, answered in SQL.
-- Each query is separated by a line starting with "-- @name:" so that
-- scripts/03_load_sqlite.py can run them one by one and save results.
-- =====================================================================

-- @name: overview
-- One-row summary: the "KPI cards" at the top of the dashboard.
SELECT
    COUNT(*)                                                    AS TotalOrders,
    SUM(CASE WHEN Status = 'Completed' THEN 1 ELSE 0 END)       AS Completed,
    SUM(CASE WHEN Status IN ('Open','On Hold') THEN 1 ELSE 0 END) AS Backlog,
    ROUND(100.0 * SUM(CASE WHEN Status = 'Completed' THEN 1 ELSE 0 END) / COUNT(*), 1) AS CompletionPct,
    ROUND(AVG(DaysToComplete), 2)                               AS AvgDaysToComplete,
    ROUND(100.0 * SUM(CASE WHEN MetSLA = 'Y' THEN 1 ELSE 0 END)
          / SUM(CASE WHEN MetSLA IS NOT NULL THEN 1 ELSE 0 END), 1) AS SLAMetPct,
    ROUND(100.0 * SUM(CASE WHEN ErrorFree = 'Y' AND Status='Completed' THEN 1 ELSE 0 END)
          / SUM(CASE WHEN Status='Completed' THEN 1 ELSE 0 END), 1) AS ErrorFreePct,
    ROUND(SUM(OrderRevenue), 0)                                 AS Revenue,
    ROUND(100.0 * SUM(GrossMargin) / NULLIF(SUM(OrderRevenue),0), 1) AS GrossMarginPct
FROM fact_order;

-- @name: monthly_trend
-- Orders and revenue per month (line chart). Shows the Q4 holiday peak.
SELECT d.YearMonth,
       COUNT(*)                         AS Orders,
       ROUND(SUM(f.OrderRevenue), 0)    AS Revenue,
       ROUND(AVG(f.DaysToComplete), 2)  AS AvgDaysToComplete
FROM fact_order f
JOIN dim_date d ON f.OrderDate = d.Date
GROUP BY d.YearMonth
ORDER BY d.YearMonth;

-- @name: by_region
-- Region comparison (bar chart).
SELECT Region,
       COUNT(*) AS Orders,
       SUM(CASE WHEN Status IN ('Open','On Hold') THEN 1 ELSE 0 END) AS Backlog,
       ROUND(100.0 * SUM(CASE WHEN MetSLA='Y' THEN 1 ELSE 0 END)
             / NULLIF(SUM(CASE WHEN MetSLA IS NOT NULL THEN 1 ELSE 0 END),0), 1) AS SLAMetPct,
       ROUND(SUM(OrderRevenue), 0) AS Revenue
FROM fact_order
GROUP BY Region
ORDER BY Revenue DESC;

-- @name: employee_productivity
-- Employee table. Utilization = productive hours / available hours.
-- Assumption (always state it alongside the KPI): ~1,600 available working hours per employee per year,
-- and the data covers ~23 months.
SELECT t.EmployeeName, t.Region, t.Role,
       COUNT(f.OrderID)              AS Orders,
       ROUND(SUM(f.HandlingHours), 1)       AS ProductiveHours,
       ROUND(100.0 * SUM(f.HandlingHours) / (1600.0 * 23 / 12), 1) AS UtilizationPct,
       ROUND(100.0 * SUM(CASE WHEN f.ErrorFree='Y' THEN 1 ELSE 0 END) / COUNT(f.OrderID), 1) AS ErrorFreePct
FROM dim_employee t
LEFT JOIN fact_order f ON f.EmployeeID = t.EmployeeID     -- LEFT JOIN keeps staff with 0 orders
GROUP BY t.EmployeeID, t.EmployeeName, t.Region, t.Role
ORDER BY ProductiveHours DESC;

-- @name: order_type_sla
-- Which order types miss their SLA most? (WHERE filters rows, HAVING filters groups)
SELECT OrderType,
       COUNT(*) AS CompletedOrders,
       ROUND(AVG(DaysToComplete), 2) AS AvgDays,
       MAX(SLATargetDays) AS SLATargetDays,
       ROUND(100.0 * SUM(CASE WHEN MetSLA='Y' THEN 1 ELSE 0 END) / COUNT(*), 1) AS SLAMetPct
FROM fact_order
WHERE MetSLA IS NOT NULL
GROUP BY OrderType
HAVING COUNT(*) >= 50
ORDER BY SLAMetPct;

-- @name: category_mix
-- Which product category generates the most rush (Express / Same-Day) orders?
SELECT Category,
       SUM(CASE WHEN OrderType IN ('Express','Same-Day') THEN 1 ELSE 0 END) AS RushOrders,
       SUM(CASE WHEN OrderType = 'Standard' THEN 1 ELSE 0 END) AS StandardOrders,
       ROUND(SUM(OrderRevenue), 0) AS Revenue
FROM fact_order
GROUP BY Category
ORDER BY RushOrders DESC;

-- @name: open_backlog_aging
-- Open orders by age bucket (how long have they been waiting?)
-- "as of" date is fixed so results are repeatable.
SELECT CASE
         WHEN julianday('2026-12-01') - julianday(OrderDate) <= 7  THEN '1) 0-7 days'
         WHEN julianday('2026-12-01') - julianday(OrderDate) <= 30 THEN '2) 8-30 days'
         WHEN julianday('2026-12-01') - julianday(OrderDate) <= 90 THEN '3) 31-90 days'
         ELSE '4) 90+ days'
       END AS AgeBucket,
       COUNT(*) AS OpenOrders
FROM fact_order
WHERE Status IN ('Open', 'On Hold')
GROUP BY AgeBucket
ORDER BY AgeBucket;

-- @name: data_quality_flags
-- Records the business should review (validation output).
SELECT 'Unassigned employee' AS Issue, COUNT(*) AS Rows FROM fact_order WHERE EmployeeID = 'UNASSIGNED'
UNION ALL
SELECT 'Hours imputed (outlier)', COUNT(*) FROM fact_order WHERE HoursImputed = 'Y'
UNION ALL
SELECT 'Completion date invalid', COUNT(*) FROM fact_order WHERE DateIssue = 'Y'
UNION ALL
SELECT 'Orphan customer (no match in dim_customer)', COUNT(*)
FROM fact_order f LEFT JOIN dim_customer c ON f.CustomerID = c.CustomerID
WHERE c.CustomerID IS NULL;
