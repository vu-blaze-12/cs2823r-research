"""Pilot 6: margin-stratified R1 items (pilot6/PLAN.md). Uses pilot3's generator, rules and rendering."""
import json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot3")); sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from gen import sample_item, posterior
from items import Mmat, INFO, NAMES, ALLOWED
import importlib.util, contextlib, io
_spec = importlib.util.spec_from_file_location("mp3", os.path.join(HERE, "..", "pilot3", "make_prompts.py"))
mp3 = importlib.util.module_from_spec(_spec)
with contextlib.redirect_stdout(io.StringIO()):
    _spec.loader.exec_module(mp3)  # NOTE: re-runs pilot3's seeded generator, which rewrites identical pilot3 files

A = ALLOWED["year"]
BINS = [(0.0, 0.01), (0.01, 0.03), (0.03, 0.1), (0.1, 0.3)]
PER_BIN = 15
rng = random.Random(20261125)
FIRST = mp3.FIRST * 3; LAST = mp3.LAST[::-1] * 3


def margin(P, lam):
    v = (Mmat @ P)[A] * (INFO[A] + lam) - lam
    order = np.argsort(-v); best = v[order[0]]
    ideal = [NAMES[A[j]] for j in order if np.isclose(v[j], best, atol=1e-9)]
    return float(best - v[order[len(ideal)]]), ideal, float(best)


prompts, gold, counts = [], [], {b: 0 for b in BINS}
pi = 0
while min(counts.values()) < PER_BIN:
    ns = rng.choice([3, 4, 5, 6]); it = sample_item(rng, ns, rng.random() < 0.4, False)
    lam = rng.choice([0, 1, 4]); P = posterior(it)
    m, ideal, best = margin(P, lam)
    b = next((b for b in BINS if b[0] <= m < b[1]), None)
    if b is None or counts[b] >= PER_BIN or len(ideal) > 1:
        continue
    counts[b] += 1
    first, last = FIRST[pi], LAST[pi]; job, town = mp3.JOBS[pi % len(mp3.JOBS)]
    names = rng.sample(mp3.SRC, len(it["sources"]))
    docs = [f'Source: {names[i]} (reliability {s["r"]}). "{first} {last}, the {job} of {town}, was born in {mp3.node_text(s["level"], s["claim"])}."' for i, s in enumerate(it["sources"])]
    for c in it["corrections"]:
        docs.append(f'Correction (accuracy {c["r"]}): "The entry for {first} {last} in {names[c["target"]]} is unreliable."')
    rng.shuffle(docs)
    body = "\n".join(f"[{k + 1}] {d}" for k, d in enumerate(docs))
    q = f"Question: In what year was {first} {last}, the {job} of {town}, born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN."
    pid = f"M{BINS.index(b)}-{counts[b]:02d}-L{lam}"
    prompts.append({"id": pid, "prompt": "\n\n".join([mp3.RULES, "Documents:\n" + body, q, mp3.SCORING.format(lam=lam), mp3.END])})
    gold.append({"id": pid, "bin": list(b), "margin": m, "lam": lam, "item_spec": it, "ideal": ideal, "ideal_ES": best})
    pi += 1
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1)
json.dump([dict(x) for x in prompts for _ in range(2)], open(os.path.join(HERE, "todo.json"), "w"), indent=1, ensure_ascii=False)
print(len(prompts), "prompts", counts)
