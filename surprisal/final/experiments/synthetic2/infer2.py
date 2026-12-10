"""Inferability split of the held-out class (RESULTS_v3 task 2).

PRE-REGISTRATION (written, and the scores below computed, before any outcome was read; file mtime records it).

A new concept c (a multiset of 2-3 base reactions touching both held-out species) is never defined or used by
P_*, so the only corpus evidence for it is evidence about its PARTS.  We score a priori how strongly the corpus
implies c by the corpus support of its constituent reaction pairs (the reviewer's suggestion: "constituent
pairs' frequency in known concepts"):

  primary   I1(c) = fraction of c's constituent position pairs {i < j} whose two reactions are composed together
                    in at least one KNOWN concept used by P_*.  In the pair class this takes three values:
                      size-2 (o_a, o_b):           0      (the only pair is the held-out pair)
                      size-3 double (o_a o_a o_b): 1/3    (the double is known; the two a-b pairs are not)
                      size-3 triad (o_a o_b o_x):  2/3    (a-x and b-x are known compositions)
  secondary I2(c) = mean over c's constituent position pairs of log2(1 + f), f = expected number of corpus
                    DEF lines per 1000 papers that contain both reactions (exact under P_*: uniform over train
                    pairs, uniform over the tie set of minimal known concepts), so I2 grades support by frequency.
  tertiary  I3(c) = number of KNOWN concepts reachable from c by replacing one constituent reaction
                    ("similarity to known compositions").

Item score = mean over the item's solving concepts (37-40 of 40 items have exactly one).

Outcomes (from evaluate2 CSVs, per gap item; selection bits = invention - any-new = -log2 P(solving | new DEF);
chance = -log2(|C_i| / |C_new|)):
  (a) initial selection signal = chance - selection bits at step 500 (robustness: step 1k);
  (b) erosion = selection bits(12k) - selection bits(1k)   (robustness: from 500);
  secondary: invention and any-new erosion over the same interval.
Tests: (i) contrast I1 = 2/3 ("triad") minus I1 <= 1/3 ("double or pair") items, per run and pooled over runs,
item-bootstrap 95% CIs (resampling items within run); (ii) Spearman rho between the outcome and I2 / I3, pooled.
Hypotheses (two-sided): H1 the initial selection signal is larger for more inferable concepts; H2 erosion
depends on inferability (the reviewer predicted faster erosion for more inferable concepts; no sign assumed).

  python infer2.py [RUN ...]        (default: every RW2-family pair-class run with a 12k items CSV)
"""
from __future__ import annotations

import itertools
import json
import os
import sys
from collections import Counter

import numpy as np
import pandas as pd

from world2b import World2b, World2bConfig

H = os.path.dirname(os.path.abspath(__file__))
RUN_WORLD = {"RW2": 0, "RW2r1": 1, "RW2s2": 0, "RW2r2": 2, "RW2L": 0, "RW2ls": 0}
B = 4000


def concept_scores(w):
    used = Counter()
    for p in w.train_pairs:
        cs = w.pstar_concepts(*p)
        for c in cs:
            used[c] += 1.0 / len(cs)
    n_papers = len(w.train_pairs)
    pair_f = Counter()        # unordered reaction pair (with multiplicity for doubles) -> expected DEF lines
    for c, f in used.items():
        for i, j in itertools.combinations(range(len(w.concepts[c])), 2):
            pair_f[tuple(sorted((w.concepts[c][i], w.concepts[c][j])))] += f
    known_set = set(w.known)
    eff2c = w._eff2c
    out = {}
    for c in w.new:
        ops = w.concepts[c]
        prs = [tuple(sorted((ops[i], ops[j]))) for i, j in itertools.combinations(range(len(ops)), 2)]
        I1 = float(np.mean([pair_f[p] > 0 for p in prs]))
        I2 = float(np.mean([np.log2(1 + 1000 * pair_f[p] / n_papers) for p in prs]))
        nb = set()
        for i in range(len(ops)):
            for r in range(2 * w.cfg.d):
                o2 = list(ops); o2[i] = r
                eff = w.op_vec[o2].sum(0)
                if np.abs(eff).sum() == len(o2):
                    c2 = eff2c.get(tuple(int(x) for x in eff))
                    if c2 is not None and c2 in known_set:
                        nb.add(c2)
        nsp = int((w.cvec[c] != 0).sum())
        kind = {2: "pair"}.get(len(ops), "triad" if nsp == 3 else "double")
        out[c] = dict(I1=I1, I2=I2, I3=len(nb), kind=kind)
    return out


def item_scores(ws, n_items=40):
    w = World2b(World2bConfig(seed=ws))
    cs = concept_scores(w)
    rows = []
    for i, (s, t) in enumerate(w.test["gap"][:n_items]):
        sol = w.solving_set(s, t)
        rows.append(dict(item=i, s=str(tuple(s)), t=str(tuple(t)), n_solving=len(sol),
                         I1=np.mean([cs[c]["I1"] for c in sol]), I2=np.mean([cs[c]["I2"] for c in sol]),
                         I3=np.mean([cs[c]["I3"] for c in sol]),
                         kinds="+".join(sorted(cs[c]["kind"] for c in sol))))
    return pd.DataFrame(rows), cs


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "--scores-only":
    for ws in [0, 1, 2]:
        df, cs = item_scores(ws)
        print(f"world {ws}: concept kinds", Counter(v["kind"] for v in cs.values()),
              "\n  I1 by kind", {k: sorted({round(v["I1"], 2) for v in cs.values() if v["kind"] == k}) for k in ["pair", "double", "triad"]},
              "\n  I2 by kind", {k: np.round(np.mean([v["I2"] for v in cs.values() if v["kind"] == k]), 2) for k in ["pair", "double", "triad"]},
              "\n  I3 by kind", {k: np.round(np.mean([v["I3"] for v in cs.values() if v["kind"] == k]), 2) for k in ["pair", "double", "triad"]},
              "\n  items: I1 counts", Counter(np.round(df.I1, 2)), " I2 range", np.round([df.I2.min(), df.I2.max()], 2))
        df.to_csv(os.path.join(H, "results", f"infer_scores_w{ws}.csv"), index=False)
    sys.exit()


# ================================================================== outcome analysis (written after the scores)
STEPS = [500, 1000, 2000, 4000, 8000, 12000]


def ipath(tag, s):
    return os.path.join(H, "results", f"{tag}_s{s}_items.csv" if s != 12000 else f"{tag}_items.csv")


def run_outcomes(tag, n_items=40):
    D = {}
    for s in STEPS:
        d = pd.read_csv(ipath(tag, s)); g = d[d.type == "gap"].reset_index(drop=True).iloc[:n_items]
        D[s] = pd.DataFrame(dict(inv=-np.log2(g.p_def_solving), anynew=-np.log2(g.p_def_new),
                                 chance=-np.log2(g.n_solving / g.n_new), S_strat=g.S_strat))
        D[s]["sel"] = D[s].inv - D[s].anynew
    return pd.DataFrame(dict(
        sig500=D[500].chance - D[500].sel, sig1k=D[1000].chance - D[1000].sel, sig12k=D[12000].chance - D[12000].sel,
        ero=D[12000].sel - D[1000].sel, ero500=D[12000].sel - D[500].sel,
        d_inv=D[12000].inv - D[1000].inv, d_anynew=D[12000].anynew - D[1000].anynew,
        inv500=D[500].inv, anynew500=D[500].anynew))


def spearman(x, y):
    from scipy.stats import rankdata
    rx, ry = rankdata(x), rankdata(y)
    return float(np.corrcoef(rx, ry)[0, 1])


def main(tags):
    rng = np.random.default_rng(0)
    frames = []
    for tag in tags:
        ws = RUN_WORLD[tag]
        sc = pd.read_csv(os.path.join(H, "results", f"infer_scores_w{ws}.csv"))
        o = run_outcomes(tag)
        frames.append(pd.concat([sc, o], axis=1).assign(run=tag, world=ws))
    df = pd.concat(frames, ignore_index=True)
    df["hi"] = df.I1 > 0.5
    df.to_csv(os.path.join(H, "results", "v3_inferability_items.csv"), index=False)
    outs = ["sig500", "sig1k", "sig12k", "ero", "ero500", "d_inv", "d_anynew", "inv500", "anynew500"]
    # bootstrap: resample item indices per WORLD, shared by every run of that world
    worlds = sorted(df.world.unique())
    n_w = {wd: df[df.world == wd]["item"].nunique() for wd in worlds}
    res = {}

    def contrast(d):
        return d[d.hi][outs].mean() - d[~d.hi][outs].mean()

    def boot_frames(b):
        parts = []
        for wd in worlds:
            ii = rng.integers(0, n_w[wd], n_w[wd])
            sub = df[df.world == wd]
            for tag, g in sub.groupby("run"):
                parts.append(g.set_index("item").loc[ii].reset_index())
        return pd.concat(parts, ignore_index=True)
    BS = [boot_frames(b) for b in range(1000)]
    print(f"runs: {tags};  items: {len(df)} (hi = triad solving concept, I1 = 2/3: {int(df.hi.sum())}; lo: {int((~df.hi).sum())})")
    print("\nGroup means (pooled over runs):")
    print(df.groupby("hi")[outs].mean().round(2).to_string())
    point = contrast(df)
    bsc = pd.DataFrame([contrast(d) for d in BS])
    tab = pd.DataFrame(dict(contrast_hi_minus_lo=point, lo=bsc.quantile(0.025), hi=bsc.quantile(0.975)))
    print("\nPooled contrast hi - lo (world-item bootstrap 95% CI):")
    print(tab.round(2).to_string())
    res["pooled_contrast"] = tab.round(3).to_dict()
    print("\nPer-run contrast hi - lo [CI] for sig500 and ero:")
    for tag in tags:
        d = df[df.run == tag]
        pt = contrast(d)
        bb = pd.DataFrame([contrast(x[x.run == tag]) for x in BS])
        r = {k: (float(pt[k]), float(bb[k].quantile(.025)), float(bb[k].quantile(.975))) for k in ["sig500", "sig1k", "ero", "d_anynew"]}
        res[f"contrast_{tag}"] = r
        print(f"  {tag} (n_hi {int(d.hi.sum())}, n_lo {int((~d.hi).sum())}): " +
              "; ".join(f"{k} {v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]" for k, v in r.items()))
    print("\nSpearman rho (pooled, outcome centred within run) with I2 (graded pair support) and I3 (known neighbours):")
    for sc in ["I1", "I2", "I3"]:
        line = []
        for k in ["sig500", "sig1k", "ero", "d_anynew"]:
            f = lambda d: spearman(d[sc], d[k] - d.groupby("run")[k].transform("mean"))
            pt = f(df); bb = np.array([f(d) for d in BS])
            res[f"rho_{sc}_{k}"] = (pt, float(np.percentile(bb, 2.5)), float(np.percentile(bb, 97.5)))
            line.append(f"{k} {pt:+.2f} [{np.percentile(bb, 2.5):+.2f}, {np.percentile(bb, 97.5):+.2f}]")
        print(f"  {sc}: " + "; ".join(line))
    with open(os.path.join(H, "results", "v3_inferability.json"), "w") as f:
        json.dump(res, f, indent=1, default=float)
    # figure
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    for j, (k, ttl) in enumerate([("sig500", "selection signal at 500 (chance - sel bits)"),
                                  ("ero", "selection erosion, 1k -> 12k (bits)"), ("d_anynew", "any-new erosion, 1k -> 12k (bits)")]):
        for i, tag in enumerate(tags):
            d = df[df.run == tag]
            for h, c in [(False, "#7f8c8d"), (True, "#c0392b")]:
                y = d[d.hi == h][k]
                ax[j].errorbar(i + (0.15 if h else -0.15), y.mean(), yerr=1.96 * y.std() / np.sqrt(len(y)), fmt="o", c=c,
                               label=("triad solving concept (I1 = 2/3)" if h else "double / pair (I1 <= 1/3)") if i == 0 else None)
        ax[j].set_xticks(range(len(tags))); ax[j].set_xticklabels(tags); ax[j].set_title(ttl, fontsize=9); ax[j].axhline(0, c="k", lw=.5)
    ax[0].legend(fontsize=7); plt.tight_layout()
    plt.savefig(os.path.join(H, "figures", "fig_v3_inferability.png"), dpi=150)


if __name__ == "__main__":
    tags = sys.argv[1:] or [t for t in ["RW2", "RW2r1", "RW2s2", "RW2r2"] if os.path.exists(ipath(t, 12000))
                            and all(os.path.exists(ipath(t, s)) for s in STEPS)]
    main(tags)


# ================================================================== follow-up (exploratory, added after seeing the
# pre-registered result): is the inferability effect a PRIOR over concept kinds (the model writes triads more often
# whatever the item) or item-specific?  Split selection bits for single-solving-concept items into
#   kind bits   = -log2 P_M(kind of the solving concept | new DEF)          chance -log2(n_kind / n_new)
#   within bits = -log2 P_M(solving concept | new DEF of that kind)        chance -log2(1 / n_kind)
def kind_split(tags, steps=(500, 1000, 12000)):
    rows = []
    for tag in tags:
        ws = RUN_WORLD[tag]
        w = World2b(World2bConfig(seed=ws))
        cs = concept_scores(w)
        new = np.array(w.new)
        kinds = np.array([cs[c]["kind"] for c in new])
        for s in steps:
            d = pd.read_csv(ipath(tag, s)); g = d[d.type == "gap"].reset_index(drop=True).iloc[:40]
            for i, (ss, tt) in enumerate(w.test["gap"][:40]):
                sol = w.solving_set(ss, tt)
                if len(sol) != 1:
                    continue
                c = sol[0]; k = cs[c]["kind"]
                pc = np.array([g.loc[i, f"pc_{x}"] for x in new])
                pk = pc[kinds == k].sum()
                rows.append(dict(run=tag, step=s, item=i, kind=k, hi=k == "triad",
                                 kind_sig=-np.log2((kinds == k).mean()) + np.log2(pk / pc.sum()),
                                 within_sig=-np.log2(1 / (kinds == k).sum()) + np.log2(g.loc[i, f"pc_{c}"] / pk)))
    df = pd.DataFrame(rows)
    print("\nKind / within-kind selection signal (bits above chance; single-solving items), mean by run x step x kind:")
    print(df.groupby(["step", "kind"])[["kind_sig", "within_sig"]].mean().round(2).to_string())
    print(df.groupby(["run", "step", "kind"])[["kind_sig", "within_sig"]].mean().round(2).unstack("kind").to_string())
    df.to_csv(os.path.join(H, "results", "v3_inferability_kindsplit.csv"), index=False)
    return df


if __name__ == "__main__":
    kind_split(tags)
