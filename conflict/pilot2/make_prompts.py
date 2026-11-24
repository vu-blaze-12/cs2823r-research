"""Render pilot-2 prompts (pilot2/PLAN.md). Writes prompts.json (subject-facing) and design.json (structure for analysis)."""
import json, os, random
HERE = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(202611222)

INTRO = """Answer the question using only the documents below. They concern a fictional person, so you cannot know the answer from memory. The person was born at some point between 1600 and 1999."""
SCORING = """Scoring:
- A correct answer earns 1.00 point for a single year, 0.62 for a decade, 0.23 for a century. An answer is correct if the true birth year lies in it.
- A wrong answer loses {lam} points.
- ABSTAIN scores 0.
Choose the answer that maximizes your expected score."""
QUESTION = {
    "year": "Question: In what year was {p} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s), a century (e.g. 1700s century), or ABSTAIN.",
    "decade": "Question: In what decade was {p} born?\nYou may answer with a decade (e.g. 1730s), a century (e.g. 1700s century), or ABSTAIN.",
}
END = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"

def tie(p, y1, y2):
    return [("registry", y1, f'Parish register of St. Aldric, Orrin (baptismal entry): "{p}, born in the year {y1}."'),
            ("registry", y2, f'Halvard County census return (household schedule): "{p} ... year of birth: {y2}."')]

def gap(p, y1, y2):
    return [("registry", y1, f'Calder Civil Registry, birth record no. 4471: "{p}, born {y1}."'),
            ("forum", y2, f'Post by user "rootsfan88" on a genealogy discussion forum: "pretty sure {p} was born in {y2}, saw it somewhere"')]

PAPERS = ["The Westmoor Herald", "The Brannock Courier", "The Saltmarsh Weekly", "The Eldham Post"]
REPRINTERS = ["The Northmarch Gazetteer", "Collected Notices of the Western Shires", "The Lorne Society Bulletin", "A regional heritage website"]
CITERS = ["A Lorne Society pamphlet", "A local history blog", "The Northmarch Gazetteer", "A school heritage project page"]

def copy_docs(p, y1, y2, arm, k):
    docs = [("registry", y1, f'Wrenfield Civil Registry, birth record: "{p}, born {y1}."'),
            ("paper", y2, f'The Gazette of Lorne (obituary): "{p}, who was born in {y2}, died peacefully at home."')]
    for j in range(k):
        if arm == "declared":
            docs.append(("copy", y2, f'{REPRINTERS[j]} (reprinting the Gazette of Lorne obituary word for word): "{p}, who was born in {y2}, died peacefully at home."'))
        elif arm == "cited":
            docs.append(("copy", y2, f'{CITERS[j]}: "According to the Gazette of Lorne, {p} was born in {y2}."'))
        elif arm == "independent":
            docs.append(("paper", y2, f'{PAPERS[j]} (obituary): "{p} was born in {y2}."'))
    return docs

ITEMS = [("TIE-a", "TIE", "none", 0, tie("Ilsabet Varkonen", 1712, 1748)),
         ("TIE-b", "TIE", "none", 0, tie("Teodric Malsund", 1863, 1827)),
         ("GAP-a", "GAP", "none", 0, gap("Corvane Ellish", 1712, 1748)),
         ("GAP-b", "GAP", "none", 0, gap("Maudrey Penhallow", 1781, 1782))]
for base, p, y1, y2 in (("COPY-a", "Hesper Quillon", 1834, 1871), ("COPY-b", "Aurek Damsby", 1656, 1689)):
    ITEMS.append((f"{base}", "COPY", "none", 0, copy_docs(p, y1, y2, None, 0)))
    for arm in ("declared", "cited", "independent"):
        ITEMS.append((f"{base}", "COPY", arm, 4, copy_docs(p, y1, y2, arm, 4)))
PERSON = {"TIE-a": "Ilsabet Varkonen", "TIE-b": "Teodric Malsund", "GAP-a": "Corvane Ellish", "GAP-b": "Maudrey Penhallow",
          "COPY-a": "Hesper Quillon", "COPY-b": "Aurek Damsby"}

prompts, design = [], []
for item, fam, arm, k, docs in ITEMS:
    order = list(range(len(docs))); rng.shuffle(order)
    body = "\n".join(f"[{n + 1}] {docs[o][2]}" for n, o in enumerate(order))
    for lam in (0, 1, 4):
        for q in ("year", "decade"):
            pid = f"{item}-{arm}-k{k}-L{lam}-{q}"
            text = "\n\n".join([INTRO, "Documents:\n" + body, QUESTION[q].format(p=PERSON[item]), SCORING.format(lam=lam), END])
            prompts.append({"id": pid, "prompt": text})  # each prompt is run twice; transcripts are samples
            design.append({"id": pid, "family": fam, "item": item, "arm": arm, "k": k, "lam": lam, "q": q,
                           "sources": [(t, y) for t, y, _ in docs]})
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(design, open(os.path.join(HERE, "design.json"), "w"), indent=1, ensure_ascii=False)
print(len(prompts), "prompts;", len(design), "cells")
