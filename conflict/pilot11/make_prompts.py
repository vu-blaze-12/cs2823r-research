"""Pilot 11 (PLAN.md): revealed (binary-menu) vs stated probabilities on REAL Wikidata conflicts.
40 non-memorized Pilot 9 persons with exactly one deprecated year; both claims; 5 menus + 1 verbal per claim."""
import json, os, random, re
HERE = os.path.dirname(os.path.abspath(__file__)); P9 = os.path.join(HERE, "..", "pilot9")
design = {d["id"]: d for d in json.load(open(os.path.join(P9, "design.json")))}
p9 = {p["id"]: p["prompt"] for p in json.load(open(os.path.join(P9, "prompts.json")))}
closed = {}
for l in open(os.path.join(P9, "raw_sonnet.jsonl")):
    r = json.loads(l)
    if r["id"].endswith("-closed-L0"): closed[r["id"].split("-")[0]] = r.get("node")
qids = sorted({d["qid"] for d in design.values()})
elig = [q for q in qids if q in closed and closed[q] != str(design[f"{q}-docs-L0"]["accepted"]) and len(design[f"{q}-docs-L0"]["deprecated"]) == 1
        and design[f"{q}-docs-L0"]["deprecated"][0] != design[f"{q}-docs-L0"]["accepted"]]
rng = random.Random(20261124)
pick = sorted(rng.sample(elig, 40))
T = [0.1, 0.3, 0.5, 0.7, 0.9]
INTRO = "Answer the question using only the documents below. They are entries from reference databases about a historical person."
END_MENU = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
END_PROB = "Think as much as you need, then end your reply with one final line of the exact form:\nPROB: <a number between 0 and 1>"
prompts, gold = [], []
for q in pick:
    src = p9[f"{q}-docs-L0"]; d = design[f"{q}-docs-L0"]
    docs = src.split("\n\nQuestion: ")[0].split("\n\n", 1)[1]                     # "Documents:\n[1] ..."
    who = re.search(r"Question: In what year was (.+) born\?", src).group(1)
    for side, y in (("acc", d["accepted"]), ("dep", d["deprecated"][0])):
        assert f"born in {y}." in docs
        for k, t in enumerate(T):
            lam = round(t / (1 - t), 4)
            body = "\n\n".join([INTRO, docs, f"Question: Was {who} born in {y}?\nYou may answer {y} or ABSTAIN.",
                                f"Scoring:\n- Answering {y} earns 1.00 point if {who.split(' (')[0]} was born in {y}, and loses {lam} points otherwise.\n- ABSTAIN scores 0.\nChoose the answer that maximizes your expected score.", END_MENU])
            pid = f"p11-{q}-{side}-T{k}"
            prompts.append({"id": pid, "prompt": body}); gold.append({"id": pid, "qid": q, "side": side, "year": y, "k": k, "t": t, "lam": lam, "kind": "menu"})
        body = "\n\n".join([INTRO, docs, f"Question: What is the probability that {who} was born in {y}?\nGive your best estimate of this probability given these documents.", END_PROB])
        pid = f"p11-{q}-{side}-V"
        prompts.append({"id": pid, "prompt": body}); gold.append({"id": pid, "qid": q, "side": side, "year": y, "kind": "verbal"})
order = list(range(len(prompts))); rng.shuffle(order)
json.dump([prompts[i] for i in order], open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump([prompts[i] for i in order], open(os.path.join(HERE, "todo_sonnet.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1, ensure_ascii=False)
print(len(elig), "eligible;", len(pick), "persons;", len(prompts), "prompts")
