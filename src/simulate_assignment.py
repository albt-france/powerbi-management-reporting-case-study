"""SIMULATED part of the case study (seed 42). Everything written here is fictional and labelled SIMULATED.
Inputs : data/raw/landing/ (Contoso public sample, personal columns already removed)
Outputs: data/sim/  budget_2025.csv (B0 frozen 2024-12-15, RF1 re-forecast 2025-07-15), requests.csv (R01-R12),
                    store_master_update.csv (F1), reload_oct2025.parquet (E2), crm_customer_versions.csv (E7),
                    landed_cost_rates.csv (E4)
         data/_hidden_truth.csv (the 8 planted events; local only, never pushed)
Run: python src/simulate_assignment.py
"""
from __future__ import annotations

import sys

import duckdb
import numpy as np
import pandas as pd

from common import DATA, RAW, SIM

sys.stdout.reconfigure(encoding="utf-8")
rng = np.random.default_rng(42)
SIM.mkdir(parents=True, exist_ok=True)
L = (RAW / "landing").as_posix()
con = duckdb.connect()
con.execute(f"CREATE VIEW sales AS SELECT * FROM '{L}/sales.parquet'")
con.execute(f"CREATE VIEW store AS SELECT * FROM '{L}/store.parquet'")
con.execute(f"CREATE VIEW product AS SELECT * FROM '{L}/product.parquet'")
con.execute(f"CREATE VIEW customer AS SELECT * FROM '{L}/customer.parquet'")
truth = []

# ---------------------------------------------------------------- F1 / E8: a store closes on 2025-03-14 (store master update)
F1_STORE, F1_CLOSE = 230, "2025-03-14"  # store code 23, Hamburg (DE)
pd.DataFrame([{"StoreKey": F1_STORE, "CloseDate": F1_CLOSE, "Status": "Closed", "ChangeDate": "2025-02-20",
               "Reason": "planned closure (store master update)"}]).to_csv(SIM / "store_master_update.csv", index=False)
removed = con.execute(f"SELECT COUNT(*) FROM sales WHERE StoreKey={F1_STORE} AND OrderDate > DATE '{F1_CLOSE}'").fetchone()[0]
truth.append(("E8", "false signal", f"store {F1_STORE} (S023)", F1_CLOSE,
              f"planned closure; {removed} later lines removed from the extract; R11 alert must NOT be escalated (F1)"))
con.execute(f"CREATE OR REPLACE VIEW ext AS SELECT * FROM sales WHERE NOT (StoreKey={F1_STORE} AND OrderDate > DATE '{F1_CLOSE}')")

# ---------------------------------------------------------------- E2: October 2025 reload duplicated 1,240 lines
oct_rows = con.execute("SELECT * FROM ext WHERE OrderDate BETWEEN DATE '2025-10-01' AND DATE '2025-10-31' ORDER BY OrderKey, LineNumber").df()
dup = oct_rows.sample(n=1240, random_state=42).copy()
dup["LoadBatch"] = "2025-11-03 reload"
dup.to_parquet(SIM / "reload_oct2025.parquet", index=False)
truth.append(("E2", "duplicates", "sales", "2025-10", f"1240 duplicated lines (same OrderKey, LineNumber); +{(dup.Quantity * dup.NetPrice).sum():,.0f} USD"))

# ---------------------------------------------------------------- E7: CRM reload adds a 2nd version (other country) for some customers
c25 = con.execute("""SELECT DISTINCT c.CustomerKey, c.Country FROM ext s JOIN customer c USING (CustomerKey)
                     WHERE year(s.OrderDate) = 2025 AND s.StoreKey <> 999999 ORDER BY c.CustomerKey""").df()
moved = c25.sample(n=2500, random_state=7)
geo = con.execute("SELECT Country, MIN(CountryFull) CountryFull, MIN(State) State, MIN(GeoAreaKey) GeoAreaKey, "
                  "MIN(Continent) Continent FROM customer GROUP BY 1 ORDER BY 1").df().set_index("Country")
others = list(geo.index)
newc = [rng.choice([x for x in others if x != c]) for c in moved["Country"]]
cv = con.execute("SELECT * FROM customer WHERE CustomerKey IN (SELECT UNNEST(?))", [moved["CustomerKey"].tolist()]).df()
cv = cv.set_index("CustomerKey").loc[moved["CustomerKey"]].reset_index()
cv["Country"] = newc
for col in ["CountryFull", "State", "GeoAreaKey", "Continent"]:
    cv[col] = [geo.loc[c, col] for c in newc]
cv["VersionDate"] = "2025-09-30"
cv.to_csv(SIM / "crm_customer_versions.csv", index=False)
truth.append(("E7", "double counting", "customer", "2025-09-30", f"{len(cv)} customers get a 2nd CRM version (new country)"))

# ---------------------------------------------------------------- E4: freight & duty rates (management gross margin), Simpson
gm = con.execute("""SELECT CASE WHEN st.CountryCode='--' THEN 'Online' ELSE st.CountryCode END AS Country, year(OrderDate) AS Year,
                    SUM(Quantity*NetPrice) AS sales, SUM(Quantity*(NetPrice-UnitCost)) / SUM(Quantity*NetPrice) AS gm
                    FROM ext s JOIN store st USING (StoreKey) WHERE year(OrderDate) IN (2024, 2025) GROUP BY ALL ORDER BY 1, 2""").df()
base = {"Online": 0.15, "US": 0.04, "CA": 0.06, "DE": 0.05, "GB": 0.05, "FR": 0.06, "NL": 0.05, "IT": 0.07, "AU": 0.08}
g = gm.pivot(index="Country", columns="Year", values="gm")
rates = []
for c, r24 in base.items():
    r25 = round(r24 + (g.loc[c, 2025] - g.loc[c, 2024]) + 0.002, 4)  # each country's management GM % falls ~0.2 pt
    rates += [{"Country": c, "Year": 2024, "FreightDutyRate": r24}, {"Country": c, "Year": 2025, "FreightDutyRate": r25}]
rates = pd.DataFrame(rates)
rates.to_csv(SIM / "landed_cost_rates.csv", index=False)
m = gm.merge(rates, on=["Country", "Year"])
m["mgm"] = m["gm"] - m["FreightDutyRate"]
tot = m.assign(w=m.sales * m.mgm).groupby("Year").apply(lambda d: d.w.sum() / d.sales.sum(), include_groups=False)
within = m.pivot(index="Country", columns="Year", values="mgm")
assert (within[2025] < within[2024]).all() and tot[2025] > tot[2024], "Simpson design failed"
truth.append(("E4", "Simpson", "management GM %", "2025",
              f"total {tot[2024]:.2%} -> {tot[2025]:.2%} while all {len(within)} countries fall"))

# ---------------------------------------------------------------- E6: budget B0 (frozen) and RF1 (re-forecast built after H1 actuals)
act = con.execute("""SELECT CASE WHEN st.CountryCode='--' THEN 'Online' ELSE st.CountryCode END AS Country, p.CategoryName AS Category,
                     year(OrderDate) AS Year, month(OrderDate) AS Month, SUM(Quantity*NetPrice) AS sales
                     FROM ext s JOIN store st USING (StoreKey) JOIN product p USING (ProductKey)
                     WHERE year(OrderDate) IN (2024, 2025) GROUP BY ALL ORDER BY 1, 2, 3, 4""").df()
a = act.pivot_table(index=["Country", "Category", "Month"], columns="Year", values="sales", fill_value=0).reset_index()
growth = {c: 0.06 + rng.normal(0, 0.02) for c in a.Country.unique()}  # hypothetical growth set in December 2024
a["B0"] = a.apply(lambda r: r[2024] * (1 + growth[r.Country]), axis=1)
h1 = act[act.Month <= 6].groupby(["Country", "Year"]).sales.sum().unstack()
trend = (h1[2025] / h1[2024]).to_dict()
a["RF1"] = np.where(a.Month <= 6, a[2025] * (1 + rng.normal(0, 0.002, len(a))),
                    a[2024] * a.Country.map(trend) * (1 + rng.normal(0, 0.01, len(a))))
bud = a.melt(id_vars=["Country", "Category", "Month"], value_vars=["B0", "RF1"], var_name="Version", value_name="BudgetUSD")
bud["VersionDate"] = bud.Version.map({"B0": "2024-12-15", "RF1": "2025-07-15"})
bud["MonthStart"] = pd.to_datetime(dict(year=2025, month=bud.Month, day=1)).dt.strftime("%Y-%m-%d")
bud["BudgetUSD"] = bud.BudgetUSD.round(0)
bud[["Version", "VersionDate", "MonthStart", "Country", "Category", "BudgetUSD"]].to_csv(SIM / "budget_2025.csv", index=False)
truth.append(("E6", "leakage", "budget RF1", "2025-07-15", "RF1 months 1-6 = H1 actuals; v1 variance uses RF1"))

# ---------------------------------------------------------------- legacy-report events (defects in the v1 PBIP)
truth += [("E1", "time intelligence", "v1 [YoY %]", "2025-11-18", "PARALLELPERIOD full prior month vs partial current month; date table not marked"),
          ("E3", "definition change", "EUR conversion", "2025", "v1 Contoso synthetic daily rates -> v2 ECB monthly averages"),
          ("E5", "denominator", "v1 [Sales per Store]", "2025", "divides by all 74 stores, closed ones included")]

# ---------------------------------------------------------------- R01-R12: simulated requests (roles only, never names)
R = [
    ("R01", "2026-01-05 09:10", "Head of Retail Operations", "Gross margin % by country for the 2025 review", "High", "today 5 pm", "2026-01-05 17:00", "2026-01-05 16:20", 5.5, "E4"),
    ("R02", "2026-01-05 11:30", "FP&A analyst", "November YoY in the pack looks far too negative: check it", "High", "tomorrow 10 am", "2026-01-06 10:00", "2026-01-06 09:15", 4.0, "E1"),
    ("R03", "2026-01-06 14:00", "Head of Retail Operations", "Average sales per store by country", "Medium", "in 2 days", "2026-01-08 17:00", "2026-01-08 12:40", 6.0, "E5"),
    ("R04", "2026-01-07 08:45", "Finance Director", "Budget vs actual 2025 for the board pack", "High", "Friday noon", "2026-01-09 12:00", "2026-01-09 10:30", 9.0, "E6"),
    ("R05", "2026-01-08 10:20", "Regional sales manager", "Sales per working day by country (public holidays)", "Medium", "next week", "2026-01-14 17:00", "2026-01-13 15:00", 6.5, ""),
    ("R06", "2026-01-09 15:00", "Group controller", "Report KPIs in EUR at ECB reference rates", "High", "next week", "2026-01-16 17:00", "2026-01-16 11:00", 12.0, "E3"),
    ("R07", "2026-01-12 09:00", "Store operations analyst", "October 2025 sales look too high", "High", "today 5 pm", "2026-01-12 17:00", "2026-01-12 14:30", 3.5, "E2"),
    ("R08", "2026-01-13 13:15", "Marketing analyst", "Category totals by customer country do not add up", "Medium", "in 2 days", "2026-01-15 17:00", "2026-01-15 11:20", 5.0, "E7"),
    ("R09", "2026-01-14 16:40", "Head of Strategy", "Add an external market benchmark card", "Low", "next week", "2026-01-21 17:00", "2026-01-20 16:00", 4.5, ""),
    ("R10", "2026-01-15 10:00", "Head of Retail Operations", "Like-for-like (comparable store) sales growth", "High", "in 2 days", "2026-01-17 12:00", "2026-01-16 17:30", 7.0, "E5"),
    ("R11", "2026-01-16 08:30", "Regional manager", "Alert: store S023 sales -100 % since March 2025", "Urgent", "today 12 pm", "2026-01-16 12:00", "2026-01-16 10:05", 1.5, "E8"),
    ("R12", "2026-01-19 09:00", "Reporting team lead", "Standardise headers, colours and number formats across pages", "Medium", "next week", "2026-01-26 17:00", "2026-01-23 17:00", 14.0, ""),
]
req = pd.DataFrame(R, columns=["RequestID", "Received", "RequesterRole", "Need", "Priority", "DeadlineAsked", "Deadline",
                               "Delivered", "HoursSpent", "Event"])
req["OnTime"] = pd.to_datetime(req.Delivered) <= pd.to_datetime(req.Deadline)
req["TurnaroundHours"] = ((pd.to_datetime(req.Delivered) - pd.to_datetime(req.Received)).dt.total_seconds() / 3600).round(1)
req["Status"] = "Delivered"
req.to_csv(SIM / "requests.csv", index=False)

pd.DataFrame(truth, columns=["event", "kind", "object", "date", "truth"]).sort_values("event").to_csv(DATA / "_hidden_truth.csv", index=False)
print("sim written:", sorted(p.name for p in SIM.iterdir()), "| truth:", len(truth), "events | F1 lines removed:", removed)
print("Simpson: total", f"{tot[2024]:.4f} -> {tot[2025]:.4f}", "| countries down:", int((within[2025] < within[2024]).sum()))
