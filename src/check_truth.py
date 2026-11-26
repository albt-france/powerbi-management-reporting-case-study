"""Compare the hidden truth (data/_hidden_truth.csv, local only, never pushed) with what the analysis found:
every planted event must have a passing test with the same id in data/output/tests.csv. Skipped when the file is absent."""
from __future__ import annotations

import sys

import pandas as pd

from common import DATA, OUT

truth = DATA / "_hidden_truth.csv"
if not truth.exists():
    print("hidden truth absent (published copy): skipped")
    sys.exit(0)
t = pd.read_csv(truth)
tests = pd.read_csv(OUT / "tests.csv")
missing = [e for e in t.event if not tests[tests.test.str.startswith(e + " ") & tests.passed].shape[0]]
f1 = tests[tests.test.str.startswith("F1 ") & tests.passed].shape[0] == 1
print(f"hidden truth: {len(t) - len(missing)}/{len(t)} events found by a passing test; F1 not escalated: {f1}")
sys.exit(1 if missing or not f1 else 0)
