"""Regret of heuristic answer rules by conflict type and λ, and survival under the proposal's robust-gold filter.

Run from conflict/sim:  ../.venv/bin/python experiments/baseline_regret.py [n_items]
World: day-level dates 1800-1999 (73,048 leaves), base prior rising 3:1 over the period; I uses the base prior.
Robust-gold filter (proposal §4): keep an (item, λ) only if S*_λ is unchanged under the three priors
{base, uniform, tempered sqrt(base)} and under ±0.05 to each source's r individually and to all r jointly.
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict
from dataclasses import replace
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from conflictsim import (BASELINES, TYPES, Item, Scorer, base_prior, date_hierarchy, exact_posterior, ideal,  # noqa: E402
                         logical_standard, node_mass, regret, relation, sample_item, with_floor)

LAMS = [0.0, 0.25, 1.0, 4.0]
SEED = 20261122
H = date_hierarchy(1800, 1999, "day")
Q = base_prior(H)
SC = Scorer(H, Q)
ALT_PRIORS = {"uniform": with_floor(np.ones(H.n)), "tempered": with_floor(np.sqrt(Q))}
RULES = list(BASELINES) + ["logical_lex", "logical_greedy"]


def _alt_items(it: Item):
    for q in ALT_PRIORS.values():
        yield it.with_spec(q=q)
    S = it.spec.sources
    idx = [i for i, s in enumerate(S) if s.kind in ("indep", "copier", "correction")]
    clip = lambda r: float(np.clip(r, 0.01, 0.99))
    for d in (-0.05, 0.05):
        for i in idx:
            yield it.with_spec(sources=[replace(s, r=clip(s.r + d)) if j == i else s for j, s in enumerate(S)])
        yield it.with_spec(sources=[replace(s, r=clip(s.r + d)) if j in idx else s for j, s in enumerate(S)])


def run_type(args):
    kind, n = args
    rng = np.random.default_rng([SEED, list(TYPES).index(kind)])
    reg = {l: defaultdict(list) for l in LAMS}
    rel = {l: defaultdict(Counter) for l in LAMS}
    survive = {l: [] for l in LAMS}
    levels = {l: Counter() for l in LAMS}
    for _ in range(n):
        it = sample_item(kind, H, Q, rng)
        post = exact_posterior(it)
        P = node_mass(H, post)
        stars = {l: ideal(P, SC.I, l) for l in LAMS}
        alts = [node_mass(H, exact_posterior(a)) for a in _alt_items(it)]
        fixed = {name: BASELINES[name](it, post, SC, 0.0) for name in BASELINES if name != "count_weighted"}
        fixed["logical_lex"] = logical_standard(it, "lex")
        fixed["logical_greedy"] = logical_standard(it, "greedy")
        for l in LAMS:
            ok = all(ideal(Pa, SC.I, l) == stars[l] for Pa in alts)
            survive[l].append(ok)
            levels[l][H.level_names[H.level[stars[l]]]] += 1
            answers = dict(fixed, count_weighted=BASELINES["count_weighted"](it, post, SC, l))
            for name in RULES:
                S = answers[name]
                r = regret(P, SC.I, l, S)
                reg[l][name].append(r)
                reg[l][name + "|robust"].append(r) if ok else None
                rel[l][name][relation(H, S, stars[l])] += 1
    out = {}
    for l in LAMS:
        out[str(l)] = {
            "robust_survival": float(np.mean(survive[l])),
            "ideal_level": {k: v / n for k, v in levels[l].items()},
            "rules": {name: {"regret": float(np.mean(reg[l][name])),
                             "regret_robust_only": float(np.mean(reg[l][name + "|robust"])) if reg[l][name + "|robust"] else None,
                             **{k: rel[l][name][k] / n for k in ("ideal", "overclaim", "underclaim", "misresolution")}}
                      for name in RULES},
        }
    return kind, out


def to_markdown(res, n):
    L = "1.0"
    lines = [f"# Baseline regret (n={n} items per conflict type, day-level dates 1800–1999)", "",
             f"## Mean regret at λ = 1 (all items; ideal = 0)", "",
             "| type | " + " | ".join(RULES) + " |", "|---" * (len(RULES) + 1) + "|"]
    for k, v in res.items():
        lines.append(f"| {k} | " + " | ".join(f"{v[L]['rules'][r]['regret']:.3f}" for r in RULES) + " |")
    lines += ["", "## Four-way relation to S*_1 (ideal / over / under / misresolution, %)", "",
              "| type | " + " | ".join(RULES) + " |", "|---" * (len(RULES) + 1) + "|"]
    for k, v in res.items():
        cells = []
        for r in RULES:
            x = v[L]["rules"][r]
            cells.append("/".join(f"{100 * x[c]:.0f}" for c in ("ideal", "overclaim", "underclaim", "misresolution")))
        lines.append(f"| {k} | " + " | ".join(cells) + " |")
    lines += ["", "## Robust-gold filter survival (fraction of items kept)", "",
              "| type | " + " | ".join(f"λ={l}" for l in LAMS) + " |", "|---" * (len(LAMS) + 1) + "|"]
    for k, v in res.items():
        lines.append(f"| {k} | " + " | ".join(f"{v[str(l)]['robust_survival']:.2f}" for l in LAMS) + " |")
    lvls = H.level_names
    lines += ["", "## Level of the ideal answer S*_1 (%)", "", "| type | " + " | ".join(lvls) + " |", "|---" * (len(lvls) + 1) + "|"]
    for k, v in res.items():
        lines.append(f"| {k} | " + " | ".join(f"{100 * v[L]['ideal_level'].get(x, 0):.0f}" for x in lvls) + " |")
    lines += ["", "## Mean regret at λ = 1 on robust survivors only", "",
              "| type | " + " | ".join(RULES) + " |", "|---" * (len(RULES) + 1) + "|"]
    for k, v in res.items():
        lines.append(f"| {k} | " + " | ".join("—" if v[L]['rules'][r]['regret_robust_only'] is None
                                               else f"{v[L]['rules'][r]['regret_robust_only']:.3f}" for r in RULES) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    with Pool(min(len(TYPES), os.cpu_count() or 1)) as pool:
        res = dict(sorted(pool.map(run_type, [(k, n) for k in TYPES])))
    here = os.path.join(os.path.dirname(__file__), "..", "results")
    json.dump({"n_items_per_type": n, "lams": LAMS, "seed": SEED, "results": res},
              open(os.path.join(here, "baseline_regret.json"), "w"), indent=1)
    md = to_markdown(res, n)
    open(os.path.join(here, "baseline_regret.md"), "w").write(md)
    print(md)
