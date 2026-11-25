"""Pilot 20 (PLAN.md): memorization controls for the Pilot 19 editor question, on Pilot 19's 131 screened persons.
anon: person's name -> invented name (description dropped; any source label containing a token of the real name -> 'a biographical dictionary');
swap: real name kept, each source states the OTHER year (accepted <-> deprecated) so documents point the other way.
Rendering follows pilot19/make_prompts.py (same seed path for document order)."""
import json, os, random, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
v2 = {r["qid"]: r for r in json.load(open(os.path.join(ROOT, "natural", "v2", "conflicts.json")))["records"]}
keep = json.load(open(os.path.join(ROOT, "pilot19", "screen.json")))["keep"]
design = {d["qid"]: d for d in json.load(open(os.path.join(ROOT, "pilot19", "design.json")))}
P19 = {p["id"]: p["prompt"] for p in json.load(open(os.path.join(ROOT, "pilot19", "prompts_editor_all.json")))}
FIRST = ["Aldren", "Bertil", "Corvan", "Delma", "Edrin", "Falka", "Gorm", "Halvar", "Ilsa", "Joren", "Kestrel", "Lisbet", "Maren", "Nils", "Orla", "Petra", "Quill", "Rasmus", "Sigrun", "Tobin", "Ulla", "Vesna", "Wendel", "Ysolde"]
LAST = ["Arvenholt", "Brissac", "Corvelin", "Dunmarrow", "Elsthorpe", "Fenwracke", "Galdrin", "Harrowind", "Istvanek", "Jorvaldt", "Kellingham", "Lorvain", "Morrowfeld", "Nesterlin", "Ostrevane", "Pellmarch", "Quarrendel", "Rostwick", "Sallowmere", "Thornquist", "Ulverstane", "Varrowby", "Wexholme", "Ydrassil"]
rng = random.Random(20261130)
INTRO = "Answer the question using only the documents below. They are entries from reference databases about a historical person."
END_PROB = "Think as much as you need, then end your reply with one final line of the exact form:\nPROB: <a number between 0 and 1>"
def docs_for(r, acc, dep, name, swap, anon_tokens):
    out, seen = [], set()
    for s in r["statements"]:
        src = "; ".join(s["stated_in_labels"]) or "an unnamed reference"
        if anon_tokens and any(t.lower() in src.lower() for t in anon_tokens): src = "a biographical dictionary"
        if (src, s["year"]) in seen: continue
        seen.add((src, s["year"])); y = s["year"]
        if swap: y = dep if y == acc else acc if y == dep else y
        out.append((y, f'Source: {src}. "{name} was born in {y}."'))
    return out
prompts, used = [], set()
for q in keep:
    r = v2[q]; acc, dep = design[q]["accepted"], design[q]["deprecated"]
    while True:
        fn = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        if fn not in used: used.add(fn); break
    toks = [t for t in re.split(r"[\s,.()\-]+", r["label"]) if len(t) >= 3]
    for cond in ("anon", "swap"):
        name = fn if cond == "anon" else r["label"]
        desc = r.get("description") or ""
        who = name if cond == "anon" else name + (f" ({desc})" if desc and not re.search(r"\d{3,4}", desc) else "")
        docs = docs_for(r, acc, dep, name, cond == "swap", toks if cond == "anon" else None)
        random.Random(f"{q}-{cond}").shuffle(docs)
        body = "\n".join(f"[{i + 1}] {d}" for i, (_, d) in enumerate(docs))
        for side, y in (("acc", acc), ("dep", dep)):
            qt = (f"Question: Wikidata's editors reviewed these conflicting records about {who}. They kept one of the two birth years "
                  f"as the accepted value and marked the other as deprecated. What is the probability that the editors kept {y}?\n"
                  "Give your best estimate of this probability given these documents.")
            prompts.append({"id": f"p20-{q}-{side}-{cond}", "qid": q, "prompt": "\n\n".join([INTRO, "Documents:\n" + body, qt, END_PROB])})
        if cond == "anon": assert r["label"] not in body, q
rng2 = random.Random(20261130); rng2.shuffle(prompts)
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
print(len(prompts)); print([p for p in prompts if p["id"].endswith("anon")][0]["prompt"][:700]); print("----"); print([p for p in prompts if p["id"].endswith("swap")][0]["prompt"][:600])
