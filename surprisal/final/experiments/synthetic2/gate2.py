"""Acceptance gate for world 2 (pre-registered, as world 1's diagnose_macro.py):
forced solving NEW definitions on gap items must give >= 0.5x the success of forced KNOWN (P_*'s own)
definitions on combinational items, and placebo definitions must not help.

  python gate2.py ckpt/RW_s2000.pt [n_items] [n_per_prefix]

Forced definitions are canonical-order DEF lines, averaged over the 4 macro symbols.
Placebo: a NEW definition that does not solve the item (gap items: success is impossible by
construction, reported as a sanity check; base items: does an irrelevant definition change success?).
"""
import json
import os
import sys

import numpy as np
import torch

from common2 import HERE, generate, load, max_new
from common2 import forced as forced_
N_MACRO_SYM = 4

STATUS = ["ok", "wrong_end", "malformed", "invalid_state", "over_budget"]


def forced(model, w, s, t, cs, n):
    """mean success over concepts cs (canonical DEF) x macro symbols, n samples each; plus status mix."""
    if not cs:
        return np.nan, np.zeros(5)
    ok, st = forced_(model, w, s, t, [w.def_tokens(c, m) for c in cs for m in range(N_MACRO_SYM)], n)
    return ok.mean(), np.bincount(st.ravel(), minlength=5) / st.size


def unforced(model, w, s, t, n):
    G = generate(model, torch.tensor([w.query(s, t)]).repeat(n, 1), max_new(w))
    ok, cid, _, _ = w.verify(s, t, G)
    dl = np.array(t) - np.array(s)
    works = [c >= 0 and w.Lc(c, dl) <= w.cfg.K for c in cid]
    return ok.mean(), np.mean(works), np.isin(cid, w.new).mean()


def main(path, n_items=30, n=16, seed=0):
    torch.manual_seed(seed)
    model, w, ck = load(path)
    rng = np.random.default_rng(seed)
    res = {"ckpt": path, "step": ck["step"]}
    comb = []
    for s, t in w.test["comb"][:n_items]:
        p, st = forced(model, w, s, t, w.pstar_concepts(s, t), n)
        u, works, _ = unforced(model, w, s, t, 64)
        comb.append((p, u, works, *st))
    comb = np.array(comb)
    gap = []
    for s, t in w.test["gap"][:n_items]:
        sol = w.solving_set(s, t)
        placebo = [c for c in w.new if c not in sol]
        p_sol, st = forced(model, w, s, t, sol, n)
        p_pla, _ = forced(model, w, s, t, list(rng.choice(placebo, 2, replace=False)), n // 2)
        p_kno, _ = forced(model, w, s, t, list(rng.choice(w.known, 2, replace=False)), n // 2)
        u, _, newfrac = unforced(model, w, s, t, 64)
        gap.append((p_sol, p_pla, p_kno, u, newfrac, *st))
    gap = np.array(gap)
    base = []
    for s, t in w.test["base"][:n_items]:
        u, _, _ = unforced(model, w, s, t, 64)
        p_pla, _ = forced(model, w, s, t, list(rng.choice(w.new, 2, replace=False)), n // 2)
        p_kno, _ = forced(model, w, s, t, list(rng.choice(w.known, 2, replace=False)), n // 2)
        base.append((u, p_pla, p_kno))
    base = np.array(base)
    ratio = gap[:, 0].mean() / comb[:, 0].mean()
    bs = []
    for _ in range(2000):
        i = rng.integers(0, len(gap), len(gap)); j = rng.integers(0, len(comb), len(comb))
        bs.append(gap[i, 0].mean() / max(comb[j, 0].mean(), 1e-9))
    res.update(
        comb_P_D_given_known_def=comb[:, 0].mean(), comb_P_D_unforced=comb[:, 1].mean(),
        comb_sampled_def_works=comb[:, 2].mean(),
        comb_status_forced=dict(zip(STATUS, np.round(comb[:, 3:].mean(0), 3).tolist())),
        gap_P_D_given_solving_new_def=gap[:, 0].mean(), gap_P_D_given_placebo_new_def=gap[:, 1].mean(),
        gap_P_D_given_known_def=gap[:, 2].mean(), gap_P_D_unforced=gap[:, 3].mean(),
        gap_frac_sampled_def_new=gap[:, 4].mean(),
        gap_status_forced=dict(zip(STATUS, np.round(gap[:, 5:].mean(0), 3).tolist())),
        gap_items_any_forced_success=int((gap[:, 0] > 0).sum()),
        base_P_D_unforced=base[:, 0].mean(), base_P_D_placebo_new_def=base[:, 1].mean(),
        base_P_D_known_irrelevant_def=base[:, 2].mean(),
        ratio_new_over_known=ratio, ratio_ci=np.percentile(bs, [2.5, 97.5]).tolist(),
        gate_pass=bool(ratio >= 0.5))
    res = {k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in res.items()}
    print(json.dumps(res, indent=1))
    tag = os.path.splitext(os.path.basename(path))[0]
    with open(os.path.join(HERE, "results", f"gate_{tag}.json"), "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1], *(int(a) for a in sys.argv[2:]))
