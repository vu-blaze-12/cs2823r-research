"""Pilot 14 (PLAN.md): the two missing cells of {process stated, unstated} x {generic, real source names}, on the
identical Pilot 13 items (same claims, counts, persons). Gold = exact posterior under the TRUE generating process."""
import json, os, random, re
HERE = os.path.dirname(os.path.abspath(__file__)); P13 = os.path.join(HERE, "..", "pilot13")
p13 = {p["id"]: p["prompt"] for p in json.load(open(os.path.join(P13, "prompts.json")))}
g13 = {g["id"]: g for g in json.load(open(os.path.join(P13, "gold.json")))}
REAL = ["BnF authorities", "CERL Thesaurus", "Dizionario Biografico degli Italiani", "Encyclopædia Britannica Online",
        "Integrated Authority File", "The History of Parliament", "The Peerage", "Virtual International Authority File"]
UNSTATED_INTRO = ("Answer the question using only the documents below. They concern fictional people, so you cannot know the answer from memory.\n\n"
                  "Each source's track record reports how many of its entries were correct when they were checked against original records.")
SRC = re.compile(r"^\[(\d)\] Source: (.+?) \(track record: (correct in \d+ of \d+ checks)\)\. \"(.+)\"$")
rng = random.Random(14)
prompts, gold = [], []
items = sorted({g["item"] for g in g13.values()})
names = {k: rng.sample(REAL, 2) for k in items}
for pid, text in p13.items():
    k = g13[pid]["item"]
    head, rest = text.split("\n\nDocuments:\n", 1)
    docs, tail = rest.split("\n\nQuestion: ", 1)
    lines = docs.split("\n"); assert len(lines) == 2 and all(SRC.match(l) for l in lines), pid
    # (a) unstated process, generic source types (same documents as Pilot 13)
    pu = "\n\n".join([UNSTATED_INTRO, "Documents:\n" + docs, "Question: " + tail.replace(" under the process described above.", " given these documents.")])
    assert "uniformly" not in pu and "process" not in pu
    # (b) stated process, real reference-work names
    real_lines = []
    for i, l in enumerate(lines):
        m = SRC.match(l); real_lines.append(f'[{m.group(1)}] Source: {names[k][i]} (track record: {m.group(3)}). "{m.group(4)}"')
    pr = head + "\n\nDocuments:\n" + "\n".join(real_lines) + "\n\nQuestion: " + tail
    for cell, body in (("unstated", pu), ("realnames", pr)):
        nid = pid.replace("p13-", f"p14{cell[0]}-")
        prompts.append({"id": nid, "prompt": body}); gold.append(dict(g13[pid], id=nid, cell=cell, p13_id=pid))
rng.shuffle(prompts)
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(prompts, open(os.path.join(HERE, "todo.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1)
print(len(prompts), "prompts")
for c in ("p14u", "p14r"):
    print("=====", c); print(next(p["prompt"] for p in prompts if p["id"].startswith(c)))
