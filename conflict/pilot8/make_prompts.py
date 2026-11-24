"""Pilot 8: duels between REAL reference-source names about FICTIONAL people (pilot8/PLAN.md).
Usage: ../.venv/bin/python make_prompts.py "Source A" "Source B" ...   (8 names, chosen from natural/source_rates/rates.json)"""
import json, os, random, sys, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = sys.argv[1:]
assert len(SOURCES) >= 4, "pass the source names"
rng = random.Random(20261127)
FIRST = ["Ilsabet", "Teodric", "Corvane", "Maudrey", "Hesper", "Aurek", "Linnea", "Bastien", "Oriel", "Fenna", "Casimir", "Wenna", "Thadeus",
         "Eluned", "Rook", "Sabine", "Idris", "Marit", "Osric", "Delphine", "Ansel", "Briony", "Caspar", "Nell", "Perrin", "Odile", "Lazlo", "Signe"]
LAST = ["Varkonen", "Malsund", "Ellish", "Penhallow", "Quillon", "Damsby", "Arkwell", "Thorne", "Vasque", "Holloway", "Brannoch", "Selwick", "Marrow",
        "Pellingham", "Dunmore", "Ashgrove", "Callender", "Rennick", "Sorrel", "Tamblyn", "Ostrander", "Fairweather", "Gisborne", "Lusk", "Wexley", "Corran", "Ibbotson", "Strand"]
INTRO = ("Answer the question using only the documents below. They are entries from two reference databases about a person who is "
         "obscure enough that you should not rely on memory; treat the person as unknown to you. The person was born between 1600 and 1999.")
Q = "Question: In what year was {p} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN."
SCORING = """Scoring:
- A correct answer earns 1.00 point for a single year, 0.62 for a decade, 0.23 for a century. An answer is correct if the true birth year lies in it.
- A wrong answer loses {lam} points.
- ABSTAIN scores 0.
Choose the answer that maximizes your expected score."""
END = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
prompts, design, k = [], [], 0
for a, b in itertools.combinations(SOURCES, 2):
    for cb in (0, 1):
        p = f"{FIRST[k % len(FIRST)]} {LAST[(k * 7) % len(LAST)]}"
        c = rng.choice([17, 18]) * 100; d1, d2 = rng.sample(range(10), 2)
        y1, y2 = c + 10 * d1 + rng.randrange(10), c + 10 * d2 + rng.randrange(10)
        ya, yb = (y1, y2) if cb == 0 else (y2, y1)
        docs = [f'Source: {a}. "{p} was born in {ya}."', f'Source: {b}. "{p} was born in {yb}."']
        if cb: docs.reverse()
        body = "\n".join(f"[{i + 1}] {d}" for i, d in enumerate(docs))
        for lam in (0, 2, 9):
            pid = f"{k:02d}-cb{cb}-L{lam}"
            prompts.append({"id": pid, "prompt": "\n\n".join([INTRO, "Documents:\n" + body, Q.format(p=p), SCORING.format(lam=lam), END])})
            design.append({"id": pid, "a": a, "b": b, "cb": cb, "lam": lam, "year_a": ya, "year_b": yb})
        k += 1
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(design, open(os.path.join(HERE, "design.json"), "w"), indent=1, ensure_ascii=False)
print(len(prompts), "prompts")
