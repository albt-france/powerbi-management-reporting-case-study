"""Matplotlib charts for the PDF and README (docs/img/*.png, 200 dpi), bank-forecasting reference style.
Every number is read from data/output/; each image carries its data label in the top-right corner.
When Power BI screenshots are not available, these charts are "rebuilt from the same measures" (same SQL reference values).
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from common import OUT, PUBLIC, ROOT, SIM, key_numbers  # noqa: E402

IMG = ROOT / "docs" / "img"
BLUE, GREY, RED, INK, MUTED, GRID, ORANGE, LIGHT = "#2A78D6", "#A3A19A", "#D03B3B", "#0B0B0B", "#52514E", "#E1E0D9", "#EB6834", "#C9DDF5"
plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white", "legend.frameon": False,
    "axes.titlesize": 11, "axes.titleweight": "semibold", "axes.titlecolor": INK, "axes.titlelocation": "left",
})
LABEL_COL = {"PUBLIC DATA": "#1C5CAB"}
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def save(fig, name: str, label: str, source: str) -> str:
    IMG.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0, 0.04, 1, 0.97))
    fig.text(0.995, 0.995, label, ha="right", va="top", fontsize=7.5, fontweight="bold", color=LABEL_COL.get(label, "#9A3B12"))
    fig.text(0.005, 0.005, source, ha="left", va="bottom", fontsize=7, color=MUTED)
    fig.savefig(IMG / f"{name}.png", dpi=200, metadata={"Software": None})
    plt.close(fig)
    return (IMG / f"{name}.png").as_uri()


def csv(name: str) -> pd.DataFrame:
    return pd.read_csv(OUT / f"{name}.csv")


SRC_C = "Source: Contoso V2 sample data (MIT) + simulated layer"


def e1(w=5.2, h=3.3):
    d = csv("yoy_snapshot")
    x = range(len(d))
    fig, ax = plt.subplots(figsize=(w, h))
    ax.bar([i - 0.2 for i in x], d.yoy_v1 * 100, 0.4, color=RED, label="v1: partial month vs full prior month")
    ax.bar([i + 0.2 for i in x], d.yoy_v2 * 100, 0.4, color=BLUE, label="v2: same days")
    n = len(d) - 1
    ax.annotate(f"{d.yoy_v1.iloc[n] * 100:.1f} %", (n - 0.2, d.yoy_v1.iloc[n] * 100), ha="center", va="top", fontsize=8.5, color=RED,
                xytext=(0, -3), textcoords="offset points")
    ax.annotate(f"{d.yoy_v2.iloc[n] * 100:+.1f} %", (n + 0.2, d.yoy_v2.iloc[n] * 100), ha="center", va="bottom", fontsize=8.5, color=BLUE,
                xytext=(0, 3), textcoords="offset points")
    ax.set_xticks(list(x), MON[: len(d)])
    ax.set_ylabel("YoY %")
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.legend(loc="lower left", fontsize=8)
    return save(fig, "e1_yoy_snapshot", "PUBLIC SAMPLE + SIMULATED", SRC_C + " · refresh of 18 Nov 2025 (simulated)")


def e7(w=5.2, h=3.3):
    d = csv("double_count")
    d = d[~d.Country.isin(["Sum of rows", "Grand total"])].sort_values("sales_v2")
    fig, ax = plt.subplots(figsize=(w, h))
    y = range(len(d))
    ax.barh([i + 0.2 for i in y], d.sales_v1 / 1e6, 0.4, color=RED, label="v1: 2 customer versions, both directions")
    ax.barh([i - 0.2 for i in y], d.sales_v2 / 1e6, 0.4, color=BLUE, label="v2: 1 version, single direction")
    for i, (a, p) in enumerate(zip(d.sales_v1 / 1e6, d.inflation_pct)):
        ax.text(a + 1, i + 0.2, f"+{p * 100:.1f} %", va="center", fontsize=8, color=RED)
    ax.set_yticks(list(y), d.Country)
    ax.set_xlabel("2025 net sales by customer country, USD m")
    ax.legend(loc="lower right", fontsize=8)
    return save(fig, "e7_double_count", "PUBLIC SAMPLE + SIMULATED", SRC_C)


def e5(w=5.2, h=3.0):
    d = csv("sales_per_store")
    x = range(len(d))
    fig, ax = plt.subplots(figsize=(w, h))
    ax.bar([i - 0.2 for i in x], d.v1_per_store / 1e6, 0.4, color=GREY, label="v1: all stores in the master (closed included)")
    ax.bar([i + 0.2 for i in x], d.v2_per_store / 1e6, 0.4, color=BLUE, label="v2: comparable stores")
    for i, (a, b) in enumerate(zip(d.v1_stores, d.v2_stores)):
        ax.text(i, 0.1, f"{b}/{a}", ha="center", fontsize=7.5, color="white")
    ax.set_xticks(list(x), d.Country)
    ax.set_ylabel("USD m per store, 2025")
    ax.set_ylim(0, max(d.v2_per_store.max(), d.v1_per_store.max()) / 1e6 * 1.4)
    ax.legend(loc="upper left", fontsize=8)
    return save(fig, "e5_sales_per_store", "PUBLIC SAMPLE + SIMULATED", SRC_C + " · bar labels: comparable / all stores")


def e6(w=5.2, h=3.0):
    d = csv("budget_monthly")
    x = range(len(d))
    fig, ax = plt.subplots(figsize=(w, h))
    ax.plot(x, d.var_rf1 * 100, color=GREY, marker="o", ms=3.5, label="v1: actual vs RF1 (built in July from H1)")
    ax.plot(x, d.var_b0 * 100, color=BLUE, marker="o", ms=3.5, label="v2: actual vs B0 (frozen 15 Dec 2024)")
    ax.axvspan(-0.4, 5.4, color=LIGHT, alpha=0.35, lw=0)
    ax.text(2.5, ax.get_ylim()[1] * 0.85, "H1: RF1 = actuals", ha="center", fontsize=8, color=MUTED)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xticks(list(x), MON)
    ax.set_ylabel("variance %")
    ax.legend(loc="lower right", fontsize=8)
    return save(fig, "e6_budget_versions", "SIMULATED", "Budgets SIMULATED; actuals: Contoso V2 sample data")


def requests(w=5.2, h=3.0):
    d = pd.read_csv(SIM / "requests.csv")
    fig, ax = plt.subplots(figsize=(w, h))
    x = range(len(d))
    ax.bar(x, d.TurnaroundHours, color=LIGHT, label="turnaround (received to delivered)")
    ax.bar(x, d.HoursSpent, 0.5, color=BLUE, label="time spent")
    for i, e in enumerate(d.Event.fillna("")):
        if e:
            ax.text(i, d.TurnaroundHours.iloc[i] + 2, e, ha="center", fontsize=7.5, color=MUTED)
    ax.set_xticks(list(x), d.RequestID, fontsize=8)
    ax.set_ylabel("hours")
    ax.legend(loc="upper right", fontsize=8)
    return save(fig, "requests", "SIMULATED", "12 simulated requests (roles only); labels = event found while answering")


def fx_month(w=5.2, h=3.3):
    d = csv("fx_impact_month")
    fig, ax = plt.subplots(figsize=(w, h))
    v = d.impact_pct * 100
    ax.bar(range(12), v, color=[BLUE if a >= 0 else RED for a in v])
    for i, a in enumerate(v):
        ax.text(i, a + (0.3 if a >= 0 else -0.3), f"{a:.1f}", ha="center", va="bottom" if a >= 0 else "top", fontsize=7.5)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xticks(range(12), MON)
    ax.set_ylabel("impact on EUR sales, %")
    ax.set_ylim(v.min() - 2, v.max() + 2)
    return save(fig, "fx_impact_month", "PUBLIC DATA", "ECB monthly average reference rates; Contoso synthetic rates; 2025 sales")


def fx_rates(w=5.2, h=3.3):
    d = csv("fx_rates")
    d["m"] = pd.to_datetime(d.MonthStart)
    fig, ax = plt.subplots(figsize=(w, h))
    ax.plot(d.m, d.ecb_usd_eur, color=BLUE, label="ECB (official)")
    ax.plot(d.m, d.contoso_usd_eur, color=GREY, label="Contoso (synthetic)")
    ax.set_ylabel("EUR per 1 USD, monthly")
    import matplotlib.dates as mdates  # noqa: PLC0415
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    ax.tick_params(axis="x", labelsize=8)
    ax.legend(loc="upper left", fontsize=8)
    return save(fig, "fx_rates", "PUBLIC DATA", "ECB Data Portal EXR (USD per EUR, inverted); Contoso V2 sample rates")


def simpson(w=5.2, h=3.3):
    d = csv("simpson")
    p = d.pivot(index="Country", columns="Year", values="mgm_pct") * 100
    order = [c for c in p.index if c != "Total"] + ["Total"]
    p = p.loc[order]
    fig, ax = plt.subplots(figsize=(w, h))
    for i, c in enumerate(p.index):
        col = INK if c == "Total" else BLUE
        ax.plot([i, i], [p.loc[c, 2024], p.loc[c, 2025]], color=GREY, lw=1)
        ax.scatter(i, p.loc[c, 2024], color=GREY, s=18, zorder=3)
        ax.scatter(i, p.loc[c, 2025], color=col if c == "Total" else RED, s=22, zorder=3)
        dlt = p.loc[c, 2025] - p.loc[c, 2024]
        ax.text(i, max(p.loc[c]) + 0.5, f"{dlt:+.2f}", ha="center", fontsize=7.5, color=INK if c == "Total" else RED)
    ax.set_xticks(range(len(p)), p.index, fontsize=8)
    ax.set_ylabel("mgmt gross margin %")
    ax.scatter([], [], color=GREY, s=18, label="2024")
    ax.scatter([], [], color=RED, s=22, label="2025 (each country lower)")
    ax.set_ylim(39.5, 53.5)
    ax.legend(loc="lower left", fontsize=8)
    return save(fig, "e4_simpson", "PUBLIC SAMPLE + SIMULATED", "Contoso V2 sample (MIT) + SIMULATED freight & duty rates · labels: change in pt")


def e2(w=5.2, h=3.0):
    b = csv("budget_monthly")
    dup = csv("duplicates")
    v1 = b.actual.copy()
    for r in dup.itertuples():
        v1[pd.to_datetime(b.MonthStart) == pd.to_datetime(r.MonthStart)] += r.duplicate_usd
    fig, ax = plt.subplots(figsize=(w, h))
    ax.plot(range(12), v1 / 1e6, color=RED, marker="o", ms=3.5, label="v1: reload appended as delivered")
    ax.plot(range(12), b.actual / 1e6, color=BLUE, marker="o", ms=3.5, label="v2: deduplicated on (OrderKey, LineNumber)")
    i = 9
    ax.annotate(f"+{(v1[i] - b.actual[i]) / 1e6:.1f} m (1,240 lines)", (i, v1[i] / 1e6), xytext=(-110, 12), textcoords="offset points",
                fontsize=8, color=RED, arrowprops={"arrowstyle": "-", "color": RED, "lw": 0.8})
    ax.set_xticks(range(12), MON)
    ax.set_ylabel("2025 net sales, USD m")
    ax.legend(loc="lower right", fontsize=8)
    return save(fig, "e2_duplicates", "PUBLIC SAMPLE + SIMULATED", SRC_C + " · reload of 3 Nov 2025 (simulated)")


def benchmark(w=5.2, h=3.0):
    d = pd.read_csv(PUBLIC / "eurostat_g474.csv")
    d["m"] = pd.to_datetime(d.month)
    fig, ax = plt.subplots(figsize=(w, h))
    for g, c in [("EU27_2020", BLUE), ("DE", GREY), ("FR", ORANGE)]:
        x = d[d.geo == g]
        ax.plot(x.m, x.index_2021_100, color=c, lw=1.6)
        ax.text(x.m.iloc[-1], x.index_2021_100.iloc[-1], f" {g.replace('_2020', '')} {x.index_2021_100.iloc[-1]:.1f} ({x.month.iloc[-1]})", fontsize=7.5, color=c, va="center")
    ax.set_ylabel("volume index, 2021 = 100")
    ax.set_xlim(d.m.min(), d.m.max() + pd.Timedelta(days=420))
    import matplotlib.dates as mdates  # noqa: PLC0415
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    return save(fig, "eurostat_benchmark", "PUBLIC DATA", "Eurostat sts_trtu_m, NACE G47.4, seasonally & calendar adjusted")


def executive_summary():
    """README picture: the v2 executive summary page, rebuilt from the same measures (no Power BI screenshot)."""
    K = key_numbers()
    r = csv("reference_values")
    c = r[(r.kpi_id == "YOY") & (r.scope != "Total")].sort_values("value")
    b = csv("budget_monthly")
    fig = plt.figure(figsize=(12, 6.2), facecolor="#F4F4F2")
    fig.text(0.02, 0.95, f"2025: net sales {K['yoy']} on 2024, but like-for-like stores {K['lfl']}: the online channel drives the fall",
             fontsize=14, fontweight="bold", color=INK)
    fig.text(0.02, 0.905, "Executive summary, report v2 · rebuilt from the same measures (SQL reference values) · USD · same days · budget = frozen B0",
             fontsize=9.5, color=MUTED)
    tiles = [("NET SALES 2025", K["sales_2025"]), ("YOY (SAME DAYS)", K["yoy"]), ("LIKE-FOR-LIKE", K["lfl"]), ("VS BUDGET B0", K["var_b0"])]
    for i, (lab, val) in enumerate(tiles):
        ax = fig.add_axes([0.02 + i * 0.245, 0.68, 0.23, 0.19], facecolor="white")
        ax.set_xticks([]), ax.set_yticks([]), ax.grid(False)
        for s in ax.spines.values():
            s.set_visible(True), s.set_color(GRID)
        ax.text(0.06, 0.72, lab, fontsize=9, color=MUTED, fontweight="bold", transform=ax.transAxes)
        ax.text(0.06, 0.22, val, fontsize=22, fontweight="bold", color=INK, transform=ax.transAxes)
    ax1 = fig.add_axes([0.08, 0.1, 0.38, 0.5])
    ax1.barh(c.scope, c.value * 100, color=[RED if v < 0 else BLUE for v in c.value])
    for i, v in enumerate(c.value * 100):
        ax1.text(v + (0.6 if v >= 0 else -0.6), i, f"{v:+.1f} %", va="center", ha="left" if v >= 0 else "right", fontsize=8)
    ax1.set_title("YoY % by store country (Online = web channel)")
    ax1.set_xlim(min(c.value * 100) - 8, max(c.value * 100) + 8)
    ax2 = fig.add_axes([0.56, 0.1, 0.42, 0.5])
    ax2.bar([i - 0.2 for i in range(12)], b.actual / 1e6, 0.4, color=BLUE, label="Actual")
    ax2.bar([i + 0.2 for i in range(12)], b.b0 / 1e6, 0.4, color=GREY, label="Budget B0")
    ax2.set_xticks(range(12), MON, fontsize=8)
    ax2.set_title("Actual vs budget B0 by month (USD m)")
    ax2.legend(loc="upper right", fontsize=8)
    fig.text(0.995, 0.99, "PUBLIC SAMPLE DATA (synthetic) + SIMULATED", ha="right", va="top", fontsize=8, fontweight="bold", color="#9A3B12")
    fig.text(0.02, 0.015, "Independent case study based on public data · not affiliated with or endorsed by any client or recruiter",
             fontsize=7.5, color=MUTED)
    IMG.mkdir(parents=True, exist_ok=True)
    fig.savefig(IMG / "v2_executive_summary_rebuilt.png", dpi=150, metadata={"Software": None}, facecolor=fig.get_facecolor())
    plt.close(fig)


def build_all() -> dict[str, str]:
    out = {f.__name__: f() for f in [e1, e7, e5, e6, requests, fx_month, fx_rates, simpson, e2, benchmark]}
    executive_summary()
    return out


if __name__ == "__main__":
    print(len(build_all()), "charts in docs/img/")
