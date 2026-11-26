-- 04_simpson.sql (E4) : management gross margin % (after SIMULATED freight & duty) rises in total in 2025
-- while it falls in every country: the sales mix moves away from the lowest-margin channel (Online).
CREATE OR REPLACE TABLE out_simpson AS
WITH c AS (SELECT Country, Year, SUM(SalesUSD) AS sales, 1 - SUM(CostUSD + FreightDutyUSD) / SUM(SalesUSD) AS mgm_pct FROM s GROUP BY ALL),
t AS (SELECT 'Total' AS Country, Year, SUM(SalesUSD) AS sales, 1 - SUM(CostUSD + FreightDutyUSD) / SUM(SalesUSD) AS mgm_pct FROM s GROUP BY ALL)
SELECT c.*, c.sales / SUM(c.sales) OVER (PARTITION BY Year) AS mix_share FROM c
UNION ALL SELECT *, 1.0 FROM t ORDER BY Country, Year;

CREATE OR REPLACE TABLE out_simpson_delta AS
SELECT Country, MAX(mgm_pct) FILTER (WHERE Year = 2025) - MAX(mgm_pct) FILTER (WHERE Year = 2024) AS delta_pts,
       MAX(mix_share) FILTER (WHERE Year = 2025) - MAX(mix_share) FILTER (WHERE Year = 2024) AS mix_delta
FROM out_simpson GROUP BY 1 ORDER BY 1;
