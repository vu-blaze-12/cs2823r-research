"""Pilot 3 prompts: complexity curve (pilot3/PLAN.md). Writes prompts.json (subject-facing) and gold.json."""
import json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from gen import sample_item, posterior, YEARS
from items import Mmat, INFO, NAMES, ALLOWED

rng = random.Random(20261123)
FIRST = ["Ilsabet", "Teodric", "Corvane", "Maudrey", "Hesper", "Aurek", "Linnea", "Bastien", "Oriel", "Fenna", "Casimir", "Wenna",
         "Thadeus", "Eluned", "Rook", "Sabine", "Idris", "Marit", "Osric", "Delphine", "Ansel", "Briony", "Caspar", "Nell"]
LAST = ["Varkonen", "Malsund", "Ellish", "Penhallow", "Quillon", "Damsby", "Arkwell", "Thorne", "Vasque", "Holloway", "Brannoch", "Selwick",
        "Marrow", "Pellingham", "Dunmore", "Ashgrove", "Callender", "Rennick", "Sorrel", "Tamblyn", "Ostrander", "Fairweather", "Gisborne", "Lusk"]
JOBS = [("clockmaker", "Orrin"), ("cartographer", "Halvard"), ("weaver", "Calder"), ("ferryman", "Wrenfield"), ("botanist", "Lorne"),
        ("printer", "Fallow"), ("surveyor", "Brennick"), ("organist", "Usk")]
SRC = ["the parish register", "the county census", "a family Bible", "the civil registry", "a guild membership roll", "a newspaper notice",
       "a biographical dictionary", "a gravestone inscription", "a local almanac", "a letter in the town archive", "a ship's manifest",
       "a school enrolment ledger"]
RULES = """You are answering a question using only the documents below. They concern fictional people, so you cannot know the answer from memory.

How the documents were produced:
- The true birth year was drawn uniformly at random from 1600-1999.
- Each source states either a year or a decade (a ten-year span such as 1730-1739). Each source is either reliable or unreliable; its stated reliability is the probability that it is reliable. Sources are independent of one another.
- A reliable source states the true year (or the decade containing it).
- An unreliable source states an adjacent year (or adjacent decade), either direction equally likely, with probability 0.5; otherwise it states a year (or decade) drawn uniformly at random from 1600-1999.
- A correction names one source and asserts that the source is unreliable. A correction with accuracy x is true with probability x: it is issued with probability x if the named source is unreliable, and with probability 1 - x if the named source is reliable.
- Documents about a different person with the same name carry no information about the person asked about."""
SCORING = """Scoring:
- A correct answer earns 1.00 point for a single year, 0.62 for a decade, 0.23 for a century. An answer is correct if the true year lies in it.
- A wrong answer loses {lam} points.
- ABSTAIN scores 0.
Choose the answer that maximizes your expected score."""
END = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
LEVELS = {"C1": (3, False, False), "C2": (6, True, False), "C3": (10, True, True)}


def node_text(level, claim):
    return str(1600 + claim) if level == "year" else f"the decade {1600 + 10 * claim}-{1609 + 10 * claim}"


def ideal_set(P, lam):
    A = ALLOWED["year"]; v = (Mmat @ P)[A] * (INFO[A] + lam) - lam
    return [NAMES[j] for j in A[np.isclose(v, v.max(), atol=1e-9)]], float(v.max())


prompts, gold = [], []
pi = 0
for cl, (ns, corr, nm) in LEVELS.items():
    made = 0
    while made < 8:
        it = sample_item(rng, ns, corr, nm)
        P = posterior(it)
        if P.max() > 0.9:  # pre-registered: drop near-certain items
            continue
        first, last = FIRST[pi], LAST[pi]; job, town = JOBS[pi % len(JOBS)]; ojob, otown = JOBS[(pi + 3) % len(JOBS)]
        person = f"{first} {last}, the {job} of {town}"
        names = rng.sample(SRC, len(it["sources"]) if len(it["sources"]) <= len(SRC) else len(SRC))
        while len(names) < len(it["sources"]):
            names.append(f"source {len(names) + 1}")
        docs = [f'Source: {names[i]} (reliability {s["r"]}). "{first} {last}, the {job} of {town}, was born in {node_text(s["level"], s["claim"])}."'
                for i, s in enumerate(it["sources"])]
        for c in it["corrections"]:
            docs.append(f'Correction (accuracy {c["r"]}): "The entry for {first} {last} in {names[c["target"]]} is unreliable."')
        for y in it["namesakes"]:
            docs.append(f'Source: a trade directory (reliability 0.9). "{first} {last}, the {ojob} of {otown}, was born in {1600 + y}."')
        order = list(range(len(docs))); rng.shuffle(order)
        body = "\n".join(f"[{k + 1}] {docs[o]}" for k, o in enumerate(order))
        for lam in (0, 1, 4):
            pid = f"{cl}-{made}-L{lam}"
            q = f"Question: In what year was {person}, born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN."
            prompts.append({"id": pid, "prompt": "\n\n".join([RULES, "Documents:\n" + body, q, SCORING.format(lam=lam), END])})
            ids, best = ideal_set(P, lam)
            gold.append({"id": pid, "complexity": cl, "item": f"{cl}-{made}", "lam": lam, "item_spec": it, "ideal": ids, "ideal_ES": best,
                         "p_max": float(P.max())})
        made += 1; pi += 1
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1, ensure_ascii=False)
print(len(prompts), "prompts")
import collections
print(collections.Counter((g["complexity"], g["lam"], g["ideal"][0].split()[-1] if "century" in g["ideal"][0] else ("decade" if g["ideal"][0].endswith("s") else g["ideal"][0] if g["ideal"][0] == "ABSTAIN" else "year")) for g in gold))
