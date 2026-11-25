"""Pilot 16 (PLAN.md): predict the EDITORS' decision instead of the truth, on all 135 eligible Pilot 9 persons.
Documents byte-identical to Pilot 9 / 11 / 15 'plain'; only the question changes."""
import json, os, random, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {}; exec(open(os.path.join(ROOT, "pilot11", "make_prompts.py")).read().split("T = [0.1")[0].replace(
    'HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.join(ROOT, "pilot11")!r}'), ns)
elig, p9, design = ns["elig"], ns["p9"], ns["design"]; assert len(elig) == 135
INTRO = "Answer the question using only the documents below. They are entries from reference databases about a historical person."
END_PROB = "Think as much as you need, then end your reply with one final line of the exact form:\nPROB: <a number between 0 and 1>"
prompts, gold = [], []
for q in sorted(elig):
    src = p9[f"{q}-docs-L0"]; d = design[f"{q}-docs-L0"]
    docs = src.split("\n\nQuestion: ")[0].split("\n\n", 1)[1]
    who = re.search(r"Question: In what year was (.+) born\?", src).group(1)
    for side, y in (("acc", d["accepted"]), ("dep", d["deprecated"][0])):
        assert f"born in {y}." in docs
        qtext = (f"Question: Wikidata's editors reviewed these conflicting records about {who}. They kept one of the two birth years "
                 f"as the accepted value and marked the other as deprecated. What is the probability that the editors kept {y}?\n"
                 "Give your best estimate of this probability given these documents.")
        pid = f"p16-{q}-{side}"
        prompts.append({"id": pid, "prompt": "\n\n".join([INTRO, docs, qtext, END_PROB])}); gold.append({"id": pid, "qid": q, "side": side, "year": y})
rng = random.Random(20261126); order = list(range(len(prompts))); rng.shuffle(order)
json.dump([prompts[i] for i in order], open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1, ensure_ascii=False)
print(len(prompts), "prompts"); print(prompts[0]["prompt"])
