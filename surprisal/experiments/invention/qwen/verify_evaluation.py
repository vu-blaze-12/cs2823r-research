"""Verify a full checkpoint evaluation and its evidence before removing its checkpoint."""
import argparse
import asyncio
from pathlib import Path

import numpy as np
import pandas as pd
import qualia

HERE = Path(__file__).resolve().parent


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--step", type=int, required=True)
    args = parser.parse_args()
    result_path = HERE / "results" / f"{args.run}_s{args.step}_items.csv"
    base_path = HERE / "results" / f"{args.prefix}_s0_fs_items.csv"
    data = pd.read_csv(result_path)
    base = pd.read_csv(base_path)
    keys = ["type", "s", "t"]
    if len(data) != 90 or data.duplicated(keys).any() or set(data["type"]) != {"gap", "comb", "base"}:
        raise ValueError(f"Evaluation is incomplete or duplicated: {result_path}")
    if set(data.groupby("type").size()) != {30} or not (data["N"] == 128).all():
        raise ValueError(f"Evaluation has unexpected item or sample counts: {result_path}")
    if set(map(tuple, data[keys].itertuples(index=False, name=None))) != set(map(tuple, base[keys].itertuples(index=False, name=None))):
        raise ValueError(f"Evaluation items do not match the base split: {result_path}")
    if not (data["step"] == args.step).all() or not (data["name"] == args.run).all():
        raise ValueError(f"Evaluation run identity is inconsistent: {result_path}")
    required_fields = {"gap": ["log2_p_def_new", "log2_p_def_solving", "share_dir", "chance_dir", "p_strat", "reach_topp0.95"],
                       "comb": ["reach_topp0.95", "p_D_given_pstar_def"], "base": ["p_def_new", "succ"]}
    for kind, fields in required_fields.items():
        for field in fields:
            values = pd.to_numeric(data.loc[data["type"] == kind, field], errors="coerce").to_numpy(float)
            if not np.isfinite(values).all():
                raise ValueError(f"Missing or non-finite {kind} field {field} in {result_path}")
    required_ids = {f"{args.run}:{args.step}:{r.type}:{r.s}->{r.t}" for r in data.itertuples(index=False)}
    snapshot = await qualia.table("qwen-reaction-world-evaluation-items").read()
    if not required_ids.issubset(set(snapshot["row_ids"])):
        raise ValueError(f"Evaluation evidence is incomplete: {result_path}")
    print(f"Verified {args.run} step {args.step}: {len(data)} evaluated items and evidence rows", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
