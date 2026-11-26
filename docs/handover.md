# Handover: management reporting pack v2

For the person who takes the pack over after the end date. Read this page, then `kpi_dictionary.md`.

## Architecture
```
Contoso V2 parquet (public sample, MIT)      ECB EXR, Eurostat, public holidays (public)     SIMULATED layer
        |  src/ingest_contoso.py (personal columns dropped)        |  src/collect_public.py          |  src/simulate_assignment.py
        v                                                           v                                v
data/raw/landing  ---------------------->  sql/01_ingest.sql (dedup, scope, rates)  <-------------  data/sim/
                                                   |
                       data/model/*.parquet  <-----+-----> sql/02-09 (reference values, events) -> data/output/*.csv
                               |                                                                        |
                  powerbi/ManagementReporting.pbip (TMDL + PBIR)                 sql/99_tests.sql, src/validate_measures.py
```

## Refresh
1. `python run_all.py` (downloads only what is missing, rebuilds the model files and every check).
2. Open `powerbi/ManagementReporting.pbip` in Power BI Desktop; if the clone is not in `C:\case-study-powerbi-reporting`,
   set the `DataFolder` parameter to `<clone>\data\` (Transform data > Manage parameters), then Refresh.
3. Run `tests/dax_validation.dax` in DAX query view and compare with `data/output/reference_values.csv`.
A refresh is accepted only if `data/output/tests.csv` is all true and the DAX values match.

## Dependencies
| Object | Depends on | If it changes |
|---|---|---|
| `Sales` | dedup in `sql/01_ingest.sql` | test K01, E2 |
| `[Sales PY]`, `[Sales YoY %]` | marked `Date` table, `Date[DateWithSales]` | keep the table marked; test E1 |
| `[Comparable Sales]`, `[Store Alert]` | `Store[IsComparable]` (open/close dates) | new store or closure: check its scope note; test E5, F1 |
| `[Budget B0 USD]` | `Budget` (Version, Country, Category, MonthStart) via TREATAS | new budget version: add a measure, never overwrite B0 |
| `[Sales EUR (ECB)]` | `FxEcb` monthly USD rate | missing month = blank: test Q03 |
| `[Sales per Working Day]` | `WorkingDays` (2025 holidays) | new year: collect the holidays first |
The full measure → visual → page lineage is in `docs/impact_assessments/lineage.csv` (`python tools/impact_analysis.py`).

## Open points
- Power BI values were not captured by the author session: run `tests/dax_validation.dax` once and fill `validation_report.md`.
- A time-intelligence calculation group was considered and not used: 30 explicit measures stay readable for the team.
- The management margin uses SIMULATED freight & duty rates: replace them with the finance rates before any real use.
- `DataFolder` is an absolute path (Power Query has no relative paths); a shared folder or a dataflow would remove this step.

## How to take it over
Day 1: run `run_all.py`, open v2, read pages 1 and 6. Day 2: read `takeover_audit.md` and the impact assessments.
Then take requests with `urgent_request_runbook.md`.
