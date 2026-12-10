"""Granular (hierarchical) decomposition of gap distance -- exact chain rule (idea adapted from the conflict/ project's
year/decade/century answer hierarchy: measure at which level of specificity the bits are lost).

  p(D|q) = P(new-class DEF | q)                       WHETHER  (proposal)
         x P(direction-consistent | new, q)            WHICH CLASS (direction filter)
         x P(solving | direction-consistent, q)        WHICH IDEA (within-filter selection)
         x P(D | solving DEF, q)  [mass-weighted]      HOW (execution)
so S = A + B + C + E exactly (per item, then averaged).  Chance baselines for B and C: -log2(|cons|/|new|),
-log2(|sol|/|cons|).  Also NEED = proposal bits on comb+base queries minus on gap queries (WHEN to invent).

Reaction-world runs read results/<run>{_sSTEP}_items.csv and results/recog_chance_items*.csv;
pretrained (Qwen) runs read ../pretrained2/results/QRW{0,1}_s*_items.csv.  Writes results/granular_decomp.csv.
"""
import glob
import os

import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(H, "results")
SYN = {"RW2": (1000, 12000), "RW2r1": (1000, 12000), "RW2s2": (1000, 12000), "RW2r2": (1000, 12000),
       "RW2t": (1000, 12000), "RW2tr1": (1000, 12000), "RW2L": (1000, 12000), "RW2Lr1": (1000, 12000),
       "RW2S": (1000, 12000), "RW2Sr1": (1000, 12000)}
QWEN = {"QRW0": (500, 2000), "QRW1": (500, 2000)}


def recog():
    fs = [os.path.join(R, "recog_chance_items.csv")] + sorted(glob.glob(os.path.join(R, "recog_chance_items_*.csv")))
    d = pd.concat([pd.read_csv(f) for f in fs if os.path.exists(f)])
    return d.drop_duplicates(subset=["run", "step", "chance_all", "share_all"], keep="last") if "s" not in d.columns else d


def syn_terms(run, step, rc):
    d = pd.read_csv(os.path.join(R, f"{run}{'' if step == 12000 else f'_s{step}'}_items.csv"))
    g = d[d.type == "gap"].reset_index(drop=True); o = d[d.type != "gap"]
    r = rc[(rc.run == run) & (rc.step == step)].reset_index(drop=True)
    assert len(r) == len(g), (run, step, len(r), len(g))
    pstrat = np.where(g.p_strat > 0, g.p_strat, np.nan)
    A = -np.log2(g.p_def_new); B = -np.log2(r.cons_share); C = -np.log2(r.share_dir)
    E = -np.log2(pstrat / g.p_def_solving)
    return dict(A=A, B=B, C=C, E=E, B0=-np.log2(r.chance_all / r.chance_dir), C0=-np.log2(r.chance_dir),
                need=-np.log2(o.p_def_new).mean() - A.mean())


def qwen_terms(run, step):
    d = pd.read_csv(os.path.join(H, "..", "pretrained2", "results", f"{run}_s{step}_items.csv"))
    g = d[d.type == "gap"].reset_index(drop=True); o = d[d.type != "gap"]
    pstrat = np.where(g.p_strat > 0, g.p_strat, np.nan)
    A = -g.log2_p_def_new; B = -np.log2(g.cons_share); C = -np.log2(g.share_dir)
    E = -np.log2(pstrat / g.p_def_solving)
    return dict(A=A, B=B, C=C, E=E, B0=-np.log2(g.chance_all / g.chance_dir), C0=-np.log2(g.chance_dir),
                need=(-o.log2_p_def_new).mean() - A.mean())


def main():
    rc = recog()
    rows = []
    for runs, f in [(SYN, lambda r, s: syn_terms(r, s, rc)), (QWEN, qwen_terms)]:
        for run, (a, b) in runs.items():
            try:
                Ta, Tb = f(run, a), f(run, b)
            except (AssertionError, FileNotFoundError) as e:
                print("skip", run, e); continue
            row = dict(run=run, early=a, late=b)
            for k in "ABCE":
                row[f"{k}_early"] = float(np.nanmean(Ta[k])); row[f"{k}_late"] = float(np.nanmean(Tb[k]))
                row[f"d{k}"] = float(np.nanmean(Tb[k] - Ta[k]))
            row.update(B_chance=float(np.mean(Ta["B0"])), C_chance=float(np.mean(Ta["C0"])),
                       need_early=Ta["need"], need_late=Tb["need"])
            rows.append(row)
    o = pd.DataFrame(rows)
    o.to_csv(os.path.join(R, "granular_decomp.csv"), index=False)
    pd.set_option("display.width", 250)
    print("Bits by level (mean over gap items). A = whether (propose any new), B = which class (direction), "
          "C = which idea, E = how (execution). dX = late - early. Chance: B, C if uniform.")
    print(o[["run", "early", "late", "A_early", "A_late", "dA", "B_early", "B_late", "dB", "B_chance", "C_early", "C_late",
             "dC", "C_chance", "E_early", "E_late", "dE", "need_early", "need_late"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
