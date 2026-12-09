# Build the dashboard in Power BI Desktop (about 45-60 minutes)

> Uses the synthetic sample data in this repo.
> Power BI Desktop is free (Windows only): Microsoft Store > "Power BI Desktop".

## 0. Prepare
1. Run `python run_all.py` (creates `data/clean/*.csv` and `output/*`).
2. Copy the project to `C:\Projects\operations-performance-dashboard\` (or edit file paths in the .m files).

## 1. Get data (Power Query)
1. **Home > Get data > Text/CSV** > pick `data/clean/orders_clean.csv` > **Transform Data**.
2. Rename the query to `Orders`. Check the column-type icons (calendar = date, 1.2 = number, ABC = text).
3. Repeat for `customers.csv` (rename `Customers`) and `employees.csv` (rename `Employees`).
4. *Practice option:* New Source > Blank Query > Advanced Editor > paste `power_query_orders.m`.
   Point it at `data/raw/orders.csv` and watch every cleaning step appear in **Applied Steps**.
5. **Close & Apply**.

## 2. Date table
1. **Modeling > New table** > paste the `Date = ADDCOLUMNS(CALENDAR(...))` code from `dax_measures.dax`.
2. Right-click the `Date` table > **Mark as date table** > choose `Date[Date]`.
3. Select the `Month` column > **Column tools > Sort by column > Month Num** (otherwise months sort alphabetiordery: Apr, Aug, Dec...).

## 3. Relationships (Model view, the icon with three boxes on the left)
Drag to connect (all **one-to-many**, single direction, from dimension to fact):

| From (one side) | To (many side) |
|---|---|
| `Customers[CustomerID]` | `Orders[CustomerID]` |
| `Employees[EmployeeID]` | `Orders[EmployeeID]` |
| `Date[Date]` | `Orders[OrderDate]` |

This is a **star schema**: `Orders` (the fact table) sits in the middle.

## 4. Measures
1. **Home > Enter data** > name the table `_Measures` > Load. (A home for all measures.)
2. Select `_Measures` > **New measure** > paste each measure from `dax_measures.dax` one at a time.
3. Format them: `Completion %`, `SLA Met %`, `Error-Free %`, `Gross Margin %`, `Utilization %` as **Percentage**; `Revenue` as **Currency**.

## 5. Report page: "Operations Overview"
| Visual | Fields |
|---|---|
| 6 **Card** visuals (top row) | Total Orders, Completion %, Backlog (Open + On Hold), SLA Met %, Error-Free %, Revenue |
| **Line chart** | X: `Date[Year-Month]`  Y: Total Orders |
| **Clustered bar chart** | Y: `Orders[Region]`  X: Revenue |
| **Column chart** | X: `Orders[OrderType]`  Y: SLA Met % (conditional color: Field value > `SLA Color`) |
| **Table** | `Employees[EmployeeName]`, Productive Hours, Utilization %, Error-Free %, Employee Rank by Hours |
| **Slicers** | `Date[Year]`, `Orders[Region]`, `Customers[Segment]`, `Orders[OrderType]` |

Compare with `output/dashboard_preview.png`.

## 6. Second page: "Data Quality" (optional but impressive)
Card: `Rows Flagged for Review`. Table: OrderID, EmployeeID, HoursImputed, DateIssue, filtered to flagged rows.

## 7. Check your numbers (validation)
- Total Orders should equal **6,000** (see `output/kpi_overview.csv`).
- Revenue should match the `Revenue` column in `kpi_overview.csv`.
- Filter Region = North and compare with the `excel_formulas` sheet in `Operations_KPI_Report.xlsx`.
If Power BI, SQL, and Excel agree, the model is correct.

## 8. Publish (talk-through only; needs a work account)
**Home > Publish** > choose a workspace > in the Power BI Service set **Scheduled refresh**
(an on-premises **data gateway** is required if the source is a file or SQL Server inside the company network).
Optional: **Row-level security** (Modeling > Manage roles) so each region manager sees only their region:
`[Region] = "North"`.
