"""Secondary analyses S1-S4 exactly as specified in PREREG.md "Addendum" (written before any fine-tuned checkpoint).
Outside the Holm family; 95% item-bootstrap CIs, no multiplicity correction.

  python secondary.py --runs QRW0 [QRW1]          -> logs/secondary_<runs>.out (stdout)
"""
import argparse
import os

import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
STEPS = [50, 100, 200, 500, 1000, 2000]
rng = np.random.default_rng(0)


def load(run, step):
    return pd.read_csv(os.path.join(H, "results", f"{run}_s{step}_items.csv"))


def boot(x, B=10000):
    x = np.asarray(x, float); i = rng.integers(0, len(x), (B, len(x)))
    return float(x.mean()), *np.percentile(x[i].mean(1), [2.5, 97.5])


def tilt(d, key, eps=0.01, betas=np.arange(0, 30.25, 0.25)):
    """beta* on comb+base (retention >= 1-eps); returns beta*, per-item p at beta* and at 0 for gap items."""
    g = d[d.type == "gap"]; o = d[d.type != "gap"]
    pa_o = o[key].values; pa_g = g[key].values
    best = 0.0
    for b in betas:
        if np.mean(1 / (1 + (2 ** b - 1) * pa_o)) >= 1 - eps:
            best = b
    p0 = g.p_strat.clip(lower=0).values
    pb = np.minimum(2 ** best * p0 / (1 + (2 ** best - 1) * pa_g), 1)
    return best, p0, pb


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", required=True); a = ap.parse_args()
    for run in a.runs:
        D = {s: load(run, s) for s in STEPS}
        print(f"=== {run}")
        # S1: label-free concept-absent tilt (new-class + non-concept DEF lines) at step 2000; class tilt for reference
        d = D[2000].copy(); d["p_absent_concept"] = d.p_def_new + d.p_def_zero
        for name, key in [("S1 concept-absent tilt", "p_absent_concept"), ("(ref) class tilt", "p_def_new")]:
            b, p0, pb = tilt(d, key)
            for N in [1024, 16384]:
                gain = (1 - (1 - pb) ** N) - (1 - (1 - p0) ** N)
                m, lo, hi = boot(gain)
                print(f"  {name}: beta*={b:.2f}  cov{N} {np.mean(1 - (1 - p0) ** N):.3f} -> {np.mean(1 - (1 - pb) ** N):.3f}"
                      f"  gain {m:+.3f} [{lo:+.3f}, {hi:+.3f}]")
        # S2: gate at 500 and 1000
        for s in [500, 1000]:
            g = D[s][D[s].type == "gap"]; c = D[s][D[s].type == "comb"]
            num = g.p_D_given_solving_def_weighted.mean(); den = c.p_D_given_pstar_def.mean()
            print(f"  S2 gate step {s}: P(D|solving new DEF) {num:.3f} / P(D|P_* DEF) {den:.3f} = {num / den:.2f}"
                  f" -> {'PASS' if num / den >= 0.5 else 'FAIL'}")
        # S3: coverage peak
        for N in [1024, 16384]:
            cov = {s: float(np.mean(1 - (1 - D[s][D[s].type == 'gap'].p_strat.clip(lower=0)) ** N)) for s in STEPS}
            pk = max(cov, key=cov.get)
            print(f"  S3 cov{N} by step {dict((k, round(v, 3)) for k, v in cov.items())}; peak at {pk}"
                  f" -> {'as predicted (not 2000)' if pk != 2000 else 'NOT as predicted'}")
        # S4: need detection at 2000
        g = D[2000][D[2000].type == "gap"]; o = D[2000][D[2000].type != "gap"]
        r = g.p_def_new.mean() / o.p_def_new.mean()
        lr = []
        for _ in range(10000):
            gi = rng.integers(0, len(g), len(g)); oi = rng.integers(0, len(o), len(o))
            lr.append(np.log2(g.p_def_new.values[gi].mean() / o.p_def_new.values[oi].mean()))
        print(f"  S4 need ratio at 2000: {r:.1f}x  (log2 {np.log2(r):.2f} [{np.percentile(lr, 2.5):.2f}, {np.percentile(lr, 97.5):.2f}])"
              f" -> {'> 1 as predicted' if np.percentile(lr, 2.5) > 0 else 'not > 1'}")


if __name__ == "__main__":
    main()
