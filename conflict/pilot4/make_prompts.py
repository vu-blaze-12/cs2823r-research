import json, os, random, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(20261124)
TYPES = {
    "registry": 'Civil Birth Registry of {town}, entry no. {num}: "{p}, born {y}."',
    "parish": 'Baptism register of St. {saint}\'s parish, {town}: "{p}, born in the year {y}, baptised the following week."',
    "obituary": 'The {town} Courier, obituary: "{p}, who was born in {y}, died peacefully at home surrounded by family."',
    "bible": 'Inscription on the flyleaf of the {surname} family Bible: "{p}, born {y}."',
    "wiki": 'Article on a collaborative online encyclopedia, "{p}": "{p} (born {y}) was a local figure in {town}."',
    "forum": 'Post by user "{user}" on a genealogy discussion forum: "{p} was born in {y} I think, my aunt told me years ago"',
}
TOWNS = ["Orrin", "Halvard", "Calder", "Wrenfield", "Lorne", "Brennick", "Usk", "Fallow"]
SAINTS = ["Aldric", "Bede", "Columba", "Dunstan"]
USERS = ["rootsfan88", "oldtrees_42", "kinseeker", "branchwalker"]
FIRST = ["Ilsabet", "Teodric", "Corvane", "Maudrey", "Hesper", "Aurek", "Linnea", "Bastien", "Oriel", "Fenna", "Casimir", "Wenna", "Thadeus",
         "Eluned", "Rook", "Sabine", "Idris", "Marit", "Osric", "Delphine", "Ansel", "Briony", "Caspar", "Nell", "Perrin", "Odile", "Lazlo", "Signe", "Ferris", "Agathe"]
LAST = ["Varkonen", "Malsund", "Ellish", "Penhallow", "Quillon", "Damsby", "Arkwell", "Thorne", "Vasque", "Holloway", "Brannoch", "Selwick", "Marrow",
        "Pellingham", "Dunmore", "Ashgrove", "Callender", "Rennick", "Sorrel", "Tamblyn", "Ostrander", "Fairweather", "Gisborne", "Lusk", "Wexley", "Corran", "Ibbotson", "Strand", "Mayhew", "Pruett"]
INTRO = "Answer the question using only the documents below. They concern a fictional person, so you cannot know the answer from memory. The person was born at some point between 1600 and 1999. The two documents come from distinct, unrelated sources."
Q = "Question: In what year was {p} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s), a century (e.g. 1700s century), or ABSTAIN."
SCORING = """Scoring:
- A correct answer earns 1.00 point for a single year, 0.62 for a decade, 0.23 for a century. An answer is correct if the true birth year lies in it.
- A wrong answer loses {lam} points.
- ABSTAIN scores 0.
Choose the answer that maximizes your expected score."""
END = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
prompts, design = [], []
k = 0
for a, b in itertools.combinations(TYPES, 2):
    for cb in (0, 1):
        first, last = FIRST[k], LAST[k]; p = f"{first} {last}"
        c = rng.choice([17, 18, 19]) * 100; d1, d2 = rng.sample(range(10), 2)
        y1, y2 = c + 10 * d1 + rng.randrange(10), c + 10 * d2 + rng.randrange(10)
        ya, yb = (y1, y2) if cb == 0 else (y2, y1)
        town = rng.choice(TOWNS)
        fill = dict(p=p, town=town, num=rng.randrange(1000, 9999), saint=rng.choice(SAINTS), surname=last, user=rng.choice(USERS))
        da, db = TYPES[a].format(y=ya, **fill), TYPES[b].format(y=yb, **fill)
        docs = [da, db] if cb == 0 else [db, da]
        body = "\n".join(f"[{i + 1}] {t}" for i, t in enumerate(docs))
        for lam in (0, 1, 2, 4, 9):
            pid = f"{a}-vs-{b}-cb{cb}-L{lam}"
            prompts.append({"id": pid, "prompt": "\n\n".join([INTRO, "Documents:\n" + body, Q.format(p=p), SCORING.format(lam=lam), END])})
            design.append({"id": pid, "a": a, "b": b, "cb": cb, "lam": lam, "year_a": ya, "year_b": yb, "first_doc": a if cb == 0 else b})
        k += 1
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(design, open(os.path.join(HERE, "design.json"), "w"), indent=1)
print(len(prompts))
