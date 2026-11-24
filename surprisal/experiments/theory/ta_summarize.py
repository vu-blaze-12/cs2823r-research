import json, math, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "ta_log_tab.json")))
log = d["log"]
print("| t | ‖θ‖ | in-support KL/query | KL k=4 | KL k=5 | KL k=6 | S k=4 | S k=5 | S k=6 | KL−S k=5–6 |")
print("|---|---|---|---|---|---|---|---|---|---|")
for r in log:
    if r["t"] in (0, 10, 100, 1000, 3162, 10000, 31623, 100000):
        klms = (r["KL_k5"] - r["S_k5"] + r["KL_k6"] - r["S_k6"]) / 2
        print(f"| {r['t']} | {r['norm']:.0f} | {r['inKL_per_query']:.3f} | {r['KL_k4']:.2f} | {r['KL_k5']:.2f} | {r['KL_k6']:.2f} | {r['S_k4']:.2f} | {r['S_k5']:.2f} | {r['S_k6']:.2f} | {klms:.2f} |")
# late-time slopes per query vs ln t and vs norm
late = [r for r in log if r["t"] >= 10000]
t = np.array([r["t"] for r in late]); nrm = np.array([r["norm"] for r in late])
print("norm vs ln t slope (late):", np.polyfit(np.log(t), nrm, 1)[0])
for k in (4, 5, 6):
    S = np.array([r[f"Sq_k{k}"] for r in late]); KL = np.array([r[f"KLq_k{k}"] for r in late])
    ins = np.array(d["inside"][str(k)])
    sS = np.polyfit(nrm, S, 1)[0]; sK = np.polyfit(nrm, KL, 1)[0]     # per query slopes d/d||θ||
    grow = sS > 1e-3
    print(f"k={k}: outside-closure {np.sum(~ins)}/{len(ins)}; dS/d‖θ‖ mean outside {sS[~ins].mean() if (~ins).any() else float('nan'):.4f}, inside {sS[ins].mean():.5f};"
          f" queries with growing S: {grow.sum()} (outside among them: {np.sum(grow & ~ins)}); dKL/d‖θ‖ mean {sK.mean():.4f}, frac KL growing {np.mean(sK>1e-3):.2f};"
          f" S at end outside {S[-1][~ins].mean() if (~ins).any() else float('nan'):.1f} inside {S[-1][ins].mean():.2f}")
