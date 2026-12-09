"""Record a previously completed evaluation from its item-level JSONL artifact."""
import argparse
import json
from pathlib import Path

from evaluation_evidence import capture_rows

parser = argparse.ArgumentParser()
parser.add_argument("path", type=Path)
parser.add_argument("--model", required=True)
args = parser.parse_args()
rows = [json.loads(line) for line in args.path.read_text().splitlines()]
if len(rows) != 90 or {row["type"] for row in rows} != {"gap", "comb", "base"}:
    raise ValueError("Expected the complete 90-item preregistered evaluation")
capture_rows(rows, args.model)
print(f"Evaluation evidence synchronized for {len(rows)} item rows", flush=True)
