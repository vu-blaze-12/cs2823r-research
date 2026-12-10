"""T-B vs data: per-step checker-search profile of the synthetic model M (CPU only).

For each held-out query, follow 16 checker-guided trajectories (as evaluate.stepwise_cost) and record
the per-step expected proposals 1/q_i.  Profile s_i := log2 mean_traj(1/q_i), so sum_i 2^{s_i} equals
the measured checker cost exactly.  Compare the measured saving
     log2(k 2^{S_exact}) - log2(checker cost)
with the profile-only prediction   log2 k + sum s_i - log2 sum 2^{s_i}   (T-B, homogeneous chain)
and the dominant-term form         log2 k + sum s_i - max s_i.
"""
import os, sys
os.environ["SYN_DEVICE"] = "cpu"
HERE = os.path.dirname(os.path.abspath(__file__))
SYN = os.path.join(HERE, "..", "synthetic")
sys.path.insert(0, SYN)
import numpy as np, pandas as pd, torch
torch.set_num_threads(4)
from measure import load, next_dist

model, world, ck = load(os.path.join(SYN, "ckpt", "M.pt"), device="cpu")
rng = np.random.default_rng(0)
R = world.cfg.R
rows = []
for k, prs in world.test_pairs.items():
    n_traj = 16
    P = [(a, b) for a, b in prs for _ in range(n_traj)]
    A = np.array([a for a, _ in P]); B = np.array([b for _, b in P])
    prefixes = np.array([world.query_tokens(a, b) for a, b in P])
    x = A.copy(); inv = np.zeros((len(P), k))
    for step in range(k):
        pr = next_dist(model, prefixes, device="cpu")
        ext = np.concatenate([prefixes.repeat(R, 0), np.tile(np.arange(R) + 6, len(P))[:, None]], 1)
        pn = next_dist(model, ext, device="cpu").reshape(len(P), R, -1)
        w = np.zeros((len(P), R))
        for r in range(R):
            y = world.edge[x, r]
            ok = (y >= 0) & (world.dist[np.maximum(y, 0), B] == world.dist[x, B] - 1)
            p_y = pn[np.arange(len(P)), r, world.ntok(np.maximum(y, 0))]
            w[:, r] = np.where(ok, pr[:, 6 + r] * p_y, 0.0)
        q = w.sum(1)
        inv[:, step] = 1.0 / np.maximum(q, 1e-30)
        choice = np.array([rng.choice(R, p=wi / wi.sum()) for wi in w])
        y = world.edge[x, choice]
        prefixes = np.concatenate([prefixes, np.stack([choice + 6, world.ntok(y)], 1)], 1)
        x = y
    inv = inv.reshape(len(prs), n_traj, k).mean(1)
    for (a, b), iv in zip(prs, inv):
        s = np.log2(iv)
        rows.append(dict(A=a, B=b, k=k, **{f"s{i+1}": s[i] for i in range(k)},
                         sum_s=s.sum(), max_s=s.max(), log2_chk=np.log2(iv.sum())))
    print("k", k, "done", flush=True)
df = pd.DataFrame(rows)
ex = pd.read_csv(os.path.join(SYN, "results", "M_exact.csv"))
df = df.merge(ex[["A", "B", "k", "S_short_exact"]], on=["A", "B", "k"])
df["saving_meas"] = np.log2(df.k) + df.S_short_exact - df.log2_chk
df["saving_pred"] = np.log2(df.k) + df.sum_s - df.log2_chk
df["saving_dom"] = np.log2(df.k) + df.sum_s - df.max_s
df["share_max"] = df.max_s / df.sum_s.where(df.sum_s > 0)
df.to_csv(os.path.join(HERE, "tb_data_profile.csv"), index=False)
g = df.groupby("k").agg(S_exact=("S_short_exact", "mean"), sum_s=("sum_s", "mean"), max_s=("max_s", "mean"),
                        meas=("saving_meas", "mean"), pred=("saving_pred", "mean"), dom=("saving_dom", "mean"),
                        share_max=("share_max", "median"))
print(g.round(2).to_string())
for k in [4, 5, 6]:
    d = df[df.k == k]
    print(k, "corr(pred, meas) =", round(np.corrcoef(d.saving_pred, d.saving_meas)[0, 1], 3),
          " median |pred-meas| =", round(np.median(np.abs(d.saving_pred - d.saving_meas)), 3),
          " frac checker worse (meas<0):", round(np.mean(d.saving_meas < 0), 3),
          " median (sum_s - S_exact):", round(np.median(d.sum_s - d.S_short_exact), 3))
