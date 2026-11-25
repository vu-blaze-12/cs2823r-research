"""Pilot 15 (PLAN.md): out-of-sample confirmation that real-conflict compression is a pure scale defect.
The 95 eligible Pilot 9 persons NOT used in Pilot 11 (same eligibility rule). Per person and claim: a plain verbal prompt
(Pilot 11 format, byte-identical construction) and a track-record verbal prompt (Pilot 12 format)."""
import json, os, random, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
ns = {}; exec(open(os.path.join(ROOT, "pilot11", "make_prompts.py")).read().split("T = [0.1")[0].replace(
    'HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.join(ROOT, "pilot11")!r}'), ns)
elig, pick, p9, design = ns["elig"], ns["pick"], ns["p9"], ns["design"]
fresh = [q for q in elig if q not in pick]; assert len(fresh) == 95
src12 = open(os.path.join(ROOT, "pilot12", "make_prompts.py")).read().split("prompts, gold = [], []")[0].replace(
    'HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.join(ROOT, "pilot12")!r}')
ns12 = {}; exec(src12, ns12); counts = ns12["counts"]
INTRO = "Answer the question using only the documents below. They are entries from reference databases about a historical person."
END_PROB = "Think as much as you need, then end your reply with one final line of the exact form:\nPROB: <a number between 0 and 1>"
NOTE = ns12["NOTE"]; SRC = re.compile(r"^\[(\d+)\] Source: (.+?)\. \"(.+)\"$")
prompts, gold = [], []
for q in sorted(fresh):
    src = p9[f"{q}-docs-L0"]; d = design[f"{q}-docs-L0"]
    docs = src.split("\n\nQuestion: ")[0].split("\n\n", 1)[1]
    who = re.search(r"Question: In what year was (.+) born\?", src).group(1)
    out = []
    for line in docs.split("\n"):
        m = SRC.match(line)
        if m:
            recs = []
            for s in [x.strip() for x in m.group(2).split(";")]:
                a, n = counts(s, q) if s != "an unnamed reference" else (0, 0)
                recs.append(f"{s}: kept in {a} of {n} other disputes" if n else f"{s}: no other disputes on record")
            line = line + f" [Track record — {'; '.join(recs)}.]"
        out.append(line)
    docs_tr = "\n".join(out)
    for side, y in (("acc", d["accepted"]), ("dep", d["deprecated"][0])):
        assert f"born in {y}." in docs
        qtext = f"Question: What is the probability that {who} was born in {y}?\nGive your best estimate of this probability given these documents."
        for cond, body in (("plain", "\n\n".join([INTRO, docs, qtext, END_PROB])), ("track", "\n\n".join([INTRO, NOTE, docs_tr, qtext, END_PROB]))):
            pid = f"p15-{q}-{side}-{cond}"
            prompts.append({"id": pid, "prompt": body}); gold.append({"id": pid, "qid": q, "side": side, "year": y, "cond": cond})
# sanity: the plain prompts use Pilot 11's construction; the track prompts use Pilot 12's (NOTE between intro and documents)
p11v = [p for p in json.load(open(os.path.join(ROOT, "pilot11", "prompts.json"))) if p["id"].endswith("-V")][0]["prompt"]
p12v = json.load(open(os.path.join(ROOT, "pilot12", "prompts.json")))[0]["prompt"]
assert p11v.startswith(INTRO + "\n\nDocuments:\n") and p12v.startswith(INTRO + "\n\n" + NOTE + "\n\nDocuments:\n")
rng = random.Random(20261125); order = list(range(len(prompts))); rng.shuffle(order)
json.dump([prompts[i] for i in order], open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1, ensure_ascii=False)
print(len(fresh), "persons;", len(prompts), "prompts"); print(prompts[1]["prompt"])
