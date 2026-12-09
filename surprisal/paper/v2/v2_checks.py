"""Numbers newly computed for discovery_distance.tex (round-2 review), from stored result files only.

CPU only; no model is loaded. Run from paper/v2:
    ../../.venv/bin/python v2_checks.py > v2_checks.out
Every value quoted in the paper that is not in a pre-existing results file is printed here.
"""
import math
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.normpath(os.path.join(HERE, "..", "..", "experiments"))
R2 = os.path.join(EXP, "synthetic2", "results")
sys.path.insert(0, os.path.join(EXP, "synthetic2"))
from world2b import World2b, World2bConfig  # noqa: E402

MAIN = ["RW2", "RW2r1", "RW2s2", "RW2r2"]
T975_DF3 = 3.182446305284263  # Student t quantile, 0.975, 3 degrees of freedom


def items(run, step):
    f = os.path.join(R2, f"{run}_s{step}_items.csv" if step < 12000 else f"{run}_items.csv")
    d = pd.read_csv(f)
    return d[d.type == "gap"].reset_index(drop=True)


def s_strat(g):
    """Stratified distance per item; censored items (p_strat = 0) at their one-sided 95% bound."""
    s = g.S_strat.astype(float).copy()
    cens = ~np.isfinite(s)
    s[cens] = g.S_strat_lb_if_zero[cens]
    return s.values, int(cens.sum())


print("== 1. Seed-level rise of gap distance, stratified estimator (replaces the canonical gap-comb contrast) ==")
dS = []
for r in MAIN:
    a, _ = s_strat(items(r, 1000)); b, cb = s_strat(items(r, 12000))
    dS.append(float(np.mean(b - a)))
    print(f"{r}: mean S 1k {a.mean():.2f} -> 12k {b.mean():.2f}; mean change {np.mean(b-a):+.2f}; "
          f"median S 1k {np.median(a):.2f} -> 12k {np.median(b):.2f}; censored at 12k {cb}/40; "
          f"items rising {int((b > a).sum())}/40")
m, sd = np.mean(dS), np.std(dS, ddof=1)
h = T975_DF3 * sd / math.sqrt(len(dS))
print(f"seed level (t, 3 df): {m:+.2f} [{m-h:+.2f}, {m+h:+.2f}]")
pmin = min(float(items(r, 12000).p_strat[items(r, 12000).p_strat > 0].min()) for r in MAIN)
print(f"smallest nonzero item probability p_strat at 12k over the main runs: {pmin:.2g}")
for r in MAIN:
    g = items(r, 12000); p = g.p_strat[g.p_strat > 0]
    print(f"  {r}: min {p.min():.2g}, max {p.max():.2g}")

print("\n== 2. Training set size and passes ==")
cfg = World2bConfig()
print(f"training questions: {cfg.n_train} (base fraction {cfg.frac_base}); 12k steps x batch 256 = "
      f"{12000*256} documents = {12000*256/cfg.n_train:.1f} passes over the questions")
print(f"one-sided 95% upper bound on forced success with 0/64 successes: {1-0.05**(1/64):.3f}")

print("\n== 3. Need detection: bits (primary) and ratios (secondary) ==")
gd = pd.read_csv(os.path.join(R2, "granular_decomp.csv")).set_index("run")
td = pd.read_csv(os.path.join(R2, "tilt_decomp.csv")).set_index("run")
for r in td.index:
    nb = gd.loc[r, "need_late"]
    print(f"{r}: need (bits, mean log-mass difference) {nb:.1f} = factor 2^{nb:.1f} = {2**nb:,.0f};  "
          f"ratio of mean masses {td.loc[r,'need_ratio']:.1f}x;  median per-item ratio {td.loc[r,'need_ratio_median']:,.0f}x")
nb = gd.loc[td.index, "need_late"]
print(f"range over the ten runs: need bits {nb.min():.1f}-{nb.max():.1f}; ratio of means "
      f"{td.need_ratio.min():.0f}-{td.need_ratio.max():.0f}x; median per-item ratio "
      f"{td.need_ratio_median.min():,.0f}-{td.need_ratio_median.max():,.0f}x")

print("\n== 4. Absent-tilt recovery: relative to each run's best checkpoint (primary) and to step 500 (secondary) ==")
dy = pd.read_csv(os.path.join(R2, "v3_discovery_yield.csv"))
at = pd.read_csv(os.path.join(R2, "absent_tilt.csv"))
for r in MAIN:
    d = dy[dy.run == r].set_index("step")
    a = at[(at.run == r) & (at.tilt == "absent")]
    bstar = a[a.retain >= 0.99].beta.max()
    row = a[a.beta == bstar].iloc[0]
    out = [f"{r}: absent beta*={bstar}"]
    for N in (16384, 1024):
        c = d[f"cov_{N}"]; final = c.loc[12000]; tilt = row[f"cov{N}"]
        peak_step = int(c.idxmax()); peak = c.max(); c500 = c.loc[500]
        out.append(f"N={N}: final {final:.3f}, tilted {tilt:.3f}, peak {peak:.3f} at {peak_step}, "
                   f"recovery vs peak {100*(tilt-final)/(peak-final):.1f}%, vs step 500 {100*(tilt-final)/(c500-final):.1f}%")
    print("; ".join(out))

print("\n== 5. Pythia: pre-registered contrasts quoted in the text (from experiments/pythia/results/analysis.txt) ==")
txt = open(os.path.join(EXP, "pythia", "results", "analysis.txt")).read()
for pat in [r"^\| COMB \|.*$", r"^\| NEWCONCEPT \|.*$", r"^\| seen \|.*$", r"^COMB-seen .*$", r"^NEWCONCEPT-seen .*$",
            r"^(seen|COMB|NEWCONCEPT) \+0\.\d+ \[.*rising items.*$"]:
    for mm in re.finditer(pat, txt, flags=re.M):
        print(mm.group(0))

print("\n== 6. Graph world, XM3: gap distance 1k -> 12k (weighted estimator, censored items at their bound) ==")
R1 = os.path.join(EXP, "synthetic", "results")
for run in ["XM3", "XM3r1", "XM3L", "XM3wd5"]:
    try:
        a = pd.read_csv(os.path.join(R1, f"{run}_s1000_macro_items.csv")); b = pd.read_csv(os.path.join(R1, f"{run}_macro_items.csv"))
    except FileNotFoundError as e:
        print(run, "missing", e.filename); continue
    a = a[a.type == "gap"].reset_index(drop=True); b = b[b.type == "gap"].reset_index(drop=True)
    sa, ca = s_strat(a); sb, cbb = s_strat(b)
    rng = np.random.default_rng(0); d = sb - sa
    bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(4000)]
    print(f"{run}: {sa.mean():.1f} -> {sb.mean():.1f}, change {d.mean():+.1f} [{np.percentile(bs,2.5):+.1f}, {np.percentile(bs,97.5):+.1f}] "
          f"(bootstrap seed 0); censored items 1k/12k {ca}/{cbb} of {len(d)}; rising {int((d>0).sum())}/{len(d)}")

print("\n== 7. How the running example was chosen ==")
w = World2b(World2bConfig(seed=0))
cand = []
steps = [500, 1000, 2000, 4000, 8000, 12000]
gs = {s: items("RW2", s) for s in steps}
for i, (s, t) in enumerate(w.test["gap"][:40]):
    uniq = len(w.solving_set(s, t)) == 1
    unc = all(np.isfinite(gs[st].S_strat[i]) for st in steps)
    if uniq and unc:
        cand.append(i + 1)
print(f"RW2 gap items with a unique solving concept and no censored checkpoint: {len(cand)} of 40: {cand}")
d12 = gs[12000].S_strat.values - gs[1000].S_strat.values
fin = np.isfinite(d12)
print(f"item 21: 1k->12k change {d12[20]:+.2f} bits; RW2 mean over uncensored items {np.nanmean(np.where(fin, d12, np.nan)):+.2f}")

print("\n== 8. Derived arithmetic quoted in the text ==")
print(f"search-budget factor for a 7.5- to 10.9-bit rise: {2**7.5:,.0f} to {2**10.9:,.0f}")
print(f"isolated-offset Adam rate 1.44*eta bits per step at eta=1e-3: {1e-3/math.log(2)*1000:.2f} bits per 1k steps")
print(f"doublings in the weight-decay windows: 12k-48k {math.log2(48/12):.2f}, 8k-24k {math.log2(24/8):.2f}")
for r in MAIN:
    a = at[(at.run == r) & (at.tilt == "absent")]
    bstar = a[a.retain >= 0.99].beta.max()
    c0 = a[a.beta == 0].comb.iloc[0]; c1 = a[a.beta == bstar].comb.iloc[0]
    print(f"{r}: absent tilt comb success {c0:.3f} -> {c1:.3f} (drop {100*(c0-c1):.1f} percentage points, keeps {100*c1/c0:.1f}%)")
print(f"Pythia COMB/seen ratios: F {-3.47/-7.15:.2f}, L {-0.53/-1.22:.2f}")
