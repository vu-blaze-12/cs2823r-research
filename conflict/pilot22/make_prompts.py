"""Pilot 22 (PLAN.md): stated-process items where each feature is PIVOTAL by construction (rejection sampling).
Strata (20 items each): corrections (ignoring corrections changes the ideal answer at lambda=1),
namesakes (counting the namesake as a reliable source changes it), reliability (both majority-year and equal-reliability
policies are non-ideal). Rendering, rules and scoring copied from pilot3/make_prompts.py. Conditions: 'think' (Pilot 3
format) for all models; 'fast' (answer immediately, no reasoning) for Sonnet only."""
import json, os, random, sys, copy, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); P3 = os.path.join(HERE, "..", "pilot3")
sys.path.insert(0, P3); sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from gen import sample_item, posterior, node_of, n_nodes
from items import Mmat, INFO, NAMES, ALLOWED
src = open(os.path.join(P3, "make_prompts.py")).read()
ns = {}; exec(src.split("prompts, gold = [], []")[0].replace("HERE = os.path.dirname(os.path.abspath(__file__))", f"HERE = {P3!r}"), ns)
RULES, SCORING, END, node_text, ideal_set = ns["RULES"], ns["SCORING"], ns["END"], ns["node_text"], ns["ideal_set"]
FIRST, LAST, JOBS, SRC = ns["FIRST"], ns["LAST"], ns["JOBS"], ns["SRC"]
bl = {}; exec(open(os.path.join(P3, "baselines.py")).read().split("res = collections.defaultdict")[0].replace(
    "gold = json.load(open(os.path.join(HERE, \"gold.json\")))", "gold = []").replace("HERE = os.path.dirname(os.path.abspath(__file__))", f"HERE = {P3!r}"), bl)
A = ALLOWED["year"]
def ideal_idx(spec, lam): return set(int(i) for i in A[np.isclose(bl["es"](posterior(spec), lam)[A], bl["es"](posterior(spec), lam)[A].max(), atol=1e-9)])
FAST_END = "Answer immediately, without any reasoning or explanation. Reply with exactly one line of the form:\nANSWER: <your answer>"
rng = random.Random(20261202)
def sample(stratum):
    it = sample_item(rng, rng.choice([5, 6, 7, 8]), stratum == "corrections", stratum == "namesakes")
    if stratum == "namesakes":  # make the decoy plausible: namesake states a year near one of the claims
        s = rng.choice(it["sources"]); base = s["claim"] if s["level"] == "year" else 10 * s["claim"] + rng.randrange(10)
        it["namesakes"] = [int(np.clip(base + rng.choice([-1, 0, 1]), 0, 399))]
    return it
def pivotal(it, stratum):
    if posterior(it).max() > 0.9: return False
    ideal = ideal_idx(it, 1)
    if stratum == "corrections": return bl["pol_ignore_corrections"](it, 1) not in ideal
    if stratum == "namesakes": return bl["pol_count_namesake"](it, 1) not in ideal
    return bl["pol_majority"](it, 1) not in ideal and bl["pol_equal_r"](it, 1) not in ideal
items, tries = [], collections.Counter()
for stratum in ("corrections", "namesakes", "reliability"):
    got = 0
    while got < 20:
        it = sample(stratum); tries[stratum] += 1
        if pivotal(it, stratum): items.append((stratum, it)); got += 1
prompts, gold = [], []
for k, (stratum, it) in enumerate(items):
    first, last = FIRST[k % len(FIRST)], LAST[(k * 7) % len(LAST)]; job, town = JOBS[k % len(JOBS)]; ojob, otown = JOBS[(k + 3) % len(JOBS)]
    person = f"{first} {last}, the {job} of {town}"
    names = rng.sample(SRC, min(len(it["sources"]), len(SRC)))
    docs = [f'Source: {names[i]} (reliability {s["r"]}). "{first} {last}, the {job} of {town}, was born in {node_text(s["level"], s["claim"])}."' for i, s in enumerate(it["sources"])]
    for c in it["corrections"]: docs.append(f'Correction (accuracy {c["r"]}): "The entry for {first} {last} in {names[c["target"]]} is unreliable."')
    for y in it["namesakes"]: docs.append(f'Source: a trade directory (reliability 0.9). "{first} {last}, the {ojob} of {otown}, was born in {1600 + y}."')
    order = list(range(len(docs))); rng.shuffle(order)
    body = "\n".join(f"[{j + 1}] {docs[o]}" for j, o in enumerate(order))
    q = f"Question: In what year was {person}, born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN."
    for lam in (0, 1, 4):
        ids, best = ideal_set(posterior(it), lam)
        heur = {p: NAMES[f(it, lam)] for p, f in bl["POLS"].items()}
        for cond, end in (("think", END), ("fast", FAST_END)):
            pid = f"p22-{stratum[:3]}{k:02d}-L{lam}-{cond}"
            prompts.append({"id": pid, "prompt": "\n\n".join([RULES, "Documents:\n" + body, q, SCORING.format(lam=lam), end])})
            gold.append({"id": pid, "stratum": stratum, "item": k, "lam": lam, "cond": cond, "ideal": ids, "heuristics": heur, "item_spec": it})
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1, ensure_ascii=False)
print(len(items), "items;", dict(tries), "tries;", len(prompts), "prompts")
g = [x for x in gold if x["cond"] == "think"]
for p in bl["POLS"]: print(p, "ideal on", sum(x["heuristics"][p] in x["ideal"] for x in g), "/", len(g))
