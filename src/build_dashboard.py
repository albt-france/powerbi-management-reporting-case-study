"""Build site/dashboard/index.html (5 tabs, self-contained) with dash_kit: the fallback for readers without Power BI,
with the same numbers as the v2 report (all read from data/output/). Run: python src/build_dashboard.py
"""
from __future__ import annotations

import json

import pandas as pd

from common import OUT, SIM, TITLE, key_numbers
from dash_kit import build


def rec(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", date_format="iso"))


K = key_numbers()
R = pd.read_csv(OUT / "reference_values.csv")
SAMPLE = '<span class="tag mix">PUBLIC SAMPLE DATA (synthetic) + SIMULATED</span>'
SIMT = '<span class="tag sim">SIMULATED</span>'
PUB = '<span class="tag pub">PUBLIC DATA</span>'
PUBS = '<span class="tag pub">PUBLIC DATA + PUBLIC SAMPLE DATA</span>'


def card(title, tag, plot_id, note):
    return f'<div class="card"><h2>{title} {tag}</h2><div id="{plot_id}" class="plot"></div><p>{note}</p></div>'


def kpi(label, value, text, tag):
    return f'<div class="card"><h2>{label} {tag}</h2><div class="big">{value}</div><p>{text}</p></div>'


ctry = R[(R.kpi_id == "YOY") & (R.scope != "Total")].sort_values("value")
monthly = pd.read_csv(OUT / "budget_monthly.csv")
snap = pd.read_csv(OUT / "yoy_snapshot.csv")
sps = pd.read_csv(OUT / "sales_per_store.csv")
dc = pd.read_csv(OUT / "double_count.csv")
dc = dc[~dc.Country.isin(["Sum of rows", "Grand total"])]
simp = pd.read_csv(OUT / "simpson.csv")
fxm = pd.read_csv(OUT / "fx_impact_month.csv")
fxc = pd.read_csv(OUT / "fx_impact_country.csv")
rates = pd.read_csv(OUT / "fx_rates.csv")
req = pd.read_csv(SIM / "requests.csv")
val = pd.read_csv(OUT / "validation.csv")
tests = pd.read_csv(OUT / "tests.csv")
bench = pd.read_csv(OUT.parent / "public" / "eurostat_g474.csv")

req_rows = "".join(f"<tr><td>{r.RequestID}</td><td>{r.RequesterRole}</td><td>{r.Need}</td><td>{r.Priority}</td><td>{r.DeadlineAsked}</td>"
                   f"<td>{r.TurnaroundHours:.1f} h</td><td>{r.HoursSpent:.1f} h</td><td>{'on time' if r.OnTime else 'late'}</td></tr>" for r in req.itertuples())
test_rows = "".join(f"<tr><td>{t.test}</td><td>{'pass' if t.passed else 'FAIL'}</td><td>{t.detail}</td></tr>" for t in tests.itertuples())
vt = val[val.scope == "Total"]
val_rows = "".join(f"<tr><td>{r.kpi_id}</td><td>{r.kpi}</td><td>{r.sql_value:,.4f}</td><td>{r.pandas_value:,.4f}</td><td>{r.status}</td><td>pending</td></tr>" for r in vt.itertuples())

tabs = [
    ("Executive summary", '<div class="kpis">'
     + kpi("Net sales 2025", K["sales_2025"], f"YoY {K['yoy']} (same days as 2024)", SAMPLE)
     + kpi("Like-for-like growth", K["lfl"], f"{K['comp_stores']} comparable stores", SAMPLE)
     + kpi("Actual vs budget B0", K["var_b0"], f"RF1 would show {K['var_rf1']} (not a target)", SIMT)
     + kpi("FX rule impact", K["kpi4"], "EUR sales, ECB monthly rates vs former rule", PUBS) + "</div>"
     + '<div class="grid">' + card("YoY % by store country, 2025", SAMPLE, "p_ctry", "Online is the web channel. Contoso is synthetic: no market conclusion.")
     + card("Actual vs budget B0 by month, 2025 (USD m)", SIMT, "p_bud0", "Budget B0 frozen on 2024-12-15 (SIMULATED).") + "</div>"),
    ("Before / after", '<div class="grid">'
     + card("E1 · November YoY at the 18 Nov refresh", SAMPLE, "p_e1", f"v1 compared 1-18 Nov 2025 with all of Nov 2024: {K['yoy_nov_v1']}; v2 same days: {K['yoy_nov_v2']}.")
     + card("E5 · Sales per store by country, 2025 (USD m)", SAMPLE, "p_e5", f"v1 divides by closed stores too: {K['per_store_v1']} vs {K['per_store_v2']} (v2, comparable scope).")
     + card("E6 · Variance by month: v1 (vs RF1) vs v2 (vs B0)", SIMT, "p_e6", "RF1 was rebuilt in July from H1 actuals: its H1 variance is ~0 by construction.")
     + card("E7 · Sales by customer country, 2025 (USD m)", SAMPLE, "p_e7", f"v1 counts 2,500 customers twice (2 CRM versions): rows exceed the total by {K['e7_excess']}.")
     + card("E4 · Management gross margin % by country, 2024 vs 2025", SAMPLE, "p_e4", f"Every country falls, the total rises ({K['simpson_total']}): the mix moves away from Online.")
     + "</div>"),
    ("FX impact", '<div class="grid">'
     + card("Impact of the ECB rule by month, 2025", PUBS, "p_fxm", "EUR sales at ECB monthly average / EUR sales at Contoso synthetic daily rates - 1.")
     + card("Impact by store country, 2025", PUBS, "p_fxc", "Same rule for every country; differences come from the monthly sales pattern.")
     + card("The two rate series: EUR per 1 USD", PUBS, "p_rates", "ECB = 1 / (USD per EUR). Contoso rates are synthetic and are never presented as real.")
     + "</div>"),
    ("Request log", f'<div class="card"><h2>12 requests, {K["kpi2"]} on time, {K["hours"]} spent {SIMT}</h2>'
     '<div id="p_req" class="plot"></div>'
     '<table><tr><th>ID</th><th>Requester (role)</th><th>Need</th><th>Priority</th><th>Deadline asked</th><th>Turnaround</th><th>Time spent</th><th>Status</th></tr>'
     f"{req_rows}</table></div>"),
    ("Validation", '<div class="grid">'
     + f'<div class="card"><h2>Measures: SQL vs pandas ({K["kpi3"]}), Power BI pending {SAMPLE}</h2><table><tr><th>KPI</th><th>Definition</th>'
       f'<th>SQL</th><th>pandas</th><th>Status</th><th>Power BI</th></tr>{val_rows}</table></div>'
     + f'<div class="card"><h2>Automated checks ({K["tests"]}) {SAMPLE}</h2><table><tr><th>Check</th><th>Result</th><th>Detail</th></tr>{test_rows}</table></div>'
     + card("External benchmark: Eurostat ICT retail volume (2021 = 100)", PUB, "p_bench", "NACE G47.4, seasonally and calendar adjusted. Context only: never compared with synthetic sales.")
     + "</div>"),
]

data = {
    "ctry": rec(ctry[["scope", "value"]]), "bud": rec(monthly), "snap": rec(snap), "sps": rec(sps), "dc": rec(dc), "simp": rec(simp),
    "fxm": rec(fxm), "fxc": rec(fxc), "rates": rec(rates), "req": rec(req[["RequestID", "HoursSpent", "TurnaroundHours"]]), "bench": rec(bench),
}
js = r"""
const m = d => d.slice(0, 7);
P('p_ctry', [{type:'bar', orientation:'h', y:D.ctry.map(r=>r.scope), x:D.ctry.map(r=>r.value*100), marker:{color:D.ctry.map(r=>r.value<0?C.bad:C.a)},
  text:D.ctry.map(r=>fmt(r.value*100,1)+' %'), textposition:'outside', cliponaxis:false}],
  {xaxis:{title:'YoY %', range:[Math.min(...D.ctry.map(r=>r.value*100))-8, Math.max(...D.ctry.map(r=>r.value*100))+8]}, margin:{l:70,r:40,t:10,b:45}});
P('p_bud0', [{type:'bar', name:'Actual', x:D.bud.map(r=>m(r.MonthStart)), y:D.bud.map(r=>r.actual/1e6), marker:{color:C.a}},
  {type:'bar', name:'Budget B0', x:D.bud.map(r=>m(r.MonthStart)), y:D.bud.map(r=>r.b0/1e6), marker:{color:C.grey}}], {yaxis:{title:'USD m'}});
P('p_e1', [{type:'bar', name:'v1 (full prior month)', x:D.snap.map(r=>m(r.MonthStart)), y:D.snap.map(r=>r.yoy_v1*100), marker:{color:C.bad}},
  {type:'bar', name:'v2 (same days)', x:D.snap.map(r=>m(r.MonthStart)), y:D.snap.map(r=>r.yoy_v2*100), marker:{color:C.a}}], {yaxis:{title:'YoY %'}});
P('p_e5', [{type:'bar', name:'v1 (all stores)', x:D.sps.map(r=>r.Country), y:D.sps.map(r=>r.v1_per_store/1e6), marker:{color:C.grey}},
  {type:'bar', name:'v2 (comparable)', x:D.sps.map(r=>r.Country), y:D.sps.map(r=>r.v2_per_store/1e6), marker:{color:C.a}}], {yaxis:{title:'USD m per store'}});
P('p_e6', [{type:'scatter', mode:'lines+markers', name:'v1: vs RF1', x:D.bud.map(r=>m(r.MonthStart)), y:D.bud.map(r=>r.var_rf1*100), line:{color:C.grey}},
  {type:'scatter', mode:'lines+markers', name:'v2: vs B0', x:D.bud.map(r=>m(r.MonthStart)), y:D.bud.map(r=>r.var_b0*100), line:{color:C.a}}], {yaxis:{title:'variance %'}});
P('p_e7', [{type:'bar', name:'v1 (2 versions)', x:D.dc.map(r=>r.Country), y:D.dc.map(r=>r.sales_v1/1e6), marker:{color:C.bad}},
  {type:'bar', name:'v2 (1 version)', x:D.dc.map(r=>r.Country), y:D.dc.map(r=>r.sales_v2/1e6), marker:{color:C.a}}], {yaxis:{title:'USD m'}});
const s24 = D.simp.filter(r=>r.Year==2024), s25 = D.simp.filter(r=>r.Year==2025);
P('p_e4', [{type:'bar', name:'2024', x:s24.map(r=>r.Country), y:s24.map(r=>r.mgm_pct*100), marker:{color:C.grey}},
  {type:'bar', name:'2025', x:s25.map(r=>r.Country), y:s25.map(r=>r.mgm_pct*100), marker:{color:C.a}, text:s25.map(r=>fmt(r.mgm_pct*100,2)), textposition:'outside'}],
  {yaxis:{title:'mgmt gross margin %', range:[38, 54]}});
P('p_fxm', [{type:'bar', x:D.fxm.map(r=>m(r.MonthStart)), y:D.fxm.map(r=>r.impact_pct*100), marker:{color:D.fxm.map(r=>r.impact_pct<0?C.bad:C.a)},
  text:D.fxm.map(r=>fmt(r.impact_pct*100,1)), textposition:'outside'}], {yaxis:{title:'impact %'}});
P('p_fxc', [{type:'bar', orientation:'h', y:D.fxc.map(r=>r.Country), x:D.fxc.map(r=>r.impact_pct*100), marker:{color:C.bad},
  text:D.fxc.map(r=>fmt(r.impact_pct*100,2)+' %'), textposition:'outside', cliponaxis:false}], {xaxis:{title:'impact %', range:[-6.5, 0]}, margin:{l:70,r:50,t:10,b:45}});
P('p_rates', [{type:'scatter', mode:'lines', name:'Contoso (synthetic)', x:D.rates.map(r=>m(r.MonthStart)), y:D.rates.map(r=>r.contoso_usd_eur), line:{color:C.grey}},
  {type:'scatter', mode:'lines', name:'ECB', x:D.rates.map(r=>m(r.MonthStart)), y:D.rates.map(r=>r.ecb_usd_eur), line:{color:C.a}}], {yaxis:{title:'EUR per USD'}});
P('p_req', [{type:'bar', name:'Time spent (h)', x:D.req.map(r=>r.RequestID), y:D.req.map(r=>r.HoursSpent), marker:{color:C.a}},
  {type:'bar', name:'Turnaround (h)', x:D.req.map(r=>r.RequestID), y:D.req.map(r=>r.TurnaroundHours), marker:{color:C.grey}}], {yaxis:{title:'hours'}});
const geos = [...new Set(D.bench.map(r=>r.geo))];
P('p_bench', geos.map((g,i)=>({type:'scatter', mode:'lines', name:g, x:D.bench.filter(r=>r.geo==g).map(r=>r.month), y:D.bench.filter(r=>r.geo==g).map(r=>r.index_2021_100),
  line:{color:[C.a, C.grey, C.org][i]}})), {yaxis:{title:'index, 2021 = 100'}});
"""
build(TITLE, "Companion to the case study: Contoso public sample data (synthetic, MIT), ECB and Eurostat public data, and a SIMULATED "
      "assignment (inherited report, budget, requests). Labelled on every view; same numbers as the Power BI v2 report.", tabs, data, js)
