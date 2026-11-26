-- 99_tests.sql : automated checks. src/run_sql.py fails if any test returns passed = false.
-- K = keys, Q = data quality and privacy, E1..E8 = the 8 simulated events (each FOUND by a rule with its date or entity),
-- F1 = the false signal is NOT escalated.
CREATE OR REPLACE TABLE tests AS
SELECT 'K01 sales business key (OrderKey, LineNumber) unique after dedup' AS test,
       COUNT(*) = COUNT(DISTINCT (OrderKey, LineNumber)) AS passed, COUNT(*) || ' lines' AS detail FROM sales
UNION ALL SELECT 'K02 store key unique', COUNT(*) = COUNT(DISTINCT StoreKey), COUNT(*) || ' stores' FROM store
UNION ALL SELECT 'K03 product key unique', COUNT(*) = COUNT(DISTINCT ProductKey), COUNT(*) || ' products' FROM product
UNION ALL SELECT 'K04 customer key unique in the v2 dimension', COUNT(*) = COUNT(DISTINCT CustomerKey), COUNT(*) || ' customers' FROM customer
UNION ALL SELECT 'Q01 customer tables hold only whitelisted columns (no personal data)',
       COUNT(*) FILTER (WHERE column_name NOT IN ('CustomerKey','GeoAreaKey','Continent','Country','CountryFull','State','Gender','AgeBand','VersionDate')) = 0,
       COUNT(*) || ' columns checked' FROM information_schema.columns WHERE table_name IN ('customer', 'customer_v1')
UNION ALL SELECT 'Q02 2025 sales by country add up to the total',
       ABS((SELECT SUM(value) FROM out_reference_values WHERE kpi_id = 'SALES' AND scope <> 'Total')
           - (SELECT value FROM out_reference_values WHERE kpi_id = 'SALES' AND scope = 'Total')) < 0.01, 'tolerance 0.01 USD'
UNION ALL SELECT 'Q03 ECB rates complete (120 months x 4 currencies)', COUNT(*) = 480, COUNT(*) || ' rows' FROM fx_ecb
UNION ALL SELECT 'Q04 every reference value is defined', COUNT(*) FILTER (WHERE value IS NULL) = 0, COUNT(*) || ' values' FROM out_reference_values
UNION ALL SELECT 'Q05 working days 2025 between 245 and 262 in every country', MIN(wd) >= 245 AND MAX(wd) <= 262, MIN(wd) || '-' || MAX(wd)
       FROM (SELECT Country, SUM(WorkingDays) wd FROM working_days GROUP BY 1)
UNION ALL SELECT 'E1 v1 November YoY (partial vs full month) understated by >20 pts; other months identical',
       MAX(yoy_v2 - yoy_v1) FILTER (WHERE month(MonthStart) = 11) > 0.20 AND MAX(ABS(yoy_v2 - yoy_v1)) FILTER (WHERE month(MonthStart) < 11) < 1e-9,
       'Nov v1 ' || ROUND(MAX(yoy_v1) FILTER (WHERE month(MonthStart) = 11) * 100, 1) || ' % vs v2 ' || ROUND(MAX(yoy_v2) FILTER (WHERE month(MonthStart) = 11) * 100, 1) || ' %'
       FROM out_yoy_snapshot
UNION ALL SELECT 'E2 1,240 duplicated lines found, all in October 2025, and removed',
       SUM(duplicate_lines) = 1240 AND MIN(MonthStart) = DATE '2025-10-01' AND MAX(MonthStart) = DATE '2025-10-01'
       AND (SELECT COUNT(*) FROM sales_raw) - (SELECT COUNT(*) FROM sales) = 1240, SUM(duplicate_lines) || ' lines' FROM out_duplicates
UNION ALL SELECT 'E3 FX rule change measured for every month x country of 2025 (12 x 9)',
       COUNT(*) = 108 AND (SELECT ABS(value) FROM out_reference_values WHERE kpi_id = 'FX_IMPACT') > 0.001,
       COUNT(*) || ' cells; total impact ' || ROUND((SELECT value FROM out_reference_values WHERE kpi_id = 'FX_IMPACT') * 100, 2) || ' %' FROM out_fx_impact
UNION ALL SELECT 'E4 Simpson: management GM % up in total, down in every country',
       MAX(delta_pts) FILTER (WHERE Country <> 'Total') < 0 AND MAX(delta_pts) FILTER (WHERE Country = 'Total') > 0,
       'total ' || ROUND(MAX(delta_pts) FILTER (WHERE Country = 'Total') * 100, 2) || ' pts' FROM out_simpson_delta
UNION ALL SELECT 'E5 v1 sales per store (73 physical stores, closed included) below the comparable-scope value',
       (SELECT value FROM out_reference_values WHERE kpi_id = 'SALES_PER_STORE_V1') < (SELECT value FROM out_reference_values WHERE kpi_id = 'SALES_PER_STORE')
       AND (SELECT value FROM out_reference_values WHERE kpi_id = 'COMP_STORES') < (SELECT COUNT(*) FROM store WHERE NOT IsOnline),
       (SELECT CAST(value AS INT) FROM out_reference_values WHERE kpi_id = 'COMP_STORES') || ' comparable stores of ' || (SELECT COUNT(*) FROM store WHERE NOT IsOnline)
UNION ALL SELECT 'E6 RF1 built after H1 copies H1 actuals (|var| < 0.5 %) and turns the B0 miss into a beat',
       MAX(ABS(var_rf1)) FILTER (WHERE month(MonthStart) <= 6) < 0.005 AND BOOL_AND(rf1_built_after_month) FILTER (WHERE month(MonthStart) <= 6)
       AND (SELECT value FROM out_reference_values WHERE kpi_id = 'VAR_B0') < 0 AND (SELECT value FROM out_reference_values WHERE kpi_id = 'VAR_RF1') > 0,
       'H1 max |var RF1| ' || ROUND(MAX(ABS(var_rf1)) FILTER (WHERE month(MonthStart) <= 6) * 100, 2) || ' %' FROM out_budget_monthly
UNION ALL SELECT 'E7 v1 rows by customer country exceed the total; v2 rows add up',
       MAX(sales_v1) FILTER (WHERE Country = 'Sum of rows') > MAX(sales_v1) FILTER (WHERE Country = 'Grand total') + 1
       AND ABS(MAX(sales_v2) FILTER (WHERE Country = 'Sum of rows') - MAX(sales_v2) FILTER (WHERE Country = 'Grand total')) < 0.01,
       'v1 excess ' || ROUND(MAX(inflation_pct) FILTER (WHERE Country = 'Sum of rows') * 100, 2) || ' %' FROM out_double_count
UNION ALL SELECT 'E8 store S023 drop explained: CloseDate 2025-03-14, no sales after it',
       (SELECT CloseDate FROM store WHERE StoreKey = 230) = DATE '2025-03-14'
       AND (SELECT COUNT(*) FROM sales WHERE StoreKey = 230 AND OrderDate > DATE '2025-03-14') = 0, 'store 230'
UNION ALL SELECT 'F1 false signal: S023 flagged by the v1 rule, not escalated by v2',
       (SELECT COUNT(*) FROM out_store_alerts_v1 WHERE StoreKey = 230) = 1 AND (SELECT COUNT(*) FROM out_store_alerts_v2 WHERE StoreKey = 230) = 0,
       (SELECT COUNT(*) FROM out_store_alerts_v1) || ' v1 alerts, ' || (SELECT COUNT(*) FROM out_store_alerts_v2) || ' v2 alerts'
;
