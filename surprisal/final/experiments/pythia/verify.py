"""Zero-count verification against the full Pile train set (infini-gram index v4_piletrain_llama).

For every item and every fill f (true + 4 alts), with core(f) = f without the final period:
  ctx1/ctx3 : count of (last k words of prefix p + " " + core(f)) for both paraphrases p   [k=3 all fills, k=1 true only]
  alone     : count of core(f) on its own
  cooc      : count of (key AND core(f)) -- infini-gram CNF, co-occurrence within its default window (approx)
and for every precursor term: its count.

Pass rules (pre-registered in PREREG.md):
  unseen, derivable : ctx3(true) == 0 for both paraphrases
  seen, timeless    : cooc(true) > 0
Every response is cached in counts_cache.jsonl (one JSON per query) so re-runs cost nothing.

usage: python verify.py            -> items.jsonl (items_raw + counts + pass flag)
"""
import json, os, ssl, sys, time, urllib.request
import certifi
_CTX = ssl.create_default_context(cafile=certifi.where())

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "counts_cache.jsonl")
URL = "https://api.infini-gram.io/"
INDEX = "v4_piletrain_llama"

_cache = {}
if os.path.exists(CACHE):
    for l in open(CACHE):
        d = json.loads(l)
        _cache[d["query"]] = d
_last = [0.0]


def count(q):
    if q in _cache:
        return _cache[q]["count"]
    for attempt in range(8):
        wait = 2.0 - (time.time() - _last[0])  # >= 2 s between requests (1 s drew intermittent 403s)
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(URL, data=json.dumps(dict(index=INDEX, query_type="count", query=q)).encode(),
                                         headers={"Content-Type": "application/json"})
            r = json.loads(urllib.request.urlopen(req, timeout=60, context=_CTX).read())
            if "error" in r:
                raise RuntimeError(r["error"])
            d = dict(query=q, count=r["count"], approx=r.get("approx", False), tokens=r.get("tokens"))
            with open(CACHE, "a") as f:
                f.write(json.dumps(d) + "\n")
            _cache[q] = d
            return d["count"]
        except Exception as e:
            print(f"  retry {attempt} for {q!r}: {e!r}", file=sys.stderr, flush=True)
            time.sleep(min(300, 5 * 2 ** attempt))  # exponential backoff on 403/429/timeouts
    raise RuntimeError(f"failed: {q}")


def core(f):
    return f[:-1] if f.endswith(".") else f


def tail(p, k):
    return " ".join(p.split()[-k:])


def verify_item(it):
    fills = [it["true"]] + it["alts"]
    c = dict(ctx3=[[count(tail(p, 3) + " " + core(f)) for p in it["prefixes"]] for f in fills],
             ctx1_true=[count(tail(p, 1) + " " + core(it["true"])) for p in it["prefixes"]],
             alone=[count(core(f)) for f in fills],
             cooc=[count(f"{it['key']} AND {core(f)}") if it.get("key") else None for f in fills],
             precursors={t: count(t) for t in it.get("precursors", [])})
    if it["cat"] in ("unseen", "derivable"):
        ok = max(c["ctx3"][0]) == 0
    else:
        ok = (c["cooc"][0] or 0) > 0
    it["counts"], it["pass"] = c, bool(ok)
    return it


def main():
    items = [json.loads(l) for l in open(os.path.join(HERE, "items_raw.jsonl"))]
    out = []
    for i, it in enumerate(items):
        t0 = time.time()
        it = verify_item(it)
        c = it["counts"]
        print(f"[{i+1}/{len(items)}] {it['cat']:9s} {it['id']:22s} pass={it['pass']!s:5s} ctx3T={c['ctx3'][0]} "
              f"ctx1T={c['ctx1_true']} aloneT={c['alone'][0]} coocT={c['cooc'][0]} altsctx3max={max(max(x) for x in c['ctx3'][1:])} "
              f"({time.time()-t0:.0f}s)", flush=True)
        out.append(it)
    with open(os.path.join(HERE, "items.jsonl"), "w") as f:
        for it in out:
            f.write(json.dumps(it) + "\n")
    from collections import Counter
    print("pass by cat:", Counter((o["cat"], o["tag"], o["pass"]) for o in out))


if __name__ == "__main__":
    main()
