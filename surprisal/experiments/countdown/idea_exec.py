"""Idea bits vs execution bits across scale (pre-registered analysis; see RESULTS.md).

Per model m and instance i (own ladder h1 <= h2):
  E = S(D|q,h2)                       execution bits
  I = S(D|q) - S(D|q,h2) = V(h1)+V(h2|h1)   idea bits
  H = plug-in entropy of the first-line step op over U samples whose first line is a step
  nu = P(first line = h1 op | success)
S uses Jeffreys p~ = (k+1/2)/(n+1). Paired 3B-1.5B differences: two-level bootstrap
(instances, then Binomial within instance) + Wilcoxon signed-rank on point estimates.
Usage: python idea_exec.py --a 1.5b --b 3b16
"""
import argparse
import json
import math
import os
from collections import Counter, defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

from countdown import first_step_canon
from plots import C1, C2, C3, GRID, INK, MUTED

HERE = os.path.dirname(os.path.abspath(__file__))
RNG = np.random.default_rng(1)
NB = 4000
LABEL = {"1.5b": "1.5B bf16", "3b16": "3B bf16", "3b": "3B 4-bit", "7b4": "7B 4-bit", "0.5b": "0.5B bf16"}


def load(m):
    d = defaultdict(dict)
    for l in open(os.path.join(HERE, "data", f"main_{m}.jsonl")):
        r = json.loads(l)
        d[r["id"]][r["cond"]] = r
    return d


def Sj(k, n):
    return -np.log2((np.asarray(k) + 0.5) / (n + 1))


def per_instance(C):
    U, h1, h2 = C["U"], C["h1"], C["h2"]
    fl = [first_step_canon(t.split("\n")[0]) for t in U["texts"]]
    c = Counter(f for f in fl if f)
    tot = sum(c.values())
    H = -sum(v / tot * math.log2(v / tot) for v in c.values()) if tot else float("nan")
    key = tuple(h1["h1_key"])
    su = np.array(U["succ"])
    m = np.array([f == key for f in fl])
    nu = float((m & su).sum() / su.sum()) if su.sum() else float("nan")
    out = dict(k0=U["k"], n0=U["n"], k1=h1["k"], n1=h1["n"], k2=h2["k"], n2=h2["n"], H=H, nu=nu,
               pi=float(m.mean()), h1=h1["prefix"].strip(), key=list(key), h2=h2["prefix"].strip())
    if "hx" in C:
        out.update(kx=C["hx"]["k"], nx=C["hx"]["n"], hx=C["hx"]["prefix"].strip(),
                   hx_same_op=C["hx"].get("hx_same_op"))
    return out


def point(r):
    S0, S1, S2 = Sj(r["k0"], r["n0"]), Sj(r["k1"], r["n1"]), Sj(r["k2"], r["n2"])
    return dict(S0=float(S0), E=float(S2), I=float(S0 - S2), V1=float(S0 - S1), V21=float(S1 - S2))


def boot_quantity(ra, rb, f):
    """Two-level bootstrap of mean_i [f(b_i) - f(a_i)]; f maps (k0,k1,k2 arrays, rec) -> value."""
    n = len(ra)
    idx = RNG.integers(0, n, size=(NB, n))
    vals = np.zeros((NB, n))
    for j in range(n):
        for side, rr, sgn in (("a", ra, -1), ("b", rb, +1)):
            r = rr[j]
            ks = {k: RNG.binomial(r["n" + k[1:]], r[k] / r["n" + k[1:]], size=NB) for k in ("k0", "k1", "k2")}
            vals[:, j] += sgn * f(ks, r)
    means = np.take_along_axis(vals, idx, axis=1).mean(1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="1.5b")
    ap.add_argument("--b", default="3b16")
    ap.add_argument("--limit_ids", default="selected_1.5b.json")
    ap.add_argument("--n", type=int, default=24)
    args = ap.parse_args()
    ids = [s["id"] for s in json.load(open(os.path.join(HERE, "data", args.limit_ids)))][: args.n]
    A, Bm = load(args.a), load(args.b)
    need = ("U", "h1", "h2")
    ids = [i for i in ids if all(c in A.get(i, {}) for c in need) and all(c in Bm.get(i, {}) for c in need)]
    ra = [per_instance(A[i]) for i in ids]
    rb = [per_instance(Bm[i]) for i in ids]
    pa, pb = [point(r) for r in ra], [point(r) for r in rb]
    res = dict(n=len(ids), ids=ids, models=[args.a, args.b])
    print(f"paired instances: {len(ids)}")
    fE = lambda ks, r: Sj(ks["k2"], r["n2"])
    fI = lambda ks, r: Sj(ks["k0"], r["n0"]) - Sj(ks["k2"], r["n2"])
    fS0 = lambda ks, r: Sj(ks["k0"], r["n0"])
    fV1 = lambda ks, r: Sj(ks["k0"], r["n0"]) - Sj(ks["k1"], r["n1"])
    fV21 = lambda ks, r: Sj(ks["k1"], r["n1"]) - Sj(ks["k2"], r["n2"])
    for name, f, key in (("S0", fS0, "S0"), ("E_exec", fE, "E"), ("I_idea", fI, "I"),
                         ("V_h1", fV1, "V1"), ("V_h2|h1", fV21, "V21")):
        xa = np.array([p[key] for p in pa]); xb = np.array([p[key] for p in pb])
        d = xb - xa
        ci = boot_quantity(ra, rb, f)
        w = stats.wilcoxon(d) if np.any(d != 0) else None
        res[name] = dict(mean_a=float(xa.mean()), mean_b=float(xb.mean()), mean_diff=float(d.mean()),
                         ci95=ci, wilcoxon_p=float(w.pvalue) if w else None,
                         n_b_lt_a=int((d < 0).sum()), n_b_gt_a=int((d > 0).sum()))
        print(f"{name:8s} {args.a}={xa.mean():.2f} {args.b}={xb.mean():.2f}  Δ={d.mean():+.2f} "
              f"[{ci[0]:+.2f},{ci[1]:+.2f}]  Wilcoxon p={res[name]['wilcoxon_p']}  "
              f"b<a: {res[name]['n_b_lt_a']}/{len(d)}")
    for name in ("H", "nu"):
        xa = np.array([r[name] for r in ra]); xb = np.array([r[name] for r in rb])
        ok = np.isfinite(xa) & np.isfinite(xb)
        d = (xb - xa)[ok]
        bs = RNG.choice(d, size=(NB, len(d))).mean(1)
        w = stats.wilcoxon(d) if np.any(d != 0) else None
        res[name] = dict(mean_a=float(xa[ok].mean()), mean_b=float(xb[ok].mean()), mean_diff=float(d.mean()),
                         ci95=(float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))),
                         wilcoxon_p=float(w.pvalue) if w else None, n=int(ok.sum()))
        print(f"{name:8s} {args.a}={xa[ok].mean():.2f} {args.b}={xb[ok].mean():.2f}  Δ={d.mean():+.2f} "
              f"[{res[name]['ci95'][0]:+.2f},{res[name]['ci95'][1]:+.2f}] n={ok.sum()}  Wilcoxon p={res[name]['wilcoxon_p']}")
    res["zero_cells"] = {m: dict(k0=sum(r["k0"] == 0 for r in rr), k2=sum(r["k2"] == 0 for r in rr))
                         for m, rr in ((args.a, ra), (args.b, rb))}
    print("k=0 cells:", res["zero_cells"])
    # ---- cross arm
    cross = []
    for i, x, y in zip(ids, ra, rb):
        if "kx" not in x or "kx" not in y:
            continue
        same = x["key"] == y["key"]
        # x = model a, y = model b; x["kx"]: a forced with b's h1; y["kx"]: b forced with a's h1
        cross.append(dict(id=i, same_op=same,
                          a_own=float(Sj(x["k1"], x["n1"])), a_other=float(Sj(x["kx"], x["nx"])),
                          b_own=float(Sj(y["k1"], y["n1"])), b_other=float(Sj(y["kx"], y["nx"])),
                          h1_a=x["h1"], h1_b=y["h1"]))
    if cross:
        diff = [c for c in cross if not c["same_op"]]
        print(f"cross arm: {len(cross)} instances, {len(diff)} with different h1 ops")

        def summ(vals):
            v = np.array(vals)
            bs = RNG.choice(v, size=(NB, len(v))).mean(1)
            return dict(mean=float(v.mean()), ci95=(float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))),
                        n=len(v), wilcoxon_p=float(stats.wilcoxon(v).pvalue) if np.any(v != 0) else None)
        if len(diff) >= 3:
            # (a) execution holding the idea fixed: b vs a on a's idea, and on b's idea
            res["exec_on_a_idea"] = summ([c["b_other"] - c["a_own"] for c in diff])
            res["exec_on_b_idea"] = summ([c["b_own"] - c["a_other"] for c in diff])
            # (b) idea preference: b's own idea vs a's idea, both executed by b (positive = b's own is worse)
            res["b_idea_pref"] = summ([c["b_own"] - c["b_other"] for c in diff])
            res["a_idea_pref"] = summ([c["a_own"] - c["a_other"] for c in diff])
            for k in ("exec_on_a_idea", "exec_on_b_idea", "b_idea_pref", "a_idea_pref"):
                print(f"  {k:16s} {res[k]}")
        res["cross"] = cross
    res["per_instance"] = {m: [dict(id=i, **r, **p) for i, r, p in zip(ids, rr, pp)]
                           for m, rr, pp in ((args.a, ra, pa), (args.b, rb, pb))}
    json.dump(res, open(os.path.join(HERE, f"summary_idea_exec_{args.a}_vs_{args.b}.json"), "w"),
              indent=1, default=str)
    figure(res, args.a, args.b)


def figure(res, a, b):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), gridspec_kw={"width_ratios": [0.8, 1.6, 0.9]})
    # (a) mean stacked idea vs execution bits per model
    ax = axes[0]
    for j, m in enumerate((a, b)):
        I, E = res["I_idea"]["mean_a" if m == a else "mean_b"], res["E_exec"]["mean_a" if m == a else "mean_b"]
        ax.bar(j, I, color=C1, width=0.6, edgecolor="white", lw=1, label="idea bits  V(h1)+V(h2|h1)" if j == 0 else None)
        ax.bar(j, E, bottom=I, color=C2, width=0.6, edgecolor="white", lw=1, label="execution bits  S(D|q,h2)" if j == 0 else None)
        ax.text(j, I / 2, f"{I:.2f}", ha="center", va="center", color="white", fontsize=8)
        ax.text(j, I + E / 2, f"{E:.2f}", ha="center", va="center", color="white", fontsize=8)
    ax.set_xticks([0, 1])
    ax.set_xticklabels([LABEL.get(a, a), LABEL.get(b, b)])
    ax.set_ylabel("mean bits (Jeffreys-smoothed)")
    ax.set_title(f"(a) S(D|q) split, n={res['n']}", fontsize=9, color=INK)
    ax.legend(fontsize=7, loc="upper left")
    top = max(res["I_idea"]["mean_a"] + res["E_exec"]["mean_a"], res["I_idea"]["mean_b"] + res["E_exec"]["mean_b"])
    ax.set_ylim(0, top * 1.4)
    # (b) per-instance paired stacked bars
    ax = axes[1]
    pa, pb = res["per_instance"][a], res["per_instance"][b]
    order = np.argsort([p["S0"] for p in pa])
    x = np.arange(len(order))
    w = 0.38
    for off, pp, alpha in ((-w / 2, pa, 1.0), (w / 2, pb, 0.55)):
        I = np.array([pp[o]["I"] for o in order]); E = np.array([pp[o]["E"] for o in order])
        ax.bar(x + off, I, width=w, color=C1, alpha=alpha, edgecolor="white", lw=0.6)
        ax.bar(x + off, E, bottom=np.maximum(I, 0), width=w, color=C2, alpha=alpha, edgecolor="white", lw=0.6)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([pa[o]["id"] for o in order], rotation=90, fontsize=6)
    ax.set_ylabel("bits")
    ax.set_title(f"(b) per instance: left = {LABEL.get(a, a)}, right (faded) = {LABEL.get(b, b)}", fontsize=9, color=INK)
    # (c) paired differences with CIs
    ax = axes[2]
    names = [("E_exec", "Δ execution"), ("I_idea", "Δ idea"), ("V_h1", "Δ V(h1)"), ("V_h2|h1", "Δ V(h2|h1)"),
             ("H", "Δ first-op entropy")]
    for j, (k, lab) in enumerate(names):
        m_, (lo, hi) = res[k]["mean_diff"], res[k]["ci95"]
        ax.errorbar(m_, j, xerr=[[m_ - lo], [hi - m_]], fmt="o", color=C3 if k == "H" else INK, ms=5, capsize=3)
    ax.axvline(0, color=MUTED, lw=0.8, ls="--")
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([n for _, n in names], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel(f"{LABEL.get(b, b)} − {LABEL.get(a, a)}  (bits; 95% CI)")
    ax.set_title("(c) paired differences", fontsize=9, color=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, f"fig6_idea_vs_exec_{a}_vs_{b}.png"))
    print("figure written")


if __name__ == "__main__":
    main()
