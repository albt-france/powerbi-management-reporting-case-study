# Taking over a management report: fix, extend, prove and hand over

**[Read the report (PDF)](https://albt-france.github.io/powerbi-management-reporting-case-study/report/powerbi_management_reporting_case_study.pdf) · [Open the interactive dashboard](https://albt-france.github.io/powerbi-management-reporting-case-study/dashboard/)**

<sub>Repository copies: [site/report/powerbi_management_reporting_case_study.pdf](site/report/powerbi_management_reporting_case_study.pdf) · [site/dashboard/index.html](site/dashboard/index.html)</sub>

A Senior Power BI Consultant - Management Reporting case study: **a consultant arrives on an existing Power BI management pack, with urgent requests and a fixed end date. How do you find what is wrong, improve the design, add KPIs fast and right, measure the impact of every change, prove the numbers and leave a clean handover?**

It uses **public sample data**: Contoso Data Generator V2 (sql-bi, MIT), a **fictional company whose data are synthetic: its sales say nothing about a real market**. Public statistics come from the ECB (exchange rates), Eurostat (retail benchmark) and Nager.Date (public holidays). Around them, the assignment is **simulated**: an inherited report (v1) with planted defects, a budget, 12 requests from roles and 8 hidden events. Every visual is labelled PUBLIC SAMPLE DATA (synthetic), PUBLIC DATA or SIMULATED. The client of the advert is not named and the study does not claim to reproduce its environment.

## Four key results
1. **8 / 8 planted defects found, fixed and tested (simulated).** The inherited report showed a November YoY of -41.1 % on a mid-month refresh (partial month vs full month; same days: +2.1 %), counted 1,240 October lines twice, let customer-country rows exceed the total by +4.69 % (many-to-many, both directions) and reported 2025 at +8.9 % against a re-forecast copied from H1 actuals, when the frozen budget shows -14.4 %.
2. **12 / 12 short-notice requests delivered on time in 78 h (simulated).** 30 documented measures added. Like-for-like sales grew +4.7 % on 56 comparable stores while total net sales (USD 298.0 m) fell -8.3 %; sales per store is USD 2.35 m on the comparable scope, not USD 1.81 m (v1 counted closed stores). The urgent "store -100 %" alert was a planned closure and is not escalated.
3. **84 / 84 reference values proven twice.** Every KPI is computed in SQL and again in pandas on the files Power BI reads; 18 / 18 automated checks pass; `tests/dax_validation.dax` returns the same KPIs in Power BI Desktop.
4. **-4.55 %: impact of switching EUR reporting to ECB monthly rates (public data).** Measured by month (+3.4 % in January to -10.3 % in December) and by country, traced to every visual by the lineage tool, then approved before release. The management margin rises in total (+0.27 pt) while it falls in every country: a mix effect, shown as such.

![Executive summary of report v2, rebuilt from the same measures](docs/img/v2_executive_summary_rebuilt.png)

<sub>Rebuilt from the same measures (SQL reference values): the Power BI project was not opened in Power BI Desktop by the author session.</sub>

## What is in the repository
| Path | Content |
|---|---|
| `powerbi/LegacyReport.pbip` | v1, the inherited report (SIMULATED): TMDL model + PBIR pages, deliberately flawed. |
| `powerbi/ManagementReporting.pbip` | v2: star schema, marked Date table, single-direction relationships, 30 explicit measures with descriptions, 6 standard pages, `theme.json`. |
| `tests/dax_validation.dax` | DAX queries returning every reference KPI (DAX query view). |
| `tools/impact_analysis.py` | Reads TMDL + PBIR: lineage measure → visuals → pages, and the v1 → v2 measure diff. |
| `tools/build_pbip.py` | Generates both PBIP projects as text (reproducible, reviewable in Git). |
| `sql/` | DuckDB: `01_ingest` to `09_data_quality`, plus `99_tests.sql` (18 tests, including E1-E8 and F1). |
| `src/` | Collection (polite, cached), ingestion without personal columns, simulation (seed 42), SQL runner, pandas validation, docs, dashboard, PDF. |
| `docs/` | Takeover audit, requirements log, KPI dictionary, style guide, impact assessments, validation report, urgent request runbook, handover, data issues log, assumptions, sources. |
| `notebooks/` | One executed notebook: sources → audit → model → reference values → events → FX impact → validation. |
| `data/model/` | Parquet files read by both Power BI projects (2024-2025). |
| `data/public/`, `data/sim/`, `data/output/` | Derived public tables, simulated data, SQL results. |

## Methods
- **Reproduce first:** every number of v1 is recomputed in SQL (DuckDB) before anything changes; the defects are ranked by business risk (`docs/takeover_audit.md`).
- **Rebuild:** star schema (`Sales`, `Date`, `Store`, `Product`, `Customer`; `Budget`, `WorkingDays`, `FxEcb` reached with `TREATAS`/`LOOKUPVALUE`), YoY on the same days with `DATEADD` over dates with sales, a comparable store scope, budget against the frozen version.
- **Prove:** SQL reference values, a second implementation in pandas, tests for keys, privacy, the 8 planted events and the false signal; DAX queries for Power BI.
- **Change safely:** before / after by month and country, lineage of the measure to every visual, requester approval (`docs/impact_assessments/`).
- **Hand over:** KPI dictionary, style guide, runbook and handover note; the whole study reruns with one command.

## How to re-run
From the repository root (Windows, Python 3.10+, 7-Zip, Microsoft Edge for the PDF):

```
pip install -r requirements.txt
python run_all.py
```
`run_all.py` runs, in order: `src/collect_public.py` (ECB, Eurostat, holidays), `src/ingest_contoso.py` (downloads `parquet-1m.7z`, 66 MB, once, and extracts it with `"C:\Program Files\7-Zip\7z.exe" x -y -odata\raw\contoso data\raw\parquet-1m.7z`), `src/simulate_assignment.py`, `src/run_sql.py`, `src/validate_measures.py`, `tools/build_pbip.py`, `tools/impact_analysis.py`, `src/key_numbers.py`, `src/build_docs.py`, `src/build_dashboard.py`, `src/build_pdf.py`, `notebooks/build_notebook.py`.

Then, in Power BI Desktop: open `powerbi/ManagementReporting.pbip` (or `LegacyReport.pbip`). If the repository is not in `C:\case-study-powerbi-reporting`, set the `DataFolder` parameter to `<your clone>\data\` (Transform data > Manage parameters; Power Query has no relative paths), refresh, then run `tests/dax_validation.dax` in DAX query view and compare with `data/output/reference_values.csv`.

## Sources and licences
| Source | Use | Terms |
|---|---|---|
| [Contoso Data Generator V2, ready-to-use data](https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/tag/ready-to-use-data) (`parquet-1m.7z`) | Sales, stores, products, customers (personal columns dropped), dates | MIT · PUBLIC SAMPLE DATA (synthetic) |
| [ECB Data Portal, EXR](https://data-api.ecb.europa.eu/service/data/EXR/M.USD+GBP+CAD+AUD.EUR.SP00.A) monthly average reference rates | EUR rule (E3), impact analysis | ECB statistics, source quoted · PUBLIC DATA |
| [Eurostat `sts_trtu_m`](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_trtu_m), NACE G47.4 | External benchmark (context only) | CC BY 4.0 · PUBLIC DATA |
| [Nager.Date](https://date.nager.at/api/v3/PublicHolidays/2025/DE) public holidays 2025 | Working days by country | MIT · PUBLIC DATA |

All accessed on 26 Nov 2026; one request per second at most, each file downloaded once and cached.

## Limits
- Contoso is fictional and synthetic: no conclusion about any real market, company or client. Yearly swings come from the generator and are not explained.
- The inherited report, budgets, freight & duty rates, CRM and October reloads, the closure of store S023 and the 12 requests are simulated; the 8 events were planted, then found by rules.
- The Power BI projects were generated as text (TMDL + PBIR) and **not opened in Power BI Desktop by the author session**: charts are rebuilt from the same measures and the Power BI column of `docs/validation_report.md` is pending until `tests/dax_validation.dax` is run.
- The model files keep 2024-2025 sales only; `DataFolder` is an absolute path.

## AI note
AI-assisted workflow: I used Claude, mainly to write scripts faster. I drove the project: I defined the questions, chose and validated the data sources, made the analytical decisions and checked every result.

---
Independent case study based on public data · not affiliated with or endorsed by any client or recruiter
