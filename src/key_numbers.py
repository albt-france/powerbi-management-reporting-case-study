"""Compute every headline number ONCE and write data/output/key_numbers.json (read by the PDF, dashboard and docs;
README copies the same strings). Run after src/run_sql.py and src/validate_measures.py."""
from __future__ import annotations

import pandas as pd

from common import OUT, SIM, save_key_numbers

R = pd.read_csv(OUT / "reference_values.csv")
T = R[R.scope == "Total"].set_index("kpi_id")["value"]
tests = pd.read_csv(OUT / "tests.csv")
val = pd.read_csv(OUT / "validation.csv")
req = pd.read_csv(SIM / "requests.csv")
sd = pd.read_csv(OUT / "simpson_delta.csv").set_index("Country")["delta_pts"]
dc = pd.read_csv(OUT / "double_count.csv").set_index("Country")
dup = pd.read_csv(OUT / "duplicates.csv")
diff = pd.read_csv(OUT.parent.parent / "docs" / "impact_assessments" / "measure_diff.csv")
events = tests[tests.test.str.match(r"^E\d")]

pct = lambda x, d=1: f"{x * 100:+.{d}f} %".replace("+-", "-")  # noqa: E731
save_key_numbers({
    "kpi1": f"{int(events.passed.sum())} / {len(events)}",                      # planted defects found, fixed, tested
    "kpi2": f"{int(req.OnTime.sum())} / {len(req)}",                            # requests delivered on time
    "kpi3": f"{int((val.status == 'PASS').sum())} / {len(val)}",                # reference values matched twice
    "kpi4": pct(T["FX_IMPACT"], 2),                                             # impact of the ECB rule on 2025 EUR sales
    "tests": f"{int(tests.passed.sum())} / {len(tests)}",
    "measures_added": f"{int((diff.change == 'added').sum())}",
    "sales_2025": f"USD {T['SALES'] / 1e6:,.1f} m",
    "yoy": pct(T["YOY"]),
    "lfl": pct(T["LFL"]),
    "comp_stores": f"{int(T['COMP_STORES'])}",
    "var_b0": pct(T["VAR_B0"]),
    "var_rf1": pct(T["VAR_RF1"]),
    "yoy_nov_v1": pct(T["YOY_NOV18_V1"]),
    "yoy_nov_v2": pct(T["YOY_NOV18_V2"]),
    "dupes": f"{int(dup.duplicate_lines.sum()):,}",
    "simpson_total": f"{sd['Total'] * 100:+.2f} pt",
    "e7_excess": pct(dc.loc["Sum of rows", "inflation_pct"], 2),
    "per_store_v1": f"USD {T['SALES_PER_STORE_V1'] / 1e6:.2f} m",
    "per_store_v2": f"USD {T['SALES_PER_STORE'] / 1e6:.2f} m",
    "hours": f"{req.HoursSpent.sum():.0f} h",
})
print("key numbers saved")
