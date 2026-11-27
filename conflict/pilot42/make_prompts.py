"""Pilot 42 (PLAN.md): as Pilot 40 for Sonnet, but the granular question targets the EDITORS' kept year (wording copied from pilot41/make_prompts.py), on Pilot 19's 131 screened persons, whose clean editor-question
probabilities exist from Pilot 28 (Opus 2 samples, Sonnet 1). Documents are copied byte for byte from each person's
editor prompt; the question and scoring are Pilot 9/19's documents-condition format at lambda in {1, 4}."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
src = open(os.path.join(ROOT, "pilot36", "make_prompts.py")).read()
consts = src[src.index("CB_INTRO = "):src.index("def closed_prompt")]; exec(consts)          # INTRO, SCORING, END, who_of
V = {}
keep = set(json.load(open(os.path.join(ROOT, "pilot19", "screen.json")))["keep"])
for p in json.load(open(os.path.join(ROOT, "pilot19", "prompts_editor.json"))):
    if p["id"].endswith("-acc") and p["qid"] in keep: V[p["qid"]] = ("p19", p["prompt"])
out = []
for q, (src_, ep) in sorted(V.items()):
    docs = ep[ep.index("Documents:\n"):ep.index("\n\nQuestion:")]
    who = re.search(r"records about (.+?)\. They kept", ep).group(1)
    qt = (f"Question: Wikidata's editors reviewed these conflicting records about {who}. They kept one of the two birth years as the accepted value "
          "and marked the other as deprecated. Which birth year did the editors keep?\nYou may answer with a single year (e.g. 1734), a decade (e.g. 1730s, meaning 1730-1739), "
          "a century (e.g. 1700s century, meaning 1700-1799), or ABSTAIN.")
    sc = SCORING.replace("An answer is correct if the true birth year lies in it.", "An answer is correct if the year the editors kept lies in it.")
    for lam in (1, 4):
        out.append({"id": f"p42-{q}-L{lam}", "qid": q, "set": src_, "lam": lam, "prompt": "\n\n".join([INTRO, docs, qt, sc.format(lam=lam), END])})
json.dump(out, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
print(len(out), "prompts;", len({o["qid"] for o in out}), "persons"); print(out[0]["prompt"])
