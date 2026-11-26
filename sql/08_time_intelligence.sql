-- 08_time_intelligence.sql (E1) : the pack refreshed on 2025-11-18 (SIMULATED refresh date). v1 compares the
-- partial current month with the FULL prior-year month (PARALLELPERIOD); v2 compares the same days (DATEADD on dates with sales).
CREATE OR REPLACE TABLE out_yoy_snapshot AS
WITH cur AS (SELECT month(OrderDate) AS m, SUM(SalesUSD) AS cy FROM s WHERE OrderDate BETWEEN DATE '2025-01-01' AND DATE '2025-11-18' GROUP BY 1),
py_full AS (SELECT month(OrderDate) AS m, SUM(SalesUSD) AS py FROM s WHERE Year = 2024 GROUP BY 1),
py_same AS (SELECT month(OrderDate) AS m, SUM(SalesUSD) AS py FROM s WHERE OrderDate BETWEEN DATE '2024-01-01' AND DATE '2024-11-18' GROUP BY 1)
SELECT make_date(2025, cur.m, 1) AS MonthStart, cur.cy, f.py AS py_full_month, p.py AS py_same_days,
       cur.cy / f.py - 1 AS yoy_v1, cur.cy / p.py - 1 AS yoy_v2
FROM cur JOIN py_full f USING (m) JOIN py_same p USING (m) ORDER BY 1;
