"""Pre-registered analysis (PREREG.md) of Pythia-deduped contrastive surprisal.

Reads results/raw/*.jsonl and items.jsonl (verified; falls back to items_raw.jsonl with pass=True for dev).
Writes results/per_item.csv (id x size x step), results/summary.json, and prints markdown tables.

usage: python analyze.py [--sizes 410m,1.4b] [--B 4000]
"""
import argparse, glob, json, os
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
PARAMS = {"70m": 70.4e6, "160m": 162.3e6, "410m": 405.3e6, "1b": 1.012e9, "1.4b": 1.415e9, "2.8b": 2.775e9, "6.9b": 6.857e9}
GROUPS = ["seen", "timeless", "derivable", "COMB", "NEWCONCEPT"]
LN2 = np.log(2)


def load_items():
    p = os.path.join(HERE, "items.jsonl")
    if not os.path.exists(p):
        print("WARNING: items.jsonl missing, using items_raw.jsonl with pass=True (dev only)")
        items = [json.loads(l) for l in open(os.path.join(HERE, "items_raw.jsonl"))]
        for it in items:
            it["pass"] = True
        return items
    return [json.loads(l) for l in open(p)]


def group_of(it):
    return it["tag"] if it["cat"] == "unseen" else it["cat"]


def load_scores(items, sizes=None, norm=False):
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "results", "raw", "*_step*.jsonl"))):
        for l in open(f):
            d = json.loads(l)
            rows.append((d["id"], d["size"], d["step"], d["pi"], d["fi"], d["lp_slot"] / (d["n_slot"] if norm else 1)))
    df = pd.DataFrame(rows, columns=["id", "size", "step", "pi", "fi", "lp"])
    if sizes:
        df = df[df["size"].isin(sizes)]
    df["S"] = -df["lp"] / LN2
    w = df.pivot_table(index=["id", "size", "step", "pi"], columns="fi", values="S").reset_index()
    Smat = w[[0, 1, 2, 3, 4]].to_numpy()
    s_alt = -np.log2(np.mean(2.0 ** (-(Smat[:, 1:] - Smat[:, 1:].min(1, keepdims=True))), 1)) + Smat[:, 1:].min(1)
    w["dS"] = Smat[:, 0] - s_alt
    lse = -(Smat - Smat.min(1, keepdims=True))
    w["ptrue"] = 2.0 ** lse[:, 0] / (2.0 ** lse).sum(1)
    w["S_true"] = Smat[:, 0]
    per = w.groupby(["id", "size", "step"], as_index=False)[["dS", "ptrue", "S_true"]].mean()
    meta = {it["id"]: it for it in items}
    per = per[per["id"].isin(meta)]
    per["group"] = per["id"].map(lambda i: group_of(meta[i]))
    per["pass"] = per["id"].map(lambda i: meta[i]["pass"])
    per["field"] = per["id"].map(lambda i: meta[i]["field"])
    per["log2step"] = np.log2(per["step"])
    per["log2N"] = np.log2(per["size"].map(PARAMS))
    # paraphrase reliability input
    w2 = w.pivot_table(index=["id", "size", "step"], columns="pi", values="dS").reset_index()
    return per, w2


def boot_mean(x, B, rng, lvl=95):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return dict(mean=np.nan, lo=np.nan, hi=np.nan, n=0)
    bs = rng.choice(x, size=(B, len(x)), replace=True).mean(1)
    a = (100 - lvl) / 2
    return dict(mean=float(x.mean()), lo=float(np.percentile(bs, a)), hi=float(np.percentile(bs, 100 - a)), n=int(len(x)),
                p=float(2 * min((bs <= 0).mean(), (bs >= 0).mean())))


def boot_diff(x, y, B, rng):
    x, y = np.asarray(x, float), np.asarray(y, float)
    x, y = x[~np.isnan(x)], y[~np.isnan(y)]
    bs = rng.choice(x, (B, len(x))).mean(1) - rng.choice(y, (B, len(y))).mean(1)
    return dict(mean=float(x.mean() - y.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                p=float(2 * min((bs <= 0).mean(), (bs >= 0).mean())))


def item_contrasts(per, s0, s1, val="dS"):
    """Per item: mean over sizes of [val(s1) - val(s0)] (only sizes that have both steps)."""
    a = per[per.step == s0].set_index(["id", "size"])[val]
    b = per[per.step == s1].set_index(["id", "size"])[val]
    d = (b - a).dropna().reset_index()
    return d.groupby("id")[val].mean()


def scale_slopes(per, step, val="dS"):
    out = {}
    for i, g in per[per.step == step].groupby("id"):
        if g["size"].nunique() >= 2:
            out[i] = np.polyfit(g["log2N"], g[val], 1)[0]
    return pd.Series(out)


def fe_fit(g):
    """Item fixed effects + log2step + log2N + interaction (centred). Returns coefficient vector."""
    y = g["dS"] - g.groupby("id")["dS"].transform("mean")
    X = np.column_stack([g["log2step"] - g["log2step"].mean(), g["log2N"] - g["log2N"].mean()])
    X = np.column_stack([X, X[:, 0] * X[:, 1]])
    X = X - pd.DataFrame(X).groupby(g["id"].values).transform("mean").to_numpy()
    if g["size"].nunique() < 2:
        X = X[:, :1]
    beta, *_ = np.linalg.lstsq(X, y.to_numpy(), rcond=None)
    return beta


def fe_boot(g, B, rng):
    ids = g["id"].unique()
    est = fe_fit(g)
    byid = {i: d for i, d in g.groupby("id")}
    bs = []
    for _ in range(min(B, 1000)):
        samp = rng.choice(ids, len(ids))
        parts = []
        for k, i in enumerate(samp):
            d = byid[i].copy()
            d["id"] = f"{i}#{k}"
            parts.append(d)
        bs.append(fe_fit(pd.concat(parts)))
    bs = np.array(bs)
    names = ["log2step", "log2N", "log2step:log2N"][: len(est)]
    return {n: dict(est=float(est[j]), lo=float(np.percentile(bs[:, j], 2.5)), hi=float(np.percentile(bs[:, j], 97.5)))
            for j, n in enumerate(names)}


def fmt(d, nd=2):
    return f"{d['mean']:+.{nd}f} [{d['lo']:+.{nd}f}, {d['hi']:+.{nd}f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", default="")
    ap.add_argument("--B", type=int, default=4000)
    ap.add_argument("--tag", default="")
    ap.add_argument("--norm", action="store_true", help="EXPLORATORY: per-token surprisal (S / n_slot) instead of summed")
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    items = load_items()
    meta = {it["id"]: it for it in items}
    per, w2 = load_scores(items, a.sizes.split(",") if a.sizes else None, a.norm)
    per.to_csv(os.path.join(HERE, "results", f"per_item{a.tag}.csv"), index=False)
    sizes = sorted(per["size"].unique(), key=PARAMS.get)
    steps = sorted(per["step"].unique())
    inc = per[per["pass"]]
    print(f"sizes={sizes} steps={steps}")
    print("included items:", inc.groupby("group")["id"].nunique().to_dict(),
          "| excluded:", per[~per["pass"]].groupby("group")["id"].nunique().to_dict())
    S = dict(sizes=sizes, steps=[int(s) for s in steps], n_items=inc.groupby("group")["id"].nunique().to_dict())

    # ---- trajectories (mean over items, per size & step)
    traj = inc.groupby(["group", "size", "step"]).agg(dS=("dS", "mean"), ptrue=("ptrue", "mean"), n=("id", "nunique")).reset_index()
    S["trajectory"] = traj.to_dict("records")
    print("\n### Mean dS (bits) by group, size, step")
    print(traj.pivot_table(index=["group", "size"], columns="step", values="dS").round(2).to_string())
    print("\n### Mean P(true|set) by group, size, step")
    print(traj.pivot_table(index=["group", "size"], columns="step", values="ptrue").round(3).to_string())

    # ---- pre-registered contrasts
    last, s33, first = max(steps), 33000, min(steps)
    res = {}
    lines = ["| group | n | F = 143k−1k | E = 33k−1k | L = 143k−33k | late slope (bits/doubling) | scale slope @143k (bits/doubling N) |",
             "|---|---|---|---|---|---|---|"]
    contr = {}
    for G in GROUPS:
        g = inc[inc.group == G]
        if g.empty:
            continue
        F = item_contrasts(g, first, last); E = item_contrasts(g, first, s33); L = item_contrasts(g, s33, last)
        Ls = L / np.log2(last / s33)
        sc = scale_slopes(g, last)
        r = dict(F=boot_mean(F, a.B, rng), E=boot_mean(E, a.B, rng), L=boot_mean(L, a.B, rng), late_slope=boot_mean(Ls, a.B, rng),
                 scale=boot_mean(sc, a.B, rng) if len(sc) else None,
                 F_bonf=boot_mean(F, a.B, rng, 98.75), L_bonf=boot_mean(L, a.B, rng, 98.75),
                 scale_bonf=boot_mean(sc, a.B, rng, 98.75) if len(sc) else None,
                 ptrue_last=boot_mean(g[g.step == last].groupby("id")["ptrue"].mean(), a.B, rng),
                 ptrue_33=boot_mean(g[g.step == s33].groupby("id")["ptrue"].mean(), a.B, rng),
                 dptrue_L=boot_mean(item_contrasts(g, s33, last, "ptrue"), a.B, rng),
                 dS_last=boot_mean(g[g.step == last].groupby("id")["dS"].mean(), a.B, rng),
                 n_rise_L=int((L > 0).sum()), n_L=int(len(L)))
        # per-size late/full change
        r["by_size"] = {}
        for sz in sizes:
            gs = g[g["size"] == sz]
            r["by_size"][sz] = dict(F=boot_mean(item_contrasts(gs, first, last), a.B, rng),
                                    L=boot_mean(item_contrasts(gs, s33, last), a.B, rng),
                                    late_slope=boot_mean(item_contrasts(gs, s33, last) / np.log2(last / s33), a.B, rng))
        r["fe"] = fe_boot(g, a.B, rng)
        res[G] = r
        contr[G] = dict(F=F, L=L, E=E, sc=sc)
        lines.append(f"| {G} | {len(F)} | {fmt(r['F'])} | {fmt(r['E'])} | {fmt(r['L'])} | {fmt(r['late_slope'])} | "
                     f"{fmt(r['scale']) if r['scale'] else '—'} |")
    print("\n### Pre-registered contrasts (item bootstrap 95% CI; dS in bits, negative = true favoured more)")
    print("\n".join(lines))
    print("\n### Per-size late change L and full change F")
    for G, r in res.items():
        print(G, {sz: f"F {fmt(v['F'])} | L {fmt(v['L'])}" for sz, v in r["by_size"].items()})
    print("\n### Fixed-effects (item FE; slopes per doubling; item-cluster bootstrap)")
    for G, r in res.items():
        print(G, {k: f"{v['est']:+.3f} [{v['lo']:+.3f}, {v['hi']:+.3f}]" for k, v in r["fe"].items()})
    print("\n### P(true|set): at 33k, at 143k, change 33k->143k")
    for G, r in res.items():
        print(G, fmt(r["ptrue_33"], 3), fmt(r["ptrue_last"], 3), fmt(r["dptrue_L"], 3), f"rising items in L: {r['n_rise_L']}/{r['n_L']}")

    # ---- between-group contrasts
    diffs = {}
    for a_, b_ in [("COMB", "seen"), ("NEWCONCEPT", "COMB"), ("NEWCONCEPT", "seen"), ("derivable", "seen")]:
        if a_ in contr and b_ in contr:
            diffs[f"{a_}-{b_}"] = {k: boot_diff(contr[a_][k], contr[b_][k], a.B, rng) for k in ("L", "F", "E")}
            if len(contr[a_]["sc"]) and len(contr[b_]["sc"]):
                diffs[f"{a_}-{b_}"]["scale"] = boot_diff(contr[a_]["sc"], contr[b_]["sc"], a.B, rng)
    print("\n### Between-group differences")
    for k, v in diffs.items():
        print(k, {m: fmt(x) + f" p={x['p']:.3f}" for m, x in v.items()})

    # ---- sensitivity: drop unseen items with any alt context count > 0
    sens = {}
    for G in ("COMB", "NEWCONCEPT"):
        ids = [i for i, it in meta.items() if group_of(it) == G and it["pass"] and "counts" in it
               and max(max(x) for x in it["counts"]["ctx3"][1:]) == 0]
        g = inc[inc.id.isin(ids)]
        if not g.empty:
            sens[G] = dict(n=len(ids), L=boot_mean(item_contrasts(g, s33, last), a.B, rng), F=boot_mean(item_contrasts(g, first, last), a.B, rng),
                           scale=boot_mean(scale_slopes(g, last), a.B, rng) if g["size"].nunique() > 1 else None)
    print("\n### Sensitivity (alt-seen items removed)")
    for G, v in sens.items():
        print(G, v["n"], "L", fmt(v["L"]), "F", fmt(v["F"]), "scale", fmt(v["scale"]) if v["scale"] else "—")

    # ---- precursor covariates
    cov = {}
    rows = []
    for i, it in meta.items():
        if group_of(it) in ("COMB", "NEWCONCEPT") and it["pass"] and "counts" in it:
            c = it["counts"]
            pc = [v for v in c["precursors"].values()]
            rows.append(dict(id=i, group=group_of(it), cooc=np.log10(1 + (c["cooc"][0] or 0)),
                             prec=float(np.mean(np.log10(1 + np.array(pc)))) if pc else np.nan,
                             alone=np.log10(1 + c["alone"][0])))
    cv = pd.DataFrame(rows, columns=["id", "group", "cooc", "prec", "alone"]).set_index("id")
    for G in (("COMB", "NEWCONCEPT", "all") if len(cv) else ()):
        sub = cv if G == "all" else cv[cv.group == G]
        L = pd.concat([contr[g_]["L"] for g_ in ("COMB", "NEWCONCEPT") if g_ in contr]) if G == "all" else contr.get(G, {}).get("L")
        F = pd.concat([contr[g_]["F"] for g_ in ("COMB", "NEWCONCEPT") if g_ in contr]) if G == "all" else contr.get(G, {}).get("F")
        if L is None:
            continue
        dl = (inc[inc.step == last].groupby("id")["dS"].mean())
        for covn in ("cooc", "prec", "alone"):
            j = sub.join(L.rename("L")).join(F.rename("F")).join(dl.rename("dS_last")).dropna()
            cov[f"{G}:{covn}"] = {m: dict(zip(("rho", "p"), map(float, stats.spearmanr(j[covn], j[m])))) for m in ("L", "F", "dS_last")}
            cov[f"{G}:{covn}"]["n"] = len(j)
    print("\n### Precursor covariates (Spearman across unseen items)")
    for k, v in cov.items():
        print(k, {m: f"rho={x['rho']:+.2f} p={x['p']:.3f}" for m, x in v.items() if m != "n"}, "n=", v["n"])

    # ---- diagnostic: token-length mismatch between true fill and alternatives
    f0 = sorted(glob.glob(os.path.join(HERE, "results", "raw", "*_step*.jsonl")))[0]
    nl = pd.DataFrame([json.loads(l) for l in open(f0)])
    nl["alt"] = nl.fi > 0
    lg = nl.groupby(["id", "alt"]).n_slot.mean().unstack()
    lgap = (lg[False] - lg[True]).rename("len_gap")
    lenres = {}
    print("\n### Token-length gap (n_true - mean n_alt) and its correlation with F, L, E")
    for G in contr:
        j = pd.concat([lgap, contr[G]["F"].rename("F"), contr[G]["L"].rename("L"), contr[G]["E"].rename("E")], axis=1, join="inner")
        lenres[G] = dict(mean_gap=float(j.len_gap.mean()),
                         **{m: dict(zip(("rho", "p"), map(float, stats.spearmanr(j.len_gap, j[m])))) for m in ("F", "L", "E")})
        print(G, f"mean gap {j.len_gap.mean():+.2f} tok;", {m: f"rho={lenres[G][m]['rho']:+.2f} p={lenres[G][m]['p']:.3f}" for m in ("F", "L", "E")})
    S["length_gap"] = lenres

    # ---- field breakdown (unseen, L and F)
    fld = {}
    for (G, f_), g in inc[inc.group.isin(["COMB", "NEWCONCEPT"])].groupby(["group", "field"]):
        fld[f"{G}:{f_}"] = dict(n=g.id.nunique(), L=float(item_contrasts(g, s33, last).mean()), F=float(item_contrasts(g, first, last).mean()))
    print("\n### Field breakdown (means)")
    for k, v in fld.items():
        print(k, v)

    # ---- paraphrase reliability: corr across checkpoints of per-paraphrase dS, per item (median)
    rel = []
    for i, g in w2.groupby("id"):
        if len(g) > 3 and g[0].std() > 0 and g[1].std() > 0:
            rel.append(np.corrcoef(g[0], g[1])[0, 1])
    S["paraphrase_reliability_median_r"] = float(np.median(rel)) if rel else None
    print("\nparaphrase reliability (median r across checkpoints):", S["paraphrase_reliability_median_r"])

    S.update(contrasts=res, diffs=diffs, sensitivity=sens, covariates=cov, fields=fld)
    json.dump(S, open(os.path.join(HERE, "results", f"summary{a.tag}.json"), "w"), indent=1, default=float)
    item_tab = []
    for i, it in meta.items():
        row = dict(id=i, group=group_of(it), field=it["field"], Y=it["Y"], pass_=it["pass"])
        for G in contr:
            for k in ("F", "L", "E"):
                if i in contr[G][k].index:
                    row[k] = float(contr[G][k][i])
            if i in contr[G]["sc"].index:
                row["scale"] = float(contr[G]["sc"][i])
        g = per[(per.id == i) & (per.step == last)]
        row["dS_last"] = float(g.dS.mean()) if len(g) else np.nan
        row["ptrue_last"] = float(g.ptrue.mean()) if len(g) else np.nan
        item_tab.append(row)
    pd.DataFrame(item_tab).to_csv(os.path.join(HERE, "results", f"item_table{a.tag}.csv"), index=False)


if __name__ == "__main__":
    main()
