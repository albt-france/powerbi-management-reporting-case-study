"""Impact analysis for a Power BI project in PBIP format (TMDL + PBIR), standard library only.
  * lineage: measure -> measures it depends on -> visuals -> pages (direct and indirect use)
  * diff v1 -> v2: measures added, removed, modified (by name and expression)
Outputs: docs/impact_assessments/lineage.csv, docs/impact_assessments/measure_diff.csv
Usage: python tools/impact_analysis.py [old.pbip] [new.pbip]   (default: the two projects of this repository)
Before changing a measure, read its rows in lineage.csv: every page and visual listed must be re-checked.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "impact_assessments"


def measures(sm: Path) -> dict[str, tuple[str, str]]:
    """{measure name: (table, expression)} from every tables/*.tmdl (single-line measure expressions)."""
    out = {}
    for f in sorted((sm / "definition" / "tables").glob("*.tmdl")):
        table = None
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^table (.+)$", line)
            if m:
                table = m.group(1).strip("'")
            m = re.match(r"^\tmeasure ('(?:[^']|'')+'|\S+) = (.*)$", line)
            if m:
                out[m.group(1).strip("'").replace("''", "'")] = (table, m.group(2).strip())
    return out


def deps(expr: str, names: set[str]) -> set[str]:
    """Measures referenced as [Name] (not Table[Column])."""
    return {n for n in re.findall(r"(?<![\w'\]])\[([^\]]+)\]", expr) if n in names}


def visuals(rp: Path) -> list[dict]:
    rows = []
    for pj in sorted((rp / "definition" / "pages").glob("*/page.json")):
        page = json.loads(pj.read_text(encoding="utf-8"))["displayName"]
        for vj in sorted(pj.parent.glob("visuals/*/visual.json")):
            v = json.loads(vj.read_text(encoding="utf-8"))
            title = ""
            t = v["visual"].get("visualContainerObjects", {}).get("title", [{}])[0].get("properties", {}).get("text")
            if t:
                title = t["expr"]["Literal"]["Value"].strip("'")
            for role, block in v["visual"].get("query", {}).get("queryState", {}).items():
                for p in block["projections"]:
                    f = p["field"]
                    if "Measure" in f:
                        rows.append({"page": page, "visual": v["name"], "visual_type": v["visual"]["visualType"], "title": title,
                                     "role": role, "object": f["Measure"]["Property"], "kind": "measure"})
                    elif "Aggregation" in f:
                        c = f["Aggregation"]["Expression"]["Column"]
                        rows.append({"page": page, "visual": v["name"], "visual_type": v["visual"]["visualType"], "title": title, "role": role,
                                     "object": f'{c["Expression"]["SourceRef"]["Entity"]}[{c["Property"]}]', "kind": "implicit measure"})
    return rows


def lineage(pbip: Path, version: str) -> list[dict]:
    base = pbip.with_suffix("")
    ms = measures(Path(str(base) + ".SemanticModel"))
    names = set(ms)
    direct = {n: deps(e, names) for n, (_, e) in ms.items()}

    def closure(n: str, seen: set[str] | None = None) -> set[str]:
        seen = seen or set()
        for d in direct.get(n, ()):
            if d not in seen:
                seen.add(d)
                closure(d, seen)
        return seen

    rows = []
    vis = visuals(Path(str(base) + ".Report"))
    for n, (table, expr) in sorted(ms.items()):
        users = [v for v in vis if v["object"] == n]
        indirect = [(v, u) for u in names if n in closure(u) for v in vis if v["object"] == u]
        for v in users:
            rows.append({"version": version, "measure": n, "table": table, "depends_on": "; ".join(sorted(direct[n])), "use": "direct",
                         "via": "", "page": v["page"], "visual": v["visual"], "visual_type": v["visual_type"], "title": v["title"]})
        for v, u in indirect:
            rows.append({"version": version, "measure": n, "table": table, "depends_on": "; ".join(sorted(direct[n])), "use": "indirect",
                         "via": u, "page": v["page"], "visual": v["visual"], "visual_type": v["visual_type"], "title": v["title"]})
        if not users and not indirect:
            rows.append({"version": version, "measure": n, "table": table, "depends_on": "; ".join(sorted(direct[n])), "use": "unused",
                         "via": "", "page": "", "visual": "", "visual_type": "", "title": ""})
    for v in vis:
        if v["kind"] == "implicit measure":
            rows.append({"version": version, "measure": v["object"], "table": "", "depends_on": "", "use": "implicit (no measure)",
                         "via": "", "page": v["page"], "visual": v["visual"], "visual_type": v["visual_type"], "title": v["title"]})
    return rows


def diff(old: Path, new: Path) -> list[dict]:
    a = measures(Path(str(old.with_suffix("")) + ".SemanticModel"))
    b = measures(Path(str(new.with_suffix("")) + ".SemanticModel"))
    rows = []
    for n in sorted(set(a) | set(b)):
        if n not in b:
            rows.append({"measure": n, "change": "removed", "old": a[n][1], "new": ""})
        elif n not in a:
            rows.append({"measure": n, "change": "added", "old": "", "new": b[n][1]})
        elif a[n][1] != b[n][1]:
            rows.append({"measure": n, "change": "modified", "old": a[n][1], "new": b[n][1]})
    return rows


def write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    old = Path(sys.argv[1]) if len(sys.argv) > 2 else ROOT / "powerbi" / "LegacyReport.pbip"
    new = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "powerbi" / "ManagementReporting.pbip"
    lin = lineage(old, "v1") + lineage(new, "v2")
    d = diff(old, new)
    write(OUT / "lineage.csv", lin)
    write(OUT / "measure_diff.csv", d)
    c = {k: sum(1 for r in d if r["change"] == k) for k in ("added", "removed", "modified")}
    print(f"lineage: {len(lin)} rows | diff v1 -> v2: {c}")
