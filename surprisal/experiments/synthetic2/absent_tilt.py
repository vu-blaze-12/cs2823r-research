"""Stress test of novelty-tilted decoding: tilt toward ALL corpus-absent DEF strings, not just the held-out class.

The corpus only writes canonical DEF lines of the 92 known compositions.  Corpus-absent DEF strings are therefore
  (i) every ordering/effect of the new class (the right ideas live here),
  (ii) non-canonical orderings of known compositions, and
  (iii) DEF lines whose net effect is no concept (wasteful or self-cancelling).
A practitioner who only knows "this line never occurred in training" must tilt all of them.
Closed form (as novelty_tilt.py, verified by tilt_sample.py for the class-only tilt):
    Z(q) = 1 + (2^b - 1) p_absent(q);   gap: 2^b p_strat / Z;   comb: >= success / Z.
(Gap solving strings are all corpus-absent, so p_strat scales by 2^b exactly.)
Per-item masses are computed here by teacher forcing (CPU ok).  Writes results/absent_tilt.csv.
"""
import os
import sys

import numpy as np
import pandas as pd

from common2 import HERE, def_strings, load, seq_log2p

RUNS = ["RW2", "RW2r1", "RW2s2", "RW2r2"]
BETAS = np.arange(0, 20.5, 0.5)


def masses(run):
    model, w, _ = load(os.path.join(HERE, "ckpt", run + ".pt"))
    ds = def_strings(w)
    strings = [x for x, _, _ in ds]
    cid = np.array([c for _, c, _ in ds]); canon = np.array([k for _, _, k in ds])
    absent = ~(np.isin(cid, w.known) & canon)
    new = np.isin(cid, w.new)
    rows = []
    for typ in ["gap", "comb", "base"]:
        for (s, t) in w.test[typ][:40]:
            p = 2.0 ** seq_log2p(model, w.query(s, t), strings)
            rows.append(dict(type=typ, s=str(tuple(s)), t=str(tuple(t)), p_absent=p[absent].sum(), p_new_all=p[new].sum(),
                             p_noncanon_known=p[np.isin(cid, w.known) & ~canon].sum(), p_nonconcept=p[cid == -2].sum()))
    return pd.DataFrame(rows), int(absent.sum() // 4), int(new.sum() // 4)


def main():
    out = []
    for run in RUNS:
        m, n_abs, n_new = masses(run)
        d = pd.read_csv(os.path.join(HERE, "results", f"{run}_items.csv"))
        d = d.merge(m, on=["type", "s", "t"])
        g = d[d.type == "gap"]; o = d[d.type != "gap"]; c = d[d.type == "comb"]
        print(f"{run}: absent op-sequences {n_abs} (new-class {n_new}); mean mass on gap queries: absent "
              f"{g.p_absent.mean():.2e}, new {g.p_new_all.mean():.2e}, noncanon-known {g.p_noncanon_known.mean():.2e}, "
              f"non-concept {g.p_nonconcept.mean():.2e}", flush=True)
        for b in BETAS:
            for kind, col in [("class", "p_def_new"), ("absent", "p_absent")]:
                Zg = 1 + (2 ** b - 1) * g[col]; Zo = 1 + (2 ** b - 1) * o[col]; Zc = 1 + (2 ** b - 1) * c[col]
                p = np.minimum(2 ** b * g.p_strat.clip(lower=0) / Zg, 1)
                out.append(dict(run=run, tilt=kind, beta=b, retain=float((1 / Zo).mean()),
                                comb=float((c.succ / c.N / Zc).mean()),
                                cov16384=float((1 - (1 - p) ** 16384).mean()), cov1024=float((1 - (1 - p) ** 1024).mean())))
    o = pd.DataFrame(out)
    o.to_csv(os.path.join(HERE, "results", "absent_tilt.csv"), index=False)
    for eps in [0.01, 0.05]:
        print(f"\n=== beta* chosen on comb+base retention >= {1 - eps}")
        for (run, kind), gg in o.groupby(["run", "tilt"]):
            b = gg[gg.retain >= 1 - eps].beta.max(); r = gg[gg.beta == b].iloc[0]
            print(f"  {run:6s} {kind:6s} beta*={b:4.1f} comb {r.comb:.3f}  cov16k {r.cov16384:.2f}  cov1k {r.cov1024:.2f}")


if __name__ == "__main__":
    main()
