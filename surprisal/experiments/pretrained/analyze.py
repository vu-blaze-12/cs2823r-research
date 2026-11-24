"""Analysis of the pretrained E2 run (Qwen2.5-0.5B on the text-rendered XM3 world).

  python analyze.py [NAME]      (default Q05)

Inputs: results/{NAME}_s{step}[_fs]_items.csv, logs/{NAME}_train.jsonl, and the from-scratch XM3 tables in
experiments/synthetic/results/ (same world, same first-30 gap items) for P1/P3.
Outputs: results/E2_pretrained_{NAME}.csv, results/E2_pretrained_{NAME}_tests.json, figures/fig_E2_pretrained.png.
Conventions as experiments/synthetic/analyze_e2_horizon.py: inv = -log2 P(DEF of a solving concept) (exact),
exp = -log2 max(P(D | solving DEF forced), 0.5/64) (censored floor), S = inv + exp; base/macro S =
-log2 max(succ/N, 0.5/N); 95% CIs by item bootstrap (paired where two checkpoints are compared).
"""
import json
import os
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

H = os.path.dirname(os.path.abspath(__file__))
SYN = os.path.join(H, "..", "synthetic", "results")
NAME = sys.argv[1] if len(sys.argv) > 1 else "Q05"
STEPS = [0, 50, 100, 200, 500, 1000, 2000]  # 2000 not reached (OOM at ~1200)
EPS = 0.5 / 64
rng = np.random.default_rng(0)


def f(step):
    return os.path.join(H, "results", f"{NAME}_s{step}{'_fs' if step == 0 else ''}_items.csv")


def split(d, floorN=None):
    g = d[d.type == "gap"].reset_index(drop=True)
    inv = -np.log2(g.p_def_solving)
    exp_ = -np.log2(g.p_D_given_solving_def.clip(lower=EPS))
    it = pd.DataFrame(dict(A=g.A, B=g.B, inv=inv, exp=exp_, S=inv + exp_, inv_cond=-np.log2(g.p_def_solving / g.p_def_any), cens=g.p_D_given_solving_def == 0,
                           pDsol=g.p_D_given_solving_def, KL=g.KL_star_bits))
    if "p_D_given_placebo_def" in g:
        it["plac"] = g.p_D_given_placebo_def
    return it


def dist(d, typ):
    x = d[d.type == typ]
    return -np.log2((x.succ / x.N).clip(lower=0.5 / x.N))


def boot(v, B=4000):
    v = np.asarray(v, float); n = len(v)
    bs = v[rng.integers(0, n, (B, n))].mean(1)
    return float(v.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def fmt(t):
    return f"{t[0]:+.2f} [{t[1]:+.2f}, {t[2]:+.2f}]"


edge = {}
lp = os.path.join(H, "logs", f"{NAME}_train.jsonl")
if os.path.exists(lp):
    for r in map(json.loads, open(lp)):
        edge[r["step"]] = r["edge_acc"]

steps = [s for s in STEPS if os.path.exists(f(s))]
rows, items = [], {}
for s in steps:
    d = pd.read_csv(f(s))
    it = split(d); items[s] = it
    mac = d[d.type == "macro"]
    r = dict(step=s, edge_acc=edge.get(s, np.nan), base_S=dist(d, "base").mean(), macro_S=dist(d, "macro").mean(),
             KL_gap=it.KL.mean(), KL_base=d[d.type == "base"].KL_star_bits.mean(),
             KL_macro=mac.KL_star_bits.mean(), p_def_new_unhinted=d[d.type == "gap"].p_def_new.mean(),
             p_def_any_gap=d[d.type == "gap"].p_def_any.mean(),
             p_D_solving_def=it.pDsol.mean(), p_D_placebo_def=it.plac.mean() if "plac" in it else np.nan,
             placebo_succ=int(d[d.type == "gap"].placebo_succ.sum()) if "placebo_succ" in d else np.nan,
             placebo_N=int(d[d.type == "gap"].placebo_N.sum()) if "placebo_N" in d else np.nan,
             macro_p_D_pstar_def=mac.p_D_given_pstar_def.mean(), gap_unhinted_succ=int(d[d.type == "gap"].succ.sum()),
             frac_exp_censored=it.cens.mean(), n_items=len(it))
    for k in ["inv", "exp", "S", "inv_cond"]:
        r[k], r[k + "_lo"], r[k + "_hi"] = boot(it[k])
    r["inv_median"] = float(it.inv.median())
    for k, v in [("base_S", dist(d, "base")), ("macro_S", dist(d, "macro"))]:
        _, r[k + "_lo"], r[k + "_hi"] = boot(v)
    rows.append(r)
df = pd.DataFrame(rows)
df.to_csv(os.path.join(H, "results", f"E2_pretrained_{NAME}.csv"), index=False)
pd.set_option("display.width", 250)
print(df[["step", "edge_acc", "base_S", "macro_S", "inv", "inv_cond", "inv_median", "exp", "S", "KL_gap", "p_D_solving_def", "p_D_placebo_def",
          "macro_p_D_pstar_def", "frac_exp_censored"]].round(3).to_string())

tests = {}


def paired(a, b, k):
    m = items[a].merge(items[b], on=["A", "B"], suffixes=("_a", "_b"))
    dl = (m[k + "_b"] - m[k + "_a"]).values
    t = boot(dl)
    return dict(delta=t, rising=int((dl > 0).sum()), falling=int((dl < 0).sum()), n=len(dl))


last = steps[-1]
gated = [s for s in steps if s > 0 and edge.get(s, 0) >= 0.95]
for a in [0, 50, 100] + gated[:-1]:
    if a in items and a != last:
        for k in ["inv", "exp", "S", "inv_cond"]:
            tests[f"paired_{k}_{a}->{last}"] = paired(a, last, k)
# per-item Spearman of inv vs log(step) over fine-tuned checkpoints
from scipy.stats import spearmanr  # noqa: E402
ft = [s for s in steps if s > 0]
if len(ft) >= 3:
    rhos = []
    for i in range(len(items[ft[0]])):
        rhos.append(spearmanr(np.log(ft), [items[s].inv.iloc[i] for s in ft]).statistic)
    tests["per_item_spearman_inv_vs_logstep_mean"] = boot(np.nan_to_num(rhos))

# ---------------- comparison with from-scratch XM3 (same world, same items)
xm = {}
for s in [500, 1000, 2000, 4000, 8000, 12000]:
    p = os.path.join(SYN, f"XM3_s{s}_macro_items.csv" if s != 12000 else "XM3_macro_items.csv")
    if os.path.exists(p):
        d = pd.read_csv(p)
        xm[s] = (split(d), dist(d, "base").mean(), d)
if 0 in items and xm:
    m = items[0].merge(xm[500][0], on=["A", "B"], suffixes=("_pt", "_xm"))
    tests["n_items_matched_with_XM3"] = len(m)
    for s, (it, bS, _) in xm.items():
        mm = items[0].merge(it, on=["A", "B"], suffixes=("_pt", "_xm"))
        tests[f"P1_inv_step0_minus_XM3_s{s}"] = dict(delta=boot(mm.inv_pt - mm.inv_xm), lower=int((mm.inv_pt < mm.inv_xm).sum()), n=len(mm))
    tests["XM3_inv_by_step"] = {s: float(v[0].inv.mean()) for s, v in xm.items()}
    tests["XM3_exp_by_step"] = {s: float(v[0].exp.mean()) for s, v in xm.items()}
    tests["XM3_pDsol_by_step"] = {s: float(v[0].pDsol.mean()) for s, v in xm.items()}
    tests["XM3_base_S_by_step"] = {s: float(v[1]) for s, v in xm.items()}
    tests["XM3_macro_S_by_step"] = {s: float(dist(v[2], "macro").mean()) for s, v in xm.items()}
    tests["XM3_macro_pD_pstar_def_by_step"] = {s: float(v[2][v[2].type == "macro"].p_D_given_pstar_def.mean()) for s, v in xm.items()}
    tests["XM3_KL_gap_by_step"] = {s: float(v[0].KL.mean()) for s, v in xm.items()}
    tests["gate_ratio_pretrained"] = {int(r.step): float(r.p_D_solving_def / r.macro_p_D_pstar_def) if r.macro_p_D_pstar_def > 0 else None
                                      for r in df.itertuples()}
    # P3: exploitation at matched base distance (closest XM3 checkpoint in base S), paired by item
    for s in gated:
        bS = df.set_index("step").base_S[s]
        sx = min(xm, key=lambda k: abs(xm[k][1] - bS))
        mm = items[s].merge(xm[sx][0], on=["A", "B"], suffixes=("_pt", "_xm"))
        tests[f"P3_exp_pt_s{s}_minus_XM3_s{sx}"] = dict(base_S_pt=float(bS), base_S_xm=float(xm[sx][1]),
                                                        delta_exp_bits=boot(mm.exp_pt - mm.exp_xm),
                                                        delta_pDsol=boot(mm.pDsol_pt - mm.pDsol_xm), n=len(mm))
json.dump(tests, open(os.path.join(H, "results", f"E2_pretrained_{NAME}_tests.json"), "w"), indent=1, default=float)
for k, v in tests.items():
    print(k, v)

# ---------------- figure (style of experiments/synthetic/figures/fig_E2_horizon.png)
X0 = 20  # where step 0 (few-shot, no fine-tuning) is drawn on the log axis
x = np.array([X0 if s == 0 else s for s in df.step])
fig, ax = plt.subplots(1, 2, figsize=(12, 5.2))
a = ax[0]
a.plot(x, df.S, "o-", c="#c0392b", label="gap items $S_M$ = invention + exploitation")
a.fill_between(x, df.S_lo, df.S_hi, color="#c0392b", alpha=.10)
a.plot(x, df.inv, "s-", c="#e67e22", label="invention bits $-\\log_2 P$(solving DEF)")
a.fill_between(x, df.inv_lo, df.inv_hi, color="#e67e22", alpha=.10)
a.plot(x, df.inv_cond, "s--", c="#e67e22", lw=1, ms=3, label="invention bits given some DEF is written")
a.plot(x, df.exp, "^-", c="#8e44ad", label="exploitation bits $-\\log_2 P(D\\,|\\,$solving DEF)")
a.plot(x, df.macro_S, "o-", c="#2980b9", label="combinational macro $S_M$")
a.plot(x, df.base_S, "o-", c="#27ae60", label="base $S_M$")
if xm:
    xs = sorted(xm)
    a.plot(xs, [xm[s][0].inv.mean() for s in xs], "s:", c="#e67e22", alpha=.6, lw=1, ms=3,
           label="from-scratch XM3 (3.5M): invention bits")
a.axvline(X0 * 1.6, c="0.8", lw=.8)
YMAX = 27
a.set_ylim(0, YMAX)
for xx, v, c in [(xx, v, c) for col, c in [("S", "#c0392b"), ("inv", "#e67e22")] for xx, v in zip(x, df[col]) if v > YMAX]:
    a.annotate(f"{v:.0f}", (xx, YMAX - 0.3), ha="center", va="top", fontsize=7, color=c,
               xytext=(8 if c == "#e67e22" else -8, -2), textcoords="offset points")
if (df.inv > YMAX).any():
    a.text(0.98, 0.97, "step 200 off-scale: DEF writing collapsed,\nP(any DEF) ~ 0 on every query", transform=a.transAxes,
           fontsize=6, color="0.3", va="top", ha="right")
a.set_xscale("log"); a.set_xticks([X0, 50, 100, 200, 500, 1000, 2000, 4000, 12000])
a.set_xticklabels(["0\n(few-shot)", "50", "100", "200", "500", "1k", "2k", "4k", "12k"], fontsize=7)
a.set_xlabel("fine-tuning step"); a.set_ylabel("bits"); a.legend(fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, frameon=False)
a.set_title("Qwen2.5-0.5B on the XM3 world: invention vs exploitation", fontsize=9)
b = ax[1]
b.plot(x, df.KL_gap, "o-", c="k", label="gap queries")
b.plot(x, df.KL_macro, "o--", c="#2980b9", label="macro queries")
b.plot(x, df.KL_base, "o--", c="#27ae60", label="base queries")
b.set_xscale("log"); b.set_xticks(a.get_xticks()); b.set_xticklabels(a.get_xticklabels(), fontsize=7)
b.set_xlim(a.get_xlim())
b.set_xlabel("fine-tuning step"); b.set_ylabel("KL$(P_*\\|P_M)$ per query [bits]"); b.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, frameon=False)
b.set_title("Imitation divergence from the corpus process", fontsize=9)
for s, xx in zip(df.step, x):
    if not np.isnan(df.set_index("step").edge_acc.get(s, np.nan)):
        b.annotate(f"{df.set_index('step').edge_acc[s]:.2f}", (xx, b.get_ylim()[1]), fontsize=6, ha="center", va="top", color="0.4")
b.text(0.98, 0.03, "numbers on top: edge-fact accuracy", transform=b.transAxes, fontsize=6, color="0.4", ha="right")
plt.tight_layout()
plt.savefig(os.path.join(H, "figures", "fig_E2_pretrained.png"), dpi=150)
print("saved figure")
