"""Collect Pilot 19 responses. Usage: collect.py <subagents_dir> <model> <stage: closed|editor>. Gold-free.
Duplicates: the earliest COMPLETED transcript (non-empty response) is kept."""
import glob, json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "..", "pilot", "collect.py")).read()
ns = {}; exec(src.split("sub_dir, prompts_path")[0], ns)
strict_answer, canon = ns["strict_answer"], ns["canon"]
PROB = re.compile(r"^\**\s*PROB:\s*\**\s*([0-9]*\.?[0-9]+)\s*(%?)\s*\**$")


def strict_prob(text):
    lines = [l for l in (text or "").rstrip().split("\n") if l.strip() and not re.match(r"^[\s`*_\-=~#>]*$", l)]
    if not lines: return None
    m = PROB.match(lines[-1].strip().strip("`").strip())
    if not m: return None
    v = float(m.group(1)) / (100 if m.group(2) else 1)
    return v if 0 <= v <= 1 else None


sub_dir, model, stage = sys.argv[1], sys.argv[2], sys.argv[3]
P = {p["prompt"]: p["id"] for p in json.load(open(os.path.join(HERE, "prompts_closed.json" if stage == "closed" else "prompts_editor_all.json")))}
rows = []
for f in glob.glob(os.path.join(sub_dir, "**", "agent-*.jsonl"), recursive=True):
    users, models, tools, handback, last, t0 = [], set(), [], None, "", None
    for line in open(f):
        try: r = json.loads(line)
        except Exception: continue
        m = r.get("message") or {}; t0 = t0 or r.get("timestamp")
        if r.get("type") == "user":
            c = m.get("content")
            if isinstance(c, list): c = "".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
            if c: users.append(c)
        elif r.get("type") == "assistant":
            if m.get("model"): models.add(m["model"])
            for x in m.get("content") or []:
                if not isinstance(x, dict): continue
                if x.get("type") == "tool_use":
                    if x.get("name") == "SubagentHandback": handback = (x.get("input") or {}).get("message")
                    else: tools.append(x.get("name"))
                elif x.get("type") == "text" and x.get("text", "").strip(): last = x["text"]
    if not users or users[0] not in P: continue
    if not models or not all(model in mm for mm in models): continue
    pid = P[users[0]]
    resp = handback if (handback or "").strip() else last
    if not (resp or "").strip(): continue                       # aborted transcript: not completed
    if stage == "closed": a_ = strict_answer(resp); node = canon(a_) if a_ else None; val = None
    else: val = strict_prob(resp); node = None
    rows.append({"id": pid, "t0": t0, "transcript": os.path.basename(f), "models": sorted(models), "tools": tools, "audit_ok": not tools,
                 "node": node, "prob": val, "response": resp})
c0 = collections.Counter(r["id"] for r in rows)
print("duplicates before dedup:", sum(v - 1 for v in c0.values()))
keep = {}
for r in sorted(rows, key=lambda r: r["t0"] or ""): keep.setdefault(r["id"], r)
rows = list(keep.values())
with open(os.path.join(HERE, f"raw_{stage}_{model}.jsonl"), "w") as fh:
    for r in sorted(rows, key=lambda r: r["id"]): fh.write(json.dumps(r, ensure_ascii=False) + "\n")
c = collections.Counter(r["id"] for r in rows)
print(f"{len(rows)} matched; {len(c)}/{len(P)} prompts; dup {[k for k, v in c.items() if v > 1]}")
print("audit fails:", [(r["id"], r["tools"]) for r in rows if not r["audit_ok"]])
print("parse fails:", [r["id"] for r in rows if r["prob"] is None and r["node"] is None])
