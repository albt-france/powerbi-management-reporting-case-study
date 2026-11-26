# Takeover audit of the inherited report (v1)

**Object:** `powerbi/LegacyReport.pbip` (SIMULATED inherited report on Contoso public sample data).
**Method:** read the TMDL model and the PBIR pages in Git, list every measure and visual with `tools/impact_analysis.py`,
then recompute each number shown on the pages in SQL (`sql/`) before changing anything.
**Rule:** nothing is fixed before it is reproduced, measured and given an owner. Severity = business risk if a manager uses the number.

## Findings, by severity

| # | Severity | Area | Finding | Evidence (2025 unless stated) | Fix in v2 | Event |
|---|---|---|---|---|---|---|
| A1 | Critical | Data prep | The October 2025 reload is appended without deduplication: 1,240 sales lines counted twice. | `sql/09_data_quality.sql`, test E2 | Deduplicate on (OrderKey, LineNumber) upstream; test K01 | E2 |
| A2 | Critical | Model | Customer table holds 2 CRM versions for 2,500 keys; relationship Sales-Customer is many-to-many, both directions. Rows by customer country add up to more than the total. | `sql/07_double_count.sql`: +4.69 % | One row per key (latest version), one-to-many, single direction | E7 |
| A3 | Critical | DAX / business rule | "Budget Var %" compares actuals with RF1, the re-forecast built in July from H1 actuals. It shows a beat (+8.9 %) where the frozen budget shows a miss (-14.4 %). | `sql/06_budget_versions.sql`, test E6 | Variance against B0; RF1 shown apart and labelled | E6 |
| A4 | Critical | DAX / time | "YoY %" uses PARALLELPERIOD on an unmarked calendar: on a mid-month refresh it compares a partial month with a full one. On 18 Nov 2025 November showed -41.1 % instead of +2.1 %. | `sql/08_time_intelligence.sql`, test E1 | Marked Date table, DATEADD on dates with sales | E1 |
| A5 | High | DAX / scope | "Sales per Store" divides by all 73 physical stores, 17 of them closed. | USD 1.81 m vs USD 2.35 m on the comparable scope | Comparable scope (56 stores), `Store[IsComparable]` | E5 |
| A6 | High | Definition | Two different "Sales EUR": page 1 uses Contoso synthetic daily rates, page 2 a hard-coded 0.915. Neither is an official rate. | `sql/03_fx_impact.sql` | One rule: ECB monthly average, impact measured and approved first | E3 |
| A7 | High | Alerting | "Store Alert" fires on any store down more than 50 %: store S023 is flagged although it closed (planned) on 14 Mar 2025. | test F1 | Alerts only inside the comparable scope; close date shown in the scope note | E8 / F1 |
| A8 | Medium | Model hygiene | Implicit measures (Sum of SalesUSD) in 3 visuals; no descriptions; keys visible; measures stored in the fact table. | `docs/impact_assessments/lineage.csv` ("implicit") | `_Measures` table with display folders, descriptions and formats; implicit measures discouraged | - |
| A9 | Medium | Visual | Months sorted alphabetically (April, August, …): no sort-by column. | Page 1, "Chart 1" | `MonthShort` sorted by `MonthNumber` | - |
| A10 | Medium | Design | Vague titles ("Chart 1", "Avg", "Sales"), pages named "Page 1/2", no source, no date, no data label. | PBIR `visual.json` titles | Title = conclusion; subtitle with scope; tag and source on every page (style guide) | - |
| A11 | Medium | Design | Number formats differ for the same quantity (`#,0.00`, `0%`, `0.00`, none). | TMDL format strings | One format per unit (style guide § 5) | - |
| A12 | Medium | Performance | "Sales EUR" calls LOOKUPVALUE for every one of 1.25 m sales lines. | DAX of `Sales EUR` | Iterate months (24 rows), not sales lines | - |
| A13 | Low | Accessibility | Default theme, no alt text, tab order not set, colour as the only signal on charts. | PBIR | Common `theme.json`, alt text on every chart, tab order by position | - |

## What was kept
The source files, the store and product dimensions and the page purposes (overview, details) were kept: managers already
know them. v2 changes definitions only where a number was wrong, and documents each change in `docs/impact_assessments/`.

## Order of work (week 1)
1. Freeze a copy of v1 and its numbers (baseline). 2. Reproduce every visible number in SQL. 3. Fix the critical items
behind the numbers managers use most (A1-A4), each with a test. 4. Agree the definition changes (A3, A6) with the requesters
before release. 5. Standardise the pages last.
