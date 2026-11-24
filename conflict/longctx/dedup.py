"""Dedup rule (PLAN5.md deviation, fixed before outcomes were examined): when a prompt has >1 transcript, keep the
earliest-started COMPLETED one (non-empty response); aborted transcripts only if nothing else exists. Usage: dedup.py <subagents_dir> <raw jsonl>"""
import json, sys, os, glob
sub, raw = sys.argv[1], sys.argv[2]
def t0(name):
    f = glob.glob(os.path.join(sub, "**", name), recursive=True)[0]
    for line in open(f):
        try: r = json.loads(line)
        except Exception: continue
        if r.get("timestamp"): return r["timestamp"]
rows = [json.loads(l) for l in open(raw)]
best = {}
for r in rows:
    r["_t0"] = t0(r["transcript"])
    key = (not (r.get("response") or "").strip(), r["_t0"])   # completed transcripts first, then earliest
    r["_key"] = key
    if r["id"] not in best or key < best[r["id"]]["_key"]: best[r["id"]] = r
dropped = [(r["id"], r["transcript"]) for r in rows if best[r["id"]] is not r]
with open(raw, "w") as fh:
    for r in sorted(best.values(), key=lambda r: r["id"]): r.pop("_t0"); r.pop("_key"); fh.write(json.dumps(r) + "\n")
print(f"kept {len(best)}, dropped {len(dropped)} later duplicates")
