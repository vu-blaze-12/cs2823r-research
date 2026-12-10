"""Analysis of the discovery-distance time series.

Inputs : results/raw/v<YEAR>.jsonl (true vintages), results/raw/p<YEAR>.jsonl (prompted-cutoff runs)
Outputs: results/curves.csv (item x vintage), results/item_fits.csv, results/summary.json, figs/*.png

Metric (per item, vintage t, prefix variant p):
  S_true = -log2 P(true slot | prefix),  S_j = -log2 P(alt_j slot | prefix)
  dS     = S_true - S_alt,  S_alt = -log2 mean_j 2^{-S_j}       (bits; lower = true content favoured)
  post   = P(true | {true, alts})                               (renormalised over the 5 fills)
dS and post are averaged over the two prefix paraphrases.
k = t - Y (years relative to first publication). Vintage t has seen year Y iff k >= 0.
"""
import glob, json, os, re
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES, FIG = os.path.join(HERE, "results"), os.path.join(HERE, "figs")
LN2 = np.log(2)
rng = np.random.default_rng(0)
# Guessability (fixed before the full sweep was seen): items whose slot is answerable from common sense /
# stock phrasing without the discovery. Their pre-Y curve is low = low snapshot distance S_*, not a failure.
GUESS_APRIORI = {"word2vec", "scaling", "green_tao"}
GUESS_THRESH = 0.4   # data flag: mean P(true|set) over pre-Y vintages k in [-8,-2] >= 2x chance (0.2)


def load(prefix="v"):
    rows = []
    for fn in sorted(glob.glob(os.path.join(RES, "raw", f"{prefix}[0-9][0-9][0-9][0-9].jsonl"))):
        t = int(re.search(r"(\d{4})\.jsonl$", fn).group(1))
        for l in open(fn):
            r = json.loads(l)
            rows.append(dict(t=t, cond=r["cond"], id=r["id"], pi=r["pi"], fi=r["fi"], lp=r["lp_slot"],
                             lp_prefix=r["lp_prefix"], n=r["n_slot"]))
    return pd.DataFrame(rows)


def contrast(df, keys):
    """df rows = one fill. Returns one row per keys+(id,pi) with dS (bits), post, S_true."""
    out = []
    for k, g in df.groupby(keys + ["id", "pi"], sort=False):
        g = g.sort_values("fi")
        lp = g["lp"].to_numpy()
        s_true = -lp[0] / LN2
        s_alt = -(np.logaddexp.reduce(lp[1:]) - np.log(len(lp) - 1)) / LN2
        post = np.exp(lp[0] - np.logaddexp.reduce(lp))
        out.append(dict(zip(keys + ["id", "pi"], k), S_true=s_true, dS=s_true - s_alt, post=post,
                        top1=float(lp[0] >= lp[1:].max()), lp_prefix=g["lp_prefix"].iloc[0]))
    o = pd.DataFrame(out)
    return o.groupby(keys + ["id"], as_index=False).agg(
        dS=("dS", "mean"), dS_p0=("dS", "first"), dS_p1=("dS", "last"), post=("post", "mean"),
        S_true=("S_true", "mean"), top1=("top1", "mean"), lp_prefix=("lp_prefix", "mean"))


def item_fit(ts, ys, Y, pre=8, post=3):
    """Fit on k in [-pre, post]:  y = a + b*k*1[k<0] + J*1[k>=0] + c*k*1[k>=0]  (k = t - Y).
    J is the discontinuity at k=0 relative to the pre-trend extrapolated to k=0 (bits).
    Also returns simple windowed jump J2 = mean(k in {0,1}) - mean(k in {-2,-1}) and pre-slope b
    from the pre-window alone."""
    k = ts - Y
    m = (k >= -pre) & (k <= post)
    k, y = k[m], ys[m]
    res = dict(n_pre=int((k < 0).sum()), n_post=int((k >= 0).sum()))
    if res["n_pre"] >= 3:
        kp, yp = k[k < 0], y[k < 0]
        b, a = np.polyfit(kp, yp, 1)
        resid = yp - (a + b * kp)
        se_b = np.sqrt(resid.var(ddof=2) / ((kp - kp.mean()) ** 2).sum()) if len(kp) > 2 else np.nan
        res.update(pre_slope=b, pre_slope_se=se_b, pre_int=a, pre_resid_sd=resid.std(ddof=2))
        if res["n_post"] >= 1:
            res["J"] = y[k >= 0][k[k >= 0] <= 1].mean() - a          # post level (k=0,1) minus extrapolated pre-trend at k=0
    if ((k == 0) | (k == 1)).any() and ((k == -1) | (k == -2)).any():
        res["J2"] = y[(k == 0) | (k == 1)].mean() - y[(k == -1) | (k == -2)].mean()
    if ((k == -1)).any() and (k == -pre).any() or res["n_pre"] >= 3:
        kp = k[k < 0]
        res["pre_drop"] = y[k < 0][kp == kp.max()].mean() - y[k < 0][kp == kp.min()].mean()
    return res


def changepoint(ts, ys):
    """Best single step change-point tau (first year of new level) by least squares; returns tau, step."""
    best = (np.inf, None, None)
    for i in range(2, len(ts) - 1):
        a, b = ys[:i], ys[i:]
        sse = ((a - a.mean()) ** 2).sum() + ((b - b.mean()) ** 2).sum()
        if sse < best[0]:
            best = (sse, ts[i], b.mean() - a.mean())
    return best[1], best[2]


BINS = ["<=-6", "-5", "-4", "-3", "-2", "0", "1", "2", "3", ">=4"]   # k=-1 is the reference


def kbin(k):
    if np.isnan(k) or k == -1:
        return None
    if k <= -6:
        return "<=-6"
    if k >= 4:
        return ">=4"
    return str(int(k))


def event_study(df, treated_ids, control_ids, B=1000, y="dS"):
    """Staggered event study with item FE + vintage FE. Treated items get event-time dummies (k=-1 ref);
    control items (no event in range) only identify vintage effects. Item-cluster bootstrap CIs."""
    d = df[df.id.isin(list(treated_ids) + list(control_ids))].copy()
    d["bin"] = [kbin(k) if i in treated_ids else None for i, k in zip(d.id, d.k)]
    ids, ts = sorted(d.id.unique()), sorted(d.t.unique())

    def fit(dd):
        iid = {v: j for j, v in enumerate(sorted(dd.uid.unique()))}
        X = np.zeros((len(dd), len(iid) + len(ts) - 1 + len(BINS)))
        for r, (u, t, b) in enumerate(zip(dd.uid, dd.t, dd.bin)):
            X[r, iid[u]] = 1
            if t != ts[0]:
                X[r, len(iid) + ts.index(t) - 1] = 1
            if isinstance(b, str):
                X[r, len(iid) + len(ts) - 1 + BINS.index(b)] = 1
        beta = np.linalg.lstsq(X, dd[y].to_numpy(), rcond=None)[0]
        return beta[-len(BINS):], beta[len(iid):len(iid) + len(ts) - 1]

    d["uid"] = d.id
    est, vfe = fit(d)
    tr, ct = [i for i in ids if i in treated_ids], [i for i in ids if i in control_ids]
    groups = {i: g for i, g in d.groupby("id")}
    bs = []
    for _ in range(B):
        pick = list(rng.choice(tr, len(tr))) + list(rng.choice(ct, len(ct)))
        dd = pd.concat([groups[i].assign(uid=f"{i}#{j}") for j, i in enumerate(pick)])
        bs.append(fit(dd)[0])
    bs = np.array(bs)
    out = {b: dict(mean=float(est[j]), lo=float(np.percentile(bs[:, j], 2.5)), hi=float(np.percentile(bs[:, j], 97.5)))
           for j, b in enumerate(BINS)}
    # summary contrasts: jump = beta_0 (vs k=-1); pre-trend = mean(beta_-5..-2) vs reference, and slope over -5..-1
    kpre = np.array([-5, -4, -3, -2, -1])
    def pre_slope(b):
        yv = np.r_[b[1:5], 0.0]
        return np.polyfit(kpre, yv, 1)[0]
    out["pre_slope_-5..-1"] = dict(mean=float(pre_slope(est)), lo=float(np.percentile([pre_slope(b) for b in bs], 2.5)),
                                   hi=float(np.percentile([pre_slope(b) for b in bs], 97.5)))
    def window(b):   # mean(beta_0..2) - mean(beta_-3, beta_-2, beta_-1 = 0)
        return np.mean(b[5:8]) - np.mean([b[3], b[4], 0.0])
    wb = [window(b) for b in bs]
    out["window_0..2_vs_-3..-1"] = dict(mean=float(window(est)), lo=float(np.percentile(wb, 2.5)), hi=float(np.percentile(wb, 97.5)))
    out["vintage_FE"] = {int(t): float(v) for t, v in zip(ts[1:], vfe)}
    return out


def boot_mean(x, B=4000):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return np.nan, np.nan, np.nan
    bs = rng.choice(x, (B, len(x))).mean(1)
    return x.mean(), *np.percentile(bs, [2.5, 97.5])


def main():
    os.makedirs(FIG, exist_ok=True)
    items = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(HERE, "items.jsonl"))}
    raw = load("v")
    raw = raw[raw.cond == "none"]
    cur = contrast(raw, ["t"])
    meta = pd.DataFrame(items.values())[["id", "cat", "Y", "field", "expect"]]
    cur = cur.merge(meta, on="id")
    cur["k"] = np.where(cur.cat == "timeless", np.nan, cur.t - cur.Y)
    vint = sorted(cur.t.unique())
    # calendar-year drift baseline from controls (timeless + pre-2000), used for detrending
    ctrl = cur[cur.cat.isin(["timeless", "pre2000"])].groupby("t").dS.mean()
    cur["dS_detr"] = cur.dS - cur.t.map(ctrl - ctrl.mean())
    cp_ = cur[cur.cat.isin(["timeless", "pre2000"])].assign(Sp=lambda x: -x.lp_prefix / LN2)
    ctrl_prefix = cp_.groupby("t").Sp.mean() - cp_.groupby("t").Sp.mean().mean()
    cur.to_csv(os.path.join(RES, "curves.csv"), index=False)

    summary = dict(vintages=[int(v) for v in vint], n_items=cur.groupby("cat").id.nunique().to_dict())

    # ---------------- per-item fits
    fits = []
    for iid, g in cur.groupby("id"):
        it = items[iid]
        g = g.sort_values("t")
        ts, ys, yd = g.t.to_numpy(), g.dS.to_numpy(), g.dS_detr.to_numpy()
        r = dict(id=iid, cat=it["cat"], Y=it["Y"], field=it["field"], expect=it["expect"])
        if it["cat"] in ("discovery", "news", "announced"):
            r.update(item_fit(ts, ys, it["Y"]))
            r.update({f"{k}_detr": v for k, v in item_fit(ts, yd, it["Y"]).items() if k in ("J", "J2", "pre_slope")})
            tau, step = changepoint(ts, ys)
            r.update(cp_year=tau, cp_step=step, cp_minus_Y=(tau - it["Y"]) if tau is not None else np.nan)
            # placebo jumps: same J2 statistic at every fake Y' with |Y'-Y|>=3 inside the vintage range
            fake = [item_fit(ts, ys, Yp).get("J2", np.nan) for Yp in range(vint[0] + 2, vint[-1])
                    if abs(Yp - it["Y"]) >= 3]
            r["placebo_J2_mean"] = np.nanmean(fake) if fake else np.nan
            r["placebo_J2_sd"] = np.nanstd(fake) if fake else np.nan
            # pre-only placebo: fake years Y' <= Y-3, so both windows lie strictly before the true Y
            fake_pre = [item_fit(ts[ts < it["Y"]], ys[ts < it["Y"]], Yp).get("J2", np.nan)
                        for Yp in range(vint[0] + 2, it["Y"] - 2)]
            r["placebo_pre_J2"] = np.nanmean(fake_pre) if fake_pre and not np.all(np.isnan(fake_pre)) else np.nan
            kk_ = ts - it["Y"]
            post_w, pre_w = (kk_ >= 0) & (kk_ <= 2), (kk_ >= -3) & (kk_ <= -1)
            r["W"] = ys[post_w].mean() - ys[pre_w].mean() if post_w.any() and pre_w.any() else np.nan   # pre-registered window
            r["W_detr"] = yd[post_w].mean() - yd[pre_w].mean() if post_w.any() and pre_w.any() else np.nan
            m99 = ts != 1999
            r["pre_slope_no1999"] = item_fit(ts[m99], ys[m99], it["Y"]).get("pre_slope", np.nan)
        else:  # controls: calendar slope and total range
            b = np.polyfit(ts, ys, 1)[0]
            r.update(cal_slope=b, sd=ys.std(), J2=np.nan)
        r.update(dS_first=ys[0], dS_last=ys[-1], post_last=g.post.iloc[-1], top1_last=g.top1.iloc[-1])
        # prefix familiarity: pre-Y slope of the prefix surprisal (bits), controls' calendar drift removed
        sp = -g.lp_prefix.to_numpy() / LN2
        r["S_prefix_first"], r["S_prefix_last"] = sp[0], sp[-1]
        if it["cat"] in ("discovery", "news", "announced"):
            pm = (ts < it["Y"]) & (ts >= it["Y"] - 8) & (ts != 1999)
            r["prefix_pre_slope"] = np.polyfit(ts[pm], sp[pm] - ts[pm].astype(float) * 0 - g.t[pm].map(ctrl_prefix).to_numpy(), 1)[0] if pm.sum() >= 3 else np.nan
        r["para_r"] = np.corrcoef(g.dS_p0, g.dS_p1)[0, 1] if len(g) >= 4 else np.nan   # paraphrase reliability over t
        if it["cat"] in ("discovery", "news", "announced"):
            kk = ts - it["Y"]
            w = (kk >= -8) & (kk <= -2)
            if not w.any():
                w = (kk >= -8) & (kk <= -1)
            r["pre_post_mean"] = g.post.to_numpy()[w].mean() if w.any() else np.nan
            r["pre_dS_mean"] = ys[w].mean() if w.any() else np.nan
            r["guess_apriori"] = iid in GUESS_APRIORI
            r["guess_data"] = bool(r["pre_post_mean"] >= GUESS_THRESH) if w.any() else None
        fits.append(r)
    fits = pd.DataFrame(fits)
    fits.to_csv(os.path.join(RES, "item_fits.csv"), index=False)
    gflag = fits.set_index("id").apply(lambda r: bool(r.get("guess_apriori") is True or r.get("guess_data") is True), axis=1)
    cur["guessable"] = cur.id.map(gflag)
    cur.to_csv(os.path.join(RES, "curves.csv"), index=False)

    # ---------------- aggregate statistics with item bootstrap
    agg = {}
    for cat in ["news", "announced", "discovery"]:
        f = fits[fits.cat == cat]
        d = {}
        for col in ["J", "J2", "pre_slope", "J_detr", "J2_detr", "pre_slope_detr", "cp_minus_Y", "placebo_J2_mean", "placebo_pre_J2", "pre_slope_no1999", "W", "W_detr"]:
            if col in f:
                m, lo, hi = boot_mean(f[col])
                d[col] = dict(mean=m, ci=[lo, hi], n=int(f[col].notna().sum()))
        if "J2" in f and "pre_slope" in f:
            ok = f[["J2", "pre_slope"]].dropna()
            d["frac_items_J2_neg"] = float((ok.J2 < 0).mean())
            d["frac_items_pre_slope_neg"] = float((ok.pre_slope < 0).mean())
            d["frac_items_pre_slope_sig_neg"] = float(((f.pre_slope + 2 * f.pre_slope_se) < 0).mean())
            # jump measured in "years of pre-trend": J2 / |mean pre-slope|
            d["jump_over_preslope_years"] = float(ok.J2.mean() / abs(ok.pre_slope.mean())) if ok.pre_slope.mean() != 0 else None
            d["frac_cp_within1"] = float((f.cp_minus_Y.abs() <= 1).mean())
        agg[cat] = d
    for cat in ["timeless", "pre2000"]:
        f = fits[fits.cat == cat]
        m, lo, hi = boot_mean(f.cal_slope)
        agg[cat] = dict(cal_slope=dict(mean=m, ci=[lo, hi]), mean_sd=float(f.sd.mean()))
    # discovery: anticipated vs surprise
    f = fits[fits.cat == "discovery"]
    for lab in ["anticipated", "surprise"]:
        g = f[f.expect == lab]
        agg["discovery_" + lab] = {c: dict(zip(["mean", "lo", "hi"], boot_mean(g[c]))) for c in ["J2", "pre_slope", "dS_first"] if c in g}
        agg["discovery_" + lab]["n"] = len(g)
    for lab, sel in [("unguessable", (f.guess_data == False) & ~f.guess_apriori),
                     ("guessable", (f.guess_data == True) | f.guess_apriori)]:
        g = f[sel]
        agg["discovery_" + lab] = {c: dict(zip(["mean", "lo", "hi"], boot_mean(g[c]))) for c in ["J", "J2", "pre_slope", "J2_detr", "pre_slope_detr", "pre_post_mean", "placebo_pre_J2", "pre_slope_no1999", "W", "W_detr"] if c in g}
        agg["discovery_" + lab]["n"] = len(g)
        agg["discovery_" + lab]["ids"] = sorted(g.id)
    from scipy.stats import spearmanr
    fu = fits[fits.id.isin(fits[(fits.cat == "discovery")].id)][["pre_slope", "prefix_pre_slope", "pre_slope_no1999"]].dropna()
    if len(fu) >= 5:
        rho, pv = spearmanr(fu.pre_slope_no1999, fu.prefix_pre_slope)
        agg["discovery_prefix_confound"] = dict(spearman_rho=float(rho), p=float(pv), n=len(fu),
                                                mean_prefix_pre_slope=float(fu.prefix_pre_slope.mean()))
    def boot_diff(a, b, B=4000):
        a, b = np.asarray(a, float), np.asarray(b, float)
        a, b = a[~np.isnan(a)], b[~np.isnan(b)]
        d = rng.choice(a, (B, len(a))).mean(1) - rng.choice(b, (B, len(b))).mean(1)
        return dict(diff=float(a.mean() - b.mean()), lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)),
                    p_two_sided=float(2 * min((d <= 0).mean(), (d >= 0).mean())), n_a=len(a), n_b=len(b),
                    mean_a=float(a.mean()), mean_b=float(b.mean()))
    fd = fits[fits.cat == "discovery"].copy()
    fd["unguess"] = (fd.guess_data == False) & ~fd.guess_apriori.fillna(False).astype(bool)
    mlv = {}
    for lab, mlset in [("field_ml", set(fd[fd.field == "ml"].id)), ("field_ml_plus_alphafold", set(fd[fd.field == "ml"].id) | {"alphafold"})]:
        for sub, sel in [("all_discoveries", fd.index == fd.index), ("unguessable", fd.unguess)]:
            g = fd[sel]
            for col in ["pre_slope_no1999", "pre_slope"]:
                mlv[f"{lab}|{sub}|{col}"] = boot_diff(g[g.id.isin(mlset)][col], g[~g.id.isin(mlset)][col])
    agg["ml_vs_rest_pre_slope"] = mlv
    # (c) 2013 Common Crawl break in controls: per-item mean over 2005-2012 vs 2013-2018 vintages
    cc = cur[cur.cat.isin(["timeless", "pre2000"])].assign(Sp=lambda x: -x.lp_prefix / LN2)
    brk = {}
    for col in ["dS", "Sp", "post"]:
        per = cc.groupby("id").apply(lambda g: g[g.t.between(2013, 2018)][col].mean() - g[g.t.between(2005, 2012)][col].mean())
        m, lo, hi = boot_mean(per)
        # same contrast at placebo break years for comparison
        plac = {}
        for yb in [2008, 2010, 2016, 2020]:
            pp = cc.groupby("id").apply(lambda g: g[g.t.between(yb, yb + 3)][col].mean() - g[g.t.between(yb - 4, yb - 1)][col].mean())
            plac[yb] = float(pp.mean())
        brk[col] = dict(shift_2013=m, ci=[lo, hi], placebo_breaks=plac,
                        by_vintage={int(t): float(v) for t, v in cc.groupby("t")[col].mean().items()})
    agg["cc2013_break_controls"] = brk
    agg["paraphrase_r_median"] = {c: float(fits[fits.cat == c].para_r.median()) for c in fits.cat.unique()}
    # staggered event studies (item FE + vintage FE; controls = timeless + pre2000)
    ctrl_ids = set(fits[fits.cat.isin(["timeless", "pre2000"])].id)
    ung = set(fits[(fits.cat == "discovery") & (fits.guess_data == False) & ~fits.guess_apriori.fillna(False).astype(bool)].id)
    gue = set(fits[(fits.cat == "discovery") & ~fits.id.isin(ung)].id)
    news_ids = set(fits[fits.cat == "news"].id)
    ann_ids = set(fits[fits.cat == "announced"].id)
    es = {}
    for name, tid in [("discovery_unguessable", ung), ("discovery_guessable", gue), ("news", news_ids), ("announced", ann_ids)]:
        es[name] = event_study(cur, tid, ctrl_ids)
        es[name + "_no1999"] = event_study(cur[cur.t != 1999], tid, ctrl_ids)
    summary["event_study"] = es
    agg["event_study"] = {k: {b: v[b] for b in ["<=-6", "-3", "-2", "0", "1", "2", "3", ">=4", "pre_slope_-5..-1", "window_0..2_vs_-3..-1"]} for k, v in es.items()}
    # aligned mean curves
    al = {}
    for cat in ["discovery", "news", "announced", "pre2000"]:
        g = cur[(cur.cat == cat) & cur.k.between(-8, 3)]
        al[cat] = {int(k): dict(zip(["mean", "lo", "hi"], boot_mean(gg.dS))) | dict(n=len(gg))
                   for k, gg in g.groupby("k")}
    summary.update(agg=agg, aligned=al)

    # ---------------- prompted cutoff (E8): p = ChronoGPT-2024 weights, q = Qwen2.5-1.5B (modern, leaky)
    e8, pcs = {}, []
    for pref, name in [("p", "chrono2024"), ("q", "qwen1.5b")]:
        praw = load(pref)
        if not len(praw):
            continue
        praw = praw[praw.cond != "none"]
        pc = contrast(praw, ["cond"]).merge(meta, on="id")
        pc["model"] = name
        pc["y"] = pc.cond.astype(int)
        pc["k"] = pc.y - pc.Y
        pcs.append(pc)
        for cat, g in pc[pc.cat.isin(["discovery", "news", "announced"])].groupby("cat"):
            jj = []
            for iid, gi in g.groupby("id"):
                gi = gi.sort_values("y")
                r = item_fit(gi.y.to_numpy(), gi.dS.to_numpy(), items[iid]["Y"])
                jj.append((r.get("J2", np.nan), r.get("pre_slope", np.nan), r.get("J", np.nan)))
            jj = np.array(jj)
            e8[f"{name}_{cat}"] = {c: dict(zip(["mean", "lo", "hi"], boot_mean(jj[:, i])))
                                   for i, c in enumerate(["J2", "pre_slope", "J"])}
        # how much does the dateline move the model at all? mean |dS(y) - dS(no header)| is not
        # available for p (no 'none' cond in p file) -> compare to the true 2024 vintage instead.
    if pcs:
        pd.concat(pcs).to_csv(os.path.join(RES, "prompted_curves.csv"), index=False)
        summary["E8"] = e8
        agg["E8"] = e8

    with open(os.path.join(RES, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1, default=float)
    print(json.dumps(agg, indent=1, default=float))


if __name__ == "__main__":
    main()
