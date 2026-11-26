"""Build site/report/powerbi_management_reporting_case_study.pdf: 7 pages (0 to 6), bank-forecasting reference look
(1600 x 900, #F4F4F2, flat white cards), via pdf_kit (Edge headless). The build fails if a card overflows or if the page
count is not 7. Numbers come from data/output (key numbers via key_numbers()). Run: python src/build_pdf.py
"""
from __future__ import annotations

import pandas as pd

import charts
from common import AI, OUT, SIM, TITLE, key_numbers
from pdf_kit import card, img, page, render, table, tile

K = key_numbers()
CH = charts.build_all()
R = pd.read_csv(OUT / "reference_values.csv")
T = R[R.scope == "Total"].set_index("kpi_id")["value"]
PS, SIMT, PUB = "PUBLIC SAMPLE DATA", "SIMULATED", "PUBLIC DATA"
SRC_C = "Contoso V2 sample data (sql-bi, MIT, accessed 26 Nov 2026) + simulated assignment"
pages = []

# ---------------------------------------------------------------- 0 overview
body = f"""<div class="grid4">
{tile("PLANTED DEFECTS FOUND", K["kpi1"], "found, fixed and covered by a test (E1-E8), incl. the false alert F1 not escalated", SIMT)}
{tile("REQUESTS ON TIME", K["kpi2"], f"12 short-notice requests in {K['hours']}; {K['measures_added']} documented measures added", SIMT)}
{tile("VALUES PROVEN TWICE", K["kpi3"], "SQL reference = second implementation; DAX query ready for Power BI", PS)}
{tile("FX RULE CHANGE", K["kpi4"], "impact of ECB monthly rates on 2025 EUR sales, approved before release", PUB)}
</div>
<div class="grid3">
{card('''<h2>Five questions</h2><ol class="qs">
<li>What is wrong in the inherited report, and how much does it move the numbers?</li>
<li>Can new KPIs be added at short notice and still be right?</li>
<li>What does a rule change do to existing numbers, before it ships?</li>
<li>How is every number proven (SQL, second implementation, DAX)?</li>
<li>What does the next person need to take the pack over?</li></ol>''')}
{card(f'''<h2>Recommendations</h2><ol class="reco">
<li><b>Fix the numbers before the design:</b> duplicates, double counting, budget version and YoY were critical; the November YoY read {K["yoy_nov_v1"]} instead of {K["yoy_nov_v2"]}.</li>
<li><b>Treat definition changes as decisions:</b> measure the impact by month and country, get the requester's approval, then release.</li>
<li><b>One measure per KPI</b>, with definition, owner, reference value and a test run at each refresh.</li>
<li><b>Alert inside a scope only:</b> a planned closure is explained, not escalated.</li>
<li><b>One theme, one grid, PBIP in Git</b> (TMDL + PBIR): every change is reviewable and its lineage known.</li></ol>''')}
<div class="stack">{card(f'''<h2>Method in three steps</h2>
<p>1. Reproduce every number of the inherited report in SQL (DuckDB) on Contoso public sample data, with a simulated assignment around it.</p>
<p>2. Rebuild the model as a star schema with {K["measures_added"]} explicit DAX measures (PBIP: TMDL + PBIR); fix and test the 8 planted events.</p>
<p>3. Validate measure by measure, measure the impact of each change, document and hand over.</p>
<p class="note">Contoso is a fictional company and its data are synthetic: its sales say nothing about a real market. The client of the advert is not named and not guessed; nothing here describes its environment.</p>''')}
{card(f'''<h2>Key results (2025)</h2><ul class="kn"><li>Like-for-like stores {K["lfl"]} while total sales are {K["yoy"]} ({K["sales_2025"]}).</li>
<li>Actual vs frozen budget {K["var_b0"]}; v1 showed {K["var_rf1"]} against a re-forecast.</li>
<li>Sales per store {K["per_store_v2"]} on {K["comp_stores"]} comparable stores, not {K["per_store_v1"]}.</li>
<li>Management margin {K["simpson_total"]} in total, lower in every country (mix).</li></ul>''', tag=PS)}</div>
</div>"""
pages.append(page(0, "A consultant can take over a management report in 360 hours: find what is wrong, prove every number, add KPIs fast and leave a clean handover",
                  f"Case study for a Senior Power BI Consultant - Management Reporting assignment · {TITLE}", ["OVERVIEW"], body.replace('class="grid3"', 'class="grid3 p0"'),
                  "Contoso V2 sample data (MIT), ECB, Eurostat, Nager.Date · accessed 26 Nov 2026"))

# ---------------------------------------------------------------- 1 assignment and data
missions = [["M1", "Gather and translate KPI needs", "requirements log, p. 3"], ["M2", "Improve design and consistency", "style guide, p. 2 and 5"],
            ["M3", "End-to-end: prep, model, DAX, visuals", "PBIP v2, p. 3"], ["M4", "New KPIs at very short notice", "12 requests, p. 3"],
            ["M5", "Assess the impact of a change", "lineage, p. 4"], ["M6", "Validate calculations and data", "validation, p. 5"],
            ["M7", "Document logic and KPI definitions", "KPI dictionary, p. 5"], ["M8", "Support and urgent requests", "runbook, p. 3"]]
body = f"""<div class="grid3 tall">
{card("<h2>The 8 missions of the advert and where the study answers them</h2>" + table(["", "Mission", "Answer"], missions))}
{card(f'''<h2>Contoso (fictional) in numbers</h2><ul class="facts">
<li>Contoso Data Generator V2, "1M" ready-to-use data (MIT): sales 2016-2025, 2,517 products, 74 stores (73 physical + online), 9 countries, 5 order currencies.</li>
<li>Study scope: 2025 vs 2024; {int(T["ORDERS"]):,} orders and {K["sales_2025"]} net sales in 2025.</li>
<li><b>Synthetic data:</b> yearly sales jump up and down because a generator made them; no cause is given to any change.</li>
<li><code>NetPrice</code> is in USD; Contoso's own exchange rates are synthetic and run into 2026.</li></ul>''', tag=PS)}
{img(CH["benchmark"], PUB, "External benchmark (request R09): ICT retail volume", "Context only: never compared with synthetic sales.")}
</div>
<div class="grid3">
{card("<h2>Sources and licences</h2>" + table(["Source", "Licence", "Use"], [["Contoso V2 parquet-1m (sql-bi)", "MIT", "sales, stores, products"], ["ECB EXR monthly rates", "ECB reuse terms", "EUR rule (E3)"],
                                          ["Eurostat sts_trtu_m G47.4", "CC BY 4.0", "benchmark"], ["Nager.Date holidays 2025", "MIT", "working days"]]), tag=PUB)}
{card('''<h2>What is simulated</h2><p>The inherited report v1 and its defects, a budget (B0 frozen, RF1 re-forecast), freight & duty rates,
a CRM reload, an October reload, one store closure (S023) and 12 requests from roles (never names). 8 events are planted and must be found.</p>''', tag=SIMT)}
{card('''<h2>Personal data</h2><p>The public customer table holds fictional personal columns (names, addresses, dates of birth, jobs). They are dropped at
ingestion; only country, region, gender and an age band remain. A test checks the column list at every run.</p>''', tag=PS)}
</div>"""
pages.append(page(1, "The assignment: take over an existing reporting pack, keep it right under short deadlines, and leave it documented",
                  "The advert lists 8 missions; Contoso data are public synthetic sample data, the assignment around them is simulated.", [PUB, SIMT], body,
                  "Job advert of 26 Nov 2026 (client not named) · " + SRC_C))

# ---------------------------------------------------------------- 2 takeover
audit = [["Critical", "October reload appended twice", f"{K['dupes']} lines"], ["Critical", "Customer M2M, both directions", f"rows {K['e7_excess']} over total"],
         ["Critical", "Variance vs re-forecast RF1", f"{K['var_rf1']} vs {K['var_b0']}"], ["Critical", "YoY partial vs full month", f"{K['yoy_nov_v1']} vs {K['yoy_nov_v2']}"],
         ["High", "Per-store KPI counts closed stores", f"{K['per_store_v1']} vs {K['per_store_v2']}"], ["High", "Two EUR rules, one hard-coded", "0.915 vs daily"],
         ["High", "Alert fires on a closed store", "S023"], ["Medium", "Implicit measures, no descriptions", "3 visuals"],
         ["Medium", "Months sorted A-Z, vague titles", "Chart 1, Avg"], ["Medium", "LOOKUPVALUE per sales line", "1.25 m rows"]]
design = [["Titles", '"Chart 1", "Avg"', "the conclusion, with the number"], ["Measures", "implicit + 6 in fact table", f"{K['measures_added']} explicit, foldered, described"],
          ["Formats", "4 formats for one unit", "one format per unit"], ["Pages", "Page 1, Page 2", "6 pages, fixed order"],
          ["Date", "calendar not marked", "marked Date table"], ["Labels", "none", "source tag on every page"]]
body = f"""<div class="grid3 tall">
{img(CH["e1"], PS, "E1 · November YoY at the 18 Nov 2025 refresh", "v1 PARALLELPERIOD returns the full prior month; v2 DATEADD on dates with sales.")}
{img(CH["e7"], PS, "E7 · Sales by customer country, 2025", "2,500 customers with 2 CRM versions appear in 2 rows in v1.")}
{card("<h2>Audit of v1: top 10 of 13 findings</h2>" + table(["Severity", "Finding", "Effect"], audit), tag=SIMT)}
</div>
<div class="grid3">
{card("<h2>Before / after design</h2>" + table(["", "v1", "v2"], design))}
{card('''<h2>What v1 would have told a manager</h2><ul><li>November sales collapsing: wrong, the month was not over.</li>
<li>"Ahead of budget" for 2025: wrong, compared with a re-forecast that copied H1.</li><li>Category totals by customer country that do not add up.</li></ul>''')}
{card('''<h2>How the takeover was run (week 1)</h2><ol><li>Freeze v1 and its numbers.</li><li>Reproduce each number in SQL.</li>
<li>Fix critical items, each with a test.</li><li>Agree definition changes with requesters.</li><li>Standardise the pages last.</li></ol>''')}
</div>"""
pages.append(page(2, f"The inherited report had 4 critical errors: November YoY read {K['yoy_nov_v1']} instead of {K['yoy_nov_v2']} and country rows exceeded the total by {K['e7_excess']}",
                  "Takeover audit of the simulated inherited report (M2, M5): reproduce, measure, fix with a test, then redesign. Details: docs/takeover_audit.md.",
                  [PS, SIMT], body, SRC_C + " · sql/07, sql/08, docs/takeover_audit.md"))

# ---------------------------------------------------------------- 3 new KPIs
wd = R[R.kpi_id == "SALES_PER_WD"].sort_values("value", ascending=False)
body = f"""<div class="grid3 tall">
{img(CH["requests"], SIMT, f"12 requests: {K['kpi2']} on time, {K['hours']} spent", "Same-day requests (R01, R07, R11) answered within the day.")}
{img(CH["e5"], PS, "E5 · Sales per store, v1 vs v2", f"{K['per_store_v1']} (v1) vs {K['per_store_v2']} (v2): {K['comp_stores']} comparable stores.")}
{img(CH["e6"], SIMT, f"E6 · Budget: {K['var_b0']} vs B0, not {K['var_rf1']} vs RF1", "RF1 copied H1 actuals: its variance means nothing.")}
</div>
<div class="grid3">
{card(f'''<h2>R10: request → testable requirement</h2><p><b>Need:</b> like-for-like growth. <b>Definition:</b> comparable sales / same days PY - 1.
<b>Scope:</b> physical stores open on 1 Jan 2024 and 31 Dec 2025. <b>Acceptance:</b> equals SQL. <b>Result:</b> {K["lfl"]} on {K["comp_stores"]} stores, while total sales are {K["yoy"]}.</p>''', tag=PS)}
{card("<h2>R05: store sales per working day, 2025</h2>" + table(["Country", "USD / day"], [[r.scope, f"{r.value:,.0f}"] for r in wd.head(5).itertuples()]), tag=PUB)}
{card('''<h2>R11: "S023 sales -100 % since March"</h2><p>The store master shows a planned closure on 14 Mar 2025. v2 excludes S023 from the comparable
scope and explains it in the store table; the alert rule fires only inside that scope: 0 alerts (test F1).</p>''', tag=SIMT)}
</div>"""
pages.append(page(3, f"12 requests delivered on time in {K['hours']}; the urgent 'store -100 %' alert was a planned closure, not an incident",
                  "New KPIs at short notice (M1, M3, M4, M8): clarify the definition, build one measure, check it in SQL, then deliver. Log: docs/requirements_log.md.",
                  [PS, SIMT], body, SRC_C + " · public holidays: Nager.Date · sql/05, sql/06"))

# ---------------------------------------------------------------- 4 rule change
lin = pd.read_csv(OUT.parent.parent / "docs" / "impact_assessments" / "lineage.csv")
l3 = lin[(lin.version == "v2") & lin.measure.isin(["Sales EUR (ECB)", "FX Rule Impact %", "Sales EUR (Contoso rates)"]) & lin.page.notna()]
lrows = [[m, u, f"{p.split('·')[-1].strip()}: {t if isinstance(t, str) else v}"] for m, u, p, t, v in
         zip(l3.measure, l3.use, l3.page, l3.title, l3.visual)][:4]
fxc = pd.read_csv(OUT / "fx_impact_country.csv")
body = f"""<div class="grid3 tall">
{img(CH["fx_month"], PUB, f"E3 · Impact of the ECB rule by month, 2025 (total {K['kpi4']})", "EUR at ECB monthly average / EUR at Contoso synthetic daily rate - 1.")}
{img(CH["fx_rates"], PUB, "Why: the two rate series", "Contoso rates are synthetic; the ECB rate is the official reference.")}
{img(CH["simpson"], PS, f"E4 · Management margin: total {K['simpson_total']}, every country lower", "Mix moves away from Online, the lowest-margin channel.")}
</div>
<div class="grid3">
{card("<h2>Lineage of the change (tools/impact_analysis.py)</h2>" + table(["Measure", "Use", "Page: visual"], lrows))}
{card("<h2>Impact by store country</h2>" + table(["Country", "Former rule EUR m", "ECB EUR m", "Impact"],
      [[r.Country, f"{r.eur_contoso / 1e6:,.1f}", f"{r.eur_ecb / 1e6:,.1f}", f"{r.impact_pct * 100:+.2f} %"] for r in fxc.itertuples()][:6]), tag=PUB)}
{card('''<h2>Decision</h2><p>A definition change, not a bug: the impact table (12 months x 9 countries) went to the Group controller, was approved,
and v2 shipped with a note on the FX page. The former rule stays as a measure only to show the impact.</p>
<p class="note">E4: the margin KPI is always shown in total and by country together, so a mix effect is not read as an improvement.</p>''', tag=SIMT)}
</div>"""
pages.append(page(4, f"Switching EUR reporting to ECB rates changes 2025 EUR sales by {K['kpi4']}: impact measured, lineage checked, approved before release",
                  "Changing a rule safely (M5): before / after by month and country, every visual that uses the measure, requester approval. Details: docs/impact_assessments/.",
                  [PUB, PS], body, "ECB Data Portal EXR (accessed 26 Nov 2026) · " + SRC_C + " · sql/03, sql/04"))

# ---------------------------------------------------------------- 5 proof and handover
val = pd.read_csv(OUT / "validation.csv")
vt = val[(val.scope == "Total") & val.kpi_id.isin(["SALES", "YOY", "MGM_PCT", "LFL", "VAR_B0", "SALES_EUR_ECB", "FX_IMPACT", "COMP_STORES"])]
fmtv = lambda v, u, k="": (f"{v * 100:+.2f} %" if k in ("YOY", "LFL", "VAR_B0", "FX_IMPACT") else f"{v * 100:.2f} %") if u == "%" else f"{v:,.0f}"  # noqa: E731
tests = pd.read_csv(OUT / "tests.csv")
body = f"""<div class="grid3 tall">
{card(f"<h2>Validation: {K['kpi3']} values, SQL = pandas</h2>" + table(["KPI", "SQL", "pandas", "Status"],
      [[r.kpi_id, fmtv(r.sql_value, r.unit, r.kpi_id), fmtv(r.pandas_value, r.unit, r.kpi_id), r.status] for r in vt.itertuples()])
      + '<p class="note">Power BI column: run tests/dax_validation.dax in Desktop (pending: the author session did not open Desktop).</p>', tag=PS)}
{img(CH["e2"], PS, f"E2 · October reload: {K['dupes']} lines removed", "Deduplicated on the business key before the model; test K01.")}
{card(f"<h2>Automated checks: {K['tests']} pass at each run</h2>" + table(["Check", "Result"],
      [[t.test.split(" ")[0] + " " + " ".join(t.test.split(" ")[1:6]) + "…", "pass" if t.passed else "FAIL"] for t in tests.itertuples() if t.test[0] in "EF"]), tag=SIMT)}
</div>
<div class="grid3">
{card('''<h2>Style guide in 5 rules</h2><ol><li>Title = conclusion with the number.</li><li>Fixed grid: title, KPI row, 2 visuals, footer.</li>
<li>Blue = actual, grey = comparison, red = alert with a label.</li><li>One format per unit; growth always signed.</li><li>Alt text and reading-order tabs.</li></ol>''')}
{card('''<h2>Handover kit</h2><ul><li>takeover_audit, requirements_log, kpi_dictionary</li><li>impact_assessments (E1, E3, E5, E6, E7) + lineage.csv</li>
<li>validation_report, data_issues_log, runbook, handover</li><li>One command rebuilds everything: python run_all.py</li></ul>''')}
{card('''<h2>Honest status</h2><p>The PBIP projects are generated as text (TMDL + PBIR) and were not opened in Power BI Desktop by the author session:
charts here are rebuilt from the same measures. Opening, refreshing and running the DAX query is the first step of the handover.</p>''')}
</div>"""
pages.append(page(5, f"{K['kpi3']} reference values matched by a second implementation and {K['tests']} checks pass: the pack is proven and documented for the next person",
                  "Proving the numbers and handing over (M6, M7): three implementations of each KPI, tests at every refresh, documents for the next consultant.",
                  [PS, SIMT], body, SRC_C + " · src/validate_measures.py, sql/99_tests.sql, docs/"))

# ---------------------------------------------------------------- 6 methods, limits, AI
body = f"""<div class="grid3 p6">
{card("<h2>Sources and licences (accessed 26 Nov 2026)</h2>" + table(["Source", "Licence", "Label"], [
    ["Contoso Data Generator V2, parquet-1m, github.com/sql-bi", "MIT", "PUBLIC SAMPLE DATA (synthetic)"],
    ["ECB Data Portal, EXR monthly average rates", "ECB reuse terms, source quoted", "PUBLIC DATA"],
    ["Eurostat sts_trtu_m, NACE G47.4, EU27_2020 / DE / FR", "CC BY 4.0", "PUBLIC DATA"],
    ["Nager.Date public holidays 2025", "MIT", "PUBLIC DATA"],
    ["Budget, requests, inherited report, events", "-", "SIMULATED"]]) +
    '<p class="note">Collection: one request per second at most, each file downloaded once and cached; neutral User-Agent; no account, no form.</p>', tag=PUB)}
{card('''<h2>Methods</h2><ul><li>Python downloads and lands the data (personal columns dropped), DuckDB SQL builds clean tables, reference values,
the 8 events and 18 tests.</li><li>pandas re-implements every KPI on the model files.</li><li>Power BI PBIP (TMDL + PBIR) v1 and v2 are generated as text and versioned;
a stdlib script reads them for lineage and the v1 → v2 diff.</li><li>Rerun: python run_all.py, then open powerbi/ManagementReporting.pbip.</li></ul>''')}
{card(f'''<h2>Limits</h2><ul><li>Contoso is fictional and synthetic: no conclusion about any real market or company.</li>
<li>The inherited report, budgets, freight & duty, requests and the S023 closure are simulated; the 8 events were planted, then found by rules.</li>
<li>Power BI values are pending until the DAX query is run in Desktop.</li><li>Model files keep 2024-2025 only; the DataFolder parameter is an absolute path.</li></ul>
<h2>AI note</h2><p class="small">{AI}</p>''', tag=SIMT)}
</div>"""
pages.append(page(6, "Methods and limits: public sample data and public statistics, a simulated assignment, every number reproducible with one command",
                  "Sources, licences, methods and limits of the study.", [PUB, SIMT], body, "docs/sources.md, docs/assumptions.md · accessed 26 Nov 2026"))

render(pages, TITLE)
