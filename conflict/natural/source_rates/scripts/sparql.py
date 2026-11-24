"""Run one SPARQL query against WDQS via curl. Usage: sparql.py <query_file> <out_json>
Prints status + elapsed. Exit 0 on success, 2 on timeout/error."""
import subprocess, sys, json, time, datetime
UA = "cs2823r-research-bot/0.1 (academic project)"
qf, out = sys.argv[1], sys.argv[2]
q = open(qf).read()
n429 = 0
for wait in [0, 30, 60, 120, 240]:
    if wait:
        print(f"  HTTP 429 -> backing off {wait}s", flush=True); time.sleep(wait)
    t0 = time.time()
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    p = subprocess.run(["curl", "-s", "-G", "-m", "70", "-A", UA, "-H", "Accept: application/sparql-results+json",
                        "-w", "\n__HTTP__%{http_code}", "--data-urlencode", f"query={q}",
                        "https://query.wikidata.org/sparql"], capture_output=True, text=True)
    el = time.time() - t0
    body, _, code = p.stdout.rpartition("\n__HTTP__")
    if code != "429":
        break
    n429 += 1
ok = False
try:
    js = json.loads(body); ok = code == "200"
except Exception:
    js = None
rec = {"query": q, "utc_started": ts, "elapsed_s": round(el, 1), "http": code, "ok": ok,
       "result": js, "n_429_backoffs": n429, "error": None if ok else body[:2000]}
json.dump(rec, open(out, "w"), indent=1)
print(f"http={code} ok={ok} elapsed={el:.1f}s")
if ok:
    for b in js["results"]["bindings"]:
        print({k: v["value"].replace("http://wikiba.se/ontology#", "") for k, v in b.items()})
else:
    print("ERR:", ("TimeoutException" in body and "TIMEOUT") or body[:300].replace("\n", " "))
sys.exit(0 if ok else 2)
