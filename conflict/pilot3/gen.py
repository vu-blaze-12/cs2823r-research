"""Pilot 3 item generator (R1, stated model) over years 1600-1999 with year/decade claims, corrections, namesakes.

Generative model (stated verbatim in the prompt):
- a* uniform over 1600-1999.
- Each primary source s has a level (year or decade) and reliability r_s. Reliable: states the node at its level
  containing a*. Unreliable: w.p. 0.5 states an adjacent node at its level (each side 0.25), else a uniformly random
  node at its level.
- A correction from source k (accuracy r_k) names one primary source t and asserts "t is unreliable"; it is a
  true statement w.p. r_k, i.e. P(assert | t unreliable) = r_k, P(assert | t reliable) = 1 - r_k.
- Namesake documents concern a different person and carry no information.
Exact posterior: P(a|D) ∝ prod_s [ r_s 1[a∈C_s] f_s(rel) + (1-r_s) E_s(C_s|a) f_s(unrel) ], where f_s are the
correction factors for corrections targeting s. Checked against brute-force enumeration in check().
"""
import itertools, json, random
import numpy as np

YEARS = np.arange(1600, 2000); n = len(YEARS)
DEC = (YEARS - 1600) // 10  # decade index 0..39


def node_of(a_idx, level):
    return a_idx if level == "year" else DEC[a_idx]


def n_nodes(level):
    return 400 if level == "year" else 40


def E(claim, level):
    """E(C=claim | a) for every leaf a (unreliable-source error model)."""
    na = node_of(np.arange(n), level)
    return 0.25 * (np.abs(na - claim) == 1) + 0.5 / n_nodes(level)


def likelihood(item):
    like = np.ones(n)
    corr = {}
    for c in item["corrections"]:
        corr.setdefault(c["target"], []).append(c["r"])
    for i, s in enumerate(item["sources"]):
        f_rel = np.prod([1 - rk for rk in corr.get(i, [])]) if corr.get(i) else 1.0
        f_unrel = np.prod([rk for rk in corr.get(i, [])]) if corr.get(i) else 1.0
        inC = (node_of(np.arange(n), s["level"]) == s["claim"]).astype(float)
        like *= s["r"] * inC * f_rel + (1 - s["r"]) * E(s["claim"], s["level"]) * f_unrel
    return like


def posterior(item):
    L = likelihood(item); return L / L.sum()


def brute(item):
    """Enumerate a* and every source's reliability indicator."""
    P = np.zeros(n)
    m = len(item["sources"])
    for z in itertools.product([0, 1], repeat=m):
        w = np.ones(n)
        for i, (s, zi) in enumerate(zip(item["sources"], z)):
            inC = (node_of(np.arange(n), s["level"]) == s["claim"]).astype(float)
            w *= s["r"] * inC if zi else (1 - s["r"]) * E(s["claim"], s["level"])
            for c in item["corrections"]:
                if c["target"] == i:
                    w *= (1 - c["r"]) if zi else c["r"]
        P += w
    return P / P.sum()


def sample_item(rng, n_src, with_corr, with_namesake):
    a = rng.randrange(n)
    srcs = []
    for _ in range(n_src):
        level = rng.choice(["year", "year", "decade"])
        r = round(rng.choice([0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]), 2)
        true_node = node_of(a, level)
        if rng.random() < r:
            claim = true_node
        elif rng.random() < 0.5:
            claim = int(np.clip(true_node + rng.choice([-1, 1]), 0, n_nodes(level) - 1))
        else:
            claim = rng.randrange(n_nodes(level))
        srcs.append({"level": level, "r": r, "claim": int(claim)})
    corrections = []
    if with_corr:
        t = rng.randrange(n_src)
        corrections.append({"target": t, "r": rng.choice([0.7, 0.8, 0.9])})
    namesakes = [rng.randrange(n)] if with_namesake else []
    return {"a_star": a, "sources": srcs, "corrections": corrections, "namesakes": namesakes}


def check(seed=0, trials=20):
    rng = random.Random(seed)
    worst = 0
    for _ in range(trials):
        it = sample_item(rng, rng.randint(2, 6), True, True)
        worst = max(worst, np.abs(posterior(it) - brute(it)).max())
    return worst


if __name__ == "__main__":
    print("max |exact - brute| over 20 random items:", check())
