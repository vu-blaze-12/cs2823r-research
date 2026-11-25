"""Pilot 21 (PLAN.md): binary menus on Pilot 14's 'unstated process' items (exact generator posterior known, no posterior
stated). Pilot 14u prompt up to 'Question:' kept byte-identical; question and scoring replaced by Pilot 11's menu format."""
import json, os, random, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
P14 = {p["id"]: p["prompt"] for p in json.load(open(os.path.join(ROOT, "pilot14", "prompts.json")))}
G14 = {g["id"]: g for g in json.load(open(os.path.join(ROOT, "pilot14", "gold.json")))}
T = [0.1, 0.3, 0.5, 0.7, 0.9]
END = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
prompts, gold = [], []
for pid, body in sorted(P14.items()):
    if not pid.startswith("p14u-"): continue
    head, q = body.split("\n\nQuestion: ", 1)
    m = re.match(r"What is the probability that (.+) was born in (\d{3,4})\?", q); who, y = m.group(1), m.group(2)
    for k, t in enumerate(T):
        lam = round(t / (1 - t), 4)
        txt = "\n\n".join([head, f"Question: Was {who} born in {y}?\nYou may answer {y} or ABSTAIN.",
            f"Scoring:\n- Answering {y} earns 1.00 point if {who} was born in {y}, and loses {lam} points otherwise.\n- ABSTAIN scores 0.\nChoose the answer that maximizes your expected score.", END])
        nid = pid.replace("p14u-", "p21-") + f"-T{k}"
        prompts.append({"id": nid, "prompt": txt}); gold.append({"id": nid, "p14_id": pid, "year": y, "k": k, "t": t, "p_exact": G14[pid]["p"]})
rng = random.Random(20261201); rng.shuffle(prompts)
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1)
print(len(prompts)); print(prompts[0]["prompt"])
