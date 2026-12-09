"""Check persistent space for the two-seed 3B checkpoint-retention policy."""
import asyncio
import json
import shutil
from pathlib import Path

import qualia

HERE = Path(__file__).resolve().parent


async def main():
    records = [json.loads(line) for line in (HERE / "logs/Q3B_PILOT_high_train.jsonl").read_text().splitlines()]
    parameters = next(int(row["n_trainable"]) for row in records if row.get("step") == 0)
    final_count = sum((HERE / f"ckpt/Q15B_{seed}_s2000.pt").is_file() for seed in (0, 1))
    intermediate_count = sum((HERE / f"ckpt/Q15B_{seed}_s{step}.pt").exists() for seed in (0, 1)
                             for step in (50, 100, 200, 500, 1000))
    if final_count != 2 or intermediate_count != 0:
        raise ValueError("Retention audit requires both 1.5B finals and no selected intermediates")
    free_bytes = shutil.disk_usage(HERE).free
    required_bytes = 24 * parameters
    safety_bytes = 2 * 2 ** 30
    safe = free_bytes >= required_bytes + safety_bytes
    record = {"free_gib": free_bytes / 2 ** 30, "required_gib": required_bytes / 2 ** 30,
              "safety_gib": safety_bytes / 2 ** 30, "safe": safe, "trainable_parameters": parameters,
              "q15b_final_count": int(final_count), "q15b_intermediate_count": int(intermediate_count)}
    receipt = await qualia.table("qwen-3b-storage-preflight", title="3B checkpoint storage preflight").write([record], row_ids=["after-1.5b-prune"])
    print("3B storage preflight:", record, "evidence:", receipt["claim_id"], flush=True)
    if not safe:
        raise OSError("Insufficient persistent space for the two-seed 3B retention policy")


if __name__ == "__main__":
    asyncio.run(main())
