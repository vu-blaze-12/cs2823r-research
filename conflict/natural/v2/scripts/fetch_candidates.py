"""Sharded candidate pull. Shard k (0..99) = items whose QID number mod 100 == k,
i.e. whose IRI ends in the two digits of k. Shards are visited in a seeded random order,
SHARDS_PER_QUERY at a time; a timed-out chunk is retried once split in halves."""
import json, subprocess, time, sys, os, random, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
UA = "cs2823r-research-bot/0.1 (academic project)"
SEED, M, PER = 2823, 100, 10
TARGET_MIN = 1500
order = list(range(M)); random.Random(SEED).shuffle(order)
TPL = open("q1_shard_template.rq").read()
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def sparql(q):
    t0 = now()
    r = subprocess.run(["curl","-s","-G","https://query.wikidata.org/sparql","--max-time","60",
        "-H","Accept: application/sparql-results+json","-A",UA,"--data-urlencode","query="+q,
        "-w","\n%{http_code}"], capture_output=True, text=True)
    body, code = r.stdout.rsplit("\n",1)
    try: return t0, code, json.loads(body)["results"]["bindings"]
    except Exception: return t0, code, None
log = json.load(open("shard_log.json")) if os.path.exists("shard_log.json") else {"seed":SEED,"M":M,"order":order,"queries":[],"shards":{}}
def run(shards):
    q = TPL.replace("%SUFFIXES%", ", ".join('"%02d"' % k for k in shards))
    t0, code, b = sparql(q)
    log["queries"].append({"start_utc":t0,"shards":shards,"http":code,"n":None if b is None else len(b)})
    print(t0, shards, code, None if b is None else len(b), file=sys.stderr); time.sleep(1.5)
    return b
deadline = time.time() + float(sys.argv[1] if len(sys.argv)>1 else 1800)
for i in range(0, M, PER):
    chunk = [k for k in order[i:i+PER] if str(k) not in log["shards"]]
    if not chunk: continue
    if time.time() > deadline: break
    b = run(chunk)
    parts = [(chunk, b)]
    if b is None:
        parts = [(h, run(h)) for h in (chunk[:len(chunk)//2], chunk[len(chunk)//2:])]
    for shards, bb in parts:
        if bb is None: print("FAILED", shards, file=sys.stderr); continue
        for k in shards:
            log["shards"][str(k)] = sorted({x["item"]["value"].rsplit("/",1)[1] for x in bb if int(x["item"]["value"].rsplit("Q",1)[1]) % M == k}, key=lambda s:int(s[1:]))
    json.dump(log, open("shard_log.json","w"), indent=1)
    print("cumulative", sum(len(v) for v in log["shards"].values()), "shards done", len(log["shards"]), file=sys.stderr)
