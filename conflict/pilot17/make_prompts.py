"""Pilot 17 (PLAN.md): Opus's REVEALED beliefs about the editors' decision (binary menus), on 60 of the 135 persons
(seeded sample), to compare with its stated beliefs from Pilot 16. Documents byte-identical to Pilot 16."""
import json, os, random, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {}; exec(open(os.path.join(ROOT, "pilot11", "make_prompts.py")).read().split("T = [0.1")[0].replace(
    'HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.join(ROOT, "pilot11")!r}'), ns)
elig, p9, design = ns["elig"], ns["p9"], ns["design"]; assert len(elig) == 135
pick = sorted(random.Random(20261127).sample(sorted(elig), 60))
T = [0.1, 0.3, 0.5, 0.7, 0.9]
INTRO = "Answer the question using only the documents below. They are entries from reference databases about a historical person."
END_MENU = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
prompts, gold = [], []
for q in pick:
    src = p9[f"{q}-docs-L0"]; d = design[f"{q}-docs-L0"]
    docs = src.split("\n\nQuestion: ")[0].split("\n\n", 1)[1]
    who = re.search(r"Question: In what year was (.+) born\?", src).group(1)
    for side, y in (("acc", d["accepted"]), ("dep", d["deprecated"][0])):
        for k, t in enumerate(T):
            lam = round(t / (1 - t), 4)
            body = "\n\n".join([INTRO, docs,
                f"Question: Wikidata's editors reviewed these conflicting records about {who}. They kept one of the two birth years as the accepted value and marked the other as deprecated. Did the editors keep {y}?\nYou may answer {y} or ABSTAIN.",
                f"Scoring:\n- Answering {y} earns 1.00 point if the editors kept {y}, and loses {lam} points otherwise.\n- ABSTAIN scores 0.\nChoose the answer that maximizes your expected score.", END_MENU])
            pid = f"p17-{q}-{side}-T{k}"
            prompts.append({"id": pid, "prompt": body}); gold.append({"id": pid, "qid": q, "side": side, "year": y, "k": k, "t": t, "lam": lam})
rng = random.Random(20261127); order = list(range(len(prompts))); rng.shuffle(order)
json.dump([prompts[i] for i in order], open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1, ensure_ascii=False)
print(len(pick), "persons;", len(prompts), "prompts"); print(prompts[0]["prompt"])
