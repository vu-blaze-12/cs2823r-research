"""Check evidence record shapes against the original two-seed baseline analysis."""
import json
from pathlib import Path

import pandas as pd
from analyze import build_evidence

results = Path(__file__).resolve().parent / "results"
tests = json.loads((results / "QRW_tests.json").read_text())
summary = pd.read_csv(results / "QRW_summary.csv")
rows, conditions, trajectory = build_evidence("QRW", tests, summary)
assert len(rows) == 4 and len(trajectory) == 12
assert len({(r["run"], r["step"]) for r in trajectory}) == 12
json.dumps([rows, conditions, trajectory], allow_nan=False)
print("Baseline analysis evidence record test passed", flush=True)
