"""Pre-registered analysis of the constant-LR weight-decay runs (WD_PREREG.md). Reads results/wd_items_<run>_s<step>.csv."""
import glob
import os

import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
WIN = {"RW2c_wd0.1": [12000, 16000, 24000, 32000, 40000, 48000], "RW2c_wd0": [8000, 12000, 16000, 24000],
       "RW2c_wd0.03": [8000, 12000, 16000, 24000]}
rng = np.random.default_rng(0)


def mat(run, steps):
    cols = []
    for s in steps:
        f = os.path.join(H, "results", f"wd_items_{run}_s{s}.csv")
        if not os.path.exists(f):
            return None
        cols.append(pd.read_csv(f).sort_values("item").anynew_bits.values)
    return np.stack(cols, 1)   # items x steps


def slopes(M, steps):
    x = np.log2(steps); x = x - x.mean()
    return (M - M.mean(1, keepdims=True)) @ x / (x ** 2).sum()   # per-item OLS slope, bits per doubling


def boot(v, B=4000):
    idx = rng.integers(0, len(v), (B, len(v)))
    return v.mean(), *np.percentile(v[idx].mean(1), [2.5, 97.5])


def main():
    res = {}
    for run, steps in WIN.items():
        M = mat(run, steps)
        if M is None:
            print(f"{run}: window incomplete"); continue
        sl = slopes(M, steps); m, lo, hi = boot(sl); res[run] = (m, lo, hi)
        print(f"{run}: late slope {m:+.2f} [{lo:+.2f}, {hi:+.2f}] bits/doubling over {steps}; means {np.round(M.mean(0), 2)}")
    common = [12000, 16000, 24000]
    A, B = mat("RW2c_wd0", common), mat("RW2c_wd0.1", common)
    if A is not None and B is not None:
        d = slopes(A, common) - slopes(B, common); m, lo, hi = boot(d)
        print(f"H1 slope(wd0) - slope(wd0.1) over 12k-24k: {m:+.2f} [{lo:+.2f}, {hi:+.2f}] -> {'SUPPORTED' if lo > 0 else 'not supported'}")
    if "RW2c_wd0.1" in res:
        m, lo, hi = res["RW2c_wd0.1"]
        print(f"H2 wd0.1 plateau (CI includes 0 and upper < 0.75): {'SUPPORTED' if lo <= 0 <= hi and hi < 0.75 else 'not supported'}")
    if "RW2c_wd0" in res:
        m, lo, hi = res["RW2c_wd0"]
        print(f"H3 wd0 keeps rising (lower > 0.75): {'SUPPORTED' if lo > 0.75 else 'not supported'}")
    if len(res) == 3:
        print("H4 ordering (point estimates) wd0 > wd0.03 > wd0.1:",
              res["RW2c_wd0"][0] > res["RW2c_wd0.03"][0] > res["RW2c_wd0.1"][0])


if __name__ == "__main__":
    main()
