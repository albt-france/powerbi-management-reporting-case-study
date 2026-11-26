"""Write and execute notebooks/management_reporting_takeover.ipynb (one notebook, short outputs).
Run from the repository root: python notebooks/build_notebook.py"""
from __future__ import annotations

from pathlib import Path

import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = Path(__file__).resolve().parents[1]
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
    md("# Taking over a management report: fix, extend, prove and hand over\n"
       "Contoso V2 public sample data (synthetic, MIT) + ECB and Eurostat public data + a SIMULATED assignment. "
       "Every number below is read from `data/output/` (built by `python run_all.py`)."),
    code("import sys, json, pandas as pd\nfrom pathlib import Path\nROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
         "sys.path.insert(0, str(ROOT / 'tools'))\nOUT = ROOT / 'data' / 'output'\npd.set_option('display.width', 140)"),
    md("## 1. Sources\nPublic sample data (Contoso), public statistics (ECB, Eurostat, public holidays) and the simulated layer."),
    code("for f in ['ecb_fx_monthly', 'eurostat_g474', 'holidays_2025']:\n    d = pd.read_csv(ROOT / 'data' / 'public' / f'{f}.csv')\n    print(f, d.shape)\n"
         "print('simulated:', sorted(p.name for p in (ROOT / 'data' / 'sim').iterdir() if p.suffix in ('.csv', '.parquet')))"),
    md("## 2. Audit of the inherited report (v1)\nMeasures and visuals are read from the PBIP text files (TMDL + PBIR)."),
    code("import impact_analysis as ia\nv1 = ia.measures(ROOT / 'powerbi' / 'LegacyReport.SemanticModel')\nfor n, (t, e) in v1.items():\n    print(f'{n:18} {e[:95]}')"),
    code("lin = pd.read_csv(ROOT / 'docs' / 'impact_assessments' / 'lineage.csv')\nlin[lin.version == 'v1'].groupby('use').size()"),
    md("## 3. Model v2\nStar schema, single-direction relationships, marked Date table, explicit measures."),
    code("v2 = ia.measures(ROOT / 'powerbi' / 'ManagementReporting.SemanticModel')\nprint(len(v2), 'measures')\n"
         "print((ROOT / 'powerbi' / 'ManagementReporting.SemanticModel' / 'definition' / 'relationships.tmdl').read_text(encoding='utf-8')[:600])"),
    md("## 4. Reference values (the numbers Power BI must return)"),
    code("ref = pd.read_csv(OUT / 'reference_values.csv')\nref[ref.scope == 'Total'][['kpi_id', 'value', 'unit']].round(4).head(24)"),
    md("## 5. The 8 planted events and the false signal\nEach one is found by a rule with its date or entity (`sql/99_tests.sql`)."),
    code("t = pd.read_csv(OUT / 'tests.csv')\nt[t.test.str.match(r'^[EF]\\d')][['test', 'passed', 'detail']]"),
    code("pd.read_csv(OUT / 'simpson_delta.csv').round(4)"),
    md("## 6. Impact of the EUR rule change (E3)"),
    code("pd.read_csv(OUT / 'fx_impact_country.csv').assign(impact_pct=lambda d: (d.impact_pct * 100).round(2)).round(0)"),
    md("## 7. Validation\nSQL reference values vs a second implementation in pandas on the files Power BI reads."),
    code("v = pd.read_csv(OUT / 'validation.csv')\nprint(v.status.value_counts().to_dict())\nprint(json.loads((OUT / 'key_numbers.json').read_text(encoding='utf-8')))"),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
ExecutePreprocessor(timeout=300, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(ROOT / "notebooks")}})
out = ROOT / "notebooks" / "management_reporting_takeover.ipynb"
nbf.write(nb, out)
print("executed", out.name)
