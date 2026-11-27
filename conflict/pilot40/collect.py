"""Pilot 40 collector (Opus and Sonnet on the same prompts): copy of pilot37/collect.py (itself pilot30's) with Pilot 39 prompts; skips files written before T0. Collect Pilot 30 transcripts (PLAN.md). Clean-channel check: a transcript counts only if its git-status attachment lists
exactly 'checkpoint' commits (and a clean status). Replicates assigned per (model, prompt) by start order among clean,
audited transcripts started after T0. Gold-free. Usage: collect.py <subagents_dir>"""
import glob, json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = "2026-11-27T13:06:14Z"
ns = {"__file__": os.path.join(HERE, "..", "pilot15", "collect.py")}
exec(open(os.path.join(HERE, "..", "pilot15", "collect.py")).read().split("sub_dir, model = sys.argv[1], sys.argv[2]")[0], ns)
strict_prob = ns["strict_prob"]
ns1 = {}; exec(open(os.path.join(HERE, "..", "pilot", "collect.py")).read().split("sub_dir, prompts_path")[0], ns1)
strict_node = lambda t: (lambda a: ns1["canon"](a) if a else None)(ns1["strict_answer"](t))
PA = {p["prompt"]: p["id"] for p in json.load(open(os.path.join(HERE, "prompts.json")))}
P = dict(PA)
ARM = {"opus": set(PA.values()), "sonnet": set(PA.values())}
NEED = {"opus": 1, "sonnet": 1}
import datetime
T0_EPOCH = datetime.datetime.strptime(T0, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc).timestamp()
rows, unclean = [], collections.Counter()
for f in glob.glob(os.path.join(sys.argv[1], "**", "agent-*.jsonl"), recursive=True):
    if os.path.getmtime(f) < T0_EPOCH: continue
    users, models, tools, handback, last, t0, commits, status_clean = [], set(), [], None, "", None, None, False
    for line in open(f):
        try: r = json.loads(line)
        except Exception: continue
        m = r.get("message") or {}; t0 = t0 or r.get("timestamp")
        if r.get("type") == "attachment" and (r.get("attachment") or {}).get("type") == "session_context":
            g = (r["attachment"].get("context") or {}).get("gitStatus", "") or ""
            mm = re.search(r"Recent commits:\n(.*)", g, re.S); commits = [c.split(" ", 1)[-1] for c in mm.group(1).strip().split("\n")] if mm else []
            status_clean = "Status:\n(clean)" in g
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
    model = "opus" if models and all("opus" in x for x in models) else "sonnet" if models and all("sonnet" in x for x in models) else None
    if model is None: continue
    resp = handback if (handback or "").strip() else last
    if not (resp or "").strip(): continue
    if P[users[0]] not in ARM.get(model, set()): continue
    clean = bool(commits) and all(c == "checkpoint" for c in commits) and status_clean
    if not clean: unclean[model] += 1; continue
    rows.append({"id": P[users[0]], "model": model, "t0": t0, "transcript": os.path.basename(f), "tools": tools, "audit_ok": not tools, "prob": strict_prob(resp), "node": strict_node(resp)})
by = collections.defaultdict(list)
for r in sorted(rows, key=lambda r: r["t0"]): by[(r["model"], r["id"])].append(r)
out = [dict(r, rep=k + 1) for (mo, pid), rs in by.items() for k, r in enumerate(rs[:NEED[mo]])]
with open(os.path.join(HERE, "raw.jsonl"), "w") as fh:
    for r in sorted(out, key=lambda r: (r["model"], r["id"], r["rep"])): fh.write(json.dumps(r) + "\n")
inv = {v: k for k, v in P.items()}
for mo in NEED:
    need = [pid for pid in ARM[mo] for _ in range(NEED[mo] - len(by.get((mo, pid), [])[:NEED[mo]]))]
    json.dump([{"id": f"{pid}#resume{i}", "prompt": inv[pid]} for i, pid in enumerate(need)], open(os.path.join(HERE, f"todo_resume_{mo}.json"), "w"), indent=1, ensure_ascii=False)
    print(mo, "kept", sum(1 for r in out if r["model"] == mo), "of", NEED[mo] * len(ARM[mo]), "| still needed", len(need), "| unclean excluded", unclean[mo],
          "| audit fails", sum(1 for r in out if r["model"] == mo and not r["audit_ok"]), "| parse fails", sum(1 for r in out if r["model"] == mo and r["prob"] is None))
