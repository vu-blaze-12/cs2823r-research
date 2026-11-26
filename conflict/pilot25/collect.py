"""Collect Pilot 25 transcripts (PLAN.md): Sonnet, Pilot 19 named + Pilot 20 anonymised editor prompts, started after T0.
One sample per prompt (earliest completed transcript); extras dropped. Gold-free.
Usage: collect.py <subagents_dir>"""
import glob, json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = "2026-11-26T06:51:01Z"
ns = {"__file__": os.path.join(HERE, "..", "pilot15", "collect.py")}; exec(open(os.path.join(HERE, "..", "pilot15", "collect.py")).read().split("sub_dir, model = sys.argv[1], sys.argv[2]")[0], ns)
strict_prob = ns["strict_prob"]
P = {p["prompt"]: p["id"] for p in json.load(open(os.path.join(HERE, "..", "pilot19", "prompts_editor.json")))}
P.update({p["prompt"]: p["id"] for p in json.load(open(os.path.join(HERE, "..", "pilot20", "prompts.json"))) if p["id"].endswith("-anon")})
rows = []
for f in glob.glob(os.path.join(sys.argv[1], "**", "agent-*.jsonl"), recursive=True):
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
    if not users or users[0] not in P or not t0 or t0 <= T0: continue
    if not models or not all("sonnet" in mm for mm in models): continue
    resp = handback if (handback or "").strip() else last
    if not (resp or "").strip(): continue
    rows.append({"id": P[users[0]], "t0": t0, "transcript": os.path.basename(f), "tools": tools, "audit_ok": not tools, "prob": strict_prob(resp)})
by = collections.defaultdict(list)
for r in sorted(rows, key=lambda r: r["t0"]): by[r["id"]].append(r)
out = []
for pid, rs in by.items():
    for k, r in enumerate(rs[:1]): out.append(dict(r, rep=k + 1))
with open(os.path.join(HERE, "raw_sonnet.jsonl"), "w") as fh:
    for r in sorted(out, key=lambda r: (r["id"], r["rep"])): fh.write(json.dumps(r) + "\n")
cnt = collections.Counter(len(v[:1]) for v in by.values())
print("prompts with 0..3 replicates:", {k: cnt.get(k, 0) for k in range(2)}, "| missing prompts:", len(P) - len(by), "| total kept", len(out), "| audit fails", sum(not r["audit_ok"] for r in out))
need = []
for pid in P.values():
    have = len(by.get(pid, [])[:1])
    need += [pid] * (1 - have)
inv = {v: k for k, v in P.items()}
json.dump([{"id": f"{pid}#resume{i}", "prompt": inv[pid]} for i, pid in enumerate(need)], open(os.path.join(HERE, "todo_resume.json"), "w"), indent=1, ensure_ascii=False)
print("still needed:", len(need))
