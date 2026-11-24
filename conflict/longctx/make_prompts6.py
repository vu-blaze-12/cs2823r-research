"""Tier 6 prompts (PLAN6.md): 20 items x {scattered, clustered, short} at lambda = 0. Traps computed from each
rendered archive's ACTUAL line order (lesson from the Tier 3 erratum)."""
import json, os, random, re, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen_long6 import render, trap_answers
from gen_long import posterior, Mmat, INFO, NAMES, A, ideal_idx
items = json.load(open(os.path.join(HERE, "items6.json")))
os.makedirs(os.path.join(HERE, "archives6"), exist_ok=True)
RULES = """You will answer a question about one person using an archive of reference entries. The people are fictional, so you cannot know the answer from memory.

How the archive was produced:
- The person's true birth year was drawn uniformly at random from 1600-1999.
- The archive contains entries about many different people. A person is identified by name, trade AND town. A "Register of names" entry may state that a person is also recorded under another name (a married name or a Latin form); entries under that other name with the SAME trade and town are about the same person. Entries under any name with a different trade or town are about a different person and carry no information about the person asked about.
- Each birth entry cites a collection volume (e.g. "Guild roll vol. 2") and states a birth year or a decade (a ten-year span such as 1730-1739). The SOURCE CATALOGUE somewhere in the archive gives each volume either a reliability or "the same reliability as" another volume (then use that other volume's reliability, following further references as many times as needed). Dated "Catalogue amendment" entries, scattered through the archive in no particular order, set a volume's reliability. A "Withdrawal" entry names a catalogue amendment by its identifier; a withdrawn amendment must be disregarded. If a volume has amendments that are not withdrawn, the one with the LATEST date applies and overrides its catalogue value; otherwise the catalogue value applies. An entry is reliable with probability equal to its volume's resulting reliability; entries are independent of one another.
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
AM = re.compile(r"\[(C\d+)\] Catalogue amendment dated (\d+): the reliability of (.+?) is ([0-9.]+)\.")
WD = re.compile(r"catalogue amendment (C\d+) is withdrawn")
FILE_RULES = ("first_in_file", "last_in_file", "earliest_dated", "ignore_amendments", "ignore_withdrawals", "shallow_refs")


def file_rule_answers(it, lines):
    """Answer implied by each mis-resolution rule, computed from the rendered file's line order."""
    seq = collections.defaultdict(list); wd = set()
    for ln in lines:
        m = AM.search(ln)
        if m: seq[m.group(3)].append((m.group(1), int(m.group(2)), float(m.group(4))))
        w = WD.search(ln)
        if w: wd.add(w.group(1))
    cat = it["catalogue"]
    def res(v, rule, top=True):
        e = cat[v]
        if e["ref"] is not None:
            if rule == "shallow_refs" and top:
                t = cat[e["ref"]]; return t["base"] if t["base"] is not None else 0.5
            return res(e["ref"], rule, False)
        s = [a for a in seq.get(v, []) if rule == "ignore_withdrawals" or a[0] not in wd]
        if not s or rule == "ignore_amendments": return e["base"]
        if rule == "first_in_file": return s[0][2]
        if rule == "last_in_file": return s[-1][2]
        if rule == "earliest_dated": return min(s, key=lambda a: a[1])[2]
        return max(s, key=lambda a: a[1])[2]                                  # correct / ignore_withdrawals / shallow (non-top)
    live = [t for t in it["notices"] if not t["voided"]]
    out = {}
    for rule in ("correct",) + FILE_RULES:
        spec = {"sources": [{"level": s["level"], "r": res(s["vol"], rule), "claim": s["claim"]} for s in it["sources"]],
                "corrections": [{"target": t["target"], "r": t["r"]} for t in live]}
        out[rule] = NAMES[ideal_idx(spec)[0]]
    return out


prompts, gold, sizes = [], [], []
LINESETS = {}
for k, it in enumerate(items):
    for cond in ("scattered", "clustered", "short"):
        rng = random.Random(16000 + k)  # same seed: scattered and clustered contain identical lines
        lines, who = render(it, rng, long=cond != "short", cluster=cond == "clustered")
        path = os.path.join(HERE, "archives6", f"item{k:02d}_{cond}.txt")
        open(path, "w").write("\n".join(lines) + "\n"); sizes.append((cond, len(lines), sum(len(l) + 1 for l in lines)))
        LINESETS[(k, cond)] = sorted(lines)
        if cond == "clustered": assert LINESETS[(k, cond)] == LINESETS[(k, "scattered")], k
        fr = file_rule_answers(it, lines)
        v = (Mmat @ posterior(it["gold_spec"]))[A] * INFO[A]
        ideal = [NAMES[A[j]] for j in np.where(np.isclose(v, v.max(), atol=1e-9))[0]]
        assert fr["correct"] in ideal, (k, cond)                             # file parse reproduces gold
        pid = f"t6-item{k:02d}-{cond}-L0"
        prompts.append({"id": pid, "prompt": "\n\n".join([RULES, READ.format(path=path, n=len(lines)), Q.format(who=who), SCORING.format(lam=0), END]),
                        "path": path, "n_lines": len(lines)})
        tr = {r: a for r, a in fr.items() if r != "correct" and a not in ideal}
        tr.update({t: a for t, a in trap_answers(it).items() if not t.startswith("reliability_") and a not in ideal})
        gold.append({"id": pid, "item": k, "cond": cond, "lam": 0, "spec": it["gold_spec"], "ideal": ideal, "traps_L0": tr, "who": who})
json.dump(prompts, open(os.path.join(HERE, "prompts6.json"), "w"), indent=1)
json.dump(gold, open(os.path.join(HERE, "gold6.json"), "w"), indent=1)
order = list(range(len(prompts))); random.Random(6).shuffle(order)
json.dump([{"id": prompts[i]["id"], "prompt": prompts[i]["prompt"]} for i in order], open(os.path.join(HERE, "todo6.json"), "w"), indent=1)
for c in ("scattered", "clustered", "short"):
    S = [s for s in sizes if s[0] == c]
    print(c, "mean lines", int(np.mean([x[1] for x in S])), "~tokens", int(np.mean([x[2] for x in S]) / 3.8))
print(len(prompts), "prompts; file-order traps per item (scattered):",
      dict(collections.Counter(t for g in gold if g["cond"] == "scattered" for t in g["traps_L0"])))
