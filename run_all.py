"""Rebuild everything from scratch, in order. Run from the repository root: python run_all.py
Downloads only what is missing (cached in data/raw/), then: SQL + tests, second implementation, Power BI projects,
lineage, documents, dashboard, PDF and the notebook. Stops at the first failure."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    ["src/collect_public.py"],       # ECB, Eurostat, public holidays (polite, cached)
    ["src/ingest_contoso.py"],       # download + 7-Zip extraction + landing without personal columns
    ["src/simulate_assignment.py"],  # SIMULATED layer, seed 42
    ["src/run_sql.py"],              # sql/01..09 + 99_tests.sql
    ["src/check_truth.py"],          # planted events vs tests (local only)
    ["src/validate_measures.py"],    # pandas re-implementation vs SQL reference values
    ["tools/build_pbip.py"],         # powerbi/LegacyReport.pbip (v1) and ManagementReporting.pbip (v2)
    ["tools/impact_analysis.py"],    # lineage + v1 -> v2 diff
    ["src/key_numbers.py"],
    ["src/build_docs.py"],
    ["src/build_dashboard.py"],
    ["src/build_pdf.py"],
    ["notebooks/build_notebook.py"],
]
env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
for step in STEPS:
    print(f"== {step[0]}", flush=True)
    r = subprocess.run([sys.executable, *step], cwd=ROOT, env=env)
    if r.returncode:
        sys.exit(f"failed: {step[0]}")
print("all steps done")
