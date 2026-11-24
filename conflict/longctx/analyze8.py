"""Tier 8 confirmatory replication (PLAN8.md). Self-contained: collects Haiku transcripts of the Tier 3 long and Tier 3c
prompts that STARTED after T0, writes raw8_haiku.jsonl (does not touch raw3*/raw3c* files), runs the single sign test."""
import glob, json, os, re, sys, collections
import numpy as np
from scipy.stats import binomtest
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = "2026-11-24T18:46:27Z"
SUB = sys.argv[1]
src = open(os.path.join(HERE, "..", "pilot", "collect.py")).read(); ns = {}; exec(src.split("sub_dir, prompts_path")[0], ns)
strict_answer, canon = ns["strict_answer"], ns["canon"]
P = {}
for f in ("prompts3.json", "prompts3c.json"):
    for p in json.load(open(os.path.join(HERE, f))):
        if "-short-" not in p["id"]: P[p["prompt"]] = p
gold = {g["id"]: g for f in ("gold3.json", "gold3c.json") for g in json.load(open(os.path.join(HERE, f)))}
rows = []
for f in glob.glob(os.path.join(SUB, "**", "agent-*.jsonl"), recursive=True):
    users, models, reads, other, handback, last, t0 = [], set(), [], [], None, "", None
    for line in open(f):
        try: r = json.loads(line)
        except Exception: continue
        t0 = t0 or r.get("timestamp"); m = r.get("message") or {}
        if r.get("type") == "user":
            c = m.get("content")
            if isinstance(c, list): c = "".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
            if c: users.append(c)
        elif r.get("type") == "assistant":
            if m.get("model"): models.add(m["model"])
            for x in m.get("content") or []:
                if not isinstance(x, dict): continue
                if x.get("type") == "tool_use":
                    if x["name"] == "SubagentHandback": handback = (x.get("input") or {}).get("message")
                    elif x["name"] == "Read": reads.append(x.get("input") or {})
                    else: other.append(x["name"])
                elif x.get("type") == "text" and x.get("text", "").strip(): last = x["text"]
    if not users or users[0] not in P or not t0 or t0 <= T0: continue
    if not models or not all("haiku" in mm for mm in models): continue
    p = P[users[0]]; resp = handback if (handback or "").strip() else last
    if not (resp or "").strip(): continue                       # aborted transcript
    a = strict_answer(resp); node = canon(a) if a else None
    covered = set()
    for rd in reads:
        if os.path.abspath(rd.get("file_path", "")) == os.path.abspath(p["path"]):
            off = int(rd.get("offset") or 1); covered |= set(range(off, off + int(rd.get("limit") or 2000)))
    rows.append({"id": p["id"], "t0": t0, "transcript": os.path.basename(f), "audit_ok": not other, "node": node,
                 "ideal_hit": node in gold[p["id"]]["ideal"], "coverage": round(len(covered & set(range(1, p["n_lines"] + 1))) / p["n_lines"], 3)})
with open(os.path.join(HERE, "raw8_haiku.jsonl"), "w") as fh:
    for r in sorted(rows, key=lambda r: (r["id"], r["t0"])): fh.write(json.dumps(r) + "\n")
ok = [r for r in rows if r["audit_ok"]]
by = collections.defaultdict(lambda: {"s": [], "c": []})
for r in ok:
    k, lam = re.search(r"item(\d+)", r["id"]).group(1), r["id"][-1]
    by[(k, lam)]["c" if r["id"].startswith("t3c-") else "s"].append(r["ideal_hit"])
units = {u: v for u, v in by.items() if v["s"] and v["c"]}
d = {u: 2 * np.mean(v["c"]) - 2 * np.mean(v["s"]) for u, v in units.items()}
pos, neg = int(sum(x > 0 for x in d.values())), int(sum(x < 0 for x in d.values()))
cnt = collections.Counter(len(v["s"]) + len(v["c"]) for v in units.values())
rate = lambda arm: np.mean([x for v in units.values() for x in v[arm]])
rng = np.random.default_rng(0); keys = list(units); bs = []
for _ in range(5000):
    pick = [keys[i] for i in rng.integers(0, len(keys), len(keys))]
    bs.append(np.mean([x for u in pick for x in units[u]["c"]]) - np.mean([x for u in pick for x in units[u]["s"]]))
S_hit = int(sum(x for v in units.values() for x in v["s"])); S_n = int(sum(len(v["s"]) for v in units.values()))
C_hit = int(sum(x for v in units.values() for x in v["c"])); C_n = int(sum(len(v["c"]) for v in units.values()))
diff = float(rate("c") - rate("s")); lo, hi = float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
out = {"transcripts": len(rows), "audit_fail": len(rows) - len(ok), "invalid": int(sum(r["node"] is None for r in ok)),
       "units": len(units), "transcripts_per_unit": {str(k): v for k, v in cnt.items()},
       "ideal_scattered": f"{S_hit}/{S_n}", "ideal_clustered": f"{C_hit}/{C_n}",
       "CONFIRMATORY_sign_test": {"clustered_better": pos, "scattered_better": neg, "ties": len(d) - pos - neg,
                                  "p_one_sided": round(float(binomtest(pos, pos + neg, .5, alternative="greater").pvalue), 5) if pos + neg else None},
       "expl_diff_and_CI": [round(diff, 3), [round(lo, 3), round(hi, 3)]],
       "partial_reads": int(sum(r["coverage"] < 1 for r in ok))}
json.dump(out, open(os.path.join(HERE, "analysis8_haiku.json"), "w"), indent=1); print(json.dumps(out, indent=1))
