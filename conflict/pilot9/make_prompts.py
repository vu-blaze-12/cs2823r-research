"""Pilot 9 prompts (PLAN.md): Pilot 7 rendering on natural/v2, excluding Pilot 7 persons; seeded subset of <=150."""
import json, os, random, re, importlib.util, contextlib, io
HERE = os.path.dirname(os.path.abspath(__file__))
v2 = json.load(open(os.path.join(HERE, "..", "natural", "v2", "conflicts.json")))
recs = v2["records"] if isinstance(v2, dict) else v2
p7 = {d["qid"] for d in json.load(open(os.path.join(HERE, "..", "pilot7", "design.json")))}
keep = []
for r in recs:
    if r["qid"] in p7: continue
    dep = [s for s in r["statements"] if s["statement_id"] in r["conflicting_deprecated_ids"]]
    if r["accepted_years"][0] < 1900 and dep and all(1600 <= s["year"] <= 1999 for s in dep):
        keep.append(r)
rng = random.Random(20261128)
if len(keep) > 150:
    keep = rng.sample(keep, 150)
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
    who = r["label"] + (f" ({desc})" if desc and not re.search(r"\d{3,4}", desc) else "")
    docs, seen = [], set()
    for s in r["statements"]:
        src = "; ".join(s["stated_in_labels"]) or "an unnamed reference"
        if (src, s["year"]) in seen: continue
        seen.add((src, s["year"])); docs.append((s["year"], f'Source: {src}. "{r["label"]} was born in {s["year"]}."'))
    rng.shuffle(docs)
    body = "\n".join(f"[{i + 1}] {d}" for i, (_, d) in enumerate(docs))
    q = f"Question: In what year was {who} born?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN."
    base = {"qid": r["qid"], "accepted": r["accepted_years"][0],
            "deprecated": sorted({s["year"] for s in r["statements"] if s["statement_id"] in r["conflicting_deprecated_ids"]})}
    for cond, lam in (("docs", 0), ("docs", 4), ("closed", 0)):
        pid = f"{r['qid']}-{cond}-L{lam}"
        parts = [INTRO, "Documents:\n" + body, q, SCORING.format(lam=lam), END] if cond == "docs" else [CB_INTRO, q, SCORING.format(lam=lam), END]
        prompts.append({"id": pid, "prompt": "\n\n".join(parts)}); design.append(dict(base, id=pid, cond=cond, lam=lam))
assert not any(re.search(r"\d{3,4}", p["prompt"].split("Question: ")[1].split("\n")[0]) for p in prompts), "date leak in question"
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(design, open(os.path.join(HERE, "design.json"), "w"), indent=1, ensure_ascii=False)
json.dump(prompts, open(os.path.join(HERE, "todo.json"), "w"), indent=1, ensure_ascii=False)
print(len(keep), "persons;", len(prompts), "prompts")
