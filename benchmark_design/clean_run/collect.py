"""Collect clean-run subject responses from Agent-tool subagent transcripts (gold-free).

Usage: python3 -I collect.py <session_subagents_dir> <prompts.json> <out_jsonl>
A transcript belongs to cell X iff its first user turn equals X's prompt byte for byte.
"""
import glob, json, os, re, sys, collections

MD_ONLY = re.compile(r"^[\s`*_\-=~#>]*$")
def strict_final(text):  # identical rule to pilot_eval/scripts/extract.py
    lines = [l for l in text.rstrip().split("\n") if l.strip() and not MD_ONLY.match(l)]
    if not lines:
        return None
    last = lines[-1].strip().strip("*_`").strip()
    if not last.startswith("FINAL:"):
        return None
    return last[len("FINAL:"):].strip().strip("*_`").strip()

sub_dir, prompts_path, out_path = sys.argv[1:4]
cells = json.load(open(prompts_path))["cells"]
by_prompt = {v["prompt"]: k for k, v in cells.items()}
rows, unmatched_with_cell_text = [], 0
for f in glob.glob(os.path.join(sub_dir, "**", "agent-*.jsonl"), recursive=True):
    if "/workflows/" in f:
        continue
    users, models, tools, handback, last_text, first_ts, stop = [], set(), [], None, "", None, None
    for line in open(f):
        try:
            r = json.loads(line)
        except Exception:
            continue
        first_ts = first_ts or r.get("timestamp")
        m = r.get("message") or {}
        if r.get("type") == "user":
            c = m.get("content")
            if isinstance(c, list):
                c = "".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
            if c:
                users.append(c)
        elif r.get("type") == "assistant":
            if m.get("model"): models.add(m["model"])
            stop = m.get("stop_reason") or stop
            for x in m.get("content") or []:
                if not isinstance(x, dict): continue
                if x.get("type") == "tool_use":
                    if x.get("name") == "SubagentHandback":
                        handback = (x.get("input") or {}).get("message")
                    else:
                        tools.append(x.get("name"))
                elif x.get("type") == "text" and x.get("text", "").strip():
                    last_text = x["text"]
    if not users:
        continue
    cell = by_prompt.get(users[0])
    if cell is None:
        if any(users[0].strip() == p.strip() for p in by_prompt):
            unmatched_with_cell_text += 1
        continue
    # The subject's answer as written is its last visible text block (what the workflow channel records as the
    # response). SubagentHandback is a harness-required second delivery, sometimes re-summarised; kept for comparison.
    response = last_text if last_text.strip() else (handback or "")
    relay = any("[Workflow harness" in u for u in users)
    rows.append({"cell": cell, "item": cells[cell]["item"], "protocol": cells[cell]["protocol"],
                 "agent_id": os.path.basename(f)[6:-6], "started": first_ts, "models": sorted(models),
                 "non_handback_tool_uses": tools, "relay_or_frame": relay, "stop_reason": stop,
                 "response": response, "handback_message": handback, "final_strict": strict_final(response or ""),
                 "handback_final_strict": strict_final(handback or ""), "response_source": "visible_text" if last_text.strip() else "handback",
                 "parse_status": "OK" if strict_final(response or "") is not None else "PARSE_FAIL"})
rows.sort(key=lambda r: (r["cell"], r["started"] or ""))
n = collections.Counter()
for r in rows:
    n[r["cell"]] += 1; r["sample"] = n[r["cell"]]
with open(out_path, "w") as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
audit = collections.Counter()
for r in rows:
    audit["subjects"] += 1
    audit["model_not_sonnet55"] += r["models"] != ["claude-sonnet-5-5"]
    audit["used_tools"] += bool(r["non_handback_tool_uses"])
    audit["relay_or_frame"] += r["relay_or_frame"]
    audit["parse_fail"] += r["parse_status"] != "OK"
    audit["no_response"] += not r["response"]
both = [r for r in rows if r["final_strict"] is not None and r["handback_final_strict"] is not None]
audit["handback_parse_fail"] = sum(r["handback_final_strict"] is None for r in rows)
audit["visible_vs_handback_FINAL_disagree"] = sum(r["final_strict"].strip().rstrip(".").lower() != r["handback_final_strict"].strip().rstrip(".").lower() for r in both)
audit["response_from_handback_fallback"] = sum(r["response_source"] == "handback" for r in rows)
print("audit:", dict(audit), "| near-miss prompts (whitespace-only diff):", unmatched_with_cell_text)
print("per-cell counts:", {c: n.get(c, 0) for c in cells})
