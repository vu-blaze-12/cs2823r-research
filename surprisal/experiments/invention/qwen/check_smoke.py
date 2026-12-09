"""Validate and record the three held-out items from the 1.5B smoke run."""
import asyncio
import json
from pathlib import Path

import pandas as pd
import qualia

HERE = Path(__file__).resolve().parent


async def main():
    items = pd.read_csv(HERE / "results" / "Q15B_SMOKE_s20_items.csv")
    records = [json.loads(line) for line in (HERE / "logs" / "Q15B_SMOKE_train.jsonl").read_text().splitlines()]
    final = next(row for row in records if row["step"] == 20)
    if len(items) != 3 or set(items["type"]) != {"gap", "comb", "base"}:
        raise ValueError("Smoke evaluation must contain exactly one item of each type")
    if items["st_malformed"].isna().any() or (items["st_malformed"] >= 1.0).any():
        raise ValueError("Smoke evaluation produced no parseable continuation for at least one item type")
    rows = [{"item_type": str(row.type), "samples": int(row.N), "malformed_fraction": float(row.st_malformed),
             "item_seconds": float(row.t_item), "train_seconds_per_step": float(final["s_per_step"]),
             "heldout_ce": float(final["heldout_ce"]), "peak_gpu_gb": float(final["peak_cuda_peak_gb"])}
            for row in items.itertuples()]
    receipt = await qualia.table("qwen-reaction-world-smoke", title="1.5B three-item smoke test").write(
        rows, row_ids=[row["item_type"] for row in rows])
    print("Smoke test passed. Evidence:", receipt, flush=True)
    print(items[["type", "st_malformed", "t_item"]].to_string(index=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
