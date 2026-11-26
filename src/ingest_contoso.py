"""Download (once) and extract Contoso Data Generator V2 'parquet-1m' (MIT, sql-bi), then write a landing copy
WITHOUT personal columns: the fictional personal columns of the customer table never leave data/raw/contoso.
Run: python src/ingest_contoso.py   (needs 7-Zip: C:\\Program Files\\7-Zip\\7z.exe)
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import duckdb
import requests

from common import RAW, USER_AGENT

sys.stdout.reconfigure(encoding="utf-8")
URL = "https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/download/ready-to-use-data/parquet-1m.7z"
SEVENZIP = r"C:\Program Files\7-Zip\7z.exe"
ARCHIVE, SRC, LAND = RAW / "parquet-1m.7z", RAW / "contoso", RAW / "landing"

# Kept customer columns: a whitelist (no personal columns, no coordinates)
CUSTOMER_KEEP = "CustomerKey, GeoAreaKey, Continent, Country, CountryFull, State, Gender"
AGE_BAND = """CASE WHEN Age < 25 THEN '18-24' WHEN Age < 35 THEN '25-34' WHEN Age < 45 THEN '35-44'
                   WHEN Age < 55 THEN '45-54' WHEN Age < 65 THEN '55-64' ELSE '65+' END AS AgeBand"""

if not ARCHIVE.exists():
    RAW.mkdir(parents=True, exist_ok=True)
    with requests.get(URL, headers={"User-Agent": USER_AGENT}, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(ARCHIVE, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
if not (SRC / "sales.parquet").exists():
    subprocess.run([SEVENZIP, "x", "-y", f"-o{SRC}", str(ARCHIVE)], check=True, stdout=subprocess.DEVNULL)

LAND.mkdir(parents=True, exist_ok=True)
con = duckdb.connect()
p = lambda t: (SRC / f"{t}.parquet").as_posix()  # noqa: E731
o = lambda t: (LAND / f"{t}.parquet").as_posix()  # noqa: E731
con.execute(f"COPY (SELECT {CUSTOMER_KEEP}, {AGE_BAND} FROM '{p('customer')}') TO '{o('customer')}' (FORMAT parquet)")
con.execute(f"""COPY (SELECT OrderKey, LineNumber, OrderDate, CustomerKey, StoreKey, ProductKey, Quantity, NetPrice, UnitCost,
                CurrencyCode, ExchangeRate FROM '{p('sales')}' WHERE OrderDate >= DATE '2023-01-01')
                TO '{o('sales')}' (FORMAT parquet)""")
for t in ["product", "store", "date", "currencyexchange"]:
    con.execute(f"COPY (SELECT * FROM '{p(t)}') TO '{o(t)}' (FORMAT parquet)")
for t in ["customer", "sales", "product", "store", "date", "currencyexchange"]:
    print(t, con.execute(f"SELECT COUNT(*) FROM '{o(t)}'").fetchone()[0])
