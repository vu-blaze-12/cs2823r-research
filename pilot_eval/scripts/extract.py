#!/usr/bin/env python3
"""Extract verbatim subject responses + audit metadata from a Claude Code workflow run.

Usage: python3 -I extract.py <workflow_transcript_dir> <out_jsonl>

Contains no gold. For every subject agent it records:
  - the exact prompt the subject received (harness frame removed, indentation undone)
  - the verbatim response (the workflow journal's return value)
  - model id(s) actually used, tool_use count, stop_reason, output tokens
  - the strict FINAL parse (pre-registered before any responses were read):
      the last non-empty line, ignoring lines made only of markdown fence/rule
      characters, must start with "FINAL:" (case-sensitive) after stripping
      surrounding markdown emphasis; otherwise PARSE_FAIL.
  - a lenient parse (last line containing "final:" in any case, anywhere), for information only.
"""
import glob
import json
import os
import re
import sys

RUN_DIR, OUT = sys.argv[1], sys.argv[2]
CELL_ORDER = ["P1", "P2", "P3T2", "P3T3", "P3T4"]
FRAME_SPLIT = "The computed task text follows:\n"
MD_ONLY = re.compile(r"^[\s`*_\-=~#>]*$")


def unframe(content):
    head, sep, body = content.partition(FRAME_SPLIT)
    if not sep:
        return None
    return "\n".join(l[2:] if l.startswith("  ") else l for l in body.split("\n"))


def strict_final(text):
    lines = [l for l in text.rstrip().split("\n") if l.strip() and not MD_ONLY.match(l)]
    if not lines:
        return None
    last = lines[-1].strip().strip("*_`").strip()
    if not last.startswith("FINAL:"):
        return None
    return last[len("FINAL:"):].strip().strip("*_`").strip()


def lenient_final(text):
    hits = [l for l in text.split("\n") if "final:" in l.lower()]
    if not hits:
        return None
    l = hits[-1]
    i = l.lower().rindex("final:")
    return l[i + len("final:"):].strip().strip("*_`").strip()


journal = [json.loads(l) for l in open(os.path.join(RUN_DIR, "journal.jsonl"))]
started = {r["agentId"]: r for r in journal if r.get("type") == "started"}
results = {r["agentId"]: r.get("result") for r in journal if r.get("type") == "result"}

rows = []
for aid, st in started.items():
    label = st["label"]
    cell, s = label.rsplit("-s", 1)
    item, _, protocol = cell.partition("-")
    prompt, models, tool_uses, stop, out_tok, last_text = None, [], 0, None, 0, None
    tpath = os.path.join(RUN_DIR, f"agent-{aid}.jsonl")
    for line in open(tpath):
        rec = json.loads(line)
        msg = rec.get("message") or {}
        if rec.get("type") == "user" and prompt is None and isinstance(msg.get("content"), str):
            prompt = unframe(msg["content"])
        elif rec.get("type") == "assistant":
            models.append(msg.get("model"))
            stop = msg.get("stop_reason") or stop
            out_tok += (msg.get("usage") or {}).get("output_tokens", 0) or 0
            blocks = msg.get("content") or []
            tool_uses += sum(1 for b in blocks if b.get("type") in ("tool_use", "server_tool_use"))
            texts = [b.get("text", "") for b in blocks if b.get("type") == "text"]
            if texts:
                last_text = "".join(texts)
    resp = results.get(aid)
    sf = strict_final(resp) if isinstance(resp, str) else None
    rows.append({
        "item": item, "protocol": protocol, "cell": cell, "sample": int(s), "agent_id": aid,
        "models": sorted(set(m for m in models if m)), "tool_uses": tool_uses, "stop_reason": stop,
        "output_tokens": out_tok, "agent_returned": resp is not None,
        "journal_matches_transcript": (resp == last_text) if resp is not None else None,
        "prompt": prompt, "response": resp,
        "final_strict": sf, "parse_status": "OK" if sf is not None else "PARSE_FAIL",
        "final_lenient": lenient_final(resp) if isinstance(resp, str) else None,
    })

rows.sort(key=lambda r: (r["item"], CELL_ORDER.index(r["protocol"]) if r["protocol"] in CELL_ORDER else 99, r["sample"]))
with open(OUT, "w") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"agents started={len(started)} returned={sum(r['agent_returned'] for r in rows)} "
      f"tool_uses_total={sum(r['tool_uses'] for r in rows)} "
      f"models={sorted(set(m for r in rows for m in r['models']))} "
      f"journal!=transcript={sum(1 for r in rows if r['journal_matches_transcript'] is False)} "
      f"parse_fail={sum(r['parse_status'] == 'PARSE_FAIL' for r in rows)}")
