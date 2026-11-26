"""Generate the two Power BI projects (PBIP: TMDL semantic model + PBIR report), same layout as a project saved by
Power BI Desktop in developer mode:
  powerbi/LegacyReport.pbip        v1, the inherited report, deliberately flawed (see docs/takeover_audit.md)
  powerbi/ManagementReporting.pbip v2, star schema, explicit documented measures, 6 standard pages, powerbi/theme.json
Both read data/model/*.parquet through the DataFolder parameter (Power Query has no relative paths: set it to
<your clone>\\data\\ once, in Transform data > Manage parameters). Run: python tools/build_pbip.py
"""
from __future__ import annotations

import json
import re
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PBI = ROOT / "powerbi"
NS = uuid.UUID("6f1c2a52-0d0e-4c55-9a51-2b7f3c1d9e10")
DATA_FOLDER = r"C:\case-study-powerbi-reporting\data" + "\\"
BASE_THEME = PBI / "themes" / "Fluent2-CY26SU10.json"  # Power BI Desktop base theme (as saved by Desktop in PBIR projects)
FOOT = "Independent case study based on public data · not affiliated with or endorsed by any client or recruiter"


def uid(*p: str) -> str:
    return str(uuid.uuid5(NS, "/".join(p)))


def q(name: str) -> str:
    return name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) else "'" + name.replace("'", "''") + "'"


# ============================================================ TMDL
TYPES = {"date": "dateTime", "int": "int64", "num": "double", "text": "string", "bool": "boolean"}
M_TYPES = {"date": "type date", "int": "Int64.Type", "num": "type number", "text": "type text", "bool": "type logical"}


def tmdl_table(model: str, name: str, cols: list[tuple], source: str | None = None, measures: list[tuple] = (),
               calc_cols: list[tuple] = (), extra: str = "", data_category: str | None = None, hidden: bool = False) -> str:
    """cols: (name, kind, props dict); measures: (name, expr, fmt, folder, description); calc_cols: (name, expr, kind, props)."""
    t = [f"table {q(name)}", f"\tlineageTag: {uid(model, name)}"]
    if data_category:
        t.append(f"\tdataCategory: {data_category}")
    if hidden:
        t.append("\tisHidden")
    t.append("")
    for m_name, expr, fmt, folder, desc in measures:
        if desc:
            t.append(f"\t/// {desc}")
        t += [f"\tmeasure {q(m_name)} = {expr}"]
        if fmt:
            t.append(f"\t\tformatString: {fmt}")
        if folder:
            t.append(f"\t\tdisplayFolder: {folder}")
        t += [f"\t\tlineageTag: {uid(model, name, m_name)}", ""]

    def col_props(kind: str, p: dict) -> list[str]:
        out = [f"\t\tdataType: {TYPES[kind]}"]
        if p.get("hidden"):
            out.append("\t\tisHidden")
        if p.get("key"):
            out.append("\t\tisKey")
        if p.get("fmt") or kind == "date":
            out.append(f"\t\tformatString: {p.get('fmt', 'dd mmm yyyy')}")
        out.append(f"\t\tsummarizeBy: {p.get('summarize', 'none')}")
        return out

    for c_name, kind, p in cols:
        t += [f"\tcolumn {q(c_name)}"] + col_props(kind, p)[:1] + col_props(kind, p)[1:] + [
            f"\t\tlineageTag: {uid(model, name, c_name)}", f"\t\tsourceColumn: {c_name}"]
        if p.get("sort"):
            t.append(f"\t\tsortByColumn: {q(p['sort'])}")
        if kind == "date":
            t += ["", "\t\tannotation UnderlyingDateTimeDataType = Date"]
        t.append("")
    for c_name, expr, kind, p in calc_cols:
        t += [f"\tcolumn {q(c_name)} = {expr}"] + col_props(kind, p) + [f"\t\tlineageTag: {uid(model, name, c_name)}", ""]
    t.append(extra if extra else "")
    if source is not None:
        t += [f"\tpartition {q(name)} = m", "\t\tmode: import", "\t\tsource ="]
        t += ["\t\t\t\t" + line for line in source.strip().splitlines()]
        t.append("")
    return "\n".join(t) + "\n"


def m_parquet(file: str, cols: list[tuple], append: str | None = None) -> str:
    typed = ", ".join(f'{{"{c}", {M_TYPES[k]}}}' for c, k, _ in cols)
    keep = ", ".join(f'"{c}"' for c, _, _ in cols)
    lines = ["let", f'\tSource = Parquet.Document(File.Contents(DataFolder & "model\\{file}")),']
    if append:  # v1: the October reload is appended as delivered, duplicates included
        lines += [f'\tReload = Parquet.Document(File.Contents(DataFolder & "model\\{append}")),',
                  "\tCombined = Table.Combine({Source, Reload}),", f"\tKept = Table.SelectColumns(Combined, {{{keep}}}),"]
    else:
        lines.append(f"\tKept = Table.SelectColumns(Source, {{{keep}}}),")
    lines += [f"\tTyped = Table.TransformColumnTypes(Kept, {{{typed}}})", "in", "\tTyped"]
    return "\n".join(lines)


def write_model(model: str, tables: dict[str, str], rels: list[dict], time_intel_auto: bool) -> None:
    sm = PBI / f"{model}.SemanticModel"
    if sm.exists():
        shutil.rmtree(sm)
    (sm / "definition" / "tables").mkdir(parents=True)
    (sm / ".platform").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": model}, "config": {"version": "2.0", "logicalId": uid(model, "sm")}}, indent=2), encoding="utf-8")
    (sm / "definition.pbism").write_text(json.dumps({"version": "4.2", "settings": {}}, indent=2), encoding="utf-8")
    d = sm / "definition"
    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1606\n", encoding="utf-8")
    order = json.dumps(list(tables) + ["DataFolder"])
    (d / "model.tmdl").write_text(
        "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n"
        + ("\tdiscourageImplicitMeasures\n" if not time_intel_auto else "")
        + "\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
        + "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
        + f"annotation PBI_QueryOrder = {order}\n\n" + "".join(f"ref table {q(t)}\n" for t in tables), encoding="utf-8")
    (d / "expressions.tmdl").write_text(
        f'expression DataFolder = "{DATA_FOLDER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {uid(model, 'DataFolder')}\n\n\tannotation PBI_ResultType = Text\n", encoding="utf-8")
    for t, body in tables.items():
        (d / "tables" / f"{t}.tmdl").write_text(body, encoding="utf-8")
    rl = []
    for r in rels:
        rl.append(f"relationship {uid(model, r['from'], r['to'])}")
        if r.get("both"):
            rl.append("\tcrossFilteringBehavior: bothDirections")
        if r.get("m2m"):
            rl += ["\tfromCardinality: many", "\ttoCardinality: many"]
        rl += [f"\tfromColumn: {r['from']}", f"\ttoColumn: {r['to']}", ""]
    (d / "relationships.tmdl").write_text("\n".join(rl), encoding="utf-8")


# ============================================================ PBIR
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
LIT = lambda v: {"expr": {"Literal": {"Value": v}}}  # noqa: E731


def fld(ref: str) -> tuple[dict, str, str]:
    """'M:Measure' | 'Table.Column' | 'SUM:Table.Column' -> (field, queryRef, nativeQueryRef)."""
    if ref.startswith("M:"):
        m = ref[2:]
        return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": m}}, f"_Measures.{m}", m
    if ref.startswith("SUM:"):
        t, c = ref[4:].split(".", 1)
        return ({"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, "Function": 0}},
                f"Sum({t}.{c})", f"Sum of {c}")
    t, c = ref.split(".", 1)
    return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, f"{t}.{c}", c


def visual(name: str, vtype: str, pos: tuple, roles: dict | None = None, title: str | None = None, objects: dict | None = None,
           text: list | None = None, filters: list | None = None, alt: str | None = None) -> dict:
    x, y, w, h = pos
    z = 1000 + len(name)
    v: dict = {"$schema": f"{SCHEMA}/visualContainer/2.4.0/schema.json", "name": name,
               "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": int(y * 10 + x)}, "visual": {"visualType": vtype}}
    if roles:
        qs = {}
        for role, refs in roles.items():
            pr = []
            for r in refs:
                label = None
                if "|" in r:
                    r, label = r.split("|", 1)
                f, qr, nq = fld(r)
                p = {"field": f, "queryRef": qr, "nativeQueryRef": nq}
                if label:
                    p["displayName"] = label
                pr.append(p)
            qs[role] = {"projections": pr}
        v["visual"]["query"] = {"queryState": qs}
        v["visual"]["drillFilterOtherVisuals"] = True
    if text is not None:  # textbox: list of (text, size_pt, color, bold)
        paras = [{"textRuns": [{"value": s, "textStyle": {"fontSize": f"{sz}pt", "color": col, **({"fontWeight": "bold"} if b else {})}}]}
                 for s, sz, col, b in text]
        v["visual"]["objects"] = {"general": [{"properties": {"paragraphs": paras}}]}
        v["visual"]["visualContainerObjects"] = {"background": [{"properties": {"show": LIT("false")}}],
                                                 "border": [{"properties": {"show": LIT("false")}}]}
        return v
    if objects:
        v["visual"]["objects"] = objects
    vco = {}
    if title is not None:
        vco["title"] = [{"properties": {"show": LIT("true"), "text": LIT("'" + title.replace("'", "''") + "'")}}]
    if alt:
        vco["general"] = [{"properties": {"altText": LIT("'" + alt.replace("'", "''") + "'")}}]
    if vco:
        v["visual"]["visualContainerObjects"] = vco
    if filters:
        v["filterConfig"] = {"filters": filters}
    return v


def year_filter(entity: str, column: str, year: int, fname: str = "yearFilter") -> dict:
    return {"name": fname, "type": "Categorical",
            "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
            "filter": {"Version": 2, "From": [{"Name": "d", "Entity": entity, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": column}}],
                                                       "Values": [[{"Literal": {"Value": f"{year}L"}}]]}}}]}}


def write_report(model: str, theme_name: str | None, pages: list[dict]) -> None:
    rp = PBI / f"{model}.Report"
    if rp.exists():
        shutil.rmtree(rp)
    (rp / "definition" / "pages").mkdir(parents=True)
    (rp / ".platform").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": model}, "config": {"version": "2.0", "logicalId": uid(model, "rp")}}, indent=2), encoding="utf-8")
    (rp / "definition.pbir").write_text(json.dumps({"version": "4.0", "datasetReference": {"byPath": {"path": f"../{model}.SemanticModel"}}}, indent=2), encoding="utf-8")
    d = rp / "definition"
    (d / "version.json").write_text(json.dumps({"$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"}, indent=2), encoding="utf-8")
    imp = {"visual": "2.14.0", "report": "3.4.0", "page": "2.3.1"}
    tc = {"baseTheme": {"name": "Fluent2-CY26SU10", "reportVersionAtImport": imp, "type": "SharedResources"}}
    pk = [{"name": "SharedResources", "type": "SharedResources",
           "items": [{"name": "Fluent2-CY26SU10", "path": "BaseThemes/Fluent2-CY26SU10.json", "type": "BaseTheme"}]}]
    (rp / "StaticResources" / "SharedResources" / "BaseThemes").mkdir(parents=True)
    shutil.copy(BASE_THEME, rp / "StaticResources" / "SharedResources" / "BaseThemes" / BASE_THEME.name)
    if theme_name:
        tc["customTheme"] = {"name": theme_name, "reportVersionAtImport": imp, "type": "RegisteredResources"}
        pk.append({"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": theme_name, "path": theme_name, "type": "CustomTheme"}]})
        (rp / "StaticResources" / "RegisteredResources").mkdir(parents=True)
        shutil.copy(PBI / "theme.json", rp / "StaticResources" / "RegisteredResources" / theme_name)
    (d / "report.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/report/3.3.0/schema.json", "themeCollection": tc, "resourcePackages": pk,
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized", "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}}, indent=2), encoding="utf-8")
    ids = []
    for i, pg in enumerate(pages):
        pid = uid(model, "page", str(i)).replace("-", "")[:20]
        ids.append(pid)
        pd_ = d / "pages" / pid
        (pd_ / "visuals").mkdir(parents=True)
        pj = {"$schema": f"{SCHEMA}/page/2.1.0/schema.json", "name": pid, "displayName": pg["name"], "displayOption": "FitToPage",
              "height": 720, "width": 1280}
        if pg.get("filters"):
            pj["filterConfig"] = {"filters": pg["filters"]}
        (pd_ / "page.json").write_text(json.dumps(pj, indent=2, ensure_ascii=False), encoding="utf-8")
        for v in pg["visuals"]:
            (pd_ / "visuals" / v["name"]).mkdir()
            (pd_ / "visuals" / v["name"] / "visual.json").write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding="utf-8")
    (d / "pages" / "pages.json").write_text(json.dumps({"$schema": f"{SCHEMA}/pagesMetadata/1.1.0/schema.json", "pageOrder": ids,
                                                        "activePageName": ids[0]}, indent=2), encoding="utf-8")
    (PBI / f"{model}.pbip").write_text(json.dumps({"version": "1.0", "artifacts": [{"report": {"path": f"{model}.Report"}}],
                                                   "settings": {"enableAutoRecovery": True}}, indent=2), encoding="utf-8")


# ============================================================ shared column lists
C_SALES = [("OrderKey", "int", {"hidden": True}), ("LineNumber", "int", {"hidden": True}), ("OrderDate", "date", {}),
           ("CustomerKey", "int", {"hidden": True}), ("StoreKey", "int", {"hidden": True}), ("ProductKey", "int", {"hidden": True}),
           ("Quantity", "int", {"fmt": "#,0"}), ("CurrencyCode", "text", {}), ("SalesUSD", "num", {"fmt": "$#,0"}),
           ("CostUSD", "num", {"fmt": "$#,0"})]
C_STORE = [("StoreKey", "int", {"hidden": True}), ("StoreCode", "text", {}), ("Country", "text", {}), ("CountryName", "text", {}),
           ("State", "text", {}), ("OpenDate", "date", {}), ("CloseDate", "date", {}), ("Status", "text", {}),
           ("SquareMeters", "num", {"fmt": "#,0"}), ("IsOnline", "bool", {})]
C_PRODUCT = [("ProductKey", "int", {"hidden": True}), ("ProductName", "text", {}), ("Brand", "text", {}), ("Manufacturer", "text", {}),
             ("Category", "text", {}), ("Subcategory", "text", {}), ("Cost", "num", {"fmt": "$#,0.00"}), ("Price", "num", {"fmt": "$#,0.00"})]
C_CUST = [("CustomerKey", "int", {"hidden": True}), ("GeoAreaKey", "int", {"hidden": True}), ("Continent", "text", {}), ("Country", "text", {}),
          ("CountryFull", "text", {}), ("State", "text", {}), ("Gender", "text", {}), ("AgeBand", "text", {}), ("VersionDate", "date", {})]
C_BUDGET = [("Version", "text", {}), ("VersionDate", "date", {}), ("MonthStart", "date", {}), ("Country", "text", {}),
            ("Category", "text", {}), ("BudgetUSD", "num", {"fmt": "$#,0"})]
C_FXC = [("Date", "date", {}), ("UsdToEur", "num", {"fmt": "0.0000"})]


# ============================================================ v1: the inherited report
def build_legacy() -> None:
    M = "LegacyReport"
    cal_src = """let
	Dates = List.Dates(#date(2024, 1, 1), 731, #duration(1, 0, 0, 0)),
	T = Table.FromList(Dates, Splitter.SplitByNothing(), type table [Date = date]),
	Y = Table.AddColumn(T, "Year", each Date.Year([Date]), Int64.Type),
	Mo = Table.AddColumn(Y, "Month", each Date.ToText([Date], "MMMM", "en-US"), type text)
in
	Mo"""
    measures = [
        ("YoY %", "VAR cur = SUM ( Sales[SalesUSD] ) VAR py = CALCULATE ( SUM ( Sales[SalesUSD] ), PARALLELPERIOD ( Calendar[Date], -12, MONTH ) ) RETURN DIVIDE ( cur - py, py )", "0.0%", None, None),
        ("Sales per Store", "DIVIDE ( SUM ( Sales[SalesUSD] ), CALCULATE ( COUNTROWS ( Store ), Store[IsOnline] = FALSE ) )", "#,0.00", None, None),
        ("Budget Var %", "DIVIDE ( SUM ( Sales[SalesUSD] ) - CALCULATE ( SUM ( Budget[BudgetUSD] ), Budget[Version] = \"RF1\" ), CALCULATE ( SUM ( Budget[BudgetUSD] ), Budget[Version] = \"RF1\" ) )", "0%", None, None),
        ("Sales EUR", "SUMX ( Sales, Sales[SalesUSD] * LOOKUPVALUE ( FxContoso[UsdToEur], FxContoso[Date], Sales[OrderDate] ) )", "#,0", None, None),
        ("Sales EUR (old)", "SUM ( Sales[SalesUSD] ) * 0.915", "0.00", None, None),
        ("Store Alert", "IF ( DIVIDE ( CALCULATE ( SUM ( Sales[SalesUSD] ), Calendar[Date] >= DATE ( 2025, 10, 1 ) ), CALCULATE ( SUM ( Sales[SalesUSD] ), Calendar[Date] >= DATE ( 2024, 10, 1 ), Calendar[Date] <= DATE ( 2024, 12, 31 ) ) ) < 0.5, \"ALERT\" )", None, None, None),
    ]
    tables = {
        "Sales": tmdl_table(M, "Sales", [(c, k, {kk: vv for kk, vv in p.items() if kk != "hidden"}) for c, k, p in C_SALES],
                            m_parquet("Sales.parquet", C_SALES, append="SalesReload.parquet"), measures=measures),
        "Calendar": tmdl_table(M, "Calendar", [("Date", "date", {}), ("Year", "int", {"summarize": "sum"}), ("Month", "text", {})], cal_src),
        "Customer": tmdl_table(M, "Customer", C_CUST, m_parquet("CustomerLegacy.parquet", C_CUST)),
        "Store": tmdl_table(M, "Store", C_STORE, m_parquet("Store.parquet", C_STORE)),
        "Product": tmdl_table(M, "Product", C_PRODUCT, m_parquet("Product.parquet", C_PRODUCT)),
        "Budget": tmdl_table(M, "Budget", C_BUDGET, m_parquet("Budget.parquet", C_BUDGET)),
        "FxContoso": tmdl_table(M, "FxContoso", C_FXC, m_parquet("FxContoso.parquet", C_FXC)),
    }
    rels = [{"from": "Sales.OrderDate", "to": "Calendar.Date"}, {"from": "Sales.StoreKey", "to": "Store.StoreKey"},
            {"from": "Sales.ProductKey", "to": "Product.ProductKey"},
            {"from": "Sales.CustomerKey", "to": "Customer.CustomerKey", "both": True, "m2m": True}]
    write_model(M, tables, rels, time_intel_auto=True)

    mm = lambda n: f"Sales.{n}"  # noqa: E731  (v1 measures live in the Sales table)
    def vm(ref):  # v1 measure reference in the Sales table
        return {"Measure": {"Expression": {"SourceRef": {"Entity": "Sales"}}, "Property": ref}}
    p1 = [
        visual("title", "textbox", (20, 10, 600, 40), text=[("Sales Dashboard", 20, "#000000", True)]),
        visual("totalSales", "card", (20, 70, 250, 110), {"Values": ["SUM:Sales.SalesUSD"]}),
        visual("yoy", "card", (290, 70, 250, 110), {"Values": ["M:YoY %"]}),
        visual("perStore", "card", (560, 70, 250, 110), {"Values": ["M:Sales per Store"]}, title="Avg"),
        visual("budgetVar", "card", (830, 70, 250, 110), {"Values": ["M:Budget Var %"]}, title="Budget"),
        visual("salesEur", "card", (1100, 70, 160, 110), {"Values": ["M:Sales EUR"]}),
        visual("chart1", "clusteredColumnChart", (20, 200, 760, 480), {"Category": ["Calendar.Month"], "Y": ["M:YoY %"]}, title="Chart 1"),
        visual("yearSlicer", "slicer", (800, 200, 200, 120), {"Values": ["Calendar.Year"]}),
    ]
    p2 = [
        visual("title", "textbox", (20, 10, 600, 40), text=[("Details", 16, "#333333", False)]),
        visual("matrix", "pivotTable", (20, 60, 820, 400), {"Rows": ["Product.Category"], "Columns": ["Customer.Country"], "Values": ["SUM:Sales.SalesUSD"]}),
        visual("salesEurOld", "card", (860, 60, 400, 110), {"Values": ["M:Sales EUR (old)"]}, title="Sales EUR"),
        visual("stores", "tableEx", (860, 190, 400, 490), {"Values": ["Store.StoreCode", "Store.Country", "SUM:Sales.SalesUSD", "M:Store Alert"]}),
        visual("countrySales", "clusteredBarChart", (20, 480, 820, 200), {"Category": ["Store.Country"], "Y": ["M:Sales per Store"]}, title="Sales"),
    ]
    # v1 measures are in the Sales table, not in _Measures: patch the entity
    for v in p1 + p2:
        for role in v["visual"].get("query", {}).get("queryState", {}).values():
            for p in role["projections"]:
                if "Measure" in p["field"]:
                    p["field"] = vm(p["field"]["Measure"]["Property"])
                    p["queryRef"] = mm(p["field"]["Measure"]["Property"])
    write_report(M, None, [{"name": "Page 1", "visuals": p1}, {"name": "Page 2", "visuals": p2}])


# ============================================================ v2: the improved report
SAME_DAYS_PY = "CALCULATETABLE ( DATEADD ( 'Date'[Date], -1, YEAR ), 'Date'[DateWithSales] = TRUE )"
V2_MEASURES = [
    # name, DAX, format, folder, description
    ("Sales USD", "SUM ( Sales[SalesUSD] )", "$#,0", "1 Sales", "Net sales in USD (Quantity x NetPrice; NetPrice is in USD in Contoso). Duplicates removed upstream."),
    ("Cost USD", "SUM ( Sales[CostUSD] )", "$#,0", "1 Sales", "Product cost in USD (Quantity x UnitCost)."),
    ("Freight & Duty USD", "SUM ( Sales[FreightDutyUSD] )", "$#,0", "1 Sales", "SIMULATED freight and duty cost (rate by store country and year)."),
    ("Gross Margin USD", "[Sales USD] - [Cost USD]", "$#,0", "2 Margin", "Product gross margin = net sales - product cost."),
    ("Gross Margin %", "DIVIDE ( [Gross Margin USD], [Sales USD] )", "0.0%", "2 Margin", "Product gross margin as a share of net sales."),
    ("Mgmt Gross Margin %", "DIVIDE ( [Sales USD] - [Cost USD] - [Freight & Duty USD], [Sales USD] )", "0.00%", "2 Margin",
     "Management gross margin: after SIMULATED freight and duty. Read it by country AND in total (mix effect)."),
    ("Mgmt Gross Margin % PY", f"CALCULATE ( [Mgmt Gross Margin %], {SAME_DAYS_PY} )", "0.00%", "2 Margin", "Management gross margin %, same days of the prior year."),
    ("Orders", "DISTINCTCOUNT ( Sales[OrderKey] )", "#,0", "1 Sales", "Number of distinct orders."),
    ("Average Order Value", "DIVIDE ( [Sales USD], [Orders] )", "$#,0", "1 Sales", "Net sales per order."),
    ("Sales PY", f"CALCULATE ( [Sales USD], {SAME_DAYS_PY} )", "$#,0", "3 Time", "Net sales on the same days one year earlier, limited to dates that have sales (no partial-month bias)."),
    ("Sales YoY %", "DIVIDE ( [Sales USD] - [Sales PY], [Sales PY] )", "+0.0%;-0.0%;0.0%", "3 Time", "Year-on-year growth, same days."),
    ("Sales YTD", "CALCULATE ( [Sales USD], DATESYTD ( 'Date'[Date] ) )", "$#,0", "3 Time", "Year to date net sales."),
    ("Sales PY YTD", f"CALCULATE ( [Sales YTD], {SAME_DAYS_PY} )", "$#,0", "3 Time", "Prior-year YTD, same days."),
    ("Comparable Sales", "CALCULATE ( [Sales USD], Store[IsComparable] = TRUE )", "$#,0", "4 Stores", "Sales of stores open on 2024-01-01 and still open on 2025-12-31 (online excluded)."),
    ("Comparable Sales PY", f"CALCULATE ( [Comparable Sales], {SAME_DAYS_PY} )", "$#,0", "4 Stores", "Comparable sales, same days of the prior year."),
    ("LFL Growth %", "DIVIDE ( [Comparable Sales] - [Comparable Sales PY], [Comparable Sales PY] )", "+0.0%;-0.0%;0.0%", "4 Stores", "Like-for-like growth on the comparable scope."),
    ("Comparable Stores", "CALCULATE ( COUNTROWS ( Store ), Store[IsComparable] = TRUE )", "#,0", "4 Stores", "Number of stores in the comparable scope."),
    ("Sales per Comparable Store", "DIVIDE ( [Comparable Sales], [Comparable Stores] )", "$#,0", "4 Stores", "Replaces v1 'Sales per Store' (which divided by closed stores too)."),
    ("Store Alert", "IF ( SELECTEDVALUE ( Store[IsComparable] ) = TRUE && [Sales YoY %] < -0.5, \"Check\" )", None, "4 Stores", "Alert only for comparable stores; a closed store is explained by its close date, not alerted."),
    ("Working Days", "CALCULATE ( SUM ( WorkingDays[WorkingDays] ), TREATAS ( VALUES ( Store[Country] ), WorkingDays[Country] ), TREATAS ( VALUES ( 'Date'[MonthStart] ), WorkingDays[MonthStart] ) )", "#,0", "4 Stores", "Monday-Friday minus national public holidays (2025, date.nager.at)."),
    ("Sales per Working Day", "IF ( HASONEVALUE ( Store[Country] ), DIVIDE ( CALCULATE ( [Sales USD], Store[IsOnline] = FALSE ), [Working Days] ) )", "$#,0", "4 Stores", "Store sales per working day, by country only (2025)."),
    ("Budget B0 USD", "CALCULATE ( SUM ( Budget[BudgetUSD] ), Budget[Version] = \"B0\", TREATAS ( VALUES ( Store[Country] ), Budget[Country] ), TREATAS ( VALUES ( Product[Category] ), Budget[Category] ), TREATAS ( VALUES ( 'Date'[MonthStart] ), Budget[MonthStart] ) )", "$#,0", "5 Budget", "Budget frozen on 2024-12-15 (SIMULATED). The reference for performance."),
    ("Budget RF1 USD", "CALCULATE ( SUM ( Budget[BudgetUSD] ), Budget[Version] = \"RF1\", TREATAS ( VALUES ( Store[Country] ), Budget[Country] ), TREATAS ( VALUES ( Product[Category] ), Budget[Category] ), TREATAS ( VALUES ( 'Date'[MonthStart] ), Budget[MonthStart] ) )", "$#,0", "5 Budget", "Re-forecast of 2025-07-15 (SIMULATED), built from H1 actuals: shown apart, never as the target."),
    ("Var vs B0 %", "DIVIDE ( [Sales USD] - [Budget B0 USD], [Budget B0 USD] )", "+0.0%;-0.0%;0.0%", "5 Budget", "Actual vs frozen budget."),
    ("Var vs RF1 %", "DIVIDE ( [Sales USD] - [Budget RF1 USD], [Budget RF1 USD] )", "+0.0%;-0.0%;0.0%", "5 Budget", "Actual vs re-forecast (information only)."),
    ("Sales EUR (ECB)", "SUMX ( VALUES ( 'Date'[MonthStart] ), DIVIDE ( [Sales USD], LOOKUPVALUE ( FxEcb[PerEUR], FxEcb[MonthStart], 'Date'[MonthStart], FxEcb[Currency], \"USD\" ) ) )", "€#,0", "6 FX", "USD converted at the ECB monthly average reference rate (USD per EUR). Rule approved by the requester."),
    ("Sales EUR (Contoso rates)", "SUMX ( VALUES ( 'Date'[Date] ), [Sales USD] * LOOKUPVALUE ( FxContoso[UsdToEur], FxContoso[Date], 'Date'[Date] ) )", "€#,0", "6 FX", "Former v1 rule: synthetic daily Contoso rate. Kept only to measure the impact of the change."),
    ("FX Rule Impact %", "DIVIDE ( [Sales EUR (ECB)] - [Sales EUR (Contoso rates)], [Sales EUR (Contoso rates)] )", "+0.00%;-0.00%;0.00%", "6 FX", "Impact of the ECB rule vs the former rule."),
    ("Eurostat Index", "AVERAGE ( Benchmark[Index2021] )", "0.0", "7 Benchmark", "Eurostat retail sales volume, ICT equipment (NACE G47.4), 2021 = 100, seasonally and calendar adjusted. PUBLIC DATA."),
    ("Checks Passed", "CALCULATE ( COUNTROWS ( Checks ), Checks[passed] = TRUE )", "#,0", "8 Quality", "Automated SQL tests passed (data/output/tests.csv)."),
    ("Checks Total", "COUNTROWS ( Checks )", "#,0", "8 Quality", "Automated SQL tests run."),
]


def ref_values() -> dict:
    import pandas as pd  # noqa: PLC0415
    r = pd.read_csv(ROOT / "data/output/reference_values.csv")
    R = r[r.scope == "Total"].set_index("kpi_id")["value"].to_dict()
    sd = pd.read_csv(ROOT / "data/output/simpson_delta.csv").set_index("Country")["delta_pts"]
    R["SIMPSON"] = sd["Total"]
    R["N_TESTS"] = len(pd.read_csv(ROOT / "data/output/tests.csv"))
    return R


def build_v2() -> None:
    M = "ManagementReporting"
    R = ref_values()
    c_sales = C_SALES + [("FreightDutyUSD", "num", {"fmt": "$#,0"})]
    c_date = [("Date", "date", {"key": True}), ("Year", "int", {}), ("MonthNumber", "int", {"hidden": True}), ("MonthShort", "text", {"sort": "MonthNumber"}),
              ("YearMonth", "text", {"sort": "YearMonthNumber"}), ("YearMonthNumber", "int", {"hidden": True}), ("MonthStart", "date", {}),
              ("Quarter", "text", {}), ("Weekday", "text", {"sort": "DayofWeekNumber"}), ("DayofWeekNumber", "int", {"hidden": True}), ("WorkingDay", "int", {"hidden": True})]
    tables = {
        "Sales": tmdl_table(M, "Sales", c_sales, m_parquet("Sales.parquet", c_sales)),
        "Date": tmdl_table(M, "Date", c_date, m_parquet("Date.parquet", c_date), data_category="Time",
                           calc_cols=[("DateWithSales", "'Date'[Date] <= MAX ( Sales[OrderDate] )", "bool", {"hidden": True})]),
        "Store": tmdl_table(M, "Store", C_STORE, m_parquet("Store.parquet", C_STORE), calc_cols=[
            ("IsComparable", "Store[IsOnline] = FALSE && Store[OpenDate] <= DATE ( 2024, 1, 1 ) && ( ISBLANK ( Store[CloseDate] ) || Store[CloseDate] > DATE ( 2025, 12, 31 ) )", "bool", {}),
            ("Scope Note", "IF ( Store[IsOnline], \"Online channel, reported apart\", IF ( NOT ISBLANK ( Store[CloseDate] ) && Store[CloseDate] >= DATE ( 2024, 1, 1 ), \"Closed on \" & FORMAT ( Store[CloseDate], \"d mmm yyyy\" ) & \" (planned): excluded from the comparable scope\", IF ( Store[IsComparable], \"Comparable\", \"Not comparable (opened or closed outside the period)\" ) ) )", "text", {})]),
        "Product": tmdl_table(M, "Product", C_PRODUCT, m_parquet("Product.parquet", C_PRODUCT)),
        "Customer": tmdl_table(M, "Customer", C_CUST, m_parquet("Customer.parquet", C_CUST)),
        "Budget": tmdl_table(M, "Budget", C_BUDGET, m_parquet("Budget.parquet", C_BUDGET), hidden=True),
        "WorkingDays": tmdl_table(M, "WorkingDays", [("Country", "text", {}), ("MonthStart", "date", {}), ("WorkingDays", "int", {})],
                                  m_parquet("WorkingDays.parquet", [("Country", "text", {}), ("MonthStart", "date", {}), ("WorkingDays", "int", {})]), hidden=True),
        "FxEcb": tmdl_table(M, "FxEcb", [("MonthStart", "date", {}), ("Currency", "text", {}), ("PerEUR", "num", {"fmt": "0.0000"})],
                            m_parquet("FxEcb.parquet", [("MonthStart", "date", {}), ("Currency", "text", {}), ("PerEUR", "num", {})]), hidden=True),
        "FxContoso": tmdl_table(M, "FxContoso", C_FXC, m_parquet("FxContoso.parquet", C_FXC), hidden=True),
        "Benchmark": tmdl_table(M, "Benchmark", [("Geo", "text", {}), ("MonthStart", "date", {}), ("Index2021", "num", {"fmt": "0.0"})],
                                m_parquet("Benchmark.parquet", [("Geo", "text", {}), ("MonthStart", "date", {}), ("Index2021", "num", {})])),
        "Checks": tmdl_table(M, "Checks", [("test", "text", {}), ("passed", "bool", {}), ("detail", "text", {})], """let
	Source = Csv.Document(File.Contents(DataFolder & "output\\tests.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
	Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
	Typed = Table.TransformColumnTypes(Promoted, {{"test", type text}, {"passed", type logical}, {"detail", type text}}, "en-US")
in
	Typed"""),
        "_Measures": tmdl_table(M, "_Measures", [("_", "text", {"hidden": True})], "#table(type table [_ = text], {})", measures=V2_MEASURES),
    }
    rels = [{"from": "Sales.OrderDate", "to": "Date.Date"}, {"from": "Sales.StoreKey", "to": "Store.StoreKey"},
            {"from": "Sales.ProductKey", "to": "Product.ProductKey"}, {"from": "Sales.CustomerKey", "to": "Customer.CustomerKey"}]
    write_model(M, tables, rels, time_intel_auto=False)

    INK, MUTED = "#0B0B0B", "#52514E"
    y25 = [year_filter("Date", "Year", 2025, "year2025")]

    def head(title: str, sub: str, tag: str, src: str) -> list[dict]:
        return [visual("title", "textbox", (20, 8, 1000, 40), text=[(title, 18, INK, True)]),
                visual("subtitle", "textbox", (20, 46, 1000, 30), text=[(sub, 10.5, MUTED, False)]),
                visual("tag", "textbox", (1030, 12, 230, 34), text=[(tag, 9, "#9A3B12" if "SIMULATED" in tag else "#1C5CAB", True)]),
                visual("footer", "textbox", (20, 688, 1240, 26), text=[(f"{src} · {FOOT}", 8, "#898781", False)])]

    def kpis(*items: tuple[str, str]) -> list[dict]:
        w = (1240 - 12 * (len(items) - 1)) / len(items)
        return [visual(f"kpi{i}", "card", (20 + i * (w + 12), 84, w, 96), {"Values": [f"M:{m}"]}, title=t,
                       objects={"labels": [{"properties": {"fontSize": LIT("24D"), "color": {"solid": {"color": LIT("'#0B0B0B'")}}}}],
                                "categoryLabels": [{"properties": {"show": LIT("false")}}]}) for i, (m, t) in enumerate(items)]

    TAG_MIX = "PUBLIC SAMPLE DATA (synthetic) + SIMULATED"
    SRC = "Contoso V2 sample data (sql-bi, MIT) + simulated layer"
    pages = [
        {"name": "1 · Executive summary", "filters": y25, "visuals": head(
            f"2025: net sales {R['YOY']*100:+.1f} % on 2024, but like-for-like stores {R['LFL']*100:+.1f} %: the online channel drives the fall",
            "Year 2025 vs same days of 2024 · USD · duplicates removed · comparable scope for stores · budget = frozen B0",
            TAG_MIX, SRC) + kpis(("Sales USD", "Net sales 2025"), ("Sales YoY %", "YoY (same days)"), ("LFL Growth %", "Like-for-like growth"), ("Var vs B0 %", "Actual vs budget B0")) + [
            visual("trend", "lineChart", (20, 192, 610, 300), {"Category": ["Date.MonthShort"], "Y": ["M:Sales USD|2025", "M:Sales PY|2024 (same days)"]},
                   title="Net sales by month, 2025 vs 2024 (USD)", alt="Line chart of 2025 and 2024 monthly net sales"),
            visual("byCountry", "clusteredBarChart", (642, 192, 618, 300), {"Category": ["Store.Country|Store country"], "Y": ["M:Sales YoY %"]},
                   title="YoY % by store country (Online = web channel)", alt="Bar chart of YoY growth by store country"),
            visual("benchmark", "lineChart", (20, 504, 610, 176), {"Category": ["Benchmark.MonthStart"], "Y": ["M:Eurostat Index"], "Series": ["Benchmark.Geo"]},
                   title="External benchmark · PUBLIC DATA · Eurostat ICT retail volume, 2021 = 100", alt="Eurostat index lines for EU, Germany, France"),
            visual("notes", "textbox", (642, 504, 618, 176), text=[
                ("What changed vs the inherited report", 11, INK, True),
                ("YoY compares the same days (v1 compared a partial month with a full one).", 9.5, MUTED, False),
                ("October duplicates removed (1,240 lines); budget variance against the frozen B0.", 9.5, MUTED, False),
                ("The benchmark is context only: Contoso is synthetic and is not compared with a real market.", 9.5, MUTED, False)]),
        ]},
        {"name": "2 · Sales & margin", "filters": y25, "visuals": head(
            f"Management margin rises in total ({R['SIMPSON']*100:+.2f} pt) while it falls in every country: a mix effect, not an improvement",
            "Management gross margin = sales - product cost - SIMULATED freight & duty · read total AND countries together",
            TAG_MIX, SRC) + kpis(("Gross Margin %", "Product gross margin"), ("Mgmt Gross Margin %", "Mgmt margin 2025"), ("Mgmt Gross Margin % PY", "Mgmt margin 2024"), ("Average Order Value", "Average order value")) + [
            visual("simpson", "clusteredBarChart", (20, 192, 610, 488), {"Category": ["Store.Country|Store country"], "Y": ["M:Mgmt Gross Margin %|2025", "M:Mgmt Gross Margin % PY|2024"]},
                   title="Management gross margin % by store country, 2025 vs 2024", alt="Each country is lower in 2025 than in 2024"),
            visual("category", "tableEx", (642, 192, 618, 488), {"Values": ["Product.Category", "M:Sales USD", "M:Sales YoY %", "M:Gross Margin %", "M:Mgmt Gross Margin %"]},
                   title="By category", alt="Table of sales, growth and margins by product category"),
        ]},
        {"name": "3 · Stores (comparable scope)", "filters": y25, "visuals": head(
            f"{R['COMP_STORES']:.0f} comparable stores grew {R['LFL']*100:+.1f} %; the S023 'drop' is a planned closure, not an alert",
            "Comparable = open on 2024-01-01 and still open on 2025-12-31, online excluded · sales per working day uses national holidays",
            TAG_MIX, SRC) + kpis(("Comparable Stores", "Comparable stores"), ("Comparable Sales", "Comparable sales 2025"), ("LFL Growth %", "Like-for-like growth"), ("Sales per Comparable Store", "Sales per comparable store")) + [
            visual("stores", "tableEx", (20, 192, 760, 488), {"Values": ["Store.StoreCode|Store", "Store.Country|Country", "Store.Scope Note|Scope", "M:Sales USD", "M:Sales YoY %", "M:Store Alert|Alert"]},
                   title="Stores: scope and alerts (alerts only inside the comparable scope)", alt="Table of stores with scope note and alert"),
            visual("perWD", "clusteredBarChart", (792, 192, 468, 488), {"Category": ["Store.Country|Store country"], "Y": ["M:Sales per Working Day"]},
                   title="Store sales per working day, 2025 (USD)", alt="Bar chart of sales per working day by country"),
        ]},
        {"name": "4 · Budget vs actual", "filters": y25, "visuals": head(
            f"2025 actuals are {-R['VAR_B0']*100:.1f} % below the frozen budget; the July re-forecast would show {R['VAR_RF1']*100:+.1f} % because it copied H1",
            "B0 frozen on 2024-12-15 = the reference · RF1 (2025-07-15) built from H1 actuals = information only · SIMULATED budgets",
            TAG_MIX, SRC) + kpis(("Budget B0 USD", "Budget B0 2025"), ("Var vs B0 %", "Actual vs B0"), ("Budget RF1 USD", "Re-forecast RF1 (apart)"), ("Var vs RF1 %", "Actual vs RF1 (not a target)")) + [
            visual("monthly", "clusteredColumnChart", (20, 192, 760, 488), {"Category": ["Date.MonthShort"], "Y": ["M:Sales USD|Actual", "M:Budget B0 USD|Budget B0", "M:Budget RF1 USD|RF1"]},
                   title="Actual, budget B0 and re-forecast RF1 by month (USD)", alt="RF1 equals actuals from January to June"),
            visual("varCountry", "clusteredBarChart", (792, 192, 468, 488), {"Category": ["Store.Country|Store country"], "Y": ["M:Var vs B0 %"]},
                   title="Variance vs budget B0 by store country", alt="Bar chart of variance vs B0 by country"),
        ]},
        {"name": "5 · FX impact", "filters": y25, "visuals": head(
            f"Switching EUR reporting to ECB monthly rates lowers 2025 EUR sales by {-R['FX_IMPACT']*100:.2f} %: a definition change, approved before release",
            "Former rule: Contoso synthetic daily USD-EUR rate · new rule: ECB reference rate, monthly average (PUBLIC DATA)",
            "PUBLIC DATA + PUBLIC SAMPLE DATA", "ECB Data Portal (EXR) · Contoso V2 sample data"
        ) + kpis(("Sales EUR (ECB)", "Net sales 2025, EUR (ECB)"), ("Sales EUR (Contoso rates)", "Net sales 2025, EUR (former rule)"), ("FX Rule Impact %", "Impact of the change")) + [
            visual("byMonth", "clusteredColumnChart", (20, 192, 610, 488), {"Category": ["Date.MonthShort"], "Y": ["M:FX Rule Impact %"]},
                   title="Impact by month (ECB vs former rule)", alt="Column chart of the FX rule impact by month"),
            visual("byCountryFx", "clusteredBarChart", (642, 192, 618, 488), {"Category": ["Store.Country|Store country"], "Y": ["M:FX Rule Impact %"]},
                   title="Impact by store country", alt="Bar chart of the FX rule impact by country"),
        ]},
        {"name": "6 · Data quality & definitions", "visuals": head(
            f"Every KPI has a definition, a SQL reference value and a test: {R['N_TESTS']} checks run on each refresh",
            "Tests from sql/99_tests.sql · definitions in docs/kpi_dictionary.md · validation in docs/validation_report.md",
            TAG_MIX, SRC) + kpis(("Checks Passed", "Checks passed"), ("Checks Total", "Checks run")) + [
            visual("checks", "tableEx", (20, 192, 760, 488), {"Values": ["Checks.test|Check", "Checks.passed|Passed", "Checks.detail|Detail"]},
                   title="Automated checks (K keys, Q quality, E1-E8 planted events, F1 false signal)", alt="Table of automated checks"),
            visual("defs", "textbox", (792, 192, 468, 488), text=[
                ("Key definitions", 11, INK, True),
                ("Net sales: Quantity x NetPrice, USD, deduplicated on (OrderKey, LineNumber).", 9.5, MUTED, False),
                ("YoY: same days of the prior year, dates with sales only.", 9.5, MUTED, False),
                ("Comparable scope: open on 2024-01-01 and on 2025-12-31, online apart.", 9.5, MUTED, False),
                ("Budget: frozen B0; RF1 shown apart.", 9.5, MUTED, False),
                ("EUR: ECB monthly average reference rate.", 9.5, MUTED, False),
                ("Management margin: after SIMULATED freight & duty.", 9.5, MUTED, False)]),
        ]},
    ]
    write_report(M, "ContosoReporting.json", pages)


if __name__ == "__main__":
    build_legacy()
    build_v2()
    n = sum(1 for _ in PBI.rglob("*") if _.is_file())
    print(f"powerbi/: {n} files (LegacyReport v1, ManagementReporting v2)")
