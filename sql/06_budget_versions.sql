-- 06_budget_versions.sql (E6) : B0 is frozen on 2024-12-15; RF1 was rebuilt on 2025-07-15 from the H1 actuals,
-- so comparing 2025 actuals with RF1 hides the H1 gap (information leakage). v2 reports against B0, RF1 shown apart.
CREATE OR REPLACE TABLE out_budget_monthly AS
WITH a AS (SELECT date_trunc('month', OrderDate)::DATE AS MonthStart, SUM(SalesUSD) AS actual FROM s WHERE Year = 2025 GROUP BY 1),
b AS (SELECT MonthStart, SUM(BudgetUSD) FILTER (WHERE Version = 'B0') AS b0, SUM(BudgetUSD) FILTER (WHERE Version = 'RF1') AS rf1,
             MAX(VersionDate) FILTER (WHERE Version = 'RF1') AS rf1_date FROM budget GROUP BY 1)
SELECT a.MonthStart, a.actual, b.b0, b.rf1, a.actual / b.b0 - 1 AS var_b0, a.actual / b.rf1 - 1 AS var_rf1,
       b.rf1_date > last_day(a.MonthStart) AS rf1_built_after_month
FROM a JOIN b USING (MonthStart) ORDER BY 1;

CREATE OR REPLACE TABLE out_budget_country AS
WITH a AS (SELECT Country, SUM(SalesUSD) AS actual FROM s WHERE Year = 2025 GROUP BY 1),
b AS (SELECT Country, SUM(BudgetUSD) FILTER (WHERE Version = 'B0') AS b0, SUM(BudgetUSD) FILTER (WHERE Version = 'RF1') AS rf1 FROM budget GROUP BY 1)
SELECT Country, actual, b0, rf1, actual / b0 - 1 AS var_b0, actual / rf1 - 1 AS var_rf1 FROM a JOIN b USING (Country) ORDER BY var_b0;
