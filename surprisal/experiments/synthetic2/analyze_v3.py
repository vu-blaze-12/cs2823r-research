"""RESULTS_v3 analysis: rational baselines (order sweep + variable order) vs transformers, new runs (held-out
class RW2t, larger model RW2L, seeds RW2s2 / RW2r2), discovery yield.

  python analyze_v3.py
Outputs: results/v3_*.csv, results/v3_summary.json, figures/fig_v3_*.png
"""
from __future__ import annotations

import json
import os

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import analyze2  # noqa: E402

H = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(H, "results")
STEPS = [500, 1000, 2000, 4000, 8000, 12000]
B = 4000
NI = 40
STREAM = {"RW2": "w0m0", "RW2r1": "w1m1", "RW2s2": "w0m2", "RW2r2": "w2m2", "RW2L": "w0m0", "RW2Lr1": "w1m1", "RW2S": "w0m0", "RW2Sr1": "w1m1", "RW2t": "w0m0_triad", "RW2tr1": "w1m1_triad",
          "RW2ls": "w0m0"}
SEEDS = ["RW2", "RW2r1", "RW2s2", "RW2r2"]          # 3.47M, pair class: the four seeds
BASEL = ["WB2", "WB3", "WB4", "WB5", "WB6", "WBinf", "PPMC"]
rng = np.random.default_rng(0)


def path(tag, s):
    return os.path.join(R, f"{tag}_s{s}_items.csv" if s != 12000 else f"{tag}_items.csv")


def have(tag):
    return all(os.path.exists(path(tag, s)) for s in STEPS)


def tf_items(tag):
    """per-item invention / any-new / selection for a transformer run: dict step -> DataFrame (40 gap items)."""
    out = {}
    for s in STEPS:
        d = pd.read_csv(path(tag, s)); g = d[d.type == "gap"].reset_index(drop=True)
        out[s] = pd.DataFrame(dict(inv=-np.log2(g.p_def_solving), any_new=-np.log2(g.p_def_new),
                                   chance=-np.log2(g.n_solving / g.n_new)))
        out[s]["sel"] = out[s].inv - out[s].any_new
    return out


def ng_items(stream):
    f = os.path.join(R, f"ngramv3_{stream}_items.csv")
    if not os.path.exists(f):
        return None
    d = pd.read_csv(f); d = d[d.item < NI]
    out = {}
    for m, g in d.groupby("model"):
        out[m] = {s: gg.sort_values("item").reset_index(drop=True).assign(sel=lambda x: x.inv - x.any_new)
                  for s, gg in g.groupby("step")}
    return out


def boot(x, idx=None):
    x = np.asarray(x, float)
    idx = rng.integers(0, len(x), (B, len(x))) if idx is None else idx
    bs = x[idx].mean(1)
    return float(x.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def f3(t, sgn=False):
    return (f"{t[0]:+.2f} [{t[1]:+.2f}, {t[2]:+.2f}]" if sgn else f"{t[0]:.2f} [{t[1]:.2f}, {t[2]:.2f}]")


def rate(D, a, b, key="inv"):
    return (D[b][key] - D[a][key]).values / np.log2(b / a)


summary = {}
runs = [t for t in ["RW2", "RW2r1", "RW2s2", "RW2r2", "RW2L", "RW2Lr1", "RW2t", "RW2tr1", "RW2S", "RW2Sr1", "RW2ls"] if have(t)]
print("runs with all checkpoints:", runs)
TF = {t: tf_items(t) for t in runs}
NG = {s: ng_items(s) for s in sorted(set(STREAM[t] for t in runs)) if ng_items(s) is not None}

# ---------------------------------------------------------------- 1. baselines: levels and rates
rows = []
for st, ng in NG.items():
    for m in BASEL:
        D = ng[m]
        r = dict(stream=st, model=m, **{f"inv_{s}": D[s].inv.mean() for s in STEPS},
                 **{f"anynew_{s}": D[s].any_new.mean() for s in STEPS},
                 **{f"sel_minus_chance_{s}": (D[s].sel - (-np.log2(D[s].n_solving / D[s].n_new))).mean() for s in STEPS})
        for a, b in zip(STEPS[:-1], STEPS[1:]):
            r[f"rate_{a}_{b}"] = rate(D, a, b).mean()
        r["rate_1k_12k"] = rate(D, 1000, 12000).mean()
        r["rate_500_12k"] = rate(D, 500, 12000).mean()
        rows.append(r)
bl = pd.DataFrame(rows)
bl.to_csv(os.path.join(R, "v3_baselines.csv"), index=False)
print("\n=== baselines (40 gap items): invention bits and rate per doubling")
print(bl[["stream", "model", "inv_500", "inv_1000", "inv_12000", "rate_500_1000", "rate_4000_8000", "rate_8000_12000",
          "rate_1k_12k", "anynew_12000", "sel_minus_chance_500", "sel_minus_chance_12000"]].round(2).to_string())


def eff_order(rt, st):
    """invert the (near-linear) order -> rate map of the fixed-order WB baselines of this stream."""
    b = bl[(bl.stream == st) & bl.model.str.match(r"WB\d")]
    n = b.model.str[2:].astype(int).values
    rr = b.rate_1k_12k.values
    o = np.argsort(rr)
    return float(np.interp(rt, rr[o], n[o], left=np.nan, right=np.nan)) if np.all(np.diff(rr[o]) > 0) else np.nan


def eff_order_interval(rt, st, a, b_):
    bb = bl[(bl.stream == st) & bl.model.str.match(r"WB\d")]
    n = bb.model.str[2:].astype(int).values
    rr = bb[f"rate_{a}_{b_}"].values
    o = np.argsort(rr)
    lin = np.polyfit(rr, n, 1)        # linear extrapolation outside [WB2, WB6]
    return float(np.interp(rt, rr[o], n[o])) if rr[o][0] <= rt <= rr[o][-1] else float(np.polyval(lin, rt))


# transformer rates and effective order, with item-bootstrap CIs
trows = []
for t in runs:
    D = TF[t]; st = STREAM[t]
    idx = rng.integers(0, NI, (B, NI))
    r = dict(run=t, stream=st, **{f"inv_{s}": D[s].inv.mean() for s in STEPS})
    for a, b in [(500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 12000), (1000, 12000), (500, 12000),
                 (1000, 4000), (4000, 12000)]:
        x = rate(D, a, b)
        m, lo, hi = boot(x, idx)
        r[f"rate_{a}_{b}"], r[f"rate_{a}_{b}_lo"], r[f"rate_{a}_{b}_hi"] = m, lo, hi
    x = rate(D, 1000, 12000)
    bs = x[idx].mean(1)
    if st in NG:
        r["eff_order_1k_12k"] = eff_order(x.mean(), st)
        eo = np.array([eff_order(v, st) for v in bs])
        r["eff_order_lo"], r["eff_order_hi"] = np.nanpercentile(eo, [2.5, 97.5])
        for (a, b) in [(1000, 4000), (4000, 12000)]:
            pass
        for m in ["WB3", "PPMC", "WBinf"]:
            y = rate(NG[st][m], 1000, 12000)
            r[f"rate_minus_{m}"], r[f"rate_minus_{m}_lo"], r[f"rate_minus_{m}_hi"] = boot(x - y, idx)
            r[f"level_minus_{m}_12k"] = float((D[12000].inv - NG[st][m][12000].inv).mean())
        # per-interval effective order (does the effective depth grow?)
        for a, b in zip(STEPS[:-1], STEPS[1:]):
            r[f"eff_order_{a}_{b}"] = eff_order_interval(rate(D, a, b).mean(), st, a, b)
    trows.append(r)
tf = pd.DataFrame(trows)
tf.to_csv(os.path.join(R, "v3_transformer_rates.csv"), index=False)
print("\n=== transformers: invention rate per doubling (item-bootstrap 95% CI) and effective WB order")
cols = ["run", "inv_1000", "inv_12000", "rate_1000_12000", "rate_1000_12000_lo", "rate_1000_12000_hi",
        "eff_order_1k_12k", "eff_order_lo", "eff_order_hi", "rate_minus_WB3", "rate_minus_WB3_lo", "rate_minus_WB3_hi",
        "rate_minus_PPMC", "rate_minus_PPMC_lo", "rate_minus_PPMC_hi", "level_minus_PPMC_12k"]
print(tf[[c for c in cols if c in tf]].round(2).to_string())
print(tf[["run"] + [c for c in tf if c.startswith("eff_order_") and c[10].isdigit()]].round(2).to_string())

# seed-level: the four 3.47M pair-class seeds
sd = [t for t in SEEDS if t in runs]
if len(sd) >= 2:
    v = tf.set_index("run").loc[sd, "rate_1000_12000"].values
    from scipy import stats
    tq = stats.t.ppf(0.975, len(v) - 1)
    summary["seed_rate_1k_12k"] = dict(runs=sd, mean=float(v.mean()), sd=float(v.std(ddof=1)),
                                       ci=[float(v.mean() - tq * v.std(ddof=1) / np.sqrt(len(v))),
                                           float(v.mean() + tq * v.std(ddof=1) / np.sqrt(len(v)))])
    eo = tf.set_index("run").loc[sd, "eff_order_1k_12k"].values
    summary["seed_eff_order"] = dict(mean=float(np.nanmean(eo)), values=eo.tolist())
    print("\nseed-level rate 1k->12k:", summary["seed_rate_1k_12k"], "eff order", summary["seed_eff_order"])

# ---------------------------------------------------------------- figure: invention vs step, baselines + transformers
if NG:
    fig, ax = plt.subplots(1, 3, figsize=(19, 4.8))
    st = "w0m0"
    cmap = plt.get_cmap("Greys")
    for i, m in enumerate(["WB2", "WB3", "WB4", "WB5", "WB6"]):
        y = [NG[st][m][s].inv.mean() for s in STEPS]
        ax[0].plot(STEPS, y, "-", c=cmap(0.35 + 0.13 * i), lw=1.5, label=f"Witten-Bell order {m[2:]}")
    for m, c, mk in [("WBinf", "#8e44ad", "v"), ("PPMC", "#16a085", "^")]:
        y = [NG[st][m][s].inv.mean() for s in STEPS]
        ax[0].plot(STEPS, y, mk + "--", c=c, label={"WBinf": "Witten-Bell, unbounded order", "PPMC": "PPM-C, unbounded order"}[m])
    pal = {"RW2": "#c0392b", "RW2r1": "#a93226", "RW2s2": "#e74c3c", "RW2r2": "#f1948a", "RW2L": "#d35400", "RW2t": "#7d3c98", "RW2S": "#f39c12", "RW2Sr1": "#f8c471", "RW2tr1": "#a569bd", "RW2Lr1": "#e59866", "RW2ls": "#2980b9"}
    for t in [x for x in runs if STREAM[x] == st]:
        y = [TF[t][s].inv.mean() for s in STEPS]
        ax[0].plot(STEPS, y, "o-", c=pal.get(t, "k"), lw=2, label=f"transformer {t}")
    ax[0].set_xscale("log"); ax[0].set_xticks(STEPS); ax[0].set_xticklabels([f"{s // 1000}k" if s >= 1000 else str(s) for s in STEPS])
    ax[0].set_xlabel("training step (256 sequences each)")
    ax[0].set_ylabel("invention bits (40 gap items, mean)"); ax[0].legend(fontsize=7, ncol=2)
    ax[0].set_title("World 2, stream w0: rational counters vs transformers")
    # rate vs order
    for st2, mk in [("w0m0", "o"), ("w1m1", "s"), ("w0m2", "D"), ("w2m2", "^")]:
        if st2 not in NG:
            continue
        b = bl[(bl.stream == st2) & bl.model.str.match(r"WB\d")]
        ax[1].plot(b.model.str[2:].astype(int), b.rate_1k_12k, mk + "-", c="grey", alpha=.7, label=f"WB order n ({st2})")
        for m, c in [("WBinf", "#8e44ad"), ("PPMC", "#16a085")]:
            ax[1].axhline(bl[(bl.stream == st2) & (bl.model == m)].rate_1k_12k.iloc[0], c=c, ls=":", lw=1)
    for t in runs:
        rr = tf.set_index("run").loc[t]
        ax[1].axhspan(rr.rate_1000_12000_lo, rr.rate_1000_12000_hi, color=pal.get(t, "#c0392b"), alpha=.12)
        ax[1].axhline(rr.rate_1000_12000, color=pal.get(t, "#c0392b"), lw=1.2)
        ax[1].text(6.05, rr.rate_1000_12000, t, fontsize=7, va="center")
    ax[1].text(2.0, bl[bl.model == "PPMC"].rate_1k_12k.mean() + 0.1, "PPM-C", color="#16a085", fontsize=8)
    ax[1].text(4.6, bl[bl.model == "WBinf"].rate_1k_12k.mean() - 0.35, "WB unbounded", color="#8e44ad", fontsize=8)
    ax[1].set_xlabel("Witten-Bell order n"); ax[1].set_ylabel("invention bits per doubling, 1k -> 12k")
    ax[1].set_title("Recession rate: transformers (bands) on the counting scale"); ax[1].set_xlim(1.8, 6.8)
    ax[1].legend(fontsize=7, loc="upper left", bbox_to_anchor=(0.0, 0.93))
    # per-interval rates: does the rate accelerate?
    mids = [np.sqrt(a * b) for a, b in zip(STEPS[:-1], STEPS[1:])]
    ivs = [f"{a}_{b}" for a, b in zip(STEPS[:-1], STEPS[1:])]
    for m, c, mk in [("WB3", "#999999", "-"), ("WB4", "#555555", "-"), ("PPMC", "#16a085", "^--"), ("WBinf", "#8e44ad", "v--")]:
        b = bl[(bl.stream == "w0m0") & (bl.model == m)]
        ax[2].plot(mids, [b[f"rate_{i}"].iloc[0] for i in ivs], mk, c=c, label=f"{m} (stream w0)")
    for t in runs:
        rr = tf.set_index("run").loc[t]
        ax[2].errorbar(np.array(mids) * (1 + 0.04 * runs.index(t)), [rr[f"rate_{i}"] for i in ivs],
                       yerr=[[rr[f"rate_{i}"] - rr[f"rate_{i}_lo"] for i in ivs], [rr[f"rate_{i}_hi"] - rr[f"rate_{i}"] for i in ivs]],
                       fmt="o-", c=pal.get(t, None), capsize=2, lw=1, alpha=.8, label=t)
    ax[2].set_xscale("log"); ax[2].axhline(0, c="k", lw=.5)
    ax[2].set_xlabel("training step (interval midpoint)"); ax[2].set_ylabel("invention bits per doubling, per interval")
    ax[2].set_title("Per-interval rate: PPM-C accelerates; transformers are noisy"); ax[2].legend(fontsize=6, ncol=2)
    plt.tight_layout(); plt.savefig(os.path.join(H, "figures", "fig_v3_baselines.png"), dpi=150)

# ---------------------------------------------------------------- 3/4. horizon protocol for the new runs
hz = {}
for t in runs:
    hp = os.path.join(R, f"horizon_{t}.csv")
    keep = open(hp).read() if os.path.exists(hp) else None      # do not overwrite earlier outputs
    df, summ, D = analyze2.run(t, np.random.default_rng(0))
    df.to_csv(os.path.join(R, f"v3_horizon_{t}.csv"), index=False)
    if keep is not None:
        open(hp, "w").write(keep)
    hz[t] = summ
summary["horizon"] = hz

# ---------------------------------------------------------------- 5. discovery yield (method of ../discovery_yield.py)
yrows = []
for t in runs + ["RW2ls"] * 0:
    g0 = pd.read_csv(path(t, 500)); g0 = g0[g0.type == "gap"].reset_index(drop=True)
    for s in STEPS:
        x = pd.read_csv(path(t, s)); g = x[x.type == "gap"].reset_index(drop=True); c = x[x.type == "comb"]
        p = g.p_strat.fillna(0).clip(0, 1).values
        ph = (g0.p_def_solving * g.p_D_given_solving_def.fillna(0)).clip(0, 1).values
        r = dict(run=t, step=s, comb_success=float((c.succ / c.N).mean()))
        for N in [1024, 16384]:
            m, lo, hi = boot(1 - (1 - p) ** N)
            r[f"cov_{N}"], r[f"cov_{N}_lo"], r[f"cov_{N}_hi"] = m, lo, hi
        r["hybrid_cov_16384"] = float((1 - (1 - ph) ** 16384).mean())
        yrows.append(r)
yd = pd.DataFrame(yrows)
yd.to_csv(os.path.join(R, "v3_discovery_yield.csv"), index=False)
print("\n=== discovery yield (coverage of gap items by verifier-guided search)")
print(yd.pivot(index="step", columns="run", values="cov_1024").round(3).to_string())
print(yd.pivot(index="step", columns="run", values="cov_16384").round(3).to_string())
print(yd.pivot(index="step", columns="run", values="comb_success").round(3).to_string())
# yield collapse 500 -> 12k per run (paired item bootstrap)
yc = {}
for t in runs:
    a = pd.read_csv(path(t, 500)); a = a[a.type == "gap"].p_strat.fillna(0).clip(0, 1).values
    b = pd.read_csv(path(t, 12000)); b = b[b.type == "gap"].p_strat.fillna(0).clip(0, 1).values
    for N in [1024, 16384]:
        yc[f"{t}_dcov{N}_500_12k"] = boot((1 - (1 - b) ** N) - (1 - (1 - a) ** N))
summary["yield_change"] = yc
for k, v in yc.items():
    print(f"  {k}: {f3(v, True)}")
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
for t, g in yd.groupby("run"):
    ax[0].plot(g.step, g.cov_16384, "o-", label=t); ax[1].plot(g.step, g.comb_success, "o-", label=t)
for a, ti in zip(ax, ["gap items found by verifier search (N = 16,384)", "combinational success (unforced)"]):
    a.set_xscale("log"); a.set_xlabel("training step"); a.set_ylim(0, 1.02); a.set_title(ti, fontsize=10)
ax[0].legend(fontsize=7); plt.tight_layout(); plt.savefig(os.path.join(H, "figures", "fig_v3_yield.png"), dpi=150)

# seed-level CIs for the three headline quantities (four pair-class seeds)
if len(sd) >= 2:
    from scipy import stats
    def seedci(vals):
        v = np.array(vals, float); tq = stats.t.ppf(0.975, len(v) - 1)
        return [float(v.mean()), float(v.mean() - tq * v.std(ddof=1) / np.sqrt(len(v))),
                float(v.mean() + tq * v.std(ddof=1) / np.sqrt(len(v)))]
    summary["seed_level"] = {
        "gap_minus_comb_1k_12k": seedci([hz[t]["d_gap_minus_d_comb"][0] for t in sd]),
        "d_sel_1k_12k": seedci([hz[t]["d_gap_sel_1k_12000"][0] for t in sd]),
        "d_inv_1k_12k": seedci([hz[t]["d_gap_inv_1k_12000"][0] for t in sd]),
        "dcov16384_500_12k": seedci([yc[f"{t}_dcov16384_500_12k"][0] for t in sd]),
        "dcov1024_500_12k": seedci([yc[f"{t}_dcov1024_500_12k"][0] for t in sd]),
        "runs": sd}
    print("\nseed-level (t-interval over seeds):", json.dumps(summary["seed_level"], indent=1))
with open(os.path.join(R, "v3_summary.json"), "w") as f:
    json.dump(summary, f, indent=1, default=float)
