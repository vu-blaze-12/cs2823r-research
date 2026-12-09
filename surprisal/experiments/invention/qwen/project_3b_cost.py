"""Estimate remaining 3B core cost using pilot timing and paired step-0 items."""
import asyncio

import qualia


async def main():
    training = (await qualia.table("qwen-reaction-world-training").read())["rows"]
    evaluations = (await qualia.table("qwen-reaction-world-evaluation-items").read())["rows"]
    pilots = (await qualia.table("qwen-reaction-world-rate-pilots").read())["rows"]
    chosen = [r for r in pilots if r["prefix"] == "Q3B" and r["selected"]]
    if len(chosen) != 1:
        raise ValueError("Expected one selected 3B pilot")
    pilot_name = "Q3B_PILOT_high" if chosen[0]["rate"] == 1e-4 else "Q3B_PILOT_low"
    pilot = [r for r in training if r["run"] == pilot_name and r["step"] == 200]
    seed_final = [r for r in training if r["run"] in {"Q15B_0", "Q15B_1"} and r["step"] == 2000]
    if len(pilot) != 1 or len(seed_final) != 2:
        raise ValueError("Missing final pilot or 1.5B seed timing")
    eval15 = [r for r in evaluations if r["model"] == "Qwen/Qwen2.5-1.5B"]
    base15 = {(r["item_type"], r["start"], r["target"]): r for r in eval15 if r["run"] == "Q15B" and r["step"] == 0}
    base3 = [r for r in evaluations if r["run"] == "Q3B" and r["step"] == 0]
    if len(eval15) != 1170 or len(base3) != 3 or {r["item_type"] for r in base3} != {"gap", "comb", "base"}:
        raise ValueError("Expected complete 1.5B timings and one paired 3B item per type")
    matched15 = [base15[(r["item_type"], r["start"], r["target"])] for r in base3]
    eval_ratio = sum(r["item_seconds"] for r in base3) / sum(r["item_seconds"] for r in matched15)
    train_ratio = pilot[0]["seconds_per_step"] / (sum(r["seconds_per_step"] for r in seed_final) / 2)
    train_seconds = sum(r["elapsed_s"] for r in seed_final) * train_ratio
    eval_seconds = sum(r["item_seconds"] for r in eval15) * eval_ratio - sum(r["item_seconds"] for r in base3)
    gpu_hours = (train_seconds + eval_seconds) / 3600
    record = {"training_hours": float(train_seconds / 3600), "evaluation_hours": float(eval_seconds / 3600),
              "gpu_hours": float(gpu_hours), "estimated_usd": float(gpu_hours * 2.87),
              "training_time_ratio": float(train_ratio), "evaluation_time_ratio": float(eval_ratio)}
    receipt = await qualia.table("qwen-3b-cost-projection", title="3B core cost projection").write([record], row_ids=["projection"])
    print("3B cost projection:", record, "evidence:", receipt["claim_id"], flush=True)
    print("Projection excludes load-time differences and uses only three paired 3B step-0 items; it is not a cost guarantee.", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
