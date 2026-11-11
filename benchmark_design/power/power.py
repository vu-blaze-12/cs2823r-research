"""How many items does the benchmark need? Variance components from the clean run, then sample sizes.

Run from the project root after score_clean.py:  python3 -I benchmark_design/power/power.py

Model (Miller 2024, "Adding Error Bars to Evals"): item i has true mean mu_i; we average k samples per item.
  Var(benchmark mean) = (sigma_b^2 + sigma_w^2 / k) / n
Paired comparison of conditions X, Y on the same n items:
  Var(mean diff) = (sigma_bd^2 + (sigma_wX^2 + sigma_wY^2) / k) / n
  n needed for power 0.8 at two-sided alpha 0.05:  n = (1.96 + 0.84)^2 * (sigma_bd^2 + (sigma_wX^2 + sigma_wY^2)/k) / Delta^2
sigma_b^2 is estimated by method of moments: var(item means) - mean(within-item variance)/k_obs, floored at 0.
"""
import csv, json, math, os, statistics as st, collections

ROOT = os.getcwd()
rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "benchmark_design/clean_run/scored_clean.csv"))) if r["source"] == "clean"]
Z = (1.96 + 0.8416) ** 2

def comps(cond, metric):
    by = collections.defaultdict(list)
    for r in rows:
        if r["protocol"] == cond:
            by[r["item"]].append(float(r[metric]))
    means = {i: st.mean(v) for i, v in by.items()}
    wvar = st.mean(st.variance(v) for v in by.values() if len(v) > 1)
    kobs = st.mean(len(v) for v in by.values())
    bvar = max(0.0, (st.variance(means.values()) if len(means) > 1 else 0.0) - wvar / kobs)
    return means, wvar, bvar, by

out = {"note": "Estimated on the clean run's discriminating items only (A, D2, L1, V1, V4, C); a real pool mixes in easier items, which lowers sigma_w and changes sigma_b.", "single_condition": {}, "paired": {}}
for metric in ("score_l1", "score_l9"):
    for cond in ("P1", "P2", "P4L1", "P4L9"):
        means, wvar, bvar, by = comps(cond, metric)
        se = {k: math.sqrt((bvar + wvar / k) / 100) for k in (1, 5, 10)}
        out["single_condition"][f"{cond}|{metric}"] = {"items": sorted(means), "sigma_w2": round(wvar, 3), "sigma_b2": round(bvar, 3),
                                                        "SE_of_mean_at_n100": {f"k={k}": round(v, 3) for k, v in se.items()}}
    for x, y in (("P2", "P1"), ("P4L1", "P2"), ("P4L9", "P2"), ("P4L9", "P4L1")):
        mx, wx, _, _ = comps(x, metric)
        my, wy, _, _ = comps(y, metric)
        common = sorted(set(mx) & set(my))
        d = [mx[i] - my[i] for i in common]
        kobs = 10
        bd = max(0.0, (st.variance(d) if len(d) > 1 else 0.0) - (wx + wy) / kobs)
        need = {}
        for delta in (0.05, 0.1, 0.2, 0.5):
            for k in (1, 5, 10):
                need[f"Delta={delta},k={k}"] = math.ceil(Z * (bd + (wx + wy) / k) / delta ** 2)
        out["paired"][f"{x}-vs-{y}|{metric}"] = {"items": common, "observed_mean_diff": round(st.mean(d), 3),
                                                 "sigma_bd2": round(bd, 3), "sigma_wX2+sigma_wY2": round(wx + wy, 3), "n_items_needed": need}
json.dump(out, open(os.path.join(ROOT, "benchmark_design/power/power_summary.json"), "w"), indent=1)
for k, v in out["single_condition"].items():
    print(f"{k:16s} sigma_w2={v['sigma_w2']:7.3f} sigma_b2={v['sigma_b2']:7.3f}  SE(n=100) {v['SE_of_mean_at_n100']}")
for k, v in out["paired"].items():
    n = v["n_items_needed"]
    print(f"{k:24s} diff={v['observed_mean_diff']:6.2f} sigma_bd2={v['sigma_bd2']:6.3f} wsum={v['sigma_wX2+sigma_wY2']:6.3f} | n for Δ=0.1: k1={n['Delta=0.1,k=1']} k5={n['Delta=0.1,k=5']} k10={n['Delta=0.1,k=10']} | Δ=0.2,k5={n['Delta=0.2,k=5']} | Δ=0.5,k5={n['Delta=0.5,k=5']}")
