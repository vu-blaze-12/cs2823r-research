"""Analysis of the pretrained reaction-world arm (Qwen2.5-0.5B, text world2b) and the PREREG.md tests.

  python analyze.py [--runs QRW0 QRW1] [--steps 0 50 100 200 500 1000 2000]

Inputs: results/{run}_s{step}_items.csv (step 0: results/QRW_s0_fs_items.csv, shared by all seeds).
Outputs: results/QRW_summary.csv (run x step table), results/QRW_tests.json (P1-P4), stdout.
Item bootstrap: items are the same 30 per type for every run; per-item quantities are averaged over seeds first,
then items are resampled (B = 10000, paired across checkpoints).  One-sided bootstrap p = share of resamples on
the wrong side of 0; Holm over the four primary tests.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os

import qualia
import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
BETAS = np.arange(0, 40.25, 0.25)
B = 10000
rng = np.random.default_rng(0)


def fpath(run, step, prefix):
    return os.path.join(H, "results", f"{prefix}_s0_fs_items.csv" if step == 0 else f"{run}_s{step}_items.csv")


def tilt_curves(d):
    """novelty_tilt.py closed form: per-item gap p_beta and mean comb/base retention, for every beta."""
    g = d[d.type == "gap"]; o = d[d.type != "gap"]
    p_gap = np.nan_to_num(g.p_strat.to_numpy(float), nan=0.0)
    pn_g = g.p_def_new.to_numpy(float); pn_o = o.p_def_new.to_numpy(float)
    ret, pb = [], []
    for b in BETAS:
        ret.append(float(np.mean(1 / (1 - pn_o + 2 ** b * pn_o))))
        pb.append(np.minimum(2 ** b * p_gap / (1 - pn_g + 2 ** b * pn_g), 1.0))
    return np.array(ret), np.array(pb)   # (n_beta,), (n_beta, n_gap)


def tilt(d, eps=0.01, N=1024):
    ret, pb = tilt_curves(d)
    ok = np.nonzero(ret >= 1 - eps)[0]
    bi = int(ok.max())
    cov = lambda p: 1 - (1 - p) ** N
    return dict(beta_star=float(BETAS[bi]), retain=float(ret[bi]), cov_T1=cov(pb[0]), cov_tilt=cov(pb[bi]))


def item_frame(d, step, run):
    g = d[d.type == "gap"].reset_index(drop=True)
    S_strat = np.where(g.S_strat.notna(), g.S_strat, g.S_strat_lb_if_zero)   # log-space, censored -> 95% bound
    out = pd.DataFrame(dict(run=run, step=step, item=g.s + "->" + g.t,
                            new_bits=-g.log2_p_def_new if "log2_p_def_new" in g else -np.log2(g.p_def_new.clip(lower=1e-300)),
                            solving_bits=-g.log2_p_def_solving if "log2_p_def_solving" in g else -np.log2(g.p_def_solving.clip(lower=1e-300)),
                            share_dir=g.share_dir, chance_dir=g.chance_dir, share_all=g.share_all, chance_all=g.chance_all,
                            S_strat=S_strat, strat_censored=g.S_strat.isna().to_numpy(), p_strat=g.p_strat.fillna(0.0)))
    for c in [c for c in g.columns if c.startswith("reach_")]:
        out[c] = g[c].astype(float)
    return out


def boot_mean(v):
    v = np.asarray(v, float); n = len(v)
    bs = v[rng.integers(0, n, (B, n))].mean(1)
    return dict(mean=float(v.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                p_le0=float(np.mean(bs <= 0)), n=n)


def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.zeros(m); run = 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (m - k) * ps[i])); adj[i] = run
    return adj


def build_evidence(prefix, tests, summary):
    keys = ["P1_new_bits_rise", "P2_share_dir_above_chance", "P3_gap_reach_topp0.95_falls", "P4_tilt_cov1024_gain"]
    rows = [{"prefix": prefix, "test": key, "mean": float(tests[key]["mean"]),
             "ci_low": float(tests[key]["lo"]), "ci_high": float(tests[key]["hi"]),
             "p_holm": float(tests[key]["p_holm"]), "n_items": int(tests[key]["n"]),
             "supported": bool(tests["P3_supported"] if key.startswith("P3") else
                               tests["P4_supported"] if key.startswith("P4") else tests[key]["supported"])} for key in keys]
    conditions = {"prefix": prefix, "p2_untestable": tests["P2_untestable"], "p3_untestable": tests["P3_untestable"],
                  "p3_initial_gap_reach": tests["P3_gap_reach_at_first"],
                  "p3_min_comb_reach": tests["P3_comb_reach_topp0.95_min_over_finetuned_steps"],
                  "p4_min_beta": float(min(tests["P4_beta_star_by_run"].values())),
                  **{f"p{i}_falsified": bool(tests[f"P{i}_falsified"]) for i in range(1, 5)}}
    clean = summary[summary.step > 0].rename(columns={"gap_reach_topp0.95": "gap_reach_topp0_95", "comb_reach_topp0.95": "comb_reach_topp0_95"})
    trajectory = [{"prefix": prefix, "run": str(row.run), "step": int(row.step),
                   "gap_new_bits": float(row.gap_new_bits), "gap_reach": float(row.gap_reach_topp0_95),
                   "comb_reach": float(row.comb_reach_topp0_95), "beta_star": float(row.beta_star),
                   "gap_coverage": float(row.cov1024_T1), "tilt_coverage": float(row.cov1024_tilt)} for row in clean.itertuples(index=False)]
    return rows, conditions, trajectory


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--no-evidence", action="store_true", help="validate outputs without appending evidence")
    ap.add_argument("--steps", nargs="+", type=int, default=[0, 50, 100, 200, 500, 1000, 2000])
    ap.add_argument("--first", type=int, default=50, help="primary contrast start (first fine-tuned checkpoint)")
    ap.add_argument("--last", type=int, default=2000)
    a = ap.parse_args()
    rows, items, tilts = [], [], []
    reference_item_keys = None
    for run in a.runs:
        for st in a.steps:
            f = fpath(run, st, a.prefix)
            if not os.path.exists(f):
                raise FileNotFoundError(f"Missing required evaluation: {f}")
            d = pd.read_csv(f)
            if (len(d) != 90 or d.duplicated(["type", "s", "t"]).any() or
                    set(d["type"]) != {"gap", "comb", "base"} or set(d.groupby("type").size()) != {30}):
                raise ValueError(f"Expected 30 distinct gap, comb, and base items in {f}")
            item_keys = frozenset(map(tuple, d[["type", "s", "t"]].itertuples(index=False, name=None)))
            if reference_item_keys is None:
                reference_item_keys = item_keys
            elif item_keys != reference_item_keys:
                raise ValueError(f"Held-out items differ across checkpoints or seeds: {f}")
            it = item_frame(d, st, run); items.append(it)
            g, c, b = (d[d.type == x] for x in ["gap", "comb", "base"])
            tl = tilt(d)
            tilts.append(pd.DataFrame(dict(run=run, step=st, item=it.item, dcov=tl["cov_tilt"] - tl["cov_T1"],
                                           cov_T1=tl["cov_T1"], cov_tilt=tl["cov_tilt"], beta_star=tl["beta_star"])))
            r = dict(run=run, step=st, n_gap=len(g),
                     gap_new_bits=it.new_bits.mean(), gap_solving_bits=it.solving_bits.mean(),
                     gap_S_strat=it.S_strat.mean(), gap_strat_censored=it.strat_censored.mean(),
                     gap_p_def_any=g.p_def_any.mean(), gap_p_first_define=g.p_first_define.mean(),
                     share_all=it.share_all.mean(), chance_all=it.chance_all.mean(),
                     share_dir=it.share_dir.mean(), chance_dir=it.chance_dir.mean(),
                     gap_unhinted_succ=int(g.succ.sum()), gap_pD_solving_def=g.p_D_given_solving_def.mean(),
                     comb_succ=(c.succ / c.N).mean(), base_succ=(b.succ / b.N).mean(),
                     comb_pD_pstar_def=c.p_D_given_pstar_def.mean() if "p_D_given_pstar_def" in c else np.nan,
                     comb_p_def_new=c.p_def_new.mean(), base_p_def_new=b.p_def_new.mean(),
                     KL_gap=g.KL_star_bits.mean(), KL_comb=c.KL_star_bits.mean(), KL_base=b.KL_star_bits.mean(),
                     beta_star=tl["beta_star"], tilt_retain=tl["retain"],
                     cov1024_T1=float(np.mean(tl["cov_T1"])), cov1024_tilt=float(np.mean(tl["cov_tilt"])))
            for k in [k for k in g.columns if k.startswith("reach_")]:
                r[f"gap_{k}"] = g[k].astype(float).mean()
                if k in c:
                    r[f"comb_{k}"] = c[k].astype(float).mean()
            rows.append(r)
    if not rows:
        print("no results"); return
    S = pd.DataFrame(rows)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60)
    print(S.round(3).to_string(index=False))
    S.to_csv(os.path.join(H, "results", f"{a.prefix}_summary.csv"), index=False)
    I = pd.concat(items); T = pd.concat(tilts)
    I = I[I.run.isin(a.runs)]
    per = lambda df, col, st: df[df.step == st].groupby("item")[col].mean()   # seed-averaged per item
    tests = {}
    fl = a.first, a.last
    if all((I.step == s).any() for s in fl):
        x = per(I, "new_bits", fl[1]) - per(I, "new_bits", fl[0])
        tests["P1_new_bits_rise"] = boot_mean(x.dropna())
        z = per(I, "share_dir", fl[1]) - per(I, "chance_dir", fl[1])
        tests["P2_share_dir_above_chance"] = boot_mean(z.dropna())
        y = per(I, "reach_topp0.95", fl[0]) - per(I, "reach_topp0.95", fl[1])
        tests["P3_gap_reach_topp0.95_falls"] = boot_mean(y.dropna())
        cr = S[(S.step > 0)].groupby("step")["comb_reach_topp0.95"].mean()
        tests["P3_comb_reach_topp0.95_min_over_finetuned_steps"] = float(cr.min())
        tests["P3_comb_ok"] = bool(cr.min() >= 0.95)
        dt = T[T.step == fl[1]].groupby("item").dcov.mean()
        tests["P4_tilt_cov1024_gain"] = boot_mean(dt)
        tests["P4_beta_star_by_run"] = {r: float(v) for r, v in T[T.step == fl[1]].groupby("run").beta_star.first().items()}
        keys = ["P1_new_bits_rise", "P2_share_dir_above_chance", "P3_gap_reach_topp0.95_falls", "P4_tilt_cov1024_gain"]
        adj = holm(np.array([tests[k]["p_le0"] for k in keys]))
        for k, p in zip(keys, adj):
            tests[k]["p_holm"] = float(p)
            tests[k]["supported"] = bool(tests[k]["lo"] > 0 and p < 0.05)
        tests["P2_untestable"] = bool(per(I, "share_dir", fl[1]).isna().mean() > 1 / 3)
        tests["P3_gap_reach_at_first"] = float(per(I, "reach_topp0.95", fl[0]).mean())
        tests["P3_untestable"] = bool(tests["P3_gap_reach_at_first"] < 0.2)
        tests["P3_supported"] = bool(tests["P3_gap_reach_topp0.95_falls"]["supported"] and tests["P3_comb_ok"] and not tests["P3_untestable"])
        tests["P4_supported"] = bool(tests["P4_tilt_cov1024_gain"]["supported"] and min(tests["P4_beta_star_by_run"].values()) > 0)
        tests["P1_falsified"] = bool(tests["P1_new_bits_rise"]["hi"] < 0)
        tests["P2_falsified"] = bool(not tests["P2_untestable"] and tests["P2_share_dir_above_chance"]["hi"] < 0)
        tests["P3_falsified"] = bool(not tests["P3_untestable"] and (tests["P3_gap_reach_topp0.95_falls"]["hi"] < 0 or cr.loc[fl[1]] < 0.90))
        tests["P4_falsified"] = bool(min(tests["P4_beta_star_by_run"].values()) == 0 or tests["P4_tilt_cov1024_gain"]["hi"] <= 0)
        if tests["P2_untestable"]:
            tests["P2_share_dir_above_chance"]["supported"] = False
        # secondary: step 0 (few-shot) -> last; per-seed P1; Spearman over fine-tuned checkpoints
        if (I.step == 0).any():
            tests["sec_P1_from_step0"] = boot_mean((per(I, "new_bits", fl[1]) - per(I, "new_bits", 0)).dropna())
        tests["sec_P1_by_run"] = {r: boot_mean((I[(I.run == r) & (I.step == fl[1])].set_index("item").new_bits
                                                - I[(I.run == r) & (I.step == fl[0])].set_index("item").new_bits).dropna())
                                  for r in a.runs if ((I.run == r) & (I.step == fl[1])).any()}
        ft = I[I.step > 0].groupby(["item", "step"]).new_bits.mean().reset_index()
        rho = ft.groupby("item").apply(lambda q: q.new_bits.rank().corr(np.log(q.step).rank()) if len(q) > 2 else np.nan,
                                       include_groups=False)
        tests["sec_P1_spearman_new_bits_logstep"] = boot_mean(rho.dropna())
    print(json.dumps(tests, indent=1))
    json.dump(tests, open(os.path.join(H, "results", f"{a.prefix}_tests.json"), "w"), indent=1)
    if not a.no_evidence and all(k in tests for k in ["P1_new_bits_rise", "P2_share_dir_above_chance", "P3_gap_reach_topp0.95_falls", "P4_tilt_cov1024_gain"]):
        rows, conditions, trajectory = build_evidence(a.prefix, tests, S)
        receipt = asyncio.run(qualia.table("qwen-reaction-world-primary-tests", title="Preregistered reaction-world tests").write(rows, row_ids=[f"{a.prefix}:{row['test']}" for row in rows]))
        print("primary-test evidence", receipt, flush=True)
        condition_receipt = asyncio.run(qualia.table("qwen-reaction-world-decision-conditions", title="Prediction decision conditions").write([conditions], row_ids=[a.prefix]))
        print("decision-condition evidence", condition_receipt, flush=True)
        trajectory_receipt = asyncio.run(qualia.table("qwen-reaction-world-trajectories", title="Per-seed checkpoint summaries").write(trajectory, row_ids=[f"{row['prefix']}:{row['run']}:{row['step']}" for row in trajectory]))
        print("trajectory evidence", trajectory_receipt, flush=True)


if __name__ == "__main__":
    main()
