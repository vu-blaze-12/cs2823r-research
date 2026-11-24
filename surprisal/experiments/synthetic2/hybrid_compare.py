"""Compare hybrid_sample.py's empirical results with the analytic predictions from the evaluate2.py CSVs.

  python hybrid_compare.py RW2 [RW2r1 ...]

Analytic per-item P(D|q) (as in ../discovery_yield.py):
  late   = p_strat of the 12k checkpoint;  early = p_strat of the step-500 checkpoint;
  hybrid = p_def_solving(500) * p_D_given_solving_def(12k).
Predicted coverage at N = mean_i [1 - (1 - p_i)^N]; its sd under independence is sqrt(sum c_i(1-c_i)) / n.
"""
import os
import sys

import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(H, "results")


def gap(tag):
    x = pd.read_csv(os.path.join(R, f"{tag}_items.csv"))
    return x[x.type == "gap"].reset_index(drop=True)


def main(runs):
    out = []
    for run in runs:
        e = pd.read_csv(os.path.join(R, f"hybrid_{run}_items.csv"))
        g12, g5 = gap(run), gap(f"{run}_s500")
        assert (e.s.values == g12.s.values).all() and (e.t.values == g5.t.values).all()
        N = int(e.N.iloc[0])
        ana = {"late": g12.p_strat.fillna(0).clip(0, 1).values,
               "hybrid": (g5.p_def_solving * g12.p_D_given_solving_def.fillna(0)).clip(0, 1).values,
               "early": g5.p_strat.fillna(0).clip(0, 1).values}
        csv_direct = {"late": (g12.succ / g12.N).values, "early": (g5.succ / g5.N).values}
        for m, col in [("late", "succ_late"), ("hybrid", "succ_hyb"), ("early", "succ_early")]:
            p = ana[m]; c = 1 - (1 - p) ** N
            out.append(dict(run=run, method=m, N=N, emp_mean_success=float((e[col] / N).mean()),
                            emp_coverage=float((e[col] > 0).mean()), emp_total_succ=int(e[col].sum()),
                            ana_mean_success=float(p.mean()), ana_coverage=float(c.mean()),
                            ana_coverage_sd=float(np.sqrt((c * (1 - c)).sum()) / len(c)),
                            csv_direct_mean_success_N512=float(csv_direct[m].mean()) if m in csv_direct else np.nan))
        # decomposition check for the hybrid
        n_sol = e.hyb_solving_def.sum()
        print(f"{run}: P_500(solving DEF) empirical {e.hyb_solving_def.mean() / N:.4f} vs CSV {g5.p_def_solving.mean():.4f}; "
              f"P_12k(D | solving DEF from 500) empirical {e.hyb_succ_given_solving.sum() / max(n_sol, 1):.3f} "
              f"(pooled over {n_sol} draws; item-mean over items with draws "
              f"{(e.hyb_succ_given_solving / e.hyb_solving_def).dropna().mean():.3f}) vs CSV canonical mean "
              f"{g12.p_D_given_solving_def.mean():.3f}, all-orders mean {g12.p_D_given_solving_def_all.mean():.3f}; "
              f"hybrid successes with non-solving DEF: {e.hyb_succ_nonsolving.sum()}; "
              f"over budget {e.hyb_over_budget.mean():.3f}")
        # per-item agreement of hybrid success rates
        ph = ana["hybrid"]; eh = e.succ_hyb / N
        print(f"{run}: per-item hybrid corr(emp, ana) = {np.corrcoef(eh, ph)[0, 1]:.3f}; "
              f"items with |emp-ana| > 3 binomial sd: {int((np.abs(eh - ph) > 3 * np.sqrt(ph * (1 - ph) / N + 1e-12)).sum())}/{len(ph)}")
    df = pd.DataFrame(out)
    df.to_csv(os.path.join(R, "hybrid_summary.csv"), index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(df.round(4).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1:] or ["RW2"])
