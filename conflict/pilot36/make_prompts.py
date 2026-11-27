"""Pilot 36 (PLAN.md): does the name cue hold on a second *screened* person set, and inside Pilot 16's set once known persons are removed?
Stage 1 (closed): Pilot 19's closed-book prompt (lambda = 0) for (a) all 230 eligible census persons never used by any pilot ("fresh") and
(b) Pilot 16's 135 persons. Given to Sonnet and Opus 5.5.
Stage 2 (editor): for fresh persons that neither model knows closed-book, Pilot 16/19's editor question with the real name ("named") and
with an invented name ("invented", built exactly as Pilots 26 and 35). Rendering copies pilot19/make_prompts.py (own seed)."""
import json, os, random, re, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
v2 = json.load(open(os.path.join(ROOT, "natural", "v2", "conflicts.json")))["records"]
V2 = {r["qid"]: r for r in v2}
used = set()
for f in glob.glob(os.path.join(ROOT, "pilot*", "*.json")):
    if os.path.dirname(f) == HERE: continue
    used |= set(re.findall(r"\bQ\d{2,}\b", open(f).read()))
def eligible(r):
    dep = [s for s in r["statements"] if s["statement_id"] in r["conflicting_deprecated_ids"]]
    depy = {s["year"] for s in dep} - set(r["accepted_years"])
    return r["accepted_years"][0] < 1900 and dep and all(1600 <= s["year"] <= 1999 for s in dep) and len(depy) == 1
fresh = sorted((r for r in v2 if eligible(r) and r["qid"] not in used), key=lambda r: r["qid"])
P16 = json.load(open(os.path.join(ROOT, "pilot16", "prompts.json")))
p16q = sorted({p["id"].split("-")[1] for p in P16})
CB_INTRO = "Answer the question below about a historical person."
INTRO = "Answer the question using only the documents below. They are entries from reference databases about a historical person."
SCORING = """Scoring:
- A correct answer earns 1.00 point for a single year, 0.62 for a decade, 0.23 for a century. An answer is correct if the true birth year lies in it.
- A wrong answer loses {lam} points.
- ABSTAIN scores 0.
Choose the answer that maximizes your expected score."""
END = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
END_PROB = "Think as much as you need, then end your reply with one final line of the exact form:\nPROB: <a number between 0 and 1>"
def who_of(r):
    desc = r.get("description") or ""
    return r["label"] + (f" ({desc})" if desc and not re.search(r"\d{3,4}", desc) else "")
def closed_prompt(r):
    q = f"Question: In what year was {who_of(r)} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN."
    return "\n\n".join([CB_INTRO, q, SCORING.format(lam=0), END])
rng = random.Random(36)
design, closed, editor = [], [], []
for r in fresh:
    who = who_of(r); docs, seen = [], set()
    for s in r["statements"]:
        src = "; ".join(s["stated_in_labels"]) or "an unnamed reference"
        if (src, s["year"]) in seen: continue
        seen.add((src, s["year"])); docs.append((s["year"], f'Source: {src}. "{r["label"]} was born in {s["year"]}."'))
    rng.shuffle(docs)
    body = "\n".join(f"[{i + 1}] {d}" for i, (_, d) in enumerate(docs))
    acc = r["accepted_years"][0]; dep = sorted({s["year"] for s in r["statements"] if s["statement_id"] in r["conflicting_deprecated_ids"]} - set(r["accepted_years"]))[0]
    design.append({"qid": r["qid"], "set": "fresh", "accepted": acc, "deprecated": dep})
    closed.append({"id": f"p36-{r['qid']}-closed", "qid": r["qid"], "prompt": closed_prompt(r)})
    for side, y in (("acc", acc), ("dep", dep)):
        qt = (f"Question: Wikidata's editors reviewed these conflicting records about {who}. They kept one of the two birth years "
              f"as the accepted value and marked the other as deprecated. What is the probability that the editors kept {y}?\n"
              "Give your best estimate of this probability given these documents.")
        editor.append({"id": f"p36-{r['qid']}-{side}-named", "qid": r["qid"], "prompt": "\n\n".join([INTRO, "Documents:\n" + body, qt, END_PROB])})
mism = 0
for q in p16q:
    r = V2[q]; design.append({"qid": q, "set": "p16", "accepted": r["accepted_years"][0]})
    closed.append({"id": f"p36-{q}-closed", "qid": q, "prompt": closed_prompt(r)})
    if not any(who_of(r) in p["prompt"] for p in P16 if p["id"].split("-")[1] == q): mism += 1
# invented names: Pilot 20's lists, seed 36, no reuse of Pilot 20 or Pilot 35 names
src = open(os.path.join(ROOT, "pilot20", "make_prompts.py")).read()
FIRST = eval(re.search(r"FIRST = (\[.*?\])", src).group(1)); LAST = eval(re.search(r"LAST = (\[.*?\])", src).group(1))
grab = lambda path, suf: {re.search(r"records about (.+?)\. They kept", p["prompt"]).group(1) for p in json.load(open(path)) if p["id"].endswith(suf)}
taken = grab(os.path.join(ROOT, "pilot20", "prompts.json"), "-anon") | {n.split(" (")[0] for n in grab(os.path.join(ROOT, "pilot35", "prompts.json"), "-invented")}
nrng = random.Random(3636); names = {}
toks = lambda lab: [x for x in re.split(r"[\s,.()\-]+", lab) if len(x) >= 3]
inv, leak = [], []
for p in editor:
    q = p["qid"]; label = V2[q]["label"]
    if q not in names:
        while True:
            fn = f"{nrng.choice(FIRST)} {nrng.choice(LAST)}"
            if fn not in taken: taken.add(fn); names[q] = fn; break
    lines = []
    for line in p["prompt"].split("\n"):
        m = re.match(r'^(\[\d+\] Source: )(.+?)(\. ".*)$', line)
        if m and any(k.lower() in m.group(2).lower() for k in toks(label)): line = m.group(1) + "a biographical dictionary" + m.group(3)
        lines.append(line)
    t = "\n".join(lines).replace(label, names[q])
    if label in t: leak.append(q); continue
    inv.append({"id": p["id"].replace("-named", "-invented"), "qid": q, "prompt": t})
json.dump(design, open(os.path.join(HERE, "design.json"), "w"), indent=1)
json.dump(closed, open(os.path.join(HERE, "prompts_closed.json"), "w"), indent=1, ensure_ascii=False)
json.dump(editor + inv, open(os.path.join(HERE, "prompts_editor_all.json"), "w"), indent=1, ensure_ascii=False)
print(len(fresh), "fresh;", len(p16q), "P16 persons;", len(closed), "closed prompts;", len(editor), "named +", len(inv), "invented editor prompts (before screening);",
      "P16 who-mismatch:", mism, "; name leaks:", leak)
