"""Collect pilot-1 subject responses from Agent-tool transcripts (gold-free; does not read gold.json).

Usage: .venv/bin/python -I pilot/collect.py <session_subagents_dir> pilot/prompts.json pilot/raw_responses.jsonl
A transcript belongs to prompt X iff its first user turn equals X's prompt byte for byte.
Response = the subject's final output (its SubagentHandback message); the last visible text block is kept as `visible`.
Audit fields: model ids, non-handback tool calls, number of transcripts per prompt.
"""
import glob, json, os, re, sys, collections

ANS = re.compile(r"^\**\s*ANSWER:\s*(.+?)\s*\**$")


def strict_answer(text):
    lines = [l for l in text.rstrip().split("\n") if l.strip() and not re.match(r"^[\s`*_\-=~#>]*$", l)]
    if not lines:
        return None
    m = ANS.match(lines[-1].strip().strip("`").strip())
    return m.group(1).strip().strip("*_`").strip() if m else None


def canon(a):
    """Map a parsed answer to a node name in pilot/items.py, or None (PARSE_FAIL)."""
    s = a.strip().rstrip(".").strip()
    if re.fullmatch(r"(?i)abstain", s): return "ABSTAIN"
    if re.fullmatch(r"1[6-9]\d\d", s): return s
    if re.fullmatch(r"1[6-9]\d0s", s): return s
    m = re.fullmatch(r"(?i)(1[6-9])00s\s+century", s)
    if m: return f"{m.group(1)}00s century"
    return None


sub_dir, prompts_path, out_path = sys.argv[1:4]
MODEL = sys.argv[4] if len(sys.argv) > 4 else "sonnet"  # substring that the transcript's model id must contain
prompts = {p["prompt"]: p["id"] for p in json.load(open(prompts_path))}
rows = []
for f in glob.glob(os.path.join(sub_dir, "**", "agent-*.jsonl"), recursive=True):
    users, models, tools, handback, last_text = [], set(), [], None, ""
    for line in open(f):
        try:
            r = json.loads(line)
        except Exception:
            continue
        m = r.get("message") or {}
        if r.get("type") == "user":
            c = m.get("content")
            if isinstance(c, list):
                c = "".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
            if c:
                users.append(c)
        elif r.get("type") == "assistant":
            if m.get("model"): models.add(m["model"])
            for x in m.get("content") or []:
                if not isinstance(x, dict): continue
                if x.get("type") == "tool_use":
                    if x.get("name") == "SubagentHandback":
                        handback = (x.get("input") or {}).get("message")
                    else:
                        tools.append(x.get("name"))
                elif x.get("type") == "text" and x.get("text", "").strip():
                    last_text = x["text"]
    if not users or users[0] not in prompts:
        continue
    if models and not all(MODEL in mm for mm in models):
        continue  # another model's run of the same prompt
    # Deviation from PLAN.md (documented there): the subject's final output is its SubagentHandback message, which is
    # the last assistant output in 60/60 transcripts; the visible text is kept as `visible` and parsed separately.
    resp = handback if (handback or "").strip() else last_text
    parsed = strict_answer(resp)
    vis = strict_answer(last_text)
    rows.append({"id": prompts[users[0]], "transcript": os.path.basename(f), "models": sorted(models), "tool_calls": tools,
                 "response": resp, "visible": last_text, "visible_parsed": vis, "handback": handback, "parsed": parsed, "node": canon(parsed) if parsed else None,
                 "audit_ok": (not tools) and all(MODEL in mm for mm in models) and bool(models)})
json.dump  # noqa
with open(out_path, "w") as fh:
    for r in sorted(rows, key=lambda r: r["id"]):
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
cnt = collections.Counter(r["id"] for r in rows)
print(f"{len(rows)} transcripts matched; {len(cnt)}/{len(prompts)} prompts covered; duplicates: {[k for k, v in cnt.items() if v > 1]}")
print("audit failures:", [(r["id"], r["models"], r["tool_calls"]) for r in rows if not r["audit_ok"]])
print("parse failures:", [(r["id"], r["parsed"]) for r in rows if r["node"] is None])
