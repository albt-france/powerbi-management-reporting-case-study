"""Write the documents whose content is data (numbers, lists) so they never drift from the outputs:
docs/requirements_log.md, kpi_dictionary.md, validation_report.md, data_issues_log.md, impact_assessments/E*.md.
Run after src/key_numbers.py."""
from __future__ import annotations

import sys

import pandas as pd

from common import OUT, ROOT, SIM, key_numbers

sys.path.insert(0, str(ROOT / "tools"))
from build_pbip import V2_MEASURES  # noqa: E402

DOCS = ROOT / "docs"
K = key_numbers()
R = pd.read_csv(OUT / "reference_values.csv")
T = R[R.scope == "Total"].set_index("kpi_id")["value"]
LIN = pd.read_csv(DOCS / "impact_assessments" / "lineage.csv")


def fmt(v: float, unit: str) -> str:
    if unit == "%":
        return f"{v * 100:+.2f} %" if abs(v) < 0.2 and v < 0.3 else f"{v * 100:.2f} %"
    if unit == "count":
        return f"{v:,.0f}"
    return f"{unit} {v:,.0f}"


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(x) for x in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


# ------------------------------------------------------------ requirements log
REQ = {
    "R01": ("Mgmt Gross Margin % = (sales - product cost - freight & duty) / sales", "store country x year", "2025 vs 2024", "Total and every country shown together; rows match SQL `out_simpson`", f"Total rises ({K['simpson_total']}) while every country falls: mix effect explained on page 2"),
    "R02": ("YoY % on the same days of the prior year", "month", "refresh of 18 Nov 2025", "November MTD compared with 1-18 Nov 2024", f"v1 showed {K['yoy_nov_v1']}, v2 shows {K['yoy_nov_v2']} (E1)"),
    "R03": ("Sales per comparable store", "store country", "2025, comparable scope", "Denominator = stores open on both period ends", f"{K['per_store_v1']} (v1, closed stores counted) → {K['per_store_v2']} (E5)"),
    "R04": ("Variance vs frozen budget B0; RF1 shown apart", "month, country", "2025", "B0 version date 2024-12-15 < first actual month", f"{K['var_b0']} vs B0; RF1 would show {K['var_rf1']} (E6)"),
    "R05": ("Store sales / working days (Mon-Fri minus national holidays)", "store country", "2025, online excluded", "Working days 245-262 per country (test Q05)", "Measure `Sales per Working Day`, page 3"),
    "R06": ("EUR = USD / ECB monthly average USD rate", "month, country", "2025", "Impact measured for all 12 x 9 cells and approved before release", f"{K['kpi4']} vs the former rule (E3)"),
    "R07": ("Count lines by business key (OrderKey, LineNumber)", "month", "2025", "No duplicate key after load (test K01)", f"{K['dupes']} duplicated lines from the 3 Nov reload, removed (E2)"),
    "R08": ("Sales by customer country, one version per customer", "customer country x category", "2025", "Sum of rows = total (DAX query 4)", f"v1 rows exceeded the total by {K['e7_excess']} (E7)"),
    "R09": ("Eurostat retail volume, ICT equipment (G47.4), 2021 = 100", "month, EU27_2020 / DE / FR", "2023-01 to latest", "Labelled PUBLIC DATA; no comparison with synthetic sales", "Benchmark card, page 1"),
    "R10": ("LFL growth = comparable sales / same days PY - 1", "total, country", "2025 vs 2024", "Scope rule written in the KPI dictionary", f"{K['lfl']} on {K['comp_stores']} stores"),
    "R11": ("Alert if a comparable store is down > 50 % vs PY", "store", "Q4 2025", "Closed stores explained, not alerted (test F1)", "S023 closed on 14 Mar 2025 (planned): no alert (E8)"),
    "R12": ("Common grid, titles, colours and formats", "all pages", "-", "Every page follows `report_style_guide.md`", "6 pages standardised, theme.json shared"),
}
req = pd.read_csv(SIM / "requests.csv")
rows = []
for r in req.itertuples():
    d = REQ[r.RequestID]
    rows.append({"ID": r.RequestID, "Received": r.Received, "Requester (role)": r.RequesterRole, "Need": r.Need, "Priority": r.Priority,
                 "Deadline": r.DeadlineAsked, "Definition": d[0], "Grain": d[1], "Filters": d[2], "Acceptance criterion": d[3],
                 "Result": d[4], "Delivered": r.Delivered, "On time": "yes" if r.OnTime else "no", "Hours": r.HoursSpent})
(DOCS / "requirements_log.md").write_text(
    "# Requirements log (12 SIMULATED requests)\n\nEach request is rewritten as a testable requirement before any build: definition, grain, "
    "filters and an acceptance criterion. Requesters are roles, never names.\n\n"
    f"Delivered on time: **{K['kpi2']}** · time spent: **{K['hours']}** (of 360 h in the assignment).\n\n" + md_table(pd.DataFrame(rows)) + "\n",
    encoding="utf-8")

# ------------------------------------------------------------ KPI dictionary
REF_OF = {"Sales USD": "SALES", "Sales PY": "SALES_PY", "Sales YoY %": "YOY", "Gross Margin %": "GM_PCT", "Mgmt Gross Margin %": "MGM_PCT",
          "Mgmt Gross Margin % PY": "MGM_PCT_PY", "Orders": "ORDERS", "Average Order Value": "AOV", "Comparable Stores": "COMP_STORES",
          "LFL Growth %": "LFL", "Sales per Comparable Store": "SALES_PER_STORE", "Budget B0 USD": "BUDGET_B0", "Var vs B0 %": "VAR_B0",
          "Budget RF1 USD": "BUDGET_RF1", "Var vs RF1 %": "VAR_RF1", "Sales EUR (ECB)": "SALES_EUR_ECB",
          "Sales EUR (Contoso rates)": "SALES_EUR_CONTOSO", "FX Rule Impact %": "FX_IMPACT"}
OWNER = {"1 Sales": "Head of Retail Operations", "2 Margin": "FP&A analyst", "3 Time": "FP&A analyst", "4 Stores": "Head of Retail Operations",
         "5 Budget": "Finance Director", "6 FX": "Group controller", "7 Benchmark": "Head of Strategy", "8 Quality": "Reporting team lead"}
units = R.drop_duplicates("kpi_id").set_index("kpi_id")["unit"]
out = ["# KPI dictionary (model v2)\n",
       "Every measure of `powerbi/ManagementReporting.SemanticModel` (`_Measures`), with its business definition, DAX, grain, "
       "exceptions, owner (role) and the 2025 reference value computed in SQL (`data/output/reference_values.csv`).\n",
       "Grain: all measures work at any level of Date, Store, Product and Customer unless an exception is stated. Filters: none hidden.\n"]
for name, dax, fmt_s, folder, desc in V2_MEASURES:
    k = REF_OF.get(name)
    ref = fmt(T[k], units[k]) if k else "-"
    exc = []
    if "TREATAS" in dax:
        exc.append("budget/working days exist by store country, category and month only (customer filters ignored)")
    if "HASONEVALUE" in dax:
        exc.append("blank unless one store country is selected")
    if "SIMULATED" in desc:
        exc.append("uses SIMULATED inputs")
    out += [f"## {name}", f"- **Definition:** {desc}", f"- **DAX:** `{dax}`", f"- **Format:** `{fmt_s}` · **folder:** {folder} · **owner:** {OWNER[folder]}",
            f"- **Exceptions:** {'; '.join(exc) if exc else 'none'}", f"- **Reference value 2025 (SQL):** {ref}" + (f" (`{k}`)" if k else ""), ""]
(DOCS / "kpi_dictionary.md").write_text("\n".join(out), encoding="utf-8")

# ------------------------------------------------------------ validation report
v = pd.read_csv(OUT / "validation.csv")
tot = v[v.scope == "Total"].copy()
tot["SQL"] = [fmt(a, u) for a, u in zip(tot.sql_value, tot.unit)]
tot["pandas"] = [fmt(a, u) for a, u in zip(tot.pandas_value, tot.unit)]
tot["gap"] = tot.abs_diff.map(lambda d: f"{d:.2g}")
ctry = v[v.scope != "Total"].groupby("kpi_id").agg(values=("status", "size"), passed=("status", lambda s: (s == "PASS").sum())).reset_index()
(DOCS / "validation_report.md").write_text(
    "# Validation report (M6)\n\n"
    "Three independent implementations of every KPI: **SQL** (`sql/02_reference_values.sql`, DuckDB), **pandas** "
    "(`src/validate_measures.py`, on the same `data/model/` files Power BI reads) and **Power BI** (`tests/dax_validation.dax`).\n\n"
    f"- SQL vs pandas: **{K['kpi3']}** values match (tolerance 0.01 for amounts, 1e-6 for ratios).\n"
    f"- Automated checks (`sql/99_tests.sql`): **{K['tests']}** passed.\n"
    "- Power BI: **pending**. The author session did not open Power BI Desktop; run `tests/dax_validation.dax` after a refresh "
    "and paste the values in the last column. Expected values are the SQL column.\n\n"
    "## Totals, 2025\n\n" + md_table(tot[["kpi_id", "kpi", "SQL", "pandas", "gap", "status"]].assign(**{"Power BI": "pending"})) +
    "\n\n## By store country\n\n" + md_table(ctry) +
    "\n\n## Presentation checks\n- Same number on every page that shows it (e.g. LFL on pages 1 and 3): one measure, no copies.\n"
    "- Titles quote the numbers from `data/output/reference_values.csv` (generated by `tools/build_pbip.py`).\n"
    "- Totals = sum of rows in v2 (DAX query 4, SQL test E7).\n", encoding="utf-8")

# ------------------------------------------------------------ data issues log (Carnelian format)
di = pd.read_csv(OUT / "data_issues.csv")
(DOCS / "data_issues_log.md").write_text(
    "# Data issues log\n\nOne line per issue: rule, object, dimension, severity, decision, data label. Source: `sql/09_data_quality.sql` "
    "(`data/output/data_issues.csv`).\n\n" + md_table(di) + "\n", encoding="utf-8")

# ------------------------------------------------------------ impact assessments
def touched(measures: list[str], version: str) -> str:
    x = LIN[(LIN.version == version) & LIN.measure.isin(measures) & (LIN.page.notna())]
    if x.empty:
        return "none"
    return "; ".join(sorted({f"{p} / {t if isinstance(t, str) and t else vis}" for p, t, vis in zip(x.page, x.title, x.visual)}))


IA = {
    "E1": ("Same-days YoY instead of PARALLELPERIOD", ["YoY %"], ["Sales PY", "Sales YoY %", "LFL Growth %", "Mgmt Gross Margin % PY"],
           f"November 2025 MTD YoY at the 18 Nov refresh: {K['yoy_nov_v1']} (v1) → {K['yoy_nov_v2']} (v2). Complete months: no change (test E1).",
           "Bug fix. Released after the FP&A analyst confirmed the same-days rule."),
    "E3": ("EUR conversion: ECB monthly average instead of Contoso synthetic rates", ["Sales EUR", "Sales EUR (old)"], ["Sales EUR (ECB)", "FX Rule Impact %"],
           f"2025 EUR sales {K['kpi4']} in total; by month from +3.4 % (Jan) to -10.3 % (Dec); by country -4.4 % (Online) to -5.2 % (IT). "
           "See `data/output/fx_impact.csv` (12 x 9 cells).",
           "Definition change, not a bug. Impact table sent to the Group controller, approved, then released with a note on page 5."),
    "E5": ("Comparable scope for per-store KPIs", ["Sales per Store"], ["Sales per Comparable Store", "Comparable Stores", "Comparable Sales", "LFL Growth %"],
           f"Sales per store 2025: {K['per_store_v1']} (v1, 73 stores incl. 17 closed) → {K['per_store_v2']} (v2, {K['comp_stores']} comparable stores).",
           "Bug fix (denominator). Scope rule added to the KPI dictionary."),
    "E6": ("Budget variance against frozen B0", ["Budget Var %"], ["Budget B0 USD", "Var vs B0 %", "Budget RF1 USD", "Var vs RF1 %"],
           f"2025 variance: {K['var_rf1']} vs RF1 (v1) → {K['var_b0']} vs B0 (v2). RF1 equals actuals in H1 (|var| < 0.2 %).",
           "Business rule change approved by the Finance Director; RF1 kept on page 4, labelled 'not a target'."),
    "E7": ("One customer version, one-to-many single-direction relationship", ["(relationship Sales-Customer)"], ["(all measures sliced by Customer)"],
           f"Rows by customer country: sum {K['e7_excess']} above the total in v1 → equal in v2.",
           "Model fix. No visual in v2 slices by customer today; DAX query 4 proves rows = total."),
}
for e, (title, old, new, effect, decision) in IA.items():
    (DOCS / "impact_assessments" / f"{e}.md").write_text(
        f"# Impact assessment {e}: {title}\n\n"
        f"| Item | Content |\n|---|---|\n"
        f"| Objects changed (v1) | {', '.join(old)} |\n| Objects in v2 | {', '.join(new)} |\n"
        f"| v1 visuals touched | {touched(old, 'v1')} |\n| v2 visuals that carry the new logic | {touched(new, 'v2')} |\n"
        f"| Before / after | {effect} |\n| Decision | {decision} |\n| Proof | `sql/99_tests.sql` test {e}; `tests/dax_validation.dax` |\n",
        encoding="utf-8")
print("docs written")
