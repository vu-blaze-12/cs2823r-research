"""Pilot 12 (PLAN.md): Pilot 11 verbal prompts with each source's public editorial track record stated
(leave-one-out counts over the v1+v2 Wikidata pulls, excluding the person asked about)."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); P9 = os.path.join(HERE, "..", "pilot9"); P11 = os.path.join(HERE, "..", "pilot11")
src = open(os.path.join(P9, "analyze.py")).read().split("rec = {}")[0].replace('rows = [json.loads(l) for l in open(os.path.join(HERE, "raw_sonnet.jsonl"))]', "rows = []")
ns = {"__file__": os.path.join(P9, "analyze.py")}; exec(src, ns)
W, L, per = ns["W"], ns["L"], ns["per"]
def counts(s, q):
    w, l = per.get(q, ({}, {})); a = W[s] - w.get(s, 0); b = L[s] - l.get(s, 0); return a, a + b
p11 = [p for p in json.load(open(os.path.join(P11, "prompts.json"))) if p["id"].endswith("-V")]
SRC = re.compile(r"^\[(\d+)\] Source: (.+?)\. \"(.+)\"$")
NOTE = ("Track record: for each source we report how often, in other recorded disputes about birth dates, Wikidata's editors "
        "kept that source's value rather than deprecating it.")
prompts, gold = [], []
for p in p11:
    q = p["id"].split("-")[1]; out = []
    for line in p["prompt"].split("\n"):
        m = SRC.match(line)
        if m:
            parts = [s.strip() for s in m.group(2).split(";")]
            recs = []
            for s in parts:
                a, n = counts(s, q) if s != "an unnamed reference" else (0, 0)
                recs.append(f"{s}: kept in {a} of {n} other disputes" if n else f"{s}: no other disputes on record")
            line = line + f" [Track record — {'; '.join(recs)}.]"
        out.append(line)
    body = "\n".join(out).replace("\n\nDocuments:\n", "\n\n" + NOTE + "\n\nDocuments:\n", 1)
    assert NOTE in body and body.count("Track record —") >= 2, p["id"]
    pid = p["id"].replace("p11-", "p12-")
    prompts.append({"id": pid, "prompt": body}); gold.append({"id": pid, "p11_id": p["id"]})
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(prompts, open(os.path.join(HERE, "todo.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1)
print(len(prompts), "prompts"); print(prompts[0]["prompt"])
