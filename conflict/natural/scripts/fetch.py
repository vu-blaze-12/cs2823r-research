import json, subprocess, time, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
UA = "cs2823r-research-bot/0.1 (academic project)"
def sparql(q):
    for attempt in range(3):
        r = subprocess.run(["curl","-s","-G","https://query.wikidata.org/sparql","-H","Accept: application/sparql-results+json","-A",UA,"--data-urlencode","query="+q], capture_output=True, text=True)
        try: return json.loads(r.stdout)["results"]["bindings"]
        except Exception: print("retry", r.stdout[:300], file=sys.stderr); time.sleep(5)
    raise RuntimeError("failed")
DETAIL = open("q2.rq").read()
ids = [b["item"]["value"].rsplit("/",1)[1] for b in json.load(open("cand.json"))["results"]["bindings"]]
rows = []
for i in range(0, len(ids), 40):
    vals = " ".join("wd:"+x for x in ids[i:i+40])
    rows += sparql(DETAIL.replace("%VALUES%", vals))
    print(i, len(rows), file=sys.stderr); time.sleep(1.5)
json.dump(rows, open("detail_rows.json","w"))
