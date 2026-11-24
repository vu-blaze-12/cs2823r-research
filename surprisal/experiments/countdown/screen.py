"""Difficulty screen: N_SCREEN unhinted samples per candidate instance.

Screen samples are used ONLY to pick instances (stratified on p); all reported
estimates use fresh samples from run_main.py, avoiding winner's-curse bias.
Output: data/screen_<model>.jsonl (one line per instance, checkpointed).
"""
import argparse
import json
import os
import random
import time
import zlib

import numpy as np

from countdown import first_step_canon, is_success
from lm import LM, build_user

HERE = os.path.dirname(os.path.abspath(__file__))
BUDGET = 96  # total assistant-token budget (hint tokens included); see RESULTS.md


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="1.5b")
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--k", type=int, default=120, help="number of candidates")
    args = ap.parse_args()
    pool = [json.loads(l) for l in open(os.path.join(HERE, "data", "pool.jsonl"))]
    rng = random.Random(0)
    by = {s: [r for r in pool if r["style"] == s] for s in ("easy", "small", "mixed", "big")}
    for s in by:
        rng.shuffle(by[s])
    # interleave strata so a partial screen is still balanced
    cands = [r for grp in zip(*by.values()) for r in grp][: args.k]
    out = os.path.join(HERE, "data", f"screen_{args.model}.jsonl")
    done = set()
    if os.path.exists(out):
        done = {json.loads(l)["id"] for l in open(out)}
    lm = LM(args.model)
    for i, inst in enumerate(cands):
        if inst["id"] in done:
            continue
        t0 = time.time()
        ids = lm.prompt_ids(build_user(inst["nums"], inst["target"]))
        texts, toks = lm.sample(ids, args.n, max_tokens=BUDGET, batch=args.n,
                                seed=zlib.crc32(inst["id"].encode()))
        succ = [is_success(x, inst["nums"], inst["target"]) for x in texts]
        first = [first_step_canon(x) for x in texts]
        rec = dict(inst, n=args.n, k=int(sum(succ)), p=float(np.mean(succ)),
                   frac_first_parsed=float(np.mean([f is not None for f in first])),
                   mean_len=float(np.mean([len(t) for t in toks])),
                   trunc=float(np.mean([len(t) >= BUDGET and t[-1] not in lm.eos for t in toks])),
                   texts=texts)
        with open(out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"[{i+1}/{len(cands)}] {inst['id']} {inst['nums']}->{inst['target']} "
              f"nsol={inst['n_solutions']} p={rec['p']:.3f} parsed={rec['frac_first_parsed']:.2f} "
              f"trunc={rec['trunc']:.2f} {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
