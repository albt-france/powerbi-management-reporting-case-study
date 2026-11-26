# Sources (all accessed on 26 Nov 2026)

| Source | URL | Licence / terms | Used for | Label |
|---|---|---|---|---|
| Contoso Data Generator V2, ready-to-use data, `parquet-1m.7z` (sql-bi) | https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/tag/ready-to-use-data | MIT | Sales, orders, products, stores, customers (personal columns dropped), dates, synthetic exchange rates | PUBLIC SAMPLE DATA (synthetic) |
| ECB Data Portal, EXR, monthly average reference rates USD, GBP, CAD, AUD per EUR, 2016-01 to 2025-12 | https://data-api.ecb.europa.eu/service/data/EXR/M.USD+GBP+CAD+AUD.EUR.SP00.A | ECB statistics, reuse with source quoted | EUR rule (E3), impact analysis | PUBLIC DATA |
| Eurostat `sts_trtu_m`, retail trade volume, NACE G47.4 (ICT equipment), EU27_2020, DE, FR, 2021 = 100, seasonally and calendar adjusted | https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_trtu_m | Eurostat, CC BY 4.0 | External benchmark card (R09) | PUBLIC DATA |
| Nager.Date public holidays 2025 (DE, FR, IT, NL, GB, US, CA, AU) | https://date.nager.at/api/v3/PublicHolidays/2025/DE | MIT (open-source API) | Working days by country (R05) | PUBLIC DATA |
| Job advert (unnamed client, through an IT consulting firm), published 26 Nov 2026 | not reproduced | - | The 8 missions the study answers | - |

Notes
- The last Eurostat month differs by country (EU27_2020 and DE: 2026-09; FR: 2026-08).
- Contoso exchange rates are synthetic and extend to 2026-12-31: they are never presented as real rates.
- Collection: one request per second at most, each file downloaded once and cached; neutral User-Agent.
