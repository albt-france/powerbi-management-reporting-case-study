# KPI dictionary (model v2)

Every measure of `powerbi/ManagementReporting.SemanticModel` (`_Measures`), with its business definition, DAX, grain, exceptions, owner (role) and the 2025 reference value computed in SQL (`data/output/reference_values.csv`).

Grain: all measures work at any level of Date, Store, Product and Customer unless an exception is stated. Filters: none hidden.

## Sales USD
- **Definition:** Net sales in USD (Quantity x NetPrice; NetPrice is in USD in Contoso). Duplicates removed upstream.
- **DAX:** `SUM ( Sales[SalesUSD] )`
- **Format:** `$#,0` · **folder:** 1 Sales · **owner:** Head of Retail Operations
- **Exceptions:** none
- **Reference value 2025 (SQL):** USD 297,950,390 (`SALES`)

## Cost USD
- **Definition:** Product cost in USD (Quantity x UnitCost).
- **DAX:** `SUM ( Sales[CostUSD] )`
- **Format:** `$#,0` · **folder:** 1 Sales · **owner:** Head of Retail Operations
- **Exceptions:** none
- **Reference value 2025 (SQL):** -

## Freight & Duty USD
- **Definition:** SIMULATED freight and duty cost (rate by store country and year).
- **DAX:** `SUM ( Sales[FreightDutyUSD] )`
- **Format:** `$#,0` · **folder:** 1 Sales · **owner:** Head of Retail Operations
- **Exceptions:** uses SIMULATED inputs
- **Reference value 2025 (SQL):** -

## Gross Margin USD
- **Definition:** Product gross margin = net sales - product cost.
- **DAX:** `[Sales USD] - [Cost USD]`
- **Format:** `$#,0` · **folder:** 2 Margin · **owner:** FP&A analyst
- **Exceptions:** none
- **Reference value 2025 (SQL):** -

## Gross Margin %
- **Definition:** Product gross margin as a share of net sales.
- **DAX:** `DIVIDE ( [Gross Margin USD], [Sales USD] )`
- **Format:** `0.0%` · **folder:** 2 Margin · **owner:** FP&A analyst
- **Exceptions:** none
- **Reference value 2025 (SQL):** 56.04 % (`GM_PCT`)

## Mgmt Gross Margin %
- **Definition:** Management gross margin: after SIMULATED freight and duty. Read it by country AND in total (mix effect).
- **DAX:** `DIVIDE ( [Sales USD] - [Cost USD] - [Freight & Duty USD], [Sales USD] )`
- **Format:** `0.00%` · **folder:** 2 Margin · **owner:** FP&A analyst
- **Exceptions:** uses SIMULATED inputs
- **Reference value 2025 (SQL):** 45.11 % (`MGM_PCT`)

## Mgmt Gross Margin % PY
- **Definition:** Management gross margin %, same days of the prior year.
- **DAX:** `CALCULATE ( [Mgmt Gross Margin %], CALCULATETABLE ( DATEADD ( 'Date'[Date], -1, YEAR ), 'Date'[DateWithSales] = TRUE ) )`
- **Format:** `0.00%` · **folder:** 2 Margin · **owner:** FP&A analyst
- **Exceptions:** none
- **Reference value 2025 (SQL):** 44.85 % (`MGM_PCT_PY`)

## Orders
- **Definition:** Number of distinct orders.
- **DAX:** `DISTINCTCOUNT ( Sales[OrderKey] )`
- **Format:** `#,0` · **folder:** 1 Sales · **owner:** Head of Retail Operations
- **Exceptions:** none
- **Reference value 2025 (SQL):** 160,719 (`ORDERS`)

## Average Order Value
- **Definition:** Net sales per order.
- **DAX:** `DIVIDE ( [Sales USD], [Orders] )`
- **Format:** `$#,0` · **folder:** 1 Sales · **owner:** Head of Retail Operations
- **Exceptions:** none
- **Reference value 2025 (SQL):** USD 1,854 (`AOV`)

## Sales PY
- **Definition:** Net sales on the same days one year earlier, limited to dates that have sales (no partial-month bias).
- **DAX:** `CALCULATE ( [Sales USD], CALCULATETABLE ( DATEADD ( 'Date'[Date], -1, YEAR ), 'Date'[DateWithSales] = TRUE ) )`
- **Format:** `$#,0` · **folder:** 3 Time · **owner:** FP&A analyst
- **Exceptions:** none
- **Reference value 2025 (SQL):** USD 325,037,485 (`SALES_PY`)

## Sales YoY %
- **Definition:** Year-on-year growth, same days.
- **DAX:** `DIVIDE ( [Sales USD] - [Sales PY], [Sales PY] )`
- **Format:** `+0.0%;-0.0%;0.0%` · **folder:** 3 Time · **owner:** FP&A analyst
- **Exceptions:** none
- **Reference value 2025 (SQL):** -8.33 % (`YOY`)

## Sales YTD
- **Definition:** Year to date net sales.
- **DAX:** `CALCULATE ( [Sales USD], DATESYTD ( 'Date'[Date] ) )`
- **Format:** `$#,0` · **folder:** 3 Time · **owner:** FP&A analyst
- **Exceptions:** none
- **Reference value 2025 (SQL):** -

## Sales PY YTD
- **Definition:** Prior-year YTD, same days.
- **DAX:** `CALCULATE ( [Sales YTD], CALCULATETABLE ( DATEADD ( 'Date'[Date], -1, YEAR ), 'Date'[DateWithSales] = TRUE ) )`
- **Format:** `$#,0` · **folder:** 3 Time · **owner:** FP&A analyst
- **Exceptions:** none
- **Reference value 2025 (SQL):** -

## Comparable Sales
- **Definition:** Sales of stores open on 2024-01-01 and still open on 2025-12-31 (online excluded).
- **DAX:** `CALCULATE ( [Sales USD], Store[IsComparable] = TRUE )`
- **Format:** `$#,0` · **folder:** 4 Stores · **owner:** Head of Retail Operations
- **Exceptions:** none
- **Reference value 2025 (SQL):** -

## Comparable Sales PY
- **Definition:** Comparable sales, same days of the prior year.
- **DAX:** `CALCULATE ( [Comparable Sales], CALCULATETABLE ( DATEADD ( 'Date'[Date], -1, YEAR ), 'Date'[DateWithSales] = TRUE ) )`
- **Format:** `$#,0` · **folder:** 4 Stores · **owner:** Head of Retail Operations
- **Exceptions:** none
- **Reference value 2025 (SQL):** -

## LFL Growth %
- **Definition:** Like-for-like growth on the comparable scope.
- **DAX:** `DIVIDE ( [Comparable Sales] - [Comparable Sales PY], [Comparable Sales PY] )`
- **Format:** `+0.0%;-0.0%;0.0%` · **folder:** 4 Stores · **owner:** Head of Retail Operations
- **Exceptions:** none
- **Reference value 2025 (SQL):** +4.74 % (`LFL`)

## Comparable Stores
- **Definition:** Number of stores in the comparable scope.
- **DAX:** `CALCULATE ( COUNTROWS ( Store ), Store[IsComparable] = TRUE )`
- **Format:** `#,0` · **folder:** 4 Stores · **owner:** Head of Retail Operations
- **Exceptions:** none
- **Reference value 2025 (SQL):** 56 (`COMP_STORES`)

## Sales per Comparable Store
- **Definition:** Replaces v1 'Sales per Store' (which divided by closed stores too).
- **DAX:** `DIVIDE ( [Comparable Sales], [Comparable Stores] )`
- **Format:** `$#,0` · **folder:** 4 Stores · **owner:** Head of Retail Operations
- **Exceptions:** none
- **Reference value 2025 (SQL):** USD 2,345,997 (`SALES_PER_STORE`)

## Store Alert
- **Definition:** Alert only for comparable stores; a closed store is explained by its close date, not alerted.
- **DAX:** `IF ( SELECTEDVALUE ( Store[IsComparable] ) = TRUE && [Sales YoY %] < -0.5, "Check" )`
- **Format:** `None` · **folder:** 4 Stores · **owner:** Head of Retail Operations
- **Exceptions:** none
- **Reference value 2025 (SQL):** -

## Working Days
- **Definition:** Monday-Friday minus national public holidays (2025, date.nager.at).
- **DAX:** `CALCULATE ( SUM ( WorkingDays[WorkingDays] ), TREATAS ( VALUES ( Store[Country] ), WorkingDays[Country] ), TREATAS ( VALUES ( 'Date'[MonthStart] ), WorkingDays[MonthStart] ) )`
- **Format:** `#,0` · **folder:** 4 Stores · **owner:** Head of Retail Operations
- **Exceptions:** budget/working days exist by store country, category and month only (customer filters ignored)
- **Reference value 2025 (SQL):** -

## Sales per Working Day
- **Definition:** Store sales per working day, by country only (2025).
- **DAX:** `IF ( HASONEVALUE ( Store[Country] ), DIVIDE ( CALCULATE ( [Sales USD], Store[IsOnline] = FALSE ), [Working Days] ) )`
- **Format:** `$#,0` · **folder:** 4 Stores · **owner:** Head of Retail Operations
- **Exceptions:** blank unless one store country is selected
- **Reference value 2025 (SQL):** -

## Budget B0 USD
- **Definition:** Budget frozen on 2024-12-15 (SIMULATED). The reference for performance.
- **DAX:** `CALCULATE ( SUM ( Budget[BudgetUSD] ), Budget[Version] = "B0", TREATAS ( VALUES ( Store[Country] ), Budget[Country] ), TREATAS ( VALUES ( Product[Category] ), Budget[Category] ), TREATAS ( VALUES ( 'Date'[MonthStart] ), Budget[MonthStart] ) )`
- **Format:** `$#,0` · **folder:** 5 Budget · **owner:** Finance Director
- **Exceptions:** budget/working days exist by store country, category and month only (customer filters ignored); uses SIMULATED inputs
- **Reference value 2025 (SQL):** USD 348,240,486 (`BUDGET_B0`)

## Budget RF1 USD
- **Definition:** Re-forecast of 2025-07-15 (SIMULATED), built from H1 actuals: shown apart, never as the target.
- **DAX:** `CALCULATE ( SUM ( Budget[BudgetUSD] ), Budget[Version] = "RF1", TREATAS ( VALUES ( Store[Country] ), Budget[Country] ), TREATAS ( VALUES ( Product[Category] ), Budget[Category] ), TREATAS ( VALUES ( 'Date'[MonthStart] ), Budget[MonthStart] ) )`
- **Format:** `$#,0` · **folder:** 5 Budget · **owner:** Finance Director
- **Exceptions:** budget/working days exist by store country, category and month only (customer filters ignored); uses SIMULATED inputs
- **Reference value 2025 (SQL):** USD 273,542,384 (`BUDGET_RF1`)

## Var vs B0 %
- **Definition:** Actual vs frozen budget.
- **DAX:** `DIVIDE ( [Sales USD] - [Budget B0 USD], [Budget B0 USD] )`
- **Format:** `+0.0%;-0.0%;0.0%` · **folder:** 5 Budget · **owner:** Finance Director
- **Exceptions:** none
- **Reference value 2025 (SQL):** -14.44 % (`VAR_B0`)

## Var vs RF1 %
- **Definition:** Actual vs re-forecast (information only).
- **DAX:** `DIVIDE ( [Sales USD] - [Budget RF1 USD], [Budget RF1 USD] )`
- **Format:** `+0.0%;-0.0%;0.0%` · **folder:** 5 Budget · **owner:** Finance Director
- **Exceptions:** none
- **Reference value 2025 (SQL):** +8.92 % (`VAR_RF1`)

## Sales EUR (ECB)
- **Definition:** USD converted at the ECB monthly average reference rate (USD per EUR). Rule approved by the requester.
- **DAX:** `SUMX ( VALUES ( 'Date'[MonthStart] ), DIVIDE ( [Sales USD], LOOKUPVALUE ( FxEcb[PerEUR], FxEcb[MonthStart], 'Date'[MonthStart], FxEcb[Currency], "USD" ) ) )`
- **Format:** `€#,0` · **folder:** 6 FX · **owner:** Group controller
- **Exceptions:** none
- **Reference value 2025 (SQL):** EUR 264,706,192 (`SALES_EUR_ECB`)

## Sales EUR (Contoso rates)
- **Definition:** Former v1 rule: synthetic daily Contoso rate. Kept only to measure the impact of the change.
- **DAX:** `SUMX ( VALUES ( 'Date'[Date] ), [Sales USD] * LOOKUPVALUE ( FxContoso[UsdToEur], FxContoso[Date], 'Date'[Date] ) )`
- **Format:** `€#,0` · **folder:** 6 FX · **owner:** Group controller
- **Exceptions:** none
- **Reference value 2025 (SQL):** EUR 277,323,810 (`SALES_EUR_CONTOSO`)

## FX Rule Impact %
- **Definition:** Impact of the ECB rule vs the former rule.
- **DAX:** `DIVIDE ( [Sales EUR (ECB)] - [Sales EUR (Contoso rates)], [Sales EUR (Contoso rates)] )`
- **Format:** `+0.00%;-0.00%;0.00%` · **folder:** 6 FX · **owner:** Group controller
- **Exceptions:** none
- **Reference value 2025 (SQL):** -4.55 % (`FX_IMPACT`)

## Eurostat Index
- **Definition:** Eurostat retail sales volume, ICT equipment (NACE G47.4), 2021 = 100, seasonally and calendar adjusted. PUBLIC DATA.
- **DAX:** `AVERAGE ( Benchmark[Index2021] )`
- **Format:** `0.0` · **folder:** 7 Benchmark · **owner:** Head of Strategy
- **Exceptions:** none
- **Reference value 2025 (SQL):** -

## Checks Passed
- **Definition:** Automated SQL tests passed (data/output/tests.csv).
- **DAX:** `CALCULATE ( COUNTROWS ( Checks ), Checks[passed] = TRUE )`
- **Format:** `#,0` · **folder:** 8 Quality · **owner:** Reporting team lead
- **Exceptions:** none
- **Reference value 2025 (SQL):** -

## Checks Total
- **Definition:** Automated SQL tests run.
- **DAX:** `COUNTROWS ( Checks )`
- **Format:** `#,0` · **folder:** 8 Quality · **owner:** Reporting team lead
- **Exceptions:** none
- **Reference value 2025 (SQL):** -
