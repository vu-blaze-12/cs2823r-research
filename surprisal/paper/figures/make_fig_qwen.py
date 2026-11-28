"""Main-text Figure 3 (Round 14): pretrained reaction-world arm, Qwen2.5-0.5B fine-tuned on world2b rendered as text.
Both pre-registered seeds (QRW0 solid, QRW1 dashed) and the non-pre-registered extension seed QRW2 (dotted, lighter);
experiments/pretrained2/PREREG.md, RESULTS.md.

(a) Any-new DEF bits on gap queries vs. on comb/base queries (need detection is the gap between them).
(b) Within-direction-filter recognition on gap queries vs. its chance level.
(c) Gap coverage by best-of-N with a perfect verifier (N = 1,024 and 16,384), per-sample comb success,
    and the share of gap items reachable under top-p 0.95.
Step 0 is the few-shot base model (a different conditioning context; plotted as an open marker at x = 25).
Inputs: experiments/pretrained2/results/QRW{0,1}_s{50,...,2000}_items.csv and QRW_s0_fs_items.csv (written by
evaluate.py). Coverage = mean over gap items of 1 - (1 - p_strat)^N, as in secondary.py. Nothing else is computed.
Run: ../../.venv/bin/python make_fig_qwen.py   (writes fig_qwen.pdf next to this file)
"""
import os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(H, "..", "..", "experiments", "pretrained2", "results")
STEPS = [50, 100, 200, 500, 1000, 2000]
VERM, BLUE, GREEN, ORANGE, PURPLE, BLACK, GREY = "#D55E00", "#0072B2", "#009E73", "#E69F00", "#CC79A7", "#000000", "#9a9a9a"
plt.rcParams.update({"font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False,
                     "lines.linewidth": 1.3, "lines.markersize": 3.5})
DS = {r: {s: pd.read_csv(os.path.join(R, f"{r}_s{s}_items.csv")) for s in STEPS} for r in ["QRW0", "QRW1", "QRW2"]}
F = pd.read_csv(os.path.join(R, "QRW_s0_fs_items.csv"))
gap = lambda d: d[d.type == "gap"]; cb = lambda d: d[d.type != "gap"]
X0 = 25  # where the few-shot step-0 point is drawn (the same base model for both seeds)
fig, ax = plt.subplots(1, 3, figsize=(6.75, 1.75))
a, b, c = ax
for r, ls, lab in [("QRW0", "-", " (seed 0)"), ("QRW1", "--", " (seed 1)"), ("QRW2", ":", " (seed 2)")]:
    D = DS[r]; first = r == "QRW0"; al = 0.55 if r == "QRW2" else 1.0
    a.plot(STEPS, [-gap(D[s]).log2_p_def_new.mean() for s in STEPS], "o" + ls, c=VERM, label="gap queries" if first else None, alpha=al)
    a.plot(STEPS, [-cb(D[s]).log2_p_def_new.mean() for s in STEPS], "s" + ls, c=GREY, label="comb/base queries" if first else None, alpha=al)
    b.plot(STEPS, [gap(D[s]).share_dir.mean() for s in STEPS], "o" + ls, c=BLUE, label="within-filter recognition" if first else None, alpha=al)
    for N, m, col in [(1024, "o", VERM), (16384, "^", ORANGE)]:
        c.plot(STEPS, [np.mean(1 - (1 - gap(D[s]).p_strat.clip(lower=0)) ** N) for s in STEPS], m + ls, c=col, alpha=al,
               label=f"gap found\n($N$={N:,})" if first else None)
    c.plot(STEPS, [(lambda d: (d.succ / d.N).mean())(D[s][D[s].type == "comb"]) for s in STEPS], "s" + ls, c=GREEN, label="comb success" if first else None, alpha=al)
    c.plot(STEPS, [gap(D[s])["reach_topp0.95"].mean() for s in STEPS], "d" + {"QRW0": "-", "QRW1": "--", "QRW2": ":"}[r], c=BLACK, lw=1.0, alpha=al,
           label="gap reachable\n(top-$p$ 0.95)" if first else None)
b.plot(STEPS, [gap(DS["QRW0"][s]).chance_dir.mean() for s in STEPS], ":", c=BLUE, lw=0.9, label="chance")
a.plot([X0], [-gap(F).log2_p_def_new.mean()], "o", c=VERM, mfc="white")
b.plot([X0], [gap(F).share_dir.mean()], "o", c=BLUE, mfc="white")
a.set_ylabel("any-new DEF bits"); a.set_title("(a) proposing any new definition", fontsize=7.5)
b.set_ylim(0, 1); b.set_title("(b) recognition", fontsize=7.5)
c.set_ylim(-0.02, 1.02); c.set_title("(c) discovery vs. imitation", fontsize=7.5)

for x in ax:
    x.set_xscale("log"); x.set_xticks([X0] + STEPS); x.set_xticklabels(["0*", "50", "100", "200", "500", "1k", "2k"])
    x.minorticks_off(); x.set_xlabel("fine-tuning step"); x.grid(alpha=0.25, lw=0.5)
    if x is not c:
        x.legend(fontsize=5.6, frameon=False, loc="upper left")
c.legend(fontsize=5.6, frameon=False, loc="center left", bbox_to_anchor=(1.0, 0.5))
plt.tight_layout(w_pad=0.5, rect=(0, 0, 0.98, 1)); plt.savefig(os.path.join(H, "fig_qwen.pdf"))
