"""Detail pull (q2_details.rq, identical to ../../scripts/q2.rq) in batches of 40 QIDs.
Resumable: batches already in detail_batches.json are skipped. A failed batch is retried
once (after 5 s); if it fails again it is retried split into two halves."""
import json, subprocess, time, sys, os, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
UA = "cs2823r-research-bot/0.1 (academic project)"
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def sparql(q):
    r = subprocess.run(["curl","-s","-G","https://query.wikidata.org/sparql","--max-time","60",
        "-H","Accept: application/sparql-results+json","-A",UA,"--data-urlencode","query="+q,
        "-w","\n%{http_code}"], capture_output=True, text=True)
    body, code = r.stdout.rsplit("\n",1)
    try: return code, json.loads(body)["results"]["bindings"]
    except Exception: return code, None
DETAIL = open("q2_details.rq").read()
log = json.load(open("shard_log.json"))
ids = [q for k in log["order"] if str(k) in log["shards"] for q in log["shards"][str(k)]]
store = json.load(open("detail_batches.json")) if os.path.exists("detail_batches.json") else {"batches":[]}
done = {q for bt in store["batches"] for q in bt["qids"]}
todo = [q for q in ids if q not in done]
print("todo", len(todo), "of", len(ids), file=sys.stderr)
def attempt(qs):
    t0 = now(); code, b = sparql(DETAIL.replace("%VALUES%", " ".join("wd:"+x for x in qs)))
    print(t0, len(qs), code, None if b is None else len(b), file=sys.stderr); time.sleep(1.5)
    return t0, code, b
for i in range(0, len(todo), 40):
    qs = todo[i:i+40]
    pieces = [qs]
    t0, code, b = attempt(qs)
    if b is None:
        time.sleep(5); t0, code, b = attempt(qs)
    results = [(qs, t0, code, b)]
    if b is None:
        results = [(h,)+attempt(h) for h in (qs[:20], qs[20:])]
    for q, t, c, bb in results:
        if bb is None: print("FAILED batch", q[:3], file=sys.stderr); continue
        store["batches"].append({"start_utc":t,"http":c,"qids":q,"rows":bb})
    json.dump(store, open("detail_batches.json","w"))
print("done batches", len(store["batches"]), file=sys.stderr)
