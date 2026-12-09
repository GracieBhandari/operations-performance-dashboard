"""
STEP 4 - Excel reporting workbook + a dashboard PREVIEW image.

Why Excel? Many managers still want an Excel file. The resume says
"Excel, SQL, Power BI", so this step shows the Excel part: one sheet per
KPI table, plus a live Excel formula sheet you can inspect.

The PNG is only a preview/mock-up of the Power BI page layout so you can
picture it. The real dashboard is built in Power BI Desktop
(see powerbi/BUILD_STEPS.md).
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # draw to a file, no screen needed
import matplotlib.pyplot as plt
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"


def build_excel():
    path = OUT / "Operations_KPI_Report.xlsx"
    names = ["overview", "monthly_trend", "by_region", "employee_productivity",
             "order_type_sla", "category_mix", "open_backlog_aging", "data_quality_flags"]
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        for n in names:
            pd.read_csv(OUT / f"kpi_{n}.csv").to_excel(xw, sheet_name=n[:31], index=False)
        pd.read_csv(OUT / "data_quality_log.csv").to_excel(xw, sheet_name="cleaning_log", index=False)
        df = pd.read_csv(ROOT / "data" / "clean" / "orders_clean.csv")
        df.to_excel(xw, sheet_name="orders_data", index=False)

    # Add an Excel FORMULA sheet: same KPIs, calculated by Excel itself (COUNTIFS / SUMIFS)
    wb = load_workbook(path)
    ws = wb.create_sheet("excel_formulas", 0)
    n = len(df) + 1
    ws["A1"] = "Region KPIs calculated with Excel formulas (COUNTIFS / SUMIFS / AVERAGEIFS)"
    ws["A1"].font = Font(bold=True, size=12)
    headers = ["Region", "Orders", "Completed", "Completion %", "Revenue", "Avg Days to Complete"]
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=3, column=c, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")
    # column letters in orders_data: D=Region, J=Status, N=OrderRevenue, R=DaysToComplete
    cols = {c: i for i, c in enumerate(df.columns)}
    L = lambda name: "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[cols[name]]
    rng = lambda name: f"orders_data!${L(name)}$2:${L(name)}${n}"
    for r, b in enumerate(sorted(df["Region"].unique()), 4):
        ws.cell(row=r, column=1, value=b)
        ws.cell(row=r, column=2, value=f'=COUNTIFS({rng("Region")},A{r})')
        ws.cell(row=r, column=3, value=f'=COUNTIFS({rng("Region")},A{r},{rng("Status")},"Completed")')
        ws.cell(row=r, column=4, value=f'=IFERROR(C{r}/B{r},0)').number_format = "0.0%"
        ws.cell(row=r, column=5, value=f'=SUMIFS({rng("OrderRevenue")},{rng("Region")},A{r})').number_format = "$#,##0"
        ws.cell(row=r, column=6, value=f'=IFERROR(AVERAGEIFS({rng("DaysToComplete")},{rng("Region")},A{r}),"")').number_format = "0.00"
    for col, w in zip("ABCDEF", [16, 14, 12, 14, 14, 22]):
        ws.column_dimensions[col].width = w
    wb.save(path)
    print(f"Excel report: {path}")


def build_preview():
    ov = pd.read_csv(OUT / "kpi_overview.csv").iloc[0]
    mt = pd.read_csv(OUT / "kpi_monthly_trend.csv")
    br = pd.read_csv(OUT / "kpi_by_region.csv")
    ct = pd.read_csv(OUT / "kpi_order_type_sla.csv")
    tp = pd.read_csv(OUT / "kpi_employee_productivity.csv")
    tp = tp[tp["EmployeeName"] != "Unassigned"].head(8)

    fig = plt.figure(figsize=(16, 9), facecolor="white")
    fig.suptitle("Operations Performance Dashboard (preview mock-up, sample data)", fontsize=16, weight="bold", x=0.02, ha="left")
    cards = [("Orders", f"{int(ov.TotalOrders):,}"), ("Completion %", f"{ov.CompletionPct}%"),
             ("Backlog", f"{int(ov.Backlog):,}"), ("SLA Met %", f"{ov.SLAMetPct}%"),
             ("Error-Free %", f"{ov.ErrorFreePct}%"), ("Revenue", f"${ov.Revenue/1e6:.1f}M")]
    for i, (label, val) in enumerate(cards):
        ax = fig.add_axes([0.02 + i * 0.163, 0.80, 0.15, 0.10]); ax.axis("off")
        ax.add_patch(plt.Rectangle((0, 0), 1, 1, color="#EEF3F8", transform=ax.transAxes))
        ax.text(0.5, 0.62, val, ha="center", fontsize=20, weight="bold", color="#1F4E79")
        ax.text(0.5, 0.2, label, ha="center", fontsize=11, color="#444")

    ax1 = fig.add_axes([0.05, 0.43, 0.55, 0.30])
    ax1.plot(mt["YearMonth"], mt["Orders"], marker="o", color="#1F4E79")
    ax1.set_title("Orders by month (Q4 peak = holiday season)", loc="left")
    ax1.tick_params(axis="x", rotation=60, labelsize=8); ax1.spines[["top", "right"]].set_visible(False)

    ax2 = fig.add_axes([0.68, 0.43, 0.29, 0.30])
    ax2.barh(br["Region"], br["Revenue"] / 1e6, color="#2E75B6")
    ax2.set_title("Revenue by region ($M)", loc="left"); ax2.spines[["top", "right"]].set_visible(False)

    ax3 = fig.add_axes([0.05, 0.06, 0.40, 0.27])
    colors = ["#C62828" if v < 90 else "#F9A825" if v < 95 else "#2E7D32" for v in ct["SLAMetPct"]]
    ax3.bar(ct["OrderType"].str.replace(" ", "\n"), ct["SLAMetPct"], color=colors)
    ax3.set_ylim(70, 100); ax3.set_title("SLA met % by order type (red < 90%)", loc="left")
    ax3.spines[["top", "right"]].set_visible(False)

    ax4 = fig.add_axes([0.55, 0.06, 0.42, 0.27])
    ax4.barh(tp["EmployeeName"][::-1], tp["UtilizationPct"][::-1], color="#5B9BD5")
    ax4.set_title("Employee utilization % (top 8)", loc="left"); ax4.spines[["top", "right"]].set_visible(False)

    fig.savefig(OUT / "dashboard_preview.png", dpi=110)
    print(f"Preview image: {OUT / 'dashboard_preview.png'}")


if __name__ == "__main__":
    build_excel()
    build_preview()
