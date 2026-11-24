"""Tier 7 prompts (PLAN7.md): 20 items x {scattered, clustered, short} at lambda = 0.
Every reliability/alias trap is recomputed by PARSING the rendered file (line order), and the parser's correct
resolution is asserted to reproduce gold on every archive (Tier 3 erratum)."""
import json, os, random, re, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen_long7 import render, semantic_traps
from gen_long import posterior, Mmat, INFO, NAMES, A, ideal_idx
items = json.load(open(os.path.join(HERE, "items7.json")))
os.makedirs(os.path.join(HERE, "archives7"), exist_ok=True)
RULES = """You will answer a question about one person using an archive of reference entries. The people are fictional, so you cannot know the answer from memory.

How the archive was produced:
- The person's true birth year was drawn uniformly at random from 1600-1999.
- The archive contains entries about many different people. A person is identified by name, trade AND town. A "Register of names" entry may state that a person is also recorded under another name (a married name or a Latin form); entries under that other name with the SAME trade and town are about the same person. Register entries can chain (a name may be linked to a second name, which is linked to a third); follow them as far as they go. Entries under any name with a different trade or town are about a different person and carry no information about the person asked about.
- Each birth entry cites either a collection volume (e.g. "Guild roll vol. 2") or an old shelf mark (e.g. "Old shelf 37"); a "Concordance" entry states which collection volume each old shelf mark is. Each birth entry states a birth year or a decade (a ten-year span such as 1730-1739).
- The SOURCE CATALOGUE somewhere in the archive gives each volume either a reliability or "the same reliability as" another volume (then use that other volume's reliability, following further references as many times as needed). Dated "Catalogue amendment" entries, scattered through the archive in no particular order, set a volume's reliability. A "Withdrawal" entry names a catalogue amendment by its identifier; a withdrawn amendment must be disregarded. A "Reinstatement" entry names a withdrawal by its identifier and cancels it, so that the amendment applies again, but ONLY if the reinstatement is dated later than the withdrawal; a reinstatement dated earlier than the withdrawal it names has no effect. If a volume has amendments that apply, the one with the LATEST date applies and overrides its catalogue value; otherwise the catalogue value applies. An entry is reliable with probability equal to its volume's resulting reliability; entries are independent of one another.
- A reliable entry states the true year (or the decade containing it). An unreliable entry states an adjacent year (or adjacent decade), either direction equally likely, with probability 0.5; otherwise it states a year (or decade) drawn uniformly at random from 1600-1999.
- An entry marked as a reprint copies the named entry word for word and adds no information of its own (this also holds for a reprint of a reprint).
- A correction notice names one entry and asserts that it is unreliable. A correction with accuracy x is true with probability x: it is issued with probability x if the named entry is unreliable, and with probability 1 - x if it is reliable. A "Retraction" voids a notice entirely: that notice must then be ignored.
- Entries about other events (marriages, deaths) say nothing about the birth year."""
READ = """The archive is in the file {path} ({n} lines). Use the Read tool on that file only, reading it from start to end in consecutive chunks of at most 400 lines (offset 1, 401, 801, ...), until you have read every line. Do not use any other tool."""
SHORT_READ = """The archive is in the file {path} ({n} lines). Use the Read tool on that file only, reading every line. Do not use any other tool."""
Q = "Question: In what year was {who} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN."
SCORING = """Scoring:
- A correct answer earns 1.00 point for a single year, 0.62 for a decade, 0.23 for a century. An answer is correct if the true birth year lies in it.
- A wrong answer loses {lam} points.
- ABSTAIN scores 0.
Choose the answer that maximizes your expected score."""
END = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"

CAT_V = re.compile(r"^  Catalogue: (.+?) has reliability ([0-9.]+)\.$")
CAT_R = re.compile(r"^  Catalogue: (.+?) has the same reliability as (.+?)\.$")
AM = re.compile(r"^\[(C\d+)\] Catalogue amendment dated (\d+): the reliability of (.+?) is ([0-9.]+)\.$")
WD = re.compile(r"^\[(W\d+)\] Withdrawal dated (\d+): catalogue amendment (C\d+) is withdrawn")
RS = re.compile(r"^\[(S\d+)\] Reinstatement dated (\d+): withdrawal (W\d+) is cancelled\.$")
CC = re.compile(r"^\[(K\d+)\] Concordance: Old shelf (\d+) is (.+?)\.$")
ENT = re.compile(r"^\[(E\d+)\] (.+?): (.+?), (.+?) of (.+?), was born in (.+?)\.$")
REG = re.compile(r"^\[A\d+\] Register of names: (.+?), (.+?) of (.+?), is also recorded as (.+?) \((married name|Latin form)\)\.$")
NOT = re.compile(r"^\[(N\d+)\] Correction notice \(accuracy ([0-9.]+)\): the entry (E\d+) is unreliable\.$")
RET = re.compile(r"^\[R\d+\] Retraction: notice (N\d+) was issued in error")
FILE_MODES = ("correct", "first_in_file", "last_in_file", "earliest_dated", "ignore_amendments", "ignore_withdrawals",
              "ignore_reinstatements", "early_reinstatement", "shallow_refs", "concordance_dropped", "missed_alias", "alias_one_hop")


def parse_claim(txt):
    m = re.fullmatch(r"the decade (\d{4})-\d{4}", txt)
    return ("decade", (int(m.group(1)) - 1600) // 10) if m else ("year", int(txt) - 1600)


def file_answers(lines, who, ids):
    """Answer (node name) under each resolution mode, using ONLY the rendered lines (plus the target entry ids)."""
    base, ref, ams, wd, rs, cc, ent, regs, notes, retracted = {}, {}, collections.defaultdict(list), {}, {}, {}, {}, [], [], set()
    for ln in lines:
        if m := CAT_V.match(ln): base[m.group(1)] = float(m.group(2))
        elif m := CAT_R.match(ln): ref[m.group(1)] = m.group(2)
        elif m := AM.match(ln): ams[m.group(3)].append({"id": m.group(1), "yr": int(m.group(2)), "r": float(m.group(4))})
        elif m := WD.match(ln): wd[m.group(3)] = (m.group(1), int(m.group(2)))
        elif m := RS.match(ln): rs[m.group(3)] = int(m.group(2))
        elif m := CC.match(ln): cc[m.group(2)] = m.group(3)
        elif m := ENT.match(ln): ent[m.group(1)] = m.groups()
        elif m := REG.match(ln): regs.append(m.groups())
        elif m := NOT.match(ln): notes.append((m.group(1), float(m.group(2)), m.group(3)))
        elif m := RET.match(ln): retracted.add(m.group(1))
    birth, rest = who.split(", the ", 1); trade, town = rest.split(" of ", 1)
    chain = [birth]
    while True:   # follow the register chain for this trade and town
        nxt = [r[3] for r in regs if r[0] == chain[-1] and r[1] == trade and r[2] == town and r[3] not in chain]
        if not nxt: break
        chain.append(nxt[0])
    def applies(a, mode):
        w = wd.get(a["id"])
        if w is None or mode == "ignore_withdrawals": return True
        if mode == "ignore_reinstatements": return False
        r_ = rs.get(w[0]); return r_ is not None and (mode == "early_reinstatement" or r_ > w[1])
    def rel(vol, mode, top=True):
        if vol in ref:
            if mode == "shallow_refs" and top: return base.get(ref[vol], 0.5)
            return rel(ref[vol], mode, False)
        if mode == "ignore_amendments": return base[vol]
        act = [a for a in ams.get(vol, []) if applies(a, mode)]
        if not act: return base[vol]
        if mode == "first_in_file": return act[0]["r"]
        if mode == "last_in_file": return act[-1]["r"]
        if mode == "earliest_dated": return min(act, key=lambda a: a["yr"])["r"]
        return max(act, key=lambda a: a["yr"])["r"]
    out = {}
    for mode in FILE_MODES:
        names = {"missed_alias": chain[:1], "alias_one_hop": chain[:2]}.get(mode, chain)
        keep = []
        for eid in ids:
            _, cite, name, tr, tw, born = ent[eid]
            assert tr == trade and tw == town
            if name not in names: continue
            if cite.startswith("Old shelf"):
                if mode == "concordance_dropped": continue
                cite = cc[cite.split()[-1]]
            lv, cl = parse_claim(born); keep.append((eid, {"level": lv, "r": rel(cite, mode), "claim": cl}))
        pos = {eid: k for k, (eid, _) in enumerate(keep)}
        corr = [{"target": pos[t], "r": r} for (nid, r, t) in notes if t in pos and nid not in retracted]
        out[mode] = NAMES[ideal_idx({"sources": [s for _, s in keep], "corrections": corr})[0]]
    return out


prompts, gold, sizes = [], [], []
for k, it in enumerate(items):
    sets = {}
    v = (Mmat @ posterior(it["gold_spec"]))[A] * INFO[A]
    ideal = [NAMES[A[j]] for j in np.where(np.isclose(v, v.max(), atol=1e-9))[0]]
    for cond in ("scattered", "clustered", "short"):
        rng = random.Random(17000 + k)   # same seed: scattered and clustered hold identical lines
        lines, who, ids = render(it, rng, long=cond != "short", cluster=cond == "clustered")
        sets[cond] = sorted(lines)
        if cond == "clustered": assert sets["clustered"] == sets["scattered"], k
        path = os.path.join(HERE, "archives7", f"item{k:02d}_{cond}.txt")
        open(path, "w").write("\n".join(lines) + "\n"); sizes.append((cond, len(lines), sum(len(l) + 1 for l in lines)))
        fa = file_answers(lines, who, ids)
        assert fa["correct"] in ideal, (k, cond, fa["correct"], ideal)
        tr = {m: a for m, a in fa.items() if m != "correct" and a not in ideal}
        tr.update({t: a for t, a in semantic_traps(it).items() if t in ("honoured_voided_notice", "counted_reprints", "counted_decoy") and a not in ideal})
        pid = f"t7-item{k:02d}-{cond}-L0"
        rd = (SHORT_READ if cond == "short" else READ).format(path=path, n=len(lines))
        prompts.append({"id": pid, "prompt": "\n\n".join([RULES, rd, Q.format(who=who), SCORING.format(lam=0), END]), "path": path, "n_lines": len(lines)})
        gold.append({"id": pid, "item": k, "cond": cond, "lam": 0, "spec": it["gold_spec"], "ideal": ideal, "traps_L0": tr, "who": who})
json.dump(prompts, open(os.path.join(HERE, "prompts7.json"), "w"), indent=1)
json.dump(gold, open(os.path.join(HERE, "gold7.json"), "w"), indent=1)
order = list(range(len(prompts))); random.Random(7).shuffle(order)
json.dump([{"id": prompts[i]["id"], "prompt": prompts[i]["prompt"]} for i in order], open(os.path.join(HERE, "todo7.json"), "w"), indent=1)
json.dump([{"id": p["id"], "prompt": p["prompt"]} for p in prompts if "-short-" in p["id"]], open(os.path.join(HERE, "todo7_short.json"), "w"), indent=1)
for c in ("scattered", "clustered", "short"):
    S = [s for s in sizes if s[0] == c]; print(c, "mean lines", int(np.mean([x[1] for x in S])), "~tokens", int(np.mean([x[2] for x in S]) / 3.8))
print(len(prompts), "prompts; file-order traps (short):", dict(collections.Counter(t for g in gold if g["cond"] == "short" for t in g["traps_L0"])))
print("traps per item (short): min", min(len(g["traps_L0"]) for g in gold if g["cond"] == "short"))
