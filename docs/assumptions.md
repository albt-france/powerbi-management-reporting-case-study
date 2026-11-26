# Assumptions

| # | Assumption | Why | Effect if wrong |
|---|---|---|---|
| H1 | Contoso V2 "1M" data is used as a stand-in for a client's sales data. It is synthetic and says nothing about a real market. | Public, licensed (MIT), realistic star schema | None on the method; every number is about a fictional company |
| H2 | Reference year 2025, compared with 2024. The model keeps 2024-2025 sales; the SQL keeps 2023-2025. | Budget base and YoY need two years | Older years can be added to `data/model/` |
| H3 | All amounts in USD (`NetPrice` is in USD in Contoso). EUR only through an explicit rate. | Summing local-currency amounts is meaningless | - |
| H4 | The online store is a channel, reported as "Online" next to store countries, outside the comparable scope. | It has no country and no opening/closing | LFL would include it otherwise |
| H5 | Comparable scope = physical store open on 2024-01-01 and still open on 2025-12-31. | Common like-for-like rule | Another rule (e.g. 12 months open) changes the store count |
| H6 | ECB monthly average of the USD reference rate is the EUR rule; rates are quoted in USD per 1 EUR. | Official, public, monthly | A daily or closing-rate rule changes the impact |
| H7 | Working days = Monday-Friday minus national public holidays of 2025 (date.nager.at, `global` holidays only). | Regional holidays differ inside a country | Small differences by region |
| H8 | SIMULATED: budget B0 (frozen 2024-12-15, hypothetical growth about +6 %), re-forecast RF1 (2025-07-15), freight & duty rates, CRM reload, October reload, closure of store S023 on 2025-03-14, 12 requests. | To reproduce the situations of a reporting team | They are labelled SIMULATED on every visual |
| H9 | The v1 report is SIMULATED: a small inherited project with realistic defects. It does not describe any real client's report. | The job is to take over existing reports | - |
| H10 | The Eurostat index is context only and is never compared with Contoso sales. | Synthetic vs real data | - |
