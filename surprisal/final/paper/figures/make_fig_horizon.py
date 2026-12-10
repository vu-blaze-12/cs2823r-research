"""Main-text Figure 1 of the revised paper (review W1/W2/W5/W10).

(a) XM3: gap-item distance with the P(DEF)-weighted estimator (censored items at their one-sided 95% lower bound),
    exact invention bits, and base / combinational macro distance; thin grey lines: gap S of the other interpolating runs
    XM3s2 (model-seed replicate), XM3r1 (new graph and seed), XM3L (11.6M params), XM3wd5 (weight decay 0.5).
    Round 6: XM3s2 added and the legend names each run (the old legend called XM3r1/XM3L/XM3wd5 "replicates").
(b) Invention bits for interpolating CE (XM3), label smoothing 0.05 (XM3ls) and a Witten-Bell trigram counting
    imitator (same data as experiments/synthetic/figures/fig_mechanism.png, re-plotted at paper size).
(c) First-token logit gap on gap queries (mean over the 30 items), all runs.
Inputs: experiments/synthetic/results/{TAG}[_s{step}]_macro_items.csv, ngram_invention.csv.
Run: ../../.venv/bin/python make_fig_horizon.py   (writes fig_horizon_revised.pdf next to this file)
"""
import os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(H, "..", "..", "experiments", "synthetic", "results")
STEPS = [500, 1000, 2000, 4000, 8000, 12000]
def items(t, s): return pd.read_csv(os.path.join(R, f"{t}_s{s}_macro_items.csv" if s != 12000 else f"{t}_macro_items.csv"))
def gap(t, s): return items(t, s).query("type=='gap'")
def S_w(g): return np.where(g.p_strat > 0, g.S_strat, g.S_strat_lb_if_zero)
def S_plug(d): return (-np.log2((d.succ / d.N).clip(lower=0.5 / 512))).mean()
VERM, BLUE, GREEN, ORANGE, PURPLE, BLACK, GREY = "#D55E00", "#0072B2", "#009E73", "#E69F00", "#CC79A7", "#000000", "#9a9a9a"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 1.6, "lines.markersize": 4.5})
fig, ax = plt.subplots(1, 3, figsize=(12, 3.5))

a = ax[0]
for t, ls in [("XM3s2", "-"), ("XM3r1", "--"), ("XM3L", "-."), ("XM3wd5", ":")]:
    a.plot(STEPS, [S_w(gap(t, s)).mean() for s in STEPS], ls, c=GREY, lw=0.9, zorder=1, label=f"gap $S_M$, {t}")
a.plot(STEPS, [S_w(gap("XM3", s)).mean() for s in STEPS], "o-", c=VERM, label="gap $S_M$, XM3 (weighted)")
a.plot(STEPS, [(-np.log2(gap("XM3", s).p_def_solving)).mean() for s in STEPS], "s--", c=ORANGE, label="gap: invention bits")
a.plot(STEPS, [S_plug(items("XM3", s).query("type=='macro'")) for s in STEPS], "^-", c=BLUE, label="macro $S_M$")
a.plot(STEPS, [S_plug(items("XM3", s).query("type=='base'")) for s in STEPS], "v-", c=GREEN, label="base $S_M$")
a.set_ylim(-1, 41)
a.set_ylabel("bits (mean over items)"); a.set_title("(a) XM3: gap items recede", fontsize=9)

b = ax[1]
ng = pd.read_csv(os.path.join(R, "ngram_invention.csv")).set_index("step")
b.plot(STEPS, ng.loc[STEPS, "inv"], "D:", c=BLACK, label="counting (WB trigram)")
for t, c, m, lab in [("XM3", VERM, "o", "CE (XM3)"), ("XM3ls", BLUE, "s", "label smooth. (XM3ls)")]:
    b.plot(STEPS, [(-np.log2(gap(t, s).p_def_solving)).mean() for s in STEPS], m + "-", c=c, label=lab + ": invention")
    b.plot(STEPS, [(-np.log2(gap(t, s).p_def_new)).mean() for s in STEPS], m + "--", c=c, alpha=0.55, mfc="none", label=lab + ": any new DEF")
b.set_ylim(6, 43); b.set_ylabel("bits (30 gap items)"); b.set_title("(b) invention bits by imitator", fontsize=9)

c = ax[2]
for t, col, m in [("XM3", VERM, "o"), ("XM3s2", GREEN, "+"), ("XM3r1", PURPLE, "x"), ("XM3L", BLACK, "D"), ("XM3wd5", ORANGE, "v"), ("XM3ls", BLUE, "s")]:
    c.plot(STEPS, [gap(t, s).first_logit_gap_nats.mean() for s in STEPS], m + "-", c=col, label=t)
c.set_ylim(0.8, 9.5); c.legend(ncol=2); c.set_ylabel("first-token logit gap (nats)"); c.set_title("(c) logit gap on gap queries", fontsize=9)

for x in ax:
    x.set_xscale("log", base=2); x.set_xticks(STEPS); x.set_xticklabels(["0.5k", "1k", "2k", "4k", "8k", "12k"])
    x.minorticks_off(); x.set_xlabel("training step"); x.grid(alpha=0.25, lw=0.5)
    x.legend(fontsize=6.8, frameon=False, loc="upper left", ncol=2 if x is c else 1)
plt.tight_layout(); plt.savefig(os.path.join(H, "fig_horizon_revised.pdf"))
