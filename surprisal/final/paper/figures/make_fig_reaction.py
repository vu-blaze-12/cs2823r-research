"""Main-text Figure 1 (Round 6 reframe): the reaction world, four runs.

(a) Recognised, then suppressed: bits to write ANY never-used (new-class) definition (rising) and selection bits
    -log2 P(solving | new-class DEF), against the chance level of selection (dashed).
(b) Distance: gap-item S (exact-weighted stratified estimator S_strat), combinational and base S.
(c) Rational baselines: transformer invention bits against Witten-Bell counters of order 2..6 and PPM-C, trained on
    the same token stream (stream w0m0, the RW2 world/sampler; the other streams are in App. Table).
Inputs: experiments/synthetic2/results/v3_horizon_{RUN}.csv, v3_baselines.csv (written by analyze_v3.py), and
(Round 7) recog_chance_items.csv (written by recog_chance.py) for the direction-aware chance level.
Nothing is recomputed here.
Run: ../../.venv/bin/python make_fig_reaction.py   (writes fig_reaction.pdf next to this file)
"""
import os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(H, "..", "..", "experiments", "synthetic2", "results")
STEPS = [500, 1000, 2000, 4000, 8000, 12000]
RUNS = ["RW2", "RW2r1", "RW2s2", "RW2r2"]
VERM, BLUE, GREEN, ORANGE, PURPLE, BLACK, GREY = "#D55E00", "#0072B2", "#009E73", "#E69F00", "#CC79A7", "#000000", "#9a9a9a"
MK = {"RW2": "o", "RW2r1": "s", "RW2s2": "^", "RW2r2": "D"}
plt.rcParams.update({"font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False,
                     "lines.linewidth": 1.2, "lines.markersize": 3.0})
hz = {r: pd.read_csv(os.path.join(R, f"v3_horizon_{r}.csv")).set_index("step").loc[STEPS] for r in RUNS}
fig, ax = plt.subplots(1, 3, figsize=(6.75, 2.05))

a = ax[0]
for r in RUNS:
    a.plot(STEPS, hz[r].anynew, MK[r] + "-", c=VERM, alpha=0.8, label="any new-class DEF" if r == "RW2" else None)
    a.plot(STEPS, hz[r].sel, MK[r] + "-", c=BLUE, alpha=0.8, label="pick the solving one (selection)" if r == "RW2" else None)
a.axhline(hz["RW2"].chance.iloc[0], c=BLUE, ls="--", lw=0.9, label="selection at uniform chance")
rc = pd.read_csv(os.path.join(R, "recog_chance_items.csv"))
rc = rc[rc.run.isin(RUNS) & (rc.step == 500)]
a.axhline((-np.log2(rc.chance_dir)).mean(), c=BLUE, ls=":", lw=1.0, label="direction-aware chance")
a.set_ylim(0, 21); a.set_ylabel("bits (mean over 40 gap items)")
a.set_title("(a) recognised, then suppressed", fontsize=7.5)

b = ax[1]
for r in RUNS:
    b.plot(STEPS, hz[r].S_strat, MK[r] + "-", c=VERM, alpha=0.8, label="gap $S_M$" if r == "RW2" else None)
    b.plot(STEPS, hz[r].comb_S, MK[r] + "-", c=GREEN, alpha=0.8, label="combinational $S_M$" if r == "RW2" else None)
    b.plot(STEPS, hz[r].base_S, MK[r] + ":", c=GREY, alpha=0.9, label="base $S_M$" if r == "RW2" else None)
b.set_ylim(-0.5, 21); b.set_ylabel("distance $S_M$ (bits)")
b.set_title("(b) gap recedes, recombination arrives", fontsize=7.5)

c = ax[2]
bl = pd.read_csv(os.path.join(R, "v3_baselines.csv"))
w = bl[bl.stream == "w0m0"].set_index("model")
for i, n in enumerate([2, 3, 4, 5, 6]):
    c.plot(STEPS, [w.loc[f"WB{n}", f"inv_{s}"] for s in STEPS], "-", c=BLACK, alpha=0.25 + 0.15 * i, lw=0.9)
    c.text(12000 * 1.08, w.loc[f"WB{n}", "inv_12000"], f"WB{n}", fontsize=5.8, va="center")
c.plot(STEPS, [w.loc["PPMC", f"inv_{s}"] for s in STEPS], "--", c=PURPLE, lw=1.2, label="PPM-C (variable order)")
for r in RUNS:
    c.plot(STEPS, hz[r].inv, MK[r] + "-", c=VERM, alpha=0.8, label="transformers" if r == "RW2" else None)
c.set_ylim(0, 85); c.set_xlim(420, 20000); c.set_ylabel("invention bits")
c.set_title("(c) against rational counters", fontsize=7.5)

for x in ax:
    x.set_xscale("log", base=2); x.set_xticks(STEPS); x.set_xticklabels(["0.5k", "1k", "2k", "4k", "8k", "12k"])
    x.minorticks_off(); x.set_xlabel("training step"); x.grid(alpha=0.25, lw=0.5)
    x.legend(fontsize=5.9, frameon=False, loc="upper left")
plt.tight_layout(w_pad=0.6); plt.savefig(os.path.join(H, "fig_reaction.pdf"))
