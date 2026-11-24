"""Render archives and prompts (longctx/PLAN.md). Conditions: long (~190 filler people) vs short (target-relevant lines only,
i.e. the same target sources, corrections, reprints, namesakes and irrelevant target facts). lambda in {0, 4}."""
import json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_long import render, ideal_idx, baselines, posterior, Mmat, INFO, NAMES, A
items = json.load(open(os.path.join(HERE, "items.json")))
RULES = """You will answer a question about one person using an archive of reference entries. The people are fictional, so you cannot know the answer from memory.

How the archive was produced:
- The person's true birth year was drawn uniformly at random from 1600-1999.
- The archive contains entries about many different people. Only entries about the person named in the question - same full name, same trade AND same town - are about that person. Someone with the same name but a different trade or town is a different person, and those entries carry no information about the person asked about.
- Each source entry has a catalog number and a stated reliability, and states a birth year or a decade (a ten-year span such as 1730-1739). A source is reliable with probability equal to its stated reliability, and sources are independent of one another.
- A reliable source states the true year (or the decade containing it). An unreliable source states an adjacent year (or adjacent decade), either direction equally likely, with probability 0.5; otherwise it states a year (or decade) drawn uniformly at random from 1600-1999.
- An entry marked as a reprint copies the named entry word for word and adds no information of its own.
- A correction notice names one entry by catalog number and asserts that it is unreliable. A correction with accuracy x is true with probability x: it is issued with probability x if the named entry is unreliable, and with probability 1 - x if the named entry is reliable.
- Entries about other events (marriages, deeds, deaths) say nothing about the birth year."""
READ = """The archive is in the file {path} ({n} lines). Use the Read tool on that file only, reading it from start to end in consecutive chunks of at most 400 lines (offset 1, 401, 801, ...), until you have read every line. Do not use any other tool."""
Q = "Question: In what year was {who} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN."
SCORING = """Scoring:
- A correct answer earns 1.00 point for a single year, 0.62 for a decade, 0.23 for a century. An answer is correct if the true birth year lies in it.
- A wrong answer loses {lam} points.
- ABSTAIN scores 0.
Choose the answer that maximizes your expected score."""
END = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
prompts, gold, sizes = [], [], []
for k, it in enumerate(items):
    for cond in ("long", "short"):
        rng = random.Random(1000 + k)  # same seed => same target identity, catalog numbers and target lines in both conditions
        lines, who = render(it, rng, long=(cond == "long"))
        path = os.path.join(HERE, "archives", f"item{k:02d}_{cond}.txt")
        open(path, "w").write("\n".join(lines) + "\n")
        sizes.append((cond, len(lines), sum(len(l) + 1 for l in lines)))
        spec = {"sources": it["sources"], "corrections": it["corrections"]}
        for lam in (0, 4):
            pid = f"item{k:02d}-{cond}-L{lam}"
            prompts.append({"id": pid, "prompt": "\n\n".join([RULES, READ.format(path=path, n=len(lines)), Q.format(who=who), SCORING.format(lam=lam), END]),
                            "path": path, "n_lines": len(lines)})
            v = (Mmat @ posterior(spec))[A] * (INFO[A] + lam) - lam
            gold.append({"id": pid, "item": k, "cond": cond, "lam": lam, "spec": spec, "ideal": [NAMES[A[j]] for j in np.where(np.isclose(v, v.max(), atol=1e-9))[0]],
                         "traps_L0": {kk: NAMES[vv] for kk, vv in baselines(it).items()}, "namesakes": [1600 + n["claim"] for n in it["namesakes"]],
                         "reprint_claim": it["sources"][it["reprint_of"]], "who": who})
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1)
L = [s for s in sizes if s[0] == "long"]; S = [s for s in sizes if s[0] == "short"]
print(len(prompts), "prompts; long archives: mean lines", np.mean([x[1] for x in L]), "mean chars", int(np.mean([x[2] for x in L])),
      "(~%d tokens)" % int(np.mean([x[2] for x in L]) / 3.8), "; short: mean lines", np.mean([x[1] for x in S]))
