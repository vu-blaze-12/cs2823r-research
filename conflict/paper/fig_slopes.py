"""Figure: recalibration slopes on real conflicts across all experiments (renormalised pairs, symmetric fit, person
bootstrap 95% CIs). Slope > 1 = compressed (underconfident) relative to the target. Reads values from the analysis files."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
COL = {"haiku": "#5f8f2e", "sonnet": "#2a78d6", "opus": "#c4522a", "reader": "#8a8984"}
INK, GRID = "#0b0b0b", "#e4e3df"
pooled = J("pilot15", "pooled.json"); ren = J("pilot11", "followup", "renorm.json")
rows = []  # (group label, model, slope, lo, hi)
rows.append(("Is X the true year?\nfirst 40 persons", "haiku", ren["haiku"]["slope_renormalised"][0], *ren["haiku"]["slope_renormalised"][1]))
for m in ("sonnet", "opus"):
    v = pooled[f"{m}/plain/old40"]; rows.append(("Is X the true year?\nfirst 40 persons", m, v["slope"], *v["ci95"]))
for m in ("sonnet", "opus"):
    v = pooled[f"{m}/plain/fresh95"]; rows.append(("Is X the true year?\n95 fresh persons*", m, v["slope"], *v["ci95"]))
for m in ("haiku", "sonnet", "opus"):
    f = os.path.join(ROOT, "pilot16", f"analysis_{m}.json")
    if os.path.exists(f):
        v = json.load(open(f))["test1_editor_question"]; rows.append(("Did editors keep X?\nexact gold, 135 persons*", m, v["slope"], *v["ci95"]))
f19 = os.path.join(ROOT, "pilot19", "explore_null.json")
if os.path.exists(f19):
    e = json.load(open(f19))
    for m in ("haiku", "sonnet", "opus"): rows.append(("Did editors keep X?\n131 fresh, unmemorized*", m, e[m]["slope"], *e[m]["ci95"]))
# identity cue on the same 131 persons, clean channel (Pilot 28)
if os.path.exists(os.path.join(ROOT, "pilot28", "analysis.json")):
    A = J("pilot28", "analysis.json")
    G1, G2 = "Did editors keep X? same 131,\nreal names, clean*", "Did editors keep X? same 131,\ninvented names, clean*"
    for g, arm in ((G1, "named"), (G2, "invented")):
        for m in ("sonnet", "opus"):
            v = A[f"desc_{m}"][arm]; sl = v["slope"]
            if arm == "invented": sl = A["T2_opus_invented_minus_named" if m == "opus" else "T3_sonnet_invented_minus_named"]["a"]  # 4-decimal value
            rows.append((g, m, sl, *v["ci95"]))
# second fresh screened set (Pilot 36, named arm) and non-typo conflicts (Pilot 38), clean channel
if os.path.exists(os.path.join(ROOT, "pilot36", "analysis.json")):
    v = J("pilot36", "analysis.json")["desc_fresh"]["named"]; rows.append(("Did editors keep X? 170 fresh,\nunmemorized, clean*", "opus", v["slope"], *v["ci95"]))
if os.path.exists(os.path.join(ROOT, "pilot38", "analysis.json")):
    v = J("pilot38", "analysis.json")["T1_all_slope_gt_1"]; rows.append(("Did editors keep X? 171 non-typo\n(20th c.), clean*", "opus", v["slope"], *v["ci95"]))
v = J("pilot17", "analysis_opus.json")["test1_revealed_slope"]; rows.append(("Did editors keep X? (bets)\nexact gold, 60 persons*", "opus", v["slope"], *v["ci95"]))
for m in ("sonnet", "opus"):
    v = J("pilot15", f"analysis_{m}.json"); rows.append(("Mechanical reader of the\nstated counts (no model)", "reader", v["qstar_slope_vs_editors"], *v["qstar_slope_ci95"]))
rows = rows[:-1]  # the reader is identical across the two models' item sets up to missing items; show one
groups = list(dict.fromkeys(r[0] for r in rows))
fig, ax = plt.subplots(figsize=(6.2, 4.9), dpi=200)
y, yt, yl = 0, [], []
for g in groups:
    rs = [r for r in rows if r[0] == g]; ys = []
    for _, m, s, lo, hi in rs:
        ax.plot([lo, hi], [y, y], color=COL[m], lw=1.6, solid_capstyle="round", zorder=2)
        ax.scatter([s], [y], s=30, color=COL[m], edgecolor="white", lw=1.2, zorder=3)
        ax.text(min(hi, 7.6) * 1.06, y, f"{round(s + 1e-9, 2):.2f}", va="center", fontsize=7.5, color=INK)
        ys.append(y); y -= 1
    yt.append(sum(ys) / len(ys)); yl.append(g); y -= 0.6
ax.axvline(1, color=INK, lw=0.9, ls="--", zorder=1)
ax.set_xscale("log"); ax.set_xlim(0.12, 10); ax.set_xticks([0.25, 0.5, 1, 2, 4, 8]); ax.set_xticklabels(["0.25", "0.5", "1", "2", "4", "8"])
ax.set_yticks(yt); ax.set_yticklabels(yl, fontsize=8); ax.tick_params(axis="x", labelsize=8)
ax.set_xlabel("recalibration slope (log scale; > 1 = underconfident)", fontsize=8)
ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
h = [plt.Line2D([], [], color=COL[m], marker="o", lw=1.6, label=l) for m, l in (("haiku", "Haiku"), ("sonnet", "Sonnet"), ("opus", "Opus"), ("reader", "count reader"))]
ax.legend(handles=h, fontsize=7.5, frameon=False, loc="upper left")
fig.text(0.01, 0.005, "* pre-registered replication or follow-up", fontsize=7)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "slopes.png")); print("saved figs/slopes.png", len(rows), "rows")
