-- 03_fx_impact.sql (E3) : changing the EUR conversion rule from Contoso synthetic daily rates (v1) to ECB monthly
-- averages (v2) is a DEFINITION change, not a bug fix: measure its impact by month and country before release.
CREATE OR REPLACE TABLE out_fx_impact AS
SELECT date_trunc('month', OrderDate)::DATE AS MonthStart, Country,
       SUM(SalesEUR_Contoso) AS eur_contoso, SUM(SalesEUR_ECB) AS eur_ecb, SUM(SalesEUR_ECB) / SUM(SalesEUR_Contoso) - 1 AS impact_pct
FROM s_eur WHERE Year = 2025 GROUP BY ALL ORDER BY 1, 2;

CREATE OR REPLACE TABLE out_fx_impact_country AS
SELECT Country, SUM(eur_contoso) AS eur_contoso, SUM(eur_ecb) AS eur_ecb, SUM(eur_ecb) / SUM(eur_contoso) - 1 AS impact_pct
FROM out_fx_impact GROUP BY 1 ORDER BY impact_pct;

CREATE OR REPLACE TABLE out_fx_impact_month AS
SELECT MonthStart, SUM(eur_contoso) AS eur_contoso, SUM(eur_ecb) AS eur_ecb, SUM(eur_ecb) / SUM(eur_contoso) - 1 AS impact_pct
FROM out_fx_impact GROUP BY 1 ORDER BY 1;

-- The two rate series side by side (EUR per 1 USD): Contoso monthly mean of its daily rate vs ECB 1 / (USD per EUR).
CREATE OR REPLACE TABLE out_fx_rates AS
SELECT c.MonthStart, c.contoso_usd_eur, 1 / e.PerEUR AS ecb_usd_eur, c.contoso_usd_eur * e.PerEUR - 1 AS gap_pct
FROM (SELECT date_trunc('month', Date)::DATE AS MonthStart, AVG(UsdToEur) AS contoso_usd_eur FROM fx_contoso GROUP BY 1) c
JOIN fx_ecb e ON e.MonthStart = c.MonthStart AND e.Currency = 'USD' ORDER BY 1;
