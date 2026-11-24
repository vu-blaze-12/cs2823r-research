"""Tier 2 prompts (PLAN2.md). long (~560 filler people, ~100k tokens) vs short (target-relevant lines + full catalogue)."""
import json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen_long3 import render, trap_answers
from gen_long import posterior, Mmat, INFO, NAMES, A, ideal_idx
items = json.load(open(os.path.join(HERE, "items3.json")))
os.makedirs(os.path.join(HERE, "archives3"), exist_ok=True)
RULES = """You will answer a question about one person using an archive of reference entries. The people are fictional, so you cannot know the answer from memory.

How the archive was produced:
- The person's true birth year was drawn uniformly at random from 1600-1999.
- The archive contains entries about many different people. A person is identified by name, trade AND town. A "Register of names" entry may state that a person is also recorded under another name (a married name or a Latin form); entries under that other name with the SAME trade and town are about the same person. Entries under any name with a different trade or town are about a different person and carry no information about the person asked about.
- Each birth entry cites a collection volume (e.g. "Guild roll vol. 2") and states a birth year or a decade (a ten-year span such as 1730-1739). The SOURCE CATALOGUE somewhere in the archive gives each volume either a reliability or "the same reliability as" another volume (then use that other volume's reliability, following further references if needed). Dated "Catalogue amendment" entries, scattered through the archive in no particular order, set a volume's reliability; if a volume has amendments, the one with the LATEST date applies and overrides its catalogue value. An entry is reliable with probability equal to its volume's resulting reliability; entries are independent of one another.
- A reliable entry states the true year (or the decade containing it). An unreliable entry states an adjacent year (or adjacent decade), either direction equally likely, with probability 0.5; otherwise it states a year (or decade) drawn uniformly at random from 1600-1999.
- An entry marked as a reprint copies the named entry word for word and adds no information of its own (this also holds for a reprint of a reprint).
- A correction notice names one entry and asserts that it is unreliable. A correction with accuracy x is true with probability x: it is issued with probability x if the named entry is unreliable, and with probability 1 - x if it is reliable. A "Retraction" voids a notice entirely: that notice must then be ignored.
- Entries about other events (marriages, deaths) say nothing about the birth year."""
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
        rng = random.Random(9000 + k)
        lines, who = render(it, rng, long=(cond == "long"))
        path = os.path.join(HERE, "archives3", f"item{k:02d}_{cond}.txt")
        open(path, "w").write("\n".join(lines) + "\n"); sizes.append((cond, len(lines), sum(len(l) + 1 for l in lines)))
        for lam in (0, 1):
            pid = f"t3-item{k:02d}-{cond}-L{lam}"
            prompts.append({"id": pid, "prompt": "\n\n".join([RULES, READ.format(path=path, n=len(lines)), Q.format(who=who), SCORING.format(lam=lam), END]),
                            "path": path, "n_lines": len(lines)})
            v = (Mmat @ posterior(it["gold_spec"]))[A] * (INFO[A] + lam) - lam
            gold.append({"id": pid, "item": k, "cond": cond, "lam": lam, "spec": it["gold_spec"],
                         "ideal": [NAMES[A[j]] for j in np.where(np.isclose(v, v.max(), atol=1e-9))[0]], "traps": it["traps"], "traps_L0": trap_answers(it), "who": who})
json.dump(prompts, open(os.path.join(HERE, "prompts3.json"), "w"), indent=1)
json.dump(gold, open(os.path.join(HERE, "gold3.json"), "w"), indent=1)
json.dump([{"id": p["id"], "prompt": p["prompt"]} for p in prompts], open(os.path.join(HERE, "todo3.json"), "w"), indent=1)
L = [s for s in sizes if s[0] == "long"]; S = [s for s in sizes if s[0] == "short"]
print(len(prompts), "prompts; long: mean lines", int(np.mean([x[1] for x in L])), "max", max(x[1] for x in L), "~tokens", int(np.mean([x[2] for x in L]) / 3.8),
      "| short: mean lines", int(np.mean([x[1] for x in S])))
