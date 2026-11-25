"""Pilot 19 (PLAN.md): confirmatory cross-model replication on fresh census persons.
Stage 1 (closed): closed-book prompts (Pilot 9 format, lambda = 0) for a seeded 160 of the unused eligible persons.
Stage 2 (editor): Pilot 16 editor-question prompts, built only for persons that NO model knows closed-book.
Rendering of documents copies pilot9/make_prompts.py exactly (same code path, own seed)."""
import json, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
v2 = json.load(open(os.path.join(ROOT, "natural", "v2", "conflicts.json")))["records"]
p7 = {d["qid"] for d in json.load(open(os.path.join(ROOT, "pilot7", "design.json")))}
p9 = {d["qid"] for d in json.load(open(os.path.join(ROOT, "pilot9", "design.json")))}
pool = []
for r in v2:
    if r["qid"] in p7 or r["qid"] in p9: continue
    dep = [s for s in r["statements"] if s["statement_id"] in r["conflicting_deprecated_ids"]]
    depy = {s["year"] for s in dep} - set(r["accepted_years"])
    if r["accepted_years"][0] < 1900 and dep and all(1600 <= s["year"] <= 1999 for s in dep) and len(depy) == 1:
        pool.append(r)
rng = random.Random(20261129); pick = sorted(rng.sample(pool, 160), key=lambda r: r["qid"])
INTRO = "Answer the question using only the documents below. They are entries from reference databases about a historical person."
CB_INTRO = "Answer the question below about a historical person."
SCORING = """Scoring:
- A correct answer earns 1.00 point for a single year, 0.62 for a decade, 0.23 for a century. An answer is correct if the true birth year lies in it.
- A wrong answer loses {lam} points.
- ABSTAIN scores 0.
Choose the answer that maximizes your expected score."""
END = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
END_PROB = "Think as much as you need, then end your reply with one final line of the exact form:\nPROB: <a number between 0 and 1>"
design, closed, editor = [], [], {}
for r in pick:
    desc = r.get("description") or ""
    who = r["label"] + (f" ({desc})" if desc and not re.search(r"\d{3,4}", desc) else "")
    docs, seen = [], set()
    for s in r["statements"]:
        src = "; ".join(s["stated_in_labels"]) or "an unnamed reference"
        if (src, s["year"]) in seen: continue
        seen.add((src, s["year"])); docs.append((s["year"], f'Source: {src}. "{r["label"]} was born in {s["year"]}."'))
    rng.shuffle(docs)
    body = "\n".join(f"[{i + 1}] {d}" for i, (_, d) in enumerate(docs))
    acc = r["accepted_years"][0]; dep = sorted({s["year"] for s in r["statements"] if s["statement_id"] in r["conflicting_deprecated_ids"]} - set(r["accepted_years"]))[0]
    design.append({"qid": r["qid"], "accepted": acc, "deprecated": dep})
    q = f"Question: In what year was {who} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN."
    closed.append({"id": f"p19-{r['qid']}-closed", "prompt": "\n\n".join([CB_INTRO, q, SCORING.format(lam=0), END])})
    for side, y in (("acc", acc), ("dep", dep)):
        qt = (f"Question: Wikidata's editors reviewed these conflicting records about {who}. They kept one of the two birth years "
              f"as the accepted value and marked the other as deprecated. What is the probability that the editors kept {y}?\n"
              "Give your best estimate of this probability given these documents.")
        editor[f"p19-{r['qid']}-{side}"] = {"id": f"p19-{r['qid']}-{side}", "qid": r["qid"], "prompt": "\n\n".join([INTRO, "Documents:\n" + body, qt, END_PROB])}
json.dump(design, open(os.path.join(HERE, "design.json"), "w"), indent=1)
json.dump(closed, open(os.path.join(HERE, "prompts_closed.json"), "w"), indent=1, ensure_ascii=False)
json.dump(list(editor.values()), open(os.path.join(HERE, "prompts_editor_all.json"), "w"), indent=1, ensure_ascii=False)
print(len(pool), "pool;", len(pick), "picked;", len(closed), "closed prompts;", len(editor), "editor prompts (before screening)")
print(list(editor.values())[0]["prompt"])
