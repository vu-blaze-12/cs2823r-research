"""Pilot 38 (PLAN.md): Opus's editor-question calibration on conflicts that are NOT one-digit typos.
Persons: every census person (natural/v2/raw.json) that passes all of the v2 filters except 'accepted year < 1900', has an accepted year
in 1900-1999, exactly one conflicting deprecated year (year precision, P248-sourced on both sides), and whose two years differ in more than
one digit. Filters are copied from natural/v2/scripts/build_v2.py. Prompts are rendered exactly as pilot19/pilot36 (own seed 38):
closed-book screen prompt (lambda = 0) and the editor question (named only)."""
import json, os, random, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
recs = json.load(open(os.path.join(ROOT, "natural", "v2", "raw.json")))["records"]
SS = lambda p: {s["statement_id"]: s for s in p["statements"]}
def keep(p):
    if not p["conflicting_deprecated_ids"] or p["sitelinks"] > 5 or len(p["accepted_years"]) != 1 or not 1900 <= p["accepted_years"][0] <= 1999: return None
    S = SS(p)
    if not all(1600 <= S[i]["year"] <= 1999 for i in p["conflicting_deprecated_ids"]): return None
    if any((S[i]["precision"] or 0) < 9 for i in p["accepted_statement_ids"]): return None
    dep = [i for i in p["conflicting_deprecated_ids"] if (S[i]["precision"] or 0) >= 9 and S[i]["stated_in_labels"]]
    if not dep or not any(S[i]["stated_in_labels"] for i in p["accepted_statement_ids"]): return None
    years = {S[i]["year"] for i in dep}
    if len(years) != 1: return None
    a, d = str(p["accepted_years"][0]), str(years.pop())
    if sum(x != y for x, y in zip(a, d)) == 1: return None          # one-digit typo -> excluded
    q = dict(p); q["conflicting_deprecated_ids"] = dep; return q
P = sorted((q for q in map(keep, recs) if q), key=lambda r: r["qid"])
# constants and helpers copied verbatim from pilot36/make_prompts.py (= Pilot 19's rendering)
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
rng = random.Random(38); design, closed, editor = [], [], []
for r in P:
    who = who_of(r); docs, seen = [], set()
    for s in r["statements"]:
        src_ = "; ".join(s["stated_in_labels"]) or "an unnamed reference"
        if (src_, s["year"]) in seen: continue
        seen.add((src_, s["year"])); docs.append((s["year"], f'Source: {src_}. "{r["label"]} was born in {s["year"]}."'))
    rng.shuffle(docs)
    body = "\n".join(f"[{i + 1}] {d}" for i, (_, d) in enumerate(docs))
    acc = r["accepted_years"][0]; dep = SS(r)[r["conflicting_deprecated_ids"][0]]["year"]
    design.append({"qid": r["qid"], "accepted": acc, "deprecated": dep, "gap": abs(acc - dep)})
    closed.append({"id": f"p38-{r['qid']}-closed", "qid": r["qid"], "prompt": closed_prompt(r)})
    for side, y in (("acc", acc), ("dep", dep)):
        qt = (f"Question: Wikidata's editors reviewed these conflicting records about {who}. They kept one of the two birth years "
              f"as the accepted value and marked the other as deprecated. What is the probability that the editors kept {y}?\n"
              "Give your best estimate of this probability given these documents.")
        editor.append({"id": f"p38-{r['qid']}-{side}", "qid": r["qid"], "prompt": "\n\n".join([INTRO, "Documents:\n" + body, qt, END_PROB])})
json.dump(design, open(os.path.join(HERE, "design.json"), "w"), indent=1)
json.dump(closed, open(os.path.join(HERE, "prompts_closed.json"), "w"), indent=1, ensure_ascii=False)
json.dump(editor, open(os.path.join(HERE, "prompts_editor.json"), "w"), indent=1, ensure_ascii=False)
import statistics
print(len(P), "persons;", len(closed), "closed;", len(editor), "editor prompts; median gap", statistics.median(d["gap"] for d in design))
