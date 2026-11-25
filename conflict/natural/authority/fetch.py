"""Fetch GND (lobid) and LoC authority records for census persons (PLAN.md). Raw responses are cached in raw/."""
import json, os, subprocess, time, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
UA = "cs2823r-research-bot/0.1 (academic project)"
recs = json.load(open("../v2/conflicts.json"))["records"]
def curl(url, extra=()):
    r = subprocess.run(["curl", "-s", "-L", "--max-time", "60", "-A", UA, *extra, url, "-w", "\n%{http_code}"], capture_output=True, text=True)
    body, code = r.stdout.rsplit("\n", 1); return code, body
if not os.path.exists("ids.json"):
    q = "SELECT ?item ?gnd ?loc WHERE { VALUES ?item { %s } OPTIONAL { ?item wdt:P227 ?gnd } OPTIONAL { ?item wdt:P244 ?loc } }" % " ".join("wd:" + r["qid"] for r in recs)
    code, body = curl("https://query.wikidata.org/sparql", ("-H", "Accept: application/sparql-results+json", "--data-urlencode", "query=" + q))
    ids = {}
    for b in json.loads(body)["results"]["bindings"]:
        d = ids.setdefault(b["item"]["value"].split("/")[-1], {"gnd": [], "loc": []})
        for k in ("gnd", "loc"):
            if k in b and b[k]["value"] not in d[k]: d[k].append(b[k]["value"])
    json.dump({"query_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ids": ids}, open("ids.json", "w"), indent=1)
ids = json.load(open("ids.json"))["ids"]
for q, d in ids.items():
    for kind, url in [("gnd", "https://lobid.org/gnd/{}.json"), ("loc", "https://id.loc.gov/authorities/names/{}.json")]:
        for i in d[kind]:
            f = f"raw/{kind}_{i}.json"
            if os.path.exists(f): continue
            code, body = curl(url.format(i))
            json.dump({"url": url.format(i), "http": code, "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "body": body}, open(f, "w"))
            time.sleep(0.3)
print(len(ids), "persons;", sum(len(d["gnd"]) for d in ids.values()), "GND ids;", sum(len(d["loc"]) for d in ids.values()), "LoC ids;", len(os.listdir("raw")), "cached")
