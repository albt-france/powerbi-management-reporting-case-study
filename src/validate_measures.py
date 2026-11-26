"""Second, independent implementation of the KPIs in pandas, on the SAME files Power BI reads (data/model/).
It checks the SQL reference values (data/output/reference_values.csv) and writes data/output/validation.csv.
Power BI values come from tests/dax_validation.dax in Desktop; until then their status is 'pending'.
Run: python src/validate_measures.py
"""
from __future__ import annotations

import sys

import pandas as pd

from common import DATA, OUT

sys.stdout.reconfigure(encoding="utf-8")
M = DATA / "model"
s = pd.read_parquet(M / "Sales.parquet")
st = pd.read_parquet(M / "Store.parquet")
pr = pd.read_parquet(M / "Product.parquet")
bud = pd.read_parquet(M / "Budget.parquet")
wd = pd.read_parquet(M / "WorkingDays.parquet")
ecb = pd.read_parquet(M / "FxEcb.parquet")
ctso = pd.read_parquet(M / "FxContoso.parquet")

s["OrderDate"] = pd.to_datetime(s["OrderDate"])
s = s.merge(st[["StoreKey", "Country", "IsOnline", "OpenDate", "CloseDate"]], on="StoreKey")
s["Year"] = s.OrderDate.dt.year
y25, y24 = s[s.Year == 2025], s[s.Year == 2024]
v: dict[tuple[str, str], float] = {}


def put(k: str, val: float, scope: str = "Total") -> None:
    v[(k, scope)] = float(val)


for scope, a, b in [("Total", y25, y24)] + [(c, y25[y25.Country == c], y24[y24.Country == c]) for c in sorted(s.Country.unique())]:
    put("SALES", a.SalesUSD.sum(), scope)
    put("SALES_PY", b.SalesUSD.sum(), scope)
    put("YOY", a.SalesUSD.sum() / b.SalesUSD.sum() - 1, scope)
    put("GM_PCT", 1 - a.CostUSD.sum() / a.SalesUSD.sum(), scope)
    put("MGM_PCT", 1 - (a.CostUSD.sum() + a.FreightDutyUSD.sum()) / a.SalesUSD.sum(), scope)
    put("MGM_PCT_PY", 1 - (b.CostUSD.sum() + b.FreightDutyUSD.sum()) / b.SalesUSD.sum(), scope)
put("ORDERS", y25.OrderKey.nunique())
put("AOV", y25.SalesUSD.sum() / y25.OrderKey.nunique())
od, cd = pd.to_datetime(st.OpenDate), pd.to_datetime(st.CloseDate)
comp = st[(~st.IsOnline) & (od <= "2024-01-01") & (cd.isna() | (cd > "2025-12-31"))].StoreKey
c25, c24 = y25[y25.StoreKey.isin(comp)].SalesUSD.sum(), y24[y24.StoreKey.isin(comp)].SalesUSD.sum()
put("COMP_STORES", len(comp))
put("LFL", c25 / c24 - 1)
put("SALES_PER_STORE", c25 / len(comp))
put("SALES_PER_STORE_V1", y25[~y25.IsOnline].SalesUSD.sum() / (~st.IsOnline).sum())
put("STORES_V1", (~st.IsOnline).sum())
b0, rf1 = bud[bud.Version == "B0"].BudgetUSD.sum(), bud[bud.Version == "RF1"].BudgetUSD.sum()
put("BUDGET_B0", b0)
put("VAR_B0", y25.SalesUSD.sum() / b0 - 1)
put("BUDGET_RF1", rf1)
put("VAR_RF1", y25.SalesUSD.sum() / rf1 - 1)
wdc = wd.groupby("Country").WorkingDays.sum()
for c, val in y25[~y25.IsOnline].groupby("Country").SalesUSD.sum().items():
    put("SALES_PER_WD", val / wdc[c], c)
y25 = y25.assign(MonthStart=y25.OrderDate.dt.to_period("M").dt.to_timestamp())
e = ecb[ecb.Currency == "USD"].assign(MonthStart=lambda d: pd.to_datetime(d.MonthStart))
m = y25.groupby("MonthStart").SalesUSD.sum().reset_index().merge(e, on="MonthStart")
put("SALES_EUR_ECB", (m.SalesUSD / m.PerEUR).sum())
dct = y25.groupby("OrderDate").SalesUSD.sum().reset_index().merge(ctso.assign(Date=lambda d: pd.to_datetime(d.Date)), left_on="OrderDate", right_on="Date")
put("SALES_EUR_CONTOSO", (dct.SalesUSD * dct.UsdToEur).sum())
put("FX_IMPACT", v[("SALES_EUR_ECB", "Total")] / v[("SALES_EUR_CONTOSO", "Total")] - 1)
nov = lambda a, b: s[(s.OrderDate >= a) & (s.OrderDate <= b)].SalesUSD.sum()  # noqa: E731
put("YOY_NOV18_V2", nov("2025-11-01", "2025-11-18") / nov("2024-11-01", "2024-11-18") - 1)
put("YOY_NOV18_V1", nov("2025-11-01", "2025-11-18") / nov("2024-11-01", "2024-11-30") - 1)

ref = pd.read_csv(OUT / "reference_values.csv")
ref["pandas_value"] = [v.get((k, sc)) for k, sc in zip(ref.kpi_id, ref.scope)]
tol = ref.unit.map({"USD": 0.01, "EUR": 0.01, "count": 0.0}).fillna(1e-6)
ref["abs_diff"] = (ref.value - ref.pandas_value).abs()
ref["status"] = ["PASS" if d <= t else "FAIL" for d, t in zip(ref.abs_diff, tol)]
ref["power_bi_value"] = ""
ref["power_bi_status"] = "pending: run tests/dax_validation.dax in Desktop"
ref.rename(columns={"value": "sql_value"}).to_csv(OUT / "validation.csv", index=False)
n_ok = (ref.status == "PASS").sum()
print(f"validation: {n_ok}/{len(ref)} SQL values matched by the pandas implementation")
sys.exit(0 if n_ok == len(ref) else 1)
