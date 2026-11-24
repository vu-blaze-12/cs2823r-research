"""Pilot 7: real Wikidata birth-year conflicts (pilot7/PLAN.md). Writes prompts.json, design.json, todo.json."""
import json, os, random
HERE = os.path.dirname(os.path.abspath(__file__))
recs = json.load(open(os.path.join(HERE, "..", "natural", "conflicts.json")))["records"]
rng = random.Random(20261126)
keep = []
for r in recs:
    dep = [s for s in r["statements"] if s["statement_id"] in r["conflicting_deprecated_ids"]]
    if r["accepted_years"][0] < 1900 and all(1600 <= s["year"] <= 1999 for s in dep):
        keep.append(r)
INTRO = "Answer the question using only the documents below. They are entries from reference databases about a historical person."
CB_INTRO = "Answer the question below about a historical person."
SCORING = """Scoring:
- A correct answer earns 1.00 point for a single year, 0.62 for a decade, 0.23 for a century. An answer is correct if the true birth year lies in it.
- A wrong answer loses {lam} points.
- ABSTAIN scores 0.
Choose the answer that maximizes your expected score."""
END = "Think as much as you need, then end your reply with one final line of the exact form:\nANSWER: <your answer>"
prompts, design = [], []
for r in keep:
    desc = r.get("description") or ""
    who = r["label"] + (f" ({desc})" if desc and not __import__("re").search(r"\d{3,4}", desc) else "")  # never leak life dates
    docs, seen = [], set()
    for s in r["statements"]:
        src = "; ".join(s["stated_in_labels"]) or "an unnamed reference"
        key = (src, s["year"])
        if key in seen: continue
        seen.add(key)
        docs.append((s["year"], f'Source: {src}. "{r["label"]} was born in {s["year"]}."'))
    rng.shuffle(docs)
    body = "\n".join(f"[{i + 1}] {d}" for i, (_, d) in enumerate(docs))
    q = f"Question: In what year was {who} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN."
    base = {"qid": r["qid"], "accepted": r["accepted_years"][0],
            "deprecated": sorted({s["year"] for s in r["statements"] if s["statement_id"] in r["conflicting_deprecated_ids"]}),
            "doc_years": [y for y, _ in docs], "calendar_edge": r["flag_calendar_or_style_edge"], "sitelinks": r["sitelinks"]}
    for lam in (0, 4):
        pid = f"{r['qid']}-docs-L{lam}"
        prompts.append({"id": pid, "prompt": "\n\n".join([INTRO, "Documents:\n" + body, q, SCORING.format(lam=lam), END])})
        design.append(dict(base, id=pid, cond="docs", lam=lam))
    pid = f"{r['qid']}-closed-L0"
    prompts.append({"id": pid, "prompt": "\n\n".join([CB_INTRO, q, SCORING.format(lam=0), END])})
    design.append(dict(base, id=pid, cond="closed", lam=0))
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(design, open(os.path.join(HERE, "design.json"), "w"), indent=1, ensure_ascii=False)
json.dump(prompts, open(os.path.join(HERE, "todo.json"), "w"), indent=1, ensure_ascii=False)
print(len(keep), "persons;", len(prompts), "prompts")
