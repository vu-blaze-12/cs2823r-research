"""EXPLORATORY (not pre-registered; added after the two-seed results, at the round-7 reviewer's request):
changes from the coverage-peak checkpoint (step 500) to the last (step 2000), items averaged over seeds QRW0/QRW1,
95% item-bootstrap CIs.  Writes to stdout (logs/explore_500_2000.out)."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(0)
RUNS = ["QRW0", "QRW1"]


def items(step):
    ds = [pd.read_csv(f"results/{r}_s{step}_items.csv") for r in RUNS]
    return ds


def per_item(step, typ, f):
    vals = [f(d[d.type == typ].sort_values(["s", "t"]).reset_index(drop=True)) for d in items(step)]
    return np.mean(vals, 0)


def boot(x, B=10000):
    x = np.asarray(x, float); i = rng.integers(0, len(x), (B, len(x)))
    return x.mean(), *np.percentile(x[i].mean(1), [2.5, 97.5])


Sx = lambda g: -np.log2(np.where(g.p_strat > 0, g.p_strat, 2.0 ** -g.S_strat_lb_if_zero))
new = lambda g: -g.log2_p_def_new.values
rec = lambda g: g.share_dir.values
reach = lambda g: g["reach_topp0.95"].astype(float).values
expl = lambda g: -np.log2(np.clip(g.p_D_given_solving_def_weighted.values, 1e-6, 1))
for name, f in [("gap distance S_strat (censored -> LB)", Sx), ("any-new bits", new), ("exploitation bits -log2 P(D|solving DEF)", expl),
                ("gap reachability top-p 0.95", reach), ("within-filter recognition", rec)]:
    d = per_item(2000, "gap", f) - per_item(500, "gap", f)
    m, lo, hi = boot(d)
    print(f"{name}: 500 -> 2000 change {m:+.3f} [{lo:+.3f}, {hi:+.3f}]")
for r in RUNS:
    for s in [500, 2000]:
        d = pd.read_csv(f"results/{r}_s{s}_items.csv"); g = d[d.type == "gap"]; c = d[d.type == "comb"]
        print(f"gate {r} step {s}: {g.p_D_given_solving_def_weighted.mean() / c.p_D_given_pstar_def.mean():.2f}")
