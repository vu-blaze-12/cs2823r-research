"""Out-of-window closure test (review W3).

Inputs:
- the three parameter snapshots saved by ta_query_horizon.py: theta at T/100 (1e3), T/10 (1e4) and T (1e5);
- the per-query S logs in ta_log_tab_v3.json.

The original test estimated the limit direction v from theta(1e5) - theta(1e4) and checked growth of S over the
same window, which is circular. Here v is estimated only from theta(1e4) - theta(1e3). Using that v, each held-out
query (k = 5, 6) is predicted to be closure-excluded or not. The prediction is then scored against whether S
*grows* over the disjoint window [1e4, 1e5].

Run: ../../.venv/bin/python ta_closure_oow.py
"""
import json, math, os, sys
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "synthetic"))
from world import World, WorldConfig  # noqa: E402

ck = torch.load(os.path.join(HERE, "..", "synthetic", "ckpt", "M.pt"), map_location="cpu", weights_only=False)
W = World(WorldConfig(**ck["world_cfg"])); dist, succ, b = W.dist, W.succ, W.cfg.b
th1e3, th1e4, th1e5 = np.load(os.path.join(HERE, "ta_theta3_tab.npy"))
log = json.load(open(os.path.join(HERE, "ta_log_tab_v3.json")))["log"]
row = {r["t"]: r for r in log}

def closure_has_path(A, B, d):
    k = dist[A, B]; frontier = {A}
    for _ in range(k):
        nxt = set()
        for x in frontier:
            z = np.round(d[succ[x], B] / (np.abs(d).max() + 1e-12), 2)
            top = np.isclose(z, z.max(), atol=1e-9 * (1 + abs(z).max()))
            for i in range(b):
                y = succ[x, i]
                if top[i] and dist[y, B] == dist[x, B] - 1: nxt.add(y)
        frontier = nxt
        if not frontier: return False
    return B in frontier

out = {}
for label, d in [("out_of_window v = th(1e4) - th(1e3)", th1e4 - th1e3), ("in_window v = th(1e5) - th(1e4) [circular, for reference]", th1e5 - th1e4)]:
    res = {}
    for k in [5, 6]:
        pairs = W.test_pairs[k]
        excl = np.array([not closure_has_path(A, B, d) for (A, B) in pairs])
        dS = np.array(row[100000][f"Sq_k{k}"]) - np.array(row[10000][f"Sq_k{k}"])
        grows = dS > 0.05
        tp = int((excl & grows).sum()); fp = int((excl & ~grows).sum()); fn = int((~excl & grows).sum())
        res[k] = dict(n=len(pairs), predicted_excluded=int(excl.sum()), growing=int(grows.sum()),
                      precision=round(tp / max(tp + fp, 1), 3), recall=round(tp / max(tp + fn, 1), 3),
                      mean_dS_excluded=round(float(dS[excl].mean()), 3) if excl.any() else None,
                      mean_dS_included=round(float(dS[~excl].mean()), 3))
    out[label] = res
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(HERE, "ta_closure_oow.json"), "w"), indent=1)
