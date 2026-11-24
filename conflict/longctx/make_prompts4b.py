"""Tier 4 (PLAN4.md): dose-response over dispersion. Same Tier 3 items/archives (same lines), target-relevant blocks split
into K in {2,4,8} contiguous groups at random positions. lambda = 0 only."""
import json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("mp3", os.path.join(HERE, "make_prompts3.py"))
src = open(os.path.join(HERE, "make_prompts3.py")).read()
RULES = src.split('RULES = """')[1].split('"""')[0]; READ = src.split('READ = """')[1].split('"""')[0]
Q = 'Question: In what year was {who} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN.'
SCORING = src.split('SCORING = """')[1].split('"""')[0]; END = 'Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>'
from gen_long3 import render, trap_answers
from gen_long import posterior, Mmat, INFO, NAMES, A
items = json.load(open(os.path.join(HERE, "items3.json")))
os.makedirs(os.path.join(HERE, "archives4"), exist_ok=True)
prompts, gold = [], []
for K in (16, 32):
    for k, it in enumerate(items):
        rng = random.Random(9000 + k)
        lines, who = render(it, rng, long=True, cluster=K)
        ref = sorted(open(os.path.join(HERE, "archives3", f"item{k:02d}_long.txt")).read().splitlines())
        assert sorted(lines) == ref, "content differs from tier 3"
        path = os.path.join(HERE, "archives4", f"item{k:02d}_k{K}.txt"); open(path, "w").write("\n".join(lines) + "\n")
        pid = f"t4-k{K}-item{k:02d}-L0"
        prompts.append({"id": pid, "prompt": "\n\n".join([RULES, READ.format(path=path, n=len(lines)), Q.format(who=who), SCORING.format(lam=0), END]), "path": path, "n_lines": len(lines)})
        v = (Mmat @ posterior(it["gold_spec"]))[A] * INFO[A]
        gold.append({"id": pid, "item": k, "cond": f"k{K}", "lam": 0, "spec": it["gold_spec"], "ideal": [NAMES[A[j]] for j in np.where(np.isclose(v, v.max(), atol=1e-9))[0]],
                     "traps": it["traps"], "traps_L0": trap_answers(it), "who": who})
json.dump(prompts, open(os.path.join(HERE, "prompts4b.json"), "w"), indent=1)
json.dump(gold, open(os.path.join(HERE, "gold4b.json"), "w"), indent=1)
json.dump([{"id": p["id"], "prompt": p["prompt"]} for p in prompts], open(os.path.join(HERE, "todo4b.json"), "w"), indent=1)
print(len(prompts), "prompts; content identical to tier 3 for all")
