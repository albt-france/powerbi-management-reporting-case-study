-- 07_double_count.sql (E7) : v1 relates Sales to a customer table holding 2 CRM versions for 2,500 keys
-- (many-to-many, both directions). Grouped by customer country, those customers' sales appear in 2 rows,
-- so the rows add up to more than the total. v2: one row per key, one-to-many, single direction.
CREATE OR REPLACE TABLE out_double_count AS
WITH v1 AS (SELECT c.Country, SUM(s.SalesUSD) AS sales_v1 FROM s JOIN customer_v1 c USING (CustomerKey) WHERE s.Year = 2025 GROUP BY 1),
v2 AS (SELECT c.Country, SUM(s.SalesUSD) AS sales_v2 FROM s JOIN customer c USING (CustomerKey) WHERE s.Year = 2025 GROUP BY 1)
SELECT Country, sales_v1, sales_v2, sales_v1 / sales_v2 - 1 AS inflation_pct FROM v1 JOIN v2 USING (Country)
UNION ALL
SELECT 'Sum of rows', (SELECT SUM(sales_v1) FROM v1), (SELECT SUM(sales_v2) FROM v2), (SELECT SUM(sales_v1) FROM v1) / (SELECT SUM(sales_v2) FROM v2) - 1
UNION ALL
SELECT 'Grand total', (SELECT SUM(SalesUSD) FROM s WHERE Year = 2025), (SELECT SUM(SalesUSD) FROM s WHERE Year = 2025), 0;
