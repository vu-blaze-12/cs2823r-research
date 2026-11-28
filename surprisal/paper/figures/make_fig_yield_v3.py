"""Main-text Figure 2: discovery yield and the imitation/discovery trade-off.

(a) Expected fraction of gap items found by best-of-N with a perfect verifier, N = 16,384, along training.
(b) Unforced per-sample combinational success (comb items in the reaction world, macro items in the graph world).
(c) Round 8: trade-off at the final (12k) reaction-world checkpoint, N = 16,384. Lines: novelty tilt toward the held-out
    class swept over beta (closed form; results/absent_tilt.csv, tilt == "class"); open circles: tilt toward ALL
    corpus-absent DEF strings at its beta* (same file, tilt == "absent"); squares: sampling temperature T = 1.5, 2
    (results/temp_summary.csv, step 12000); stars: the 1k checkpoint at T = 1 (temp_summary.csv, step 1000, T = 1).
Inputs: experiments/synthetic2/results/v3_discovery_yield.csv, absent_tilt.csv, temp_summary.csv (written by
analyze_v3.py, absent_tilt.py, analyze_temp.py) and experiments/discovery_yield.csv (graph world). Nothing recomputed.
(Round 6-7 version had the N = 1,024 coverage in panel (b); those numbers are in App. Table "Discovery yield".)
Run: ../../.venv/bin/python make_fig_yield_v3.py   (writes fig_yield_v3.pdf next to this file)
"""
import os, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__))
E = os.path.join(H, "..", "..", "experiments")
R2 = os.path.join(E, "synthetic2", "results")
rw = pd.read_csv(os.path.join(R2, "v3_discovery_yield.csv"))
gw = pd.read_csv(os.path.join(E, "discovery_yield.csv"))
at = pd.read_csv(os.path.join(R2, "absent_tilt.csv"))
ts = pd.read_csv(os.path.join(R2, "temp_summary.csv"))
STEPS = [500, 1000, 2000, 4000, 8000, 12000]
VERM, BLUE, GREEN, ORANGE, PURPLE, BLACK = "#D55E00", "#0072B2", "#009E73", "#E69F00", "#CC79A7", "#000000"
RW = {"RW2": (VERM, "o"), "RW2r1": (ORANGE, "s"), "RW2s2": (PURPLE, "^"), "RW2r2": (BLACK, "D")}
GW = {"W1:XM3": (BLUE, "o", "XM3"), "W1:XM3s2": (GREEN, "s", "XM3s2"), "W1:XM3r1": ("#56B4E9", "^", "XM3r1"),
      "W1:XM3L": ("#7f7f7f", "D", "XM3L")}
plt.rcParams.update({"font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False,
                     "lines.linewidth": 1.2, "lines.markersize": 3.0})
fig, ax = plt.subplots(1, 3, figsize=(6.75, 2.25), gridspec_kw={"width_ratios": [1, 1, 1.25]})
for a, (col, title) in zip(ax[:2], [("cov_16384", "(a) gap items found, $N{=}16{,}384$"),
                                    ("comb_success", "(b) comb. success")]):
    for run, (c, m) in RW.items():
        g = rw[rw.run == run].set_index("step").loc[STEPS]
        a.plot(STEPS, g[col], m + "-", c=c, label=run)
    for run, (c, m, lab) in GW.items():
        g = gw[gw.run == run].set_index("step").loc[STEPS]
        a.plot(STEPS, g[col], m + "--", c=c, mfc="none", label=lab)
    a.set_title(title, fontsize=7.5); a.set_xscale("log", base=2); a.set_xticks(STEPS)
    a.set_xticklabels(["0.5k", "1k", "2k", "4k", "8k", "12k"]); a.minorticks_off()
    a.set_xlabel("training step"); a.set_ylim(-0.02, 1.02); a.grid(alpha=0.25, lw=0.5)
ax[0].set_ylabel("fraction")
c3 = ax[2]
# Round 12: x = 1 - comb success on a log axis (reversed, so better imitation is to the right), which spreads the
# points that all sit near comb success 1; larger markers.
fx = lambda comb: (1 - comb).clip(lower=1e-3)
for run, (c, m) in RW.items():
    cl = at[(at.run == run) & (at.tilt == "class")].sort_values("beta")
    c3.plot(fx(cl.comb), cl.cov16384, "-", c=c, lw=1.3)
    ab = at[(at.run == run) & (at.tilt == "absent") & (at.retain >= 0.99)]
    b = ab.loc[[ab.beta.idxmax()]]
    c3.plot(fx(b.comb), b.cov16384, "o", c=c, mfc="white", ms=5, mew=1.1)
    t = ts[(ts.run == run) & (ts.step == 12000) & (ts["T"].isin([1.5, 2.0]))]
    c3.plot(fx(t.comb), t.cov16384, "s", c=c, ms=4.5, alpha=0.85)
    e = ts[(ts.run == run) & (ts.step == 1000) & (ts["T"] == 1.0)]
    c3.plot(fx(e.comb), e.cov16384, "*", c=c, ms=9, mec="k", mew=0.4)
    f = ts[(ts.run == run) & (ts.step == 12000) & (ts["T"] == 1.0)]
    c3.plot(fx(f.comb), f.cov16384, "x", c=c, ms=5, mew=1.2)
c3.set_xscale("log"); c3.set_xlim(0.8, 0.003); c3.set_ylim(-0.02, 1.02); c3.grid(alpha=0.25, lw=0.5)
c3.set_xticks([0.5, 0.1, 0.02, 0.005]); c3.set_xticklabels(["0.5", "0.1", "0.02", "0.005"]); c3.minorticks_off()
c3.set_xlabel("1 $-$ comb. success (log; better $\\rightarrow$)")
c3.set_title("(c) final ckpt: gap found vs. imitation", fontsize=7.5)
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="center right", frameon=False, fontsize=6.2, title="solid: reaction\ndashed: graph",
           title_fontsize=5.9)
plt.tight_layout(rect=(0, 0, 0.885, 1), w_pad=0.5); plt.savefig(os.path.join(H, "fig_yield_v3.pdf"))
