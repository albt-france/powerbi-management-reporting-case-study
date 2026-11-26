-- 05_store_scope.sql (E5, E8/F1) : which stores belong in "sales per store" and in the store alert list.
CREATE OR REPLACE TABLE out_store_scope AS
SELECT st.StoreKey, st.StoreCode, st.Country, st.OpenDate, st.CloseDate, st.IsOnline,
       st.StoreKey IN (SELECT StoreKey FROM comp_store) AS comparable,
       COALESCE(SUM(s.SalesUSD) FILTER (WHERE s.Year = 2024), 0) AS sales_2024,
       COALESCE(SUM(s.SalesUSD) FILTER (WHERE s.Year = 2025), 0) AS sales_2025,
       CASE WHEN st.IsOnline THEN 'online channel, reported apart'
            WHEN st.CloseDate <= DATE '2024-01-01' THEN 'closed before 2024'
            WHEN st.CloseDate <= DATE '2025-12-31' THEN 'closed during the period'
            WHEN st.OpenDate > DATE '2024-01-01' THEN 'opened during the period'
            ELSE 'comparable' END AS scope_reason
FROM store st LEFT JOIN s USING (StoreKey) GROUP BY ALL ORDER BY st.StoreKey;

-- v1 alert rule: any store whose Q4 2025 sales are more than 50 % below Q4 2024 (no scope check).
CREATE OR REPLACE TABLE out_store_alerts_v1 AS
WITH q AS (SELECT StoreKey, SUM(SalesUSD) FILTER (WHERE OrderDate BETWEEN DATE '2025-10-01' AND DATE '2025-12-31') AS q25,
                  SUM(SalesUSD) FILTER (WHERE OrderDate BETWEEN DATE '2024-10-01' AND DATE '2024-12-31') AS q24
           FROM sales GROUP BY 1)
SELECT st.StoreKey, st.StoreCode, st.Country, q.q24, COALESCE(q.q25, 0) AS q25, COALESCE(q.q25, 0) / q.q24 - 1 AS change_pct
FROM q JOIN store st USING (StoreKey) WHERE q.q24 > 0 AND COALESCE(q.q25, 0) / q.q24 - 1 < -0.5;

-- v2 alert rule: the same threshold, only for comparable stores; a store with a CloseDate is explained, not alerted.
CREATE OR REPLACE TABLE out_store_alerts_v2 AS
SELECT * FROM out_store_alerts_v1 WHERE StoreKey IN (SELECT StoreKey FROM comp_store);

CREATE OR REPLACE TABLE out_sales_per_store AS
SELECT Country,
       SUM(sales_2025) / COUNT(*) AS v1_per_store, COUNT(*) AS v1_stores,
       SUM(sales_2025) FILTER (WHERE comparable) / NULLIF(COUNT(*) FILTER (WHERE comparable), 0) AS v2_per_store,
       COUNT(*) FILTER (WHERE comparable) AS v2_stores
FROM out_store_scope WHERE NOT IsOnline GROUP BY 1 ORDER BY 1;
