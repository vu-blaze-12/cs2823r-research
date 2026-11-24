"""Pick instances from the screen, stratified by screened success rate.

Output data/selected_<model>.json (ordered so that any prefix of the list is
roughly balanced across strata). n0 = unhinted sample size for the main run.
"""
import argparse
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="1.5b")
    ap.add_argument("--k", type=int, default=40)
    ap.add_argument("--n0", type=int, default=512)
    args = ap.parse_args()
    scr = [json.loads(l) for l in open(os.path.join(HERE, "data", f"screen_{args.model}.jsonl"))]
    bins = {
        "easy": [r for r in scr if r["p"] >= 0.15],
        "mid": [r for r in scr if 0.04 <= r["p"] < 0.15],
        "hard": [r for r in scr if 0 < r["p"] < 0.04],
        "zero": [r for r in scr if r["p"] == 0],
    }
    rng = random.Random(1)
    for b in bins.values():
        rng.shuffle(b)
    weights = {"easy": 3, "mid": 3, "hard": 3, "zero": 1}
    sel = []
    while len(sel) < args.k and any(bins.values()):
        for b, w in weights.items():
            for _ in range(w):
                if bins[b] and len(sel) < args.k:
                    r = bins[b].pop()
                    sel.append(dict(id=r["id"], nums=r["nums"], target=r["target"], style=r["style"],
                                    n_solutions=r["n_solutions"], n_valid_first=r["n_valid_first"],
                                    p_screen=r["p"], stratum=b, n0=args.n0))
    json.dump(sel, open(os.path.join(HERE, "data", f"selected_{args.model}.json"), "w"), indent=1)
    from collections import Counter
    print(len(sel), Counter(s["stratum"] for s in sel))


if __name__ == "__main__":
    main()
