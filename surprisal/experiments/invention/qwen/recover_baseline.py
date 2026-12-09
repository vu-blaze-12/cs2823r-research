"""Capture baseline decision conditions and per-seed rows from saved analysis artifacts."""
import asyncio
import json
from pathlib import Path

import pandas as pd
import qualia
from analyze import build_evidence

HERE = Path(__file__).resolve().parent


async def main():
    tests = json.loads((HERE / "results/QRW_tests.json").read_text())
    summary = pd.read_csv(HERE / "results/QRW_summary.csv")
    _, conditions, trajectory = build_evidence("QRW", tests, summary)
    condition_table = qualia.table("qwen-reaction-world-decision-conditions", title="Prediction decision conditions")
    trajectory_table = qualia.table("qwen-reaction-world-trajectories", title="Per-seed checkpoint summaries")
    condition_receipt = await condition_table.write([conditions], row_ids=["QRW"])
    trajectory_receipt = await trajectory_table.write(trajectory, row_ids=[f"{r['prefix']}:{r['run']}:{r['step']}" for r in trajectory])
    print("Baseline decision conditions:", condition_receipt["claim_id"], flush=True)
    print("Baseline trajectories:", trajectory_receipt["claim_id"], flush=True)


if __name__ == "__main__":
    asyncio.run(main())
