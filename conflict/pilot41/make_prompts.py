"""Pilot 41 (PLAN.md): as Pilot 39 (same persons, documents, lambdas), but the granular question targets the EDITORS' kept year, for the 341 persons whose clean editor-question
probabilities exist (Pilot 36 fresh named arm, 170; Pilot 38, 171). Documents are copied byte for byte from each person's
editor prompt; the question and scoring are Pilot 9/19's documents-condition format at lambda in {1, 4}."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
src = open(os.path.join(ROOT, "pilot36", "make_prompts.py")).read()
consts = src[src.index("CB_INTRO = "):src.index("def closed_prompt")]; exec(consts)          # INTRO, SCORING, END, who_of
V = {}
for p in json.load(open(os.path.join(ROOT, "pilot36", "prompts_editor_all.json"))):
    if p["id"].endswith("-acc-named"): V[p["qid"]] = ("p36", p["prompt"])
for p in json.load(open(os.path.join(ROOT, "pilot38", "prompts_editor.json"))):
    if p["id"].endswith("-acc"): V[p["qid"]] = ("p38", p["prompt"])
keep36 = set(json.load(open(os.path.join(ROOT, "pilot36", "screen.json")))["keep_fresh"])
out = []
for q, (src_, ep) in sorted(V.items()):
    if src_ == "p36" and q not in keep36: continue
    docs = ep[ep.index("Documents:\n"):ep.index("\n\nQuestion:")]
    who = re.search(r"records about (.+?)\. They kept", ep).group(1)
    qt = (f"Question: Wikidata's editors reviewed these conflicting records about {who}. They kept one of the two birth years as the accepted value "
          "and marked the other as deprecated. Which birth year did the editors keep?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), "
          "a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN.")
    sc = SCORING.replace("An answer is correct if the true birth year lies in it.", "An answer is correct if the year the editors kept lies in it.")
    for lam in (1, 4):
        out.append({"id": f"p41-{q}-L{lam}", "qid": q, "set": src_, "lam": lam, "prompt": "\n\n".join([INTRO, docs, qt, sc.format(lam=lam), END])})
json.dump(out, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
print(len(out), "prompts;", len({o["qid"] for o in out}), "persons"); print(out[0]["prompt"])
