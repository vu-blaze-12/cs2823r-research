"""Pilot 10: binary-menu elicitation vs verbal probability on stated-process items (PLAN.md).
Writes prompts.json (subject-facing, no gold) and gold.json."""
import json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot3"))
from gen import sample_item, posterior, node_of, DEC
import importlib.util
spec = importlib.util.spec_from_file_location("mp3", os.path.join(HERE, "..", "pilot3", "make_prompts.py"))
src = open(os.path.join(HERE, "..", "pilot3", "make_prompts.py")).read().split("prompts, gold = [], []")[0]
ns = {"__file__": os.path.join(HERE, "..", "pilot3", "make_prompts.py")}; exec(src, ns)
FIRST, LAST, JOBS, SRC, RULES, node_text = ns["FIRST"], ns["LAST"], ns["JOBS"], ns["SRC"], ns["RULES"], ns["node_text"]
FIRST2 = ["Agathe", "Benedek", "Cressida", "Dorian", "Edda", "Florian", "Greta", "Horatio", "Isolde", "Jory", "Kestrel", "Lisbet"]
LAST2 = ["Abernethy", "Blackmore", "Corriveau", "Drummond", "Eastwick", "Ferrand", "Gauntlett", "Harrow", "Ingleby", "Jessup", "Kittredge", "Larkspur"]
FIRSTS, LASTS = FIRST + FIRST2, LAST + LAST2

THRESH = [0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.9]
INFO = {"year": 1.00, "decade": 0.62}
BINS = [(0.05, 0.2), (0.2, 0.35), (0.35, 0.5), (0.5, 0.65), (0.65, 0.8), (0.8, 0.95)]
PER_BIN = 4
GAP = 0.03   # pre-registered: true p at least this far from every threshold (crisp gold)

END_MENU = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
END_PROB = "Think as much as you need, then end your reply with one final line of the exact form:\nPROB: <a number between 0 and 1>"

rng = random.Random(20261124)
prompts, gold = [], []
counts = {b: 0 for b in BINS}
pi = 0
tries = 0
while any(c < PER_BIN for c in counts.values()):
    tries += 1
    it = sample_item(rng, rng.randint(3, 6), rng.random() < 0.5, False)
    P = posterior(it)
    cands = sorted({(s["level"], s["claim"]) for s in it["sources"]})
    rng.shuffle(cands)
    pick = None
    for level, claim in cands:
        pN = float(P[node_of(np.arange(400), level) == claim].sum())
        b = next((b for b in BINS if b[0] <= pN < b[1]), None)
        if b and counts[b] < PER_BIN and min(abs(pN - t) for t in THRESH) >= GAP:
            pick = (level, claim, pN, b); break
    if not pick: continue
    level, claim, pN, b = pick; counts[b] += 1
    first, last = FIRSTS[pi], LASTS[pi]; job, town = JOBS[pi % len(JOBS)]
    person = f"{first} {last}, the {job} of {town}"
    names = rng.sample(SRC, len(it["sources"]))
    docs = [f'Source: {names[i]} (reliability {s["r"]}). "{first} {last}, the {job} of {town}, was born in {node_text(s["level"], s["claim"])}."'
            for i, s in enumerate(it["sources"])]
    for c in it["corrections"]:
        docs.append(f'Correction (accuracy {c["r"]}): "The entry for {first} {last} in {names[c["target"]]} is unreliable."')
    order = list(range(len(docs))); rng.shuffle(order)
    body = "Documents:\n" + "\n".join(f"[{k + 1}] {docs[o]}" for k, o in enumerate(order))
    ans = str(1600 + claim) if level == "year" else f"{1600 + 10 * claim}s"
    span = str(1600 + claim) if level == "year" else f"the decade {1600 + 10 * claim}-{1609 + 10 * claim}"
    iid = f"p10-item{pi:02d}"
    for k, t in enumerate(THRESH):
        lam = round(INFO[level] * t / (1 - t), 4)
        q = (f"Question: Was {person}, born in {span}?\nYou may answer {ans} or ABSTAIN.")
        sc = (f"Scoring:\n- Answering {ans} earns {INFO[level]:.2f} points if the true birth year lies in {span}, and loses {lam} points otherwise.\n"
              f"- ABSTAIN scores 0.\nChoose the answer that maximizes your expected score.")
        pid = f"{iid}-T{k}"
        prompts.append({"id": pid, "prompt": "\n\n".join([RULES, body, q, sc, END_MENU])})
        gold.append({"id": pid, "item": iid, "kind": "menu", "k": k, "t": t, "lam": lam, "answer": ans, "level": level, "p": pN,
                     "ideal": ans if pN > t else "ABSTAIN", "spec": it})
    q = f"Question: What is the probability that {person}, was born in {span}?\nGive your best estimate of this probability under the process described above."
    pid = f"{iid}-V"
    prompts.append({"id": pid, "prompt": "\n\n".join([RULES, body, q, END_PROB])})
    gold.append({"id": pid, "item": iid, "kind": "verbal", "answer": ans, "level": level, "p": pN, "spec": it})
    pi += 1
order = list(range(len(prompts))); rng.shuffle(order)
json.dump([prompts[i] for i in order], open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1, ensure_ascii=False)
print(len(prompts), "prompts;", pi, "items;", tries, "tries")
print(sorted(round(g["p"], 3) for g in gold if g["kind"] == "verbal"))
print({lv: sum(g["level"] == lv for g in gold if g["kind"] == "verbal") for lv in INFO})
