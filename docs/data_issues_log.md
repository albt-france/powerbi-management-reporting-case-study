# Data issues log

One line per issue: rule, object, dimension, severity, decision, data label. Source: `sql/09_data_quality.sql` (`data/output/data_issues.csv`).

| issue_id | rule_id | table_name | record_id | dimension | severity | description | status | decision | source_label |
|---|---|---|---|---|---|---|---|---|---|
| I01 | UNIQ-01 | sales | OrderKey+LineNumber | uniqueness | critical | 1240 lines duplicated by the 2025-11-03 reload (October 2025) | Fixed | Deduplicate upstream on the business key; tests K01 and E2 | SIMULATED |
| I02 | REF-01 | customer | CustomerKey | uniqueness | high | 2500 customer keys with 2 CRM versions | Fixed | Keep the latest version; one-to-many relationship; test E7 | SIMULATED |
| I03 | FX-01 | currencyexchange | USD to EUR | validity | medium | Contoso rates are synthetic and run to 2026-12-31 (future dates) | Accepted | Use ECB monthly averages for EUR reporting (E3) | PUBLIC SAMPLE DATA |
| I04 | SCOPE-01 | store | CloseDate | consistency | medium | 17 stores have a close date; v1 still counts them | Fixed | Comparable scope for per-store KPIs (E5) | PUBLIC + SIMULATED |
| I05 | TIME-01 | date | Date | validity | high | Date table not marked; auto date/time used | Fixed | Marked Date table, DATEADD on dates with sales (E1) | SIMULATED |
| I06 | VER-01 | budget | Version | consistency | high | Variance computed against RF1, built after H1 actuals | Fixed | Report against B0; RF1 shown apart (E6) | SIMULATED |
| I07 | PII-01 | customer | personal columns | privacy | high | Fictional personal columns in the public sample | Fixed | Dropped at ingestion; whitelist test Q01 | PUBLIC SAMPLE DATA |
| I08 | NET-01 | sales | NetPrice | validity | medium | NetPrice is in USD; summing local-currency amounts is meaningless | Accepted | All amounts in USD; EUR only via an explicit rate | PUBLIC SAMPLE DATA |
