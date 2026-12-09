# Project 1: Business Operations Performance Dashboard (Excel, SQL, Power BI)

> **Note:** This is a rebuild of an earlier project, recreated with synthetic sample data. All data is fictional.
> Project scope:
> *"Built an end-to-end reporting workflow using operational data; cleaned and validated records,
> defined core KPIs, analyzed operational trends, and developed an interactive Power BI dashboard."*
> The data is **synthetic** and themed on general business order-fulfillment operations
> (employees, customers, orders, regions). It is not any company's real data.

## What it does
```
raw CSVs ──> Python cleaning ──> SQLite star schema ──> SQL KPI queries ──> Excel report
 (messy)     (validate + log)    (fact + dimensions)    (overview, trend,     + dashboard preview
                                                         region, staff, SLA)  ──> Power BI (DAX + Power Query)
```

## Dashboard layout preview
![Dashboard layout preview](output/dashboard_preview.png)

*Layout preview generated from the project's query results (Python/matplotlib). The Power BI build steps and DAX measures are in the `powerbi/` folder.*

## Folder structure
```
operations-performance-dashboard/
├── run_all.py                     # runs steps 1-4 in order
├── requirements.txt
├── scripts/
│   ├── 01_generate_sample_data.py # makes sample data WITH realistic errors
│   ├── 02_clean_validate.py       # pandas cleaning rules + data quality log
│   ├── 03_load_sqlite.py          # builds the database, date table, runs SQL
│   └── 04_excel_and_preview.py    # Excel workbook (incl. COUNTIFS/SUMIFS sheet) + preview PNG
├── sql/
│   ├── schema.sql                 # star schema: fact_order + 3 dimensions
│   └── kpi_queries.sql            # 8 business questions in SQL
├── powerbi/
│   ├── BUILD_STEPS.md             # click-by-click Power BI Desktop instructions
│   ├── dax_measures.dax           # all DAX measures + Date table
│   ├── power_query_orders.m  # full cleaning in Power Query (M)
│   └── power_query_simple_load.m  # simple load of the clean file
├── tests/test_pipeline.py         # 6 automated tests
├── data/raw, data/clean           # created by the scripts
└── output/                        # database, KPI CSVs, Excel report, preview PNG
```

## Install and run (Windows, Mac, or Linux)
```bash
# 1. Install Python 3.10+ from python.org (Windows: tick "Add Python to PATH")
# 2. Open a terminal in this folder, then:
pip install -r requirements.txt
python run_all.py
python -m pytest -q        # expect: 6 passed
```
Then open `output/Operations_KPI_Report.xlsx` and `output/dashboard_preview.png`,
and follow `powerbi/BUILD_STEPS.md` to build the real dashboard.

## Explore the database yourself
```bash
python -c "import sqlite3; c=sqlite3.connect('output/operations.db'); print(c.execute('SELECT Region, COUNT(*) FROM fact_order GROUP BY Region').fetchall())"
```
Or install the free **DB Browser for SQLite** and open `output/operations.db` to run queries with a GUI.

## KPIs defined
| KPI | Definition |
|---|---|
| Completion % | Completed orders ÷ all orders |
| Backlog | Orders with status Open or On Hold |
| Avg Days to Complete | CompletedDate − OrderDate, averaged |
| SLA Met % | Completed within the target days for that order type (Same-Day 1, Express 2, Standard/Custom 5, Bulk 10) |
| Error-Free % | Completed orders delivered with no errors or rework ÷ completed orders |
| Gross Margin % | (Revenue − staff cost − materials cost) ÷ Revenue |
| Utilization % | Productive handling hours ÷ available hours (assumed 1,600 per employee per year) |
