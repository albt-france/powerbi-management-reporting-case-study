-- 01_ingest.sql : landing (Contoso public sample, personal columns already dropped) + SIMULATED layer -> clean tables,
-- then the Power BI model files in data/model/ (2024-2025). Run by src/run_sql.py from the repository root.

-- Stores: SIMULATED store-master update (F1: store 230 closes on 2025-03-14). Online store = channel, country label 'Online'.
CREATE OR REPLACE TABLE store AS
SELECT s.StoreKey, 'S' || lpad(CAST(s.StoreCode AS VARCHAR), 3, '0') AS StoreCode,
       CASE WHEN s.CountryCode = '--' THEN 'Online' ELSE s.CountryCode END AS Country,
       s.CountryName, s.State, CAST(s.OpenDate AS DATE) AS OpenDate, COALESCE(CAST(u.CloseDate AS DATE), CAST(s.CloseDate AS DATE)) AS CloseDate,
       COALESCE(u.Status, s.Status) AS Status, s.SquareMeters, s.CountryCode = '--' AS IsOnline
FROM 'data/raw/landing/store.parquet' s
LEFT JOIN read_csv_auto('data/sim/store_master_update.csv') u USING (StoreKey);

CREATE OR REPLACE TABLE product AS
SELECT ProductKey, ProductName, Brand, Manufacturer, CategoryName AS Category, SubCategoryName AS Subcategory, CAST(Cost AS DOUBLE) AS Cost, CAST(Price AS DOUBLE) AS Price
FROM 'data/raw/landing/product.parquet';

-- Customers: v1 appends the SIMULATED CRM reload (2 versions for 2,500 keys); v2 keeps one row per key (latest version).
CREATE OR REPLACE TABLE customer_v1 AS
SELECT CustomerKey, GeoAreaKey, Continent, Country, CountryFull, State, Gender, AgeBand, DATE '2016-01-01' AS VersionDate
FROM 'data/raw/landing/customer.parquet'
UNION ALL
SELECT CustomerKey, GeoAreaKey, Continent, Country, CountryFull, State, Gender, AgeBand, CAST(VersionDate AS DATE)
FROM read_csv_auto('data/sim/crm_customer_versions.csv');

CREATE OR REPLACE TABLE customer AS
SELECT * EXCLUDE (rn) FROM (
  SELECT *, row_number() OVER (PARTITION BY CustomerKey ORDER BY VersionDate DESC) AS rn FROM customer_v1) WHERE rn = 1;

-- Sales extract as delivered to the reporting team: public sample, minus the closed store's later lines (F1),
-- plus the SIMULATED October 2025 reload that duplicated 1,240 lines (E2).
CREATE OR REPLACE TABLE sales_raw AS
SELECT *, 'initial load' AS LoadBatch FROM 'data/raw/landing/sales.parquet'
WHERE NOT (StoreKey = 230 AND OrderDate > DATE '2025-03-14')
UNION ALL
SELECT * FROM 'data/sim/reload_oct2025.parquet';

-- Freight & duty rates (SIMULATED) by store country and year -> management gross margin.
CREATE OR REPLACE TABLE freight_rates AS SELECT * FROM read_csv_auto('data/sim/landed_cost_rates.csv');

-- E2 fix: deduplicate on the business key (OrderKey, LineNumber), keep the first load.
CREATE OR REPLACE TABLE sales AS
SELECT s.OrderKey, s.LineNumber, CAST(s.OrderDate AS DATE) AS OrderDate, s.CustomerKey, s.StoreKey, s.ProductKey, s.Quantity, s.CurrencyCode,
       s.Quantity * s.NetPrice AS SalesUSD, s.Quantity * s.UnitCost AS CostUSD,
       s.Quantity * s.NetPrice * COALESCE(f.FreightDutyRate, 0) AS FreightDutyUSD
FROM (SELECT *, row_number() OVER (PARTITION BY OrderKey, LineNumber ORDER BY LoadBatch = 'initial load' DESC) AS rn FROM sales_raw) s
JOIN store st USING (StoreKey)
LEFT JOIN freight_rates f ON f.Country = st.Country AND f.Year = year(s.OrderDate)
WHERE s.rn = 1;

-- Exchange rates. ECB: currency per 1 EUR, monthly average (PUBLIC DATA). Contoso: synthetic daily USD -> EUR (sample data).
CREATE OR REPLACE TABLE fx_ecb AS
SELECT CAST(month || '-01' AS DATE) AS MonthStart, currency AS Currency, per_eur AS PerEUR
FROM read_csv_auto('data/public/ecb_fx_monthly.csv');
CREATE OR REPLACE TABLE fx_contoso AS
SELECT CAST(Date AS DATE) AS Date, CAST(Exchange AS DOUBLE) AS UsdToEur FROM 'data/raw/landing/currencyexchange.parquet'
WHERE FromCurrency = 'USD' AND ToCurrency = 'EUR' AND Date BETWEEN DATE '2023-01-01' AND DATE '2025-12-31';

CREATE OR REPLACE TABLE budget AS
SELECT Version, CAST(VersionDate AS DATE) AS VersionDate, CAST(MonthStart AS DATE) AS MonthStart, Country, Category, BudgetUSD
FROM read_csv_auto('data/sim/budget_2025.csv');

-- Working days 2025 per country: Monday-Friday minus national public holidays (date.nager.at, PUBLIC DATA).
CREATE OR REPLACE TABLE working_days AS
WITH d AS (SELECT CAST(x AS DATE) AS Date FROM range(DATE '2025-01-01', DATE '2026-01-01', INTERVAL 1 DAY) t(x)),
c AS (SELECT DISTINCT Country FROM store WHERE NOT IsOnline),
h AS (SELECT country AS Country, CAST(date AS DATE) AS Date FROM read_csv_auto('data/public/holidays_2025.csv'))
SELECT c.Country, date_trunc('month', d.Date)::DATE AS MonthStart,
       COUNT(*) FILTER (WHERE isodow(d.Date) <= 5 AND h.Date IS NULL) AS WorkingDays
FROM c CROSS JOIN d LEFT JOIN h ON h.Country = c.Country AND h.Date = d.Date
GROUP BY ALL;

CREATE OR REPLACE TABLE benchmark AS
SELECT geo AS Geo, CAST(month || '-01' AS DATE) AS MonthStart, index_2021_100 AS Index2021
FROM read_csv_auto('data/public/eurostat_g474.csv');

CREATE OR REPLACE TABLE dates AS
SELECT CAST(Date AS DATE) AS Date, Year, MonthNumber, MonthShort, YearMonthShort AS YearMonth, YearMonthNumber,
       date_trunc('month', Date)::DATE AS MonthStart, Quarter, DayofWeekShort AS Weekday, DayofWeekNumber, WorkingDay
FROM 'data/raw/landing/date.parquet' WHERE Date BETWEEN DATE '2024-01-01' AND DATE '2025-12-31';

-- Power BI model files (relative folder data/model/; the PBIP DataFolder parameter points here).
COPY (SELECT * FROM sales WHERE OrderDate >= DATE '2024-01-01' ORDER BY OrderDate, OrderKey, LineNumber)
  TO 'data/model/Sales.parquet' (FORMAT parquet, COMPRESSION zstd);
COPY (SELECT OrderKey, LineNumber, CAST(OrderDate AS DATE) AS OrderDate, CustomerKey, StoreKey, ProductKey, Quantity, CurrencyCode,
             Quantity * NetPrice AS SalesUSD, Quantity * UnitCost AS CostUSD, LoadBatch
      FROM sales_raw WHERE LoadBatch <> 'initial load') TO 'data/model/SalesReload.parquet' (FORMAT parquet, COMPRESSION zstd);
COPY customer TO 'data/model/Customer.parquet' (FORMAT parquet, COMPRESSION zstd);
COPY customer_v1 TO 'data/model/CustomerLegacy.parquet' (FORMAT parquet, COMPRESSION zstd);
COPY store TO 'data/model/Store.parquet' (FORMAT parquet);
COPY product TO 'data/model/Product.parquet' (FORMAT parquet, COMPRESSION zstd);
COPY dates TO 'data/model/Date.parquet' (FORMAT parquet);
COPY (SELECT * FROM fx_ecb WHERE MonthStart >= DATE '2024-01-01') TO 'data/model/FxEcb.parquet' (FORMAT parquet);
COPY (SELECT * FROM fx_contoso WHERE Date >= DATE '2024-01-01') TO 'data/model/FxContoso.parquet' (FORMAT parquet);
COPY budget TO 'data/model/Budget.parquet' (FORMAT parquet);
COPY working_days TO 'data/model/WorkingDays.parquet' (FORMAT parquet);
COPY benchmark TO 'data/model/Benchmark.parquet' (FORMAT parquet);
