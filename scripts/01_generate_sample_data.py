"""
STEP 1 - Generate SAMPLE operational data.

This is not real company data. It imitates what a business that processes and
fulfils customer orders might export from its
order management system: employees, customers, and orders.

On purpose, we add "dirty" records (duplicates, typos, blanks, bad dates,
outliers) so the cleaning step in 02_clean_validate.py has real work to do.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)  # same "random" data every run, so results are repeatable
RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

REGIONS = ["North", "South", "East", "West"]
ROLES = ["Team Lead", "Senior Associate", "Associate", "Trainee"]
SEGMENTS = ["Retail", "Wholesale", "Corporate", "Small Business", "Education", "Government"]
ORDER_TYPES = {  # order type: (share of orders, typical hours, SLA target hours)
    "Standard": (0.40, 3, 120),
    "Express": (0.30, 5, 48),
    "Same-Day": (0.10, 6, 8),
    "Bulk": (0.10, 16, 240),
    "Custom": (0.10, 2, 120),
}
CATEGORIES = ["Electronics", "Furniture", "Office Supplies", "Apparel", "Home & Kitchen", "Sports"]
FIRST = ["Alex", "Maria", "James", "Priya", "Daniel", "Sofia", "Kevin", "Linda",
         "Omar", "Grace", "Ryan", "Elena", "Victor", "Nina", "Tom", "Aisha"]
LAST = ["Garcia", "Nguyen", "Smith", "Patel", "Lopez", "Kim", "Brown", "Chen"]
COMPANY_A = ["Pacific", "Harbor", "Summit", "Coastal", "Orange", "Valley", "Metro", "Golden"]
COMPANY_B = ["Trading Co", "Supplies", "Group", "Enterprises",
             "Partners", "Outfitters", "Holdings", "Market"]


def write_csv(name, header, rows):
    with open(RAW / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  wrote {name}: {len(rows)} rows")


def main():
    # ---- Employees (a "dimension" table: describes WHO did the work)
    staff = []
    for i in range(1, 17):
        staff.append([f"E{i:03d}", f"{FIRST[i-1]} {random.choice(LAST)}",
                      REGIONS[(i - 1) % 4], random.choice(ROLES),
                      (date(2015, 1, 1) + timedelta(days=random.randint(0, 3500))).isoformat()])
    write_csv("employees.csv", ["EmployeeID", "EmployeeName", "Region", "Role", "HireDate"], staff)

    # ---- Customers (dimension: describes WHO we served)
    customers = []
    for i in range(1, 61):
        seg = random.choice(SEGMENTS)
        name = f"{random.choice(COMPANY_A)} {random.choice(COMPANY_B)} {i:02d}"
        customers.append([f"C{i:03d}", name, seg, random.choice(REGIONS),
                          random.choice(["Contract", "Non-Contract"])])
    write_csv("customers.csv", ["CustomerID", "CustomerName", "Segment", "Region", "AccountType"], customers)

    # ---- Orders (the "fact" table: one row per order)
    rows = []
    start = date(2025, 1, 1)
    types = list(ORDER_TYPES)
    weights = [ORDER_TYPES[t][0] for t in types]
    for n in range(1, 6001):
        otype = random.choices(types, weights)[0]
        _, base_hours, sla = ORDER_TYPES[otype]
        emp = random.choice(staff)
        cust = random.choice(customers)
        # Q4 (Oct-Dec) gets more rush orders (holiday seasonality)
        ordered = start + timedelta(days=random.randint(0, 698))  # through ~Nov 2026
        if otype in ("Express", "Same-Day") and ordered.month not in (10, 11, 12) and random.random() < 0.35:
            peak = [10, 11, 12] if ordered.year == 2025 else [10, 11]   # data ends Nov 2026
            ordered = ordered.replace(month=random.choice(peak), day=min(ordered.day, 28))
        hours = max(0.5, round(random.gauss(base_hours, base_hours * 0.35), 1))
        resolve_hours = max(1, int(random.gauss(sla * 0.7, sla * 0.4)))
        completed = ordered + timedelta(hours=resolve_hours)
        status = random.choices(["Completed", "Open", "On Hold", "Cancelled"], [0.86, 0.07, 0.04, 0.03])[0]
        if ordered > date(2026, 11, 1) and random.random() < 0.6:
            status = "Open"
        elif ordered < date(2026, 8, 1) and status in ("Open", "On Hold") and random.random() < 0.9:
            status = "Completed"   # old orders are almost always closed by now
        materials = round(random.uniform(0, 400) if otype != "Bulk" else random.uniform(2000, 12000), 2)
        hourly_rate = 145.0
        staff_cost = round(hours * hourly_rate * 0.55, 2)          # what the employee costs us
        revenue_amt = round(hours * hourly_rate + materials * 1.25, 2)       # what we charge the customer
        if cust[4] == "Contract" and otype == "Standard":
            revenue_amt = round(revenue_amt * 0.85, 2)                       # contract discount
        err_free = "Y" if random.random() < (0.82 if otype != "Same-Day" else 0.65) else "N"
        rows.append([f"ORD{n:05d}", cust[0], emp[0], emp[2], otype, random.choice(CATEGORIES),
                     "High" if otype == "Same-Day" else random.choice(["Medium", "Low"]),
                     ordered.isoformat(),
                     completed.isoformat() if status == "Completed" else "",
                     status, hours, materials, staff_cost, revenue_amt if status != "Cancelled" else 0, err_free])

    # ---- Inject realistic data-quality problems -------------------------
    dirty = random.sample(range(len(rows)), 240)
    for k, i in enumerate(dirty):
        r = rows[i]
        kind = k % 8
        if kind == 0: r[9] = r[9].lower() + " "                  # "completed " -> inconsistent text
        elif kind == 1: r[3] = r[3].upper()                      # "NORTH" vs "North"
        elif kind == 2: r[2] = ""                                # missing employee
        elif kind == 3: r[10] = -r[10]                           # negative handling hours (typo)
        elif kind == 4: r[10] = 99.0                             # outlier hours
        elif kind == 5 and r[8]:                                 # completed BEFORE ordered
            r[8] = (date.fromisoformat(r[7]) - timedelta(days=3)).isoformat()
        elif kind == 6:                                          # US-style date format
            d = date.fromisoformat(r[7]); r[7] = d.strftime("%m/%d/%Y")
        elif kind == 7: r[13] = ""                               # missing revenue_amt amount
    rows += [list(rows[i]) for i in random.sample(range(len(rows)), 60)]  # exact duplicates
    random.shuffle(rows)
    write_csv("orders.csv",
              ["OrderID", "CustomerID", "EmployeeID", "Region", "OrderType", "Category", "Priority",
               "OrderDate", "CompletedDate", "Status", "HandlingHours", "MaterialCost", "StaffCost",
               "OrderRevenue", "ErrorFree"], rows)


if __name__ == "__main__":
    print("Generating sample data...")
    main()
