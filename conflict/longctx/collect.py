"""Collect long-context transcripts: match by exact first turn; audit tool use (Read of the named file only) and coverage."""
import glob, json, os, re, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pilot"))
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "..", "pilot", "collect.py")).read()
ns = {}; exec(src.split("sub_dir, prompts_path")[0], ns)  # strict_answer, canon
strict_answer, canon = ns["strict_answer"], ns["canon"]
sub_dir, model = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "haiku")
TIER = sys.argv[3] if len(sys.argv) > 3 else ""          # "" for tier 1, "2" for tier 2
P = {p["prompt"]: p for p in json.load(open(os.path.join(HERE, f"prompts{TIER}.json")))}
rows = []
for f in glob.glob(os.path.join(sub_dir, "**", "agent-*.jsonl"), recursive=True):
    users, models, reads, other, handback, last = [], set(), [], [], None, ""
    for line in open(f):
        try: r = json.loads(line)
        except Exception: continue
        m = r.get("message") or {}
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
    if not users or users[0] not in P: continue
    if models and not all(model in mm for mm in models): continue
    p = P[users[0]]
    covered = set()
    wrong_file = False
    for rd in reads:
        if os.path.abspath(rd.get("file_path", "")) != os.path.abspath(p["path"]): wrong_file = True; continue
        off = int(rd.get("offset") or 1); lim = int(rd.get("limit") or 2000)
        covered |= set(range(max(1, off), off + lim))
    coverage = len(covered & set(range(1, p["n_lines"] + 1))) / p["n_lines"]
    resp = handback if (handback or "").strip() else last
    parsed = strict_answer(resp)
    rows.append({"id": p["id"], "transcript": os.path.basename(f), "models": sorted(models), "n_reads": len(reads), "other_tools": other,
                 "wrong_file": wrong_file, "coverage": round(coverage, 4), "parsed": parsed, "node": canon(parsed) if parsed else None,
                 "audit_ok": bool(models) and not other and not wrong_file, "response": resp})
with open(os.path.join(HERE, f"raw{TIER}_{model}.jsonl"), "w") as fh:
    for r in sorted(rows, key=lambda r: r["id"]): fh.write(json.dumps(r) + "\n")
c = collections.Counter(r["id"] for r in rows)
print(f"{len(rows)} matched; {len(c)}/{len(P)} prompts; dup {[k for k, v in c.items() if v > 1]}")
print("audit fails:", [(r["id"], r["other_tools"], r["wrong_file"]) for r in rows if not r["audit_ok"] and r["models"]])
print("incomplete coverage:", [(r["id"], r["coverage"]) for r in rows if r["coverage"] < 1 and r["models"]])
print("parse fails:", [r["id"] for r in rows if r["node"] is None and r["models"]])
