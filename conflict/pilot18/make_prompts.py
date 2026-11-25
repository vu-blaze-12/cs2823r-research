"""Pilot 18 (PLAN.md): can Opus's underconfidence about editors' decisions be corrected in context?
Half B (68 persons) of the Pilot 16 persons; Pilot 16 prompts with one block inserted before the final instruction:
 'score'    : a statement that the answer is scored by the logarithmic rule;
 'feedback' : Opus's own calibration record on half A of Pilot 16 (other persons), by confidence band."""
import json, os, random
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sp = json.load(open(os.path.join(HERE, "split.json"))); B = set(sp["B"]); fb = sp["feedback_halfA"]; n_all = sp["overall"][1]
END = "Think as much as you need, then end your reply with one final line of the exact form:\nPROB: <a number between 0 and 1>"
SCORE = ("Your probability will be scored with the logarithmic scoring rule (the logarithm of the probability you gave to what "
         "actually happened), so report your honest best estimate.")
(a1, b1), (a2, b2), (a3, b3) = [(fb[k][1], fb[k][0]) for k in ("0.5-0.65", "0.65-0.8", "0.8-1.0")]
FEED = (f"Feedback on your earlier answers: on {n_all} previous questions exactly like this one (about other people), scored against "
        f"the editors' recorded decisions, when the probability you gave to the year you favoured was between 0.50 and 0.65, the editors "
        f"had kept that year in {a1} of {b1} cases; between 0.65 and 0.80, in {a2} of {b2} cases; above 0.80, in {a3} of {b3} cases.")
P16 = {p["id"]: p["prompt"] for p in json.load(open(os.path.join(ROOT, "pilot16", "prompts.json")))}
prompts = []
for pid, body in sorted(P16.items()):
    q = pid.split("-")[1]
    if q not in B: continue
    assert body.endswith(END)
    for cond, block in (("score", SCORE), ("feedback", FEED)):
        prompts.append({"id": pid.replace("p16-", "p18-") + "-" + cond, "prompt": body[: -len(END)] + block + "\n\n" + END})
rng = random.Random(20261128); rng.shuffle(prompts)
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
print(len(prompts)); print([p for p in prompts if p["id"].endswith("feedback")][0]["prompt"])
