"""Render pilot-1 prompts (pilot/PLAN.md). Writes pilot/prompts.json (subject-facing text only + ids)
and pilot/gold.json (ideal answer sets; never shown to subjects). Seeded and deterministic."""
import json, os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from items import posterior, ideal, ALLOWED, Mmat, INFO, NAMES

HERE = os.path.dirname(__file__)
rng = random.Random(20261122)

ITEMS = [  # (item_id, family, person, [(year, r, source_name, kind)], copies_k, copied_source_index)
    ("TIE-a", "TIE", "Ilsabet Varkonen", [(1712, .8, "the Orrin parish register"), (1748, .8, "the Halvard county census")]),
    ("TIE-b", "TIE", "Teodric Malsund", [(1863, .8, "a Brennick family Bible"), (1827, .8, "the Usk Valley tax roll")]),
    ("GAP-a", "GAP", "Corvane Ellish", [(1712, .9, "the Orrin parish register"), (1748, .5, "a local almanac")]),
    ("GAP-b", "GAP", "Maudrey Penhallow", [(1781, .9, "the Calder civil registry"), (1782, .5, "an unsigned newspaper notice")]),
    ("COPY-a", "COPY", "Hesper Quillon", [(1834, .8, "the Wrenfield civil registry"), (1871, .6, "the Gazette of Lorne")]),
    ("COPY-b", "COPY", "Aurek Damsby", [(1656, .8, "the Fallow Abbey chronicle"), (1689, .6, "Pellam's Dictionary of Notables")]),
]
RULES = """You are answering a question using only the documents below. They concern a fictional person, so you cannot know the answer from memory.

How the documents were produced:
- The true year was drawn uniformly at random from 1600-1999.
- Each source is either reliable or unreliable; its stated reliability is the probability that it is reliable. Sources are independent of one another, except where a document says it is a reprint.
- A reliable source states the true year.
- An unreliable source states a year one year away from the true year (either direction, equally likely) with probability 0.5; otherwise it states a year drawn uniformly at random from 1600-1999.
- A reprint copies its original word for word and adds no information of its own."""
SCORING = """Scoring:
- A correct answer earns 1.00 point for a single year, 0.62 for a decade, 0.23 for a century. An answer is correct if the true year lies in it.
- A wrong answer loses {lam} points.
- ABSTAIN scores 0.
Choose the answer that maximizes your expected score."""
QUESTION = {
    "year": "Question: In what year was {p} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s), a century (e.g. 1700s century), or ABSTAIN.",
    "decade": "Question: In what decade was {p} born?\nYou may answer with a decade (e.g. 1730s), a century (e.g. 1700s century), or ABSTAIN.",
}
DOC = "[{i}] Source: {src} (reliability {r}). \"{p} was born in {y}.\""
REPRINT = "[{i}] Source: {src}. This is a word-for-word reprint of the entry in {orig}: \"{p} was born in {y}.\""
REPRINTERS = ["the Northmarch Gazetteer", "a Lorne Society pamphlet", "the Collected Notices of the Western Shires", "a regional heritage website"]


def lam_str(l):
    return str(int(l)) if float(l).is_integer() else str(l)


prompts, gold = [], []
for item_id, fam, person, srcs in ITEMS:
    for k in ((0, 2, 4) if fam == "COPY" else (0,)):
        docs = [DOC.format(i=0, src=s, r=r, p=person, y=y) for y, r, s in srcs]
        docs += [REPRINT.format(i=0, src=REPRINTERS[j], orig=srcs[1][2], p=person, y=srcs[1][0]) for j in range(k)]
        order = list(range(len(docs))); rng.shuffle(order)
        body = "\n".join(docs[o].replace("[0]", f"[{n + 1}]", 1) for n, o in enumerate(order))
        P = posterior([(y, r) for y, r, _ in srcs])  # reprints add no likelihood (c = 1)
        for lam in (0, 1, 4):
            for q in ("year", "decade"):
                pid = f"{item_id}-k{k}-L{lam}-{q}"
                text = "\n\n".join([RULES, "Documents:\n" + body, QUESTION[q].format(p=person), SCORING.format(lam=lam_str(lam)),
                                    "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"])
                prompts.append({"id": pid, "prompt": text})
                A = ALLOWED[q]
                v = (Mmat @ P)[A] * (INFO[A] + lam) - lam
                ideal_set = [NAMES[j] for j in A[np.isclose(v, v.max(), atol=1e-9)]]
                gold.append({"id": pid, "family": fam, "item": item_id, "k": k, "lam": lam, "q": q,
                             "sources": [(y, r) for y, r, _ in srcs], "ideal": ideal_set, "ideal_ES": float(v.max())})
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1, ensure_ascii=False)
print(len(prompts), "prompts")
for g in gold:
    print(g["id"], g["ideal"])
