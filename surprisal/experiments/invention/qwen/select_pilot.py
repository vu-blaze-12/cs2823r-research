"""Apply the preregistered learning-rate pilot rule to completed pilot logs."""
import argparse
import asyncio
import json
from pathlib import Path

import qualia

HERE = Path(__file__).resolve().parent


def read_pilot(prefix, label):
    path = HERE / "logs" / f"{prefix}_PILOT_{label}_train.jsonl"
    records = [json.loads(line) for line in path.read_text().splitlines()]
    failures = any(row.get("event") == "nonfinite" for row in records)
    monitors = sorted((int(row["step"]), float(row["heldout_ce"])) for row in records if "heldout_ce" in row)
    spiked = any(value > 2 * min(v for _, v in monitors[:i]) for i, (_, value) in enumerate(monitors) if i > 0)
    return failures, spiked, monitors


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prefix", required=True)
    args = parser.parse_args()
    high_fail, high_spike, high = read_pilot(args.prefix, "high")
    low_fail, low_spike, low = read_pilot(args.prefix, "low")
    if low_fail or low_spike or not low or low[-1][0] != 200:
        raise RuntimeError("Low-rate pilot failed or did not finish step 200")
    if not high_fail and (not high or high[-1][0] != 200):
        raise RuntimeError("High-rate pilot did not finish and has no recorded non-finite failure")
    selected = 3e-5 if high_fail or high_spike or low[-1][1] <= high[-1][1] else 1e-4
    rows = [{"prefix": args.prefix, "rate": 3e-5, "heldout_ce_step200": low[-1][1],
             "spiked": low_spike, "selected": selected == 3e-5}]
    if not high_fail and high and high[-1][0] == 200:
        rows.append({"prefix": args.prefix, "rate": 1e-4, "heldout_ce_step200": high[-1][1],
                     "spiked": high_spike, "selected": selected == 1e-4})
    receipt = await qualia.table("qwen-reaction-world-rate-pilots", title="Learning-rate pilot held-out loss").write(
        rows, row_ids=[f"{args.prefix}:{row['rate']}" for row in rows])
    output = HERE / "results" / f"{args.prefix}_pilot_choice.txt"
    output.parent.mkdir(exist_ok=True)
    output.write_text(f"{selected}\n")
    print(f"Selected learning rate {selected} for {args.prefix}; high_nonfinite={high_fail}, high_spiked={high_spike}", flush=True)
    print("Pilot evidence:", receipt, flush=True)


if __name__ == "__main__":
    asyncio.run(main())
