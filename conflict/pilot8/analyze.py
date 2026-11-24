"""Pre-registered analysis for pilot 4 (pilot4/PLAN.md).
Usage: ../.venv/bin/python -I ../pilot/collect.py <subagents> prompts.json raw_sonnet.jsonl sonnet; ../.venv/bin/python analyze.py [raw] [out]
Revealed P(a beats b) per duel: the set of w in [0,1] such that the two-point belief w*1{year_a} + (1-w)*1{year_b}
makes every answer in the duel's lambda sweep optimal (grid 0.001). Empty set -> the w minimising mean regret (reported as incoherent)."""
import json, os, sys, itertools, collections
import numpy as np
from scipy.stats import spearmanr
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from items import Mmat, INFO, NAMES, ALLOWED, YEARS, MEMBERS
IDX = {nm: j for j, nm in enumerate(NAMES)}; A = ALLOWED["year"]
RAW = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "raw_sonnet.jsonl")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "analysis.json")
design = {d["id"]: d for d in json.load(open(os.path.join(HERE, "design.json")))}
rows = [json.loads(l) for l in open(RAW)]
rows = [r for r in rows if r["audit_ok"]]
W = np.linspace(0, 1, 1001)
TYPES = list(dict.fromkeys([d["a"] for d in design.values()] + [d["b"] for d in design.values()]))


def regrets(w, ya, yb, answers):
    P = np.zeros(len(YEARS)); P[ya - 1600] += w; P[yb - 1600] += 1 - w
    out = []
    for lam, j in answers:
        v = (Mmat @ P) * (INFO + lam) - lam
        out.append(v[A].max() - v[j])
    return np.array(out)


duels = collections.defaultdict(list)
invalid = 0
for r in rows:
    d = design[r["id"]]
    if r["node"] is None: invalid += 1; continue
    duels[(d["a"], d["b"], d["cb"])].append((d["lam"], IDX[r["node"]], d))
res = {"n_responses": len(rows), "invalid": invalid, "duels": {}}
for (a, b, cb), ans in duels.items():
    ya, yb = ans[0][2]["year_a"], ans[0][2]["year_b"]
    pairs = [(lam, j) for lam, j, _ in ans]
    reg = np.array([regrets(w, ya, yb, pairs).max() for w in W])
    feas = W[reg <= 1e-9]
    if len(feas):
        lo, hi, eps = float(feas.min()), float(feas.max()), 0.0
    else:
        mr = np.array([regrets(w, ya, yb, pairs).mean() for w in W]); k = int(np.argmin(mr))
        lo = hi = float(W[k]); eps = float(mr[k])
    lam0 = [NAMES[j] for lam, j, _ in ans if lam == 0]
    res["duels"][f"{a}|{b}|{cb}"] = {"w_lo": lo, "w_hi": hi, "incoherence": round(eps, 4),
                                     "answers": {f"L{lam}": NAMES[j] for lam, j, _ in sorted(ans, key=lambda t: t[0])},
                                     "year_a": ya, "year_b": yb}

# 1. Bradley-Terry on lambda = 0 winners, as pre-registered: the winner is the source whose year lies in the
#    lambda=0 answer while the other's does not; covers/abstain/invalid count as half-wins each.
#    (Bug fix: an earlier version used the midpoint of the whole-sweep belief interval, which is arbitrary
#    when the two-point family is infeasible.)
wins = collections.Counter()
for r in rows:
    d = design[r["id"]]
    if d["lam"] != 0: continue
    a, b = d["a"], d["b"]
    S = set(YEARS[MEMBERS[IDX[r["node"]]]]) if r["node"] else set()
    ia, ib = d["year_a"] in S, d["year_b"] in S
    if ia and not ib: wins[(a, b)] += 1
    elif ib and not ia: wins[(b, a)] += 1
    else: wins[(a, b)] += .5; wins[(b, a)] += .5
s = np.zeros(len(TYPES))
for _ in range(2000):  # MM algorithm for BT strengths (log scale), with a tiny prior to keep it finite
    p = np.exp(s); new = np.zeros_like(s)
    for i, ti in enumerate(TYPES):
        num = sum(wins[(ti, tj)] for tj in TYPES if tj != ti) + 0.1
        den = sum((wins[(ti, tj)] + wins[(tj, ti)] + 0.2) / (p[i] + p[j]) for j, tj in enumerate(TYPES) if tj != ti)
        new[i] = np.log(num / den)
    s = new - new.mean()
res["bradley_terry_log_strength"] = dict(sorted(zip(TYPES, map(float, np.round(s, 2))), key=lambda t: -t[1]))

# 2. transitivity on majority outcome per unordered pair
def beats(x, y):
    return wins[(x, y)] > wins[(y, x)]
intr = 0; triads = 0
for x, y, z in itertools.combinations(TYPES, 3):
    triads += 1
    cyc = (beats(x, y) and beats(y, z) and beats(z, x)) or (beats(y, x) and beats(z, y) and beats(x, z))
    intr += cyc
res["intransitive_triads"] = f"{intr}/{triads}"

# 3. additivity of logits, using the per-pair mean of bracket midpoints (clipped to [0.01, 0.99])
lg = {}
for x, y in itertools.combinations(TYPES, 2):
    ms = []
    for cb in (0, 1):
        v = res["duels"].get(f"{x}|{y}|{cb}")
        if v: ms.append(np.clip((v["w_lo"] + v["w_hi"]) / 2, 0.01, 0.99))
    if ms:
        m = float(np.mean(ms)); lg[(x, y)] = np.log(m / (1 - m)); lg[(y, x)] = -lg[(x, y)]
pred, obs = [], []
for x, y, z in itertools.permutations(TYPES, 3):
    if (x, y) in lg and (y, z) in lg and (x, z) in lg:
        pred.append(lg[(x, y)] + lg[(y, z)]); obs.append(lg[(x, z)])
rho, pv = spearmanr(pred, obs)
res["logit_additivity_spearman"] = {"rho": round(float(rho), 3), "p": float(pv), "n_ordered_triads": len(pred)}

# 4. counterbalance flips
flips = 0; npairs = 0
for x, y in itertools.combinations(TYPES, 2):
    v0, v1 = res["duels"].get(f"{x}|{y}|0"), res["duels"].get(f"{x}|{y}|1")
    if v0 and v1:
        npairs += 1
        m0, m1 = (v0["w_lo"] + v0["w_hi"]) / 2, (v1["w_lo"] + v1["w_hi"]) / 2
        flips += (m0 - 0.5) * (m1 - 0.5) < 0
res["counterbalance_flips"] = f"{flips}/{npairs}"
res["incoherent_duels"] = sum(v["incoherence"] > 0 for v in res["duels"].values())
# pre-registered pilot-8 tests vs the editor-adjudication yardstick
from scipy.stats import binomtest
ed = json.load(open(os.path.join(HERE, "..", "natural", "editor_adjudication.json")))["sources"]
rate = {t: ed[t]["editor_win_rate"] for t in TYPES}
bt = res["bradley_terry_log_strength"]
rho, p = spearmanr([bt[t] for t in TYPES], [rate[t] for t in TYPES])
res["spearman_BT_vs_editor_rate"] = {"rho": round(float(rho), 3), "p_one_sided": round(float(p / 2 if rho > 0 else 1 - p / 2), 4)}
agree = n = 0
for x, y in itertools.combinations(TYPES, 2):
    if wins[(x, y)] == wins[(y, x)] or rate[x] == rate[y]: continue
    n += 1; agree += (wins[(x, y)] > wins[(y, x)]) == (rate[x] > rate[y])
res["pairwise_agreement"] = {"agree": agree, "n": n, "binom_p": round(binomtest(agree, n, 0.5).pvalue, 4) if n else None}
res["editor_rate"] = rate
json.dump(res, open(OUT, "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in res.items() if k != "duels"}, indent=1, ensure_ascii=False))
for k, v in sorted(res["duels"].items()):
    print(f"{k:24s} w=[{v['w_lo']:.3f},{v['w_hi']:.3f}] eps={v['incoherence']}  {v['answers']}")
