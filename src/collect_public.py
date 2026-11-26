"""Collect the three small public sources (polite: 1 request/second per host, cached in data/raw/http/).
  * ECB reference rates, monthly averages, USD/GBP/CAD/AUD per 1 EUR, 2016-01 to 2025-12  -> data/public/ecb_fx_monthly.csv
  * Eurostat sts_trtu_m, retail sales volume of ICT equipment (NACE G47.4), EU27_2020/DE/FR -> data/public/eurostat_g474.csv
  * Public holidays 2025 (date.nager.at) for the countries of the Contoso stores                 -> data/public/holidays_2025.csv
Run: python src/collect_public.py
"""
from __future__ import annotations

import io
import json
import sys

import pandas as pd

from common import PUBLIC, polite_get

sys.stdout.reconfigure(encoding="utf-8")
PUBLIC.mkdir(parents=True, exist_ok=True)

# --- ECB (rates are "currency per 1 EUR"; UNIT_MULT = 0)
ecb_url = ("https://data-api.ecb.europa.eu/service/data/EXR/M.USD+GBP+CAD+AUD.EUR.SP00.A"
           "?format=csvdata&startPeriod=2016-01&endPeriod=2025-12")
ecb = pd.read_csv(io.BytesIO(polite_get(ecb_url)))
assert set(ecb["UNIT_MULT"].unique()) == {0}, "unexpected unit multiplier"
ecb = ecb.rename(columns={"TIME_PERIOD": "month", "CURRENCY": "currency", "OBS_VALUE": "per_eur"})[["month", "currency", "per_eur"]]
ecb.to_csv(PUBLIC / "ecb_fx_monthly.csv", index=False)
print("ECB", ecb.shape, ecb["month"].min(), ecb["month"].max())

# --- Eurostat (JSON-stat: value index = position in the id x size grid; last month differs by country)
eu_url = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_trtu_m?geo=EU27_2020&geo=FR&geo=DE"
          "&nace_r2=G474&s_adj=SCA&unit=I21&indic_bt=VOL_SLS&sinceTimePeriod=2023-01")
js = json.loads(polite_get(eu_url))
dims, size = js["id"], js["size"]
geo_idx = js["dimension"]["geo"]["category"]["index"]
time_idx = js["dimension"]["time"]["category"]["index"]
rows = []
for g, gi in geo_idx.items():
    for t, ti in time_idx.items():
        pos = {"geo": gi, "time": ti}
        flat = 0
        for d, s in zip(dims, size):
            flat = flat * s + pos.get(d, 0)
        v = js["value"].get(str(flat))
        if v is not None:  # a month listed in `time` may have no value
            rows.append({"geo": g, "month": t, "index_2021_100": v})
eu = pd.DataFrame(rows).sort_values(["geo", "month"])
eu.to_csv(PUBLIC / "eurostat_g474.csv", index=False)
print("Eurostat", eu.shape, eu.groupby("geo")["month"].max().to_dict())

# --- Public holidays 2025 (national ones: `global` = True)
hol = []
for cc in ["DE", "FR", "IT", "NL", "GB", "US", "CA", "AU"]:
    for h in json.loads(polite_get(f"https://date.nager.at/api/v3/PublicHolidays/2025/{cc}")):
        if h.get("global"):
            hol.append({"country": cc, "date": h["date"], "name": h["name"]})
hol = pd.DataFrame(hol).drop_duplicates(["country", "date"])
hol.to_csv(PUBLIC / "holidays_2025.csv", index=False)
print("holidays", hol.shape, hol.groupby("country").size().to_dict())
