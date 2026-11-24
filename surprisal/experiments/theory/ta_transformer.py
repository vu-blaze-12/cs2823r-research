"""Mechanism check on the real synthetic transformer (CPU): do off-support predictions sharpen
(logit-scale growth / determinisation) over training while in-support ones stay calibrated?"""
import os, sys
os.environ["SYN_DEVICE"] = "cpu"
HERE = os.path.dirname(os.path.abspath(__file__))
SYN = os.path.join(HERE, "..", "synthetic"); sys.path.insert(0, SYN)
import numpy as np, pandas as pd, torch
torch.set_num_threads(4)
from measure import load, next_dist

tags = ["M_s1500", "M_s4000", "M_s6000", "M_s8000", "M_s10000", "M"]
steps = [1500, 4000, 6000, 8000, 10000, 12000]
rows = []
for tag, st in zip(tags, steps):
    model, W, ck = load(os.path.join(SYN, "ckpt", tag + ".pt"), device="cpu")
    R = W.cfg.R
    pn = float(torch.sqrt(sum((p.float() ** 2).sum() for p in model.parameters())))
    rng = np.random.default_rng(0)
    groups = {"corpus": [W.train_pairs[i] for i in rng.choice(len(W.train_pairs), 300, replace=False)]}
    for k, prs in W.test_pairs.items():
        groups[f"held k={k}"] = prs
    ex = pd.read_csv(os.path.join(SYN, "results", ("M" if tag == "M" else tag) + "_exact.csv"))
    for g, prs in groups.items():
        pr = next_dist(model, np.array([W.query_tokens(a, b) for a, b in prs]), device="cpu")
        rel = pr[:, 6:6 + R]; rel = rel / rel.sum(1, keepdims=True)
        H = -(rel * np.log2(np.maximum(rel, 1e-30))).sum(1)
        am = rel.argmax(1)
        A = np.array([a for a, _ in prs]); B = np.array([b for _, b in prs])
        y = W.edge[A, am]
        right = (y >= 0) & (W.dist[np.maximum(y, 0), B] == W.dist[A, B] - 1)
        # log-odds spread: logit gap between top relation and the mean of the other valid ones
        lg = np.log(np.maximum(rel, 1e-30))
        valid = np.stack([W.edge[A, r] >= 0 for r in range(R)], 1)
        gap = np.array([lg[i, am[i]] - np.max(np.where(valid[i] & (np.arange(R) != am[i]), lg[i], -np.inf)) for i in range(len(prs))])
        row = dict(step=st, group=g, param_norm=pn, H_first_bits=H.mean(), top_gap_nats=np.median(gap),
                   argmax_right=right.mean())
        if g.startswith("held"):
            k = int(g.split("=")[1]); e = ex[ex.k == k]
            row.update(KL=e.KL_star_bits.mean(), S=e.S_short_exact.mean())
        rows.append(row)
    print(tag, "done", flush=True)
df = pd.DataFrame(rows)
df.to_csv(os.path.join(HERE, "ta_transformer.csv"), index=False)
pd.set_option("display.width", 200)
print(df.round(3).to_string())
