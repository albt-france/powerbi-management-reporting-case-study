-- 02_reference_values.sql : the reference value of every v2 KPI (2025), computed independently of Power BI.
-- These are the numbers the Power BI model must return (tests/dax_validation.dax). Output: data/output/reference_values.csv

-- Comparable (like-for-like) scope: physical stores open on 2024-01-01 and still open on 2025-12-31.
CREATE OR REPLACE TABLE comp_store AS
SELECT StoreKey FROM store
WHERE NOT IsOnline AND OpenDate <= DATE '2024-01-01' AND (CloseDate IS NULL OR CloseDate > DATE '2025-12-31');

CREATE OR REPLACE VIEW s AS
SELECT s.*, year(OrderDate) AS Year, st.Country, st.IsOnline, p.Category FROM sales s
JOIN store st USING (StoreKey) JOIN product p USING (ProductKey) WHERE year(OrderDate) IN (2024, 2025);

-- EUR conversions: ECB = USD / (USD per EUR, monthly average); Contoso = USD x synthetic daily USD->EUR rate.
CREATE OR REPLACE VIEW s_eur AS
SELECT s.*, s.SalesUSD / e.PerEUR AS SalesEUR_ECB, s.SalesUSD * c.UsdToEur AS SalesEUR_Contoso
FROM s JOIN fx_ecb e ON e.MonthStart = date_trunc('month', s.OrderDate) AND e.Currency = 'USD'
JOIN fx_contoso c ON c.Date = s.OrderDate;

CREATE OR REPLACE TABLE out_reference_values AS
WITH y AS (
  SELECT 'Total' AS scope, Year, SUM(SalesUSD) AS sales, SUM(CostUSD) AS cst, SUM(FreightDutyUSD) AS fd, COUNT(DISTINCT OrderKey) AS orders FROM s GROUP BY Year
  UNION ALL
  SELECT Country, Year, SUM(SalesUSD), SUM(CostUSD), SUM(FreightDutyUSD), COUNT(DISTINCT OrderKey) FROM s GROUP BY Country, Year),
p AS (SELECT scope,
        MAX(sales) FILTER (WHERE Year = 2025) s25, MAX(sales) FILTER (WHERE Year = 2024) s24,
        MAX(cst) FILTER (WHERE Year = 2025) c25, MAX(fd) FILTER (WHERE Year = 2025) fd25,
        MAX(cst) FILTER (WHERE Year = 2024) c24, MAX(fd) FILTER (WHERE Year = 2024) fd24,
        MAX(orders) FILTER (WHERE Year = 2025) o25 FROM y GROUP BY scope),
comp AS (SELECT SUM(SalesUSD) FILTER (WHERE Year = 2025) c25, SUM(SalesUSD) FILTER (WHERE Year = 2024) c24,
                COUNT(DISTINCT StoreKey) n FROM s WHERE StoreKey IN (SELECT StoreKey FROM comp_store)),
bud AS (SELECT SUM(BudgetUSD) FILTER (WHERE Version = 'B0') b0, SUM(BudgetUSD) FILTER (WHERE Version = 'RF1') rf1 FROM budget),
wd AS (SELECT s.Country, SUM(s.SalesUSD) / ANY_VALUE(w.wd) AS v FROM s
       JOIN (SELECT Country, SUM(WorkingDays) wd FROM working_days GROUP BY 1) w USING (Country)
       WHERE s.Year = 2025 AND NOT s.IsOnline GROUP BY s.Country),
eur AS (SELECT SUM(SalesEUR_ECB) ecb, SUM(SalesEUR_Contoso) ctso FROM s_eur WHERE Year = 2025),
nov AS (SELECT SUM(SalesUSD) FILTER (WHERE OrderDate BETWEEN DATE '2025-11-01' AND DATE '2025-11-18') mtd25,
               SUM(SalesUSD) FILTER (WHERE OrderDate BETWEEN DATE '2024-11-01' AND DATE '2024-11-18') mtd24,
               SUM(SalesUSD) FILTER (WHERE OrderDate BETWEEN DATE '2024-11-01' AND DATE '2024-11-30') full24 FROM s)
SELECT 'SALES' AS kpi_id, 'Net sales 2025' AS kpi, scope, s25 AS value, 'USD' AS unit FROM p
UNION ALL SELECT 'SALES_PY', 'Net sales 2024 (prior year)', scope, s24, 'USD' FROM p
UNION ALL SELECT 'YOY', 'Net sales YoY % 2025', scope, s25 / s24 - 1, '%' FROM p
UNION ALL SELECT 'GM_PCT', 'Product gross margin % 2025', scope, 1 - c25 / s25, '%' FROM p
UNION ALL SELECT 'MGM_PCT', 'Management gross margin % 2025', scope, 1 - (c25 + fd25) / s25, '%' FROM p
UNION ALL SELECT 'MGM_PCT_PY', 'Management gross margin % 2024', scope, 1 - (c24 + fd24) / s24, '%' FROM p
UNION ALL SELECT 'ORDERS', 'Orders 2025', scope, o25, 'count' FROM p WHERE scope = 'Total'
UNION ALL SELECT 'AOV', 'Average order value 2025', scope, s25 / o25, 'USD' FROM p WHERE scope = 'Total'
UNION ALL SELECT 'COMP_STORES', 'Comparable stores', 'Total', n, 'count' FROM comp
UNION ALL SELECT 'LFL', 'Like-for-like sales growth 2025', 'Total', c25 / c24 - 1, '%' FROM comp
UNION ALL SELECT 'SALES_PER_STORE', 'Sales per comparable store 2025', 'Total', c25 / n, 'USD' FROM comp
UNION ALL SELECT 'SALES_PER_STORE_V1', 'v1 sales per store 2025 (all 73 physical stores, closed included)', 'Total',
       (SELECT SUM(SalesUSD) FROM s WHERE Year = 2025 AND NOT IsOnline) / (SELECT COUNT(*) FROM store WHERE NOT IsOnline), 'USD'
UNION ALL SELECT 'STORES_V1', 'Physical stores in the store master', 'Total', (SELECT COUNT(*) FROM store WHERE NOT IsOnline), 'count'
UNION ALL SELECT 'BUDGET_B0', 'Budget 2025, B0 (frozen 2024-12-15)', 'Total', b0, 'USD' FROM bud
UNION ALL SELECT 'VAR_B0', 'Actual vs budget B0 %', 'Total', (SELECT s25 FROM p WHERE scope = 'Total') / b0 - 1, '%' FROM bud
UNION ALL SELECT 'BUDGET_RF1', 'Re-forecast 2025, RF1 (2025-07-15)', 'Total', rf1, 'USD' FROM bud
UNION ALL SELECT 'VAR_RF1', 'Actual vs re-forecast RF1 %', 'Total', (SELECT s25 FROM p WHERE scope = 'Total') / rf1 - 1, '%' FROM bud
UNION ALL SELECT 'SALES_PER_WD', 'Store sales per working day 2025', Country, v, 'USD' FROM wd
UNION ALL SELECT 'SALES_EUR_ECB', 'Net sales 2025 in EUR, ECB monthly rates', 'Total', ecb, 'EUR' FROM eur
UNION ALL SELECT 'SALES_EUR_CONTOSO', 'Net sales 2025 in EUR, Contoso synthetic rates (v1)', 'Total', ctso, 'EUR' FROM eur
UNION ALL SELECT 'FX_IMPACT', 'Impact of the ECB rule on 2025 EUR sales %', 'Total', ecb / ctso - 1, '%' FROM eur
UNION ALL SELECT 'YOY_NOV18_V2', 'Nov 2025 MTD YoY at 18 Nov, same days (v2)', 'Total', mtd25 / mtd24 - 1, '%' FROM nov
UNION ALL SELECT 'YOY_NOV18_V1', 'Nov 2025 MTD YoY at 18 Nov, full prior month (v1)', 'Total', mtd25 / full24 - 1, '%' FROM nov;
