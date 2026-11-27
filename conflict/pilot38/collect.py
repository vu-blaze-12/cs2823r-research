"""Collect Pilot 38 transcripts (PLAN.md); copy of pilot36/collect.py with Opus-only screen. Usage: collect.py <subagents_dir> <stage: closed|editor>. Gold-free.
closed: Sonnet and Opus, prompts_closed.json, 1 sample each. editor: Opus, prompts_editor.json (screened list), 1 sample each.
Clean-channel check as in Pilots 28-35: a transcript counts only if its git-status attachment lists exactly 'checkpoint' commits and a clean
status. Earliest clean, completed transcript after T0 per (model, prompt) is kept."""
import glob, json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = "2026-11-27T08:30:56Z"
ns = {"__file__": os.path.join(HERE, "..", "pilot15", "collect.py")}
exec(open(os.path.join(HERE, "..", "pilot15", "collect.py")).read().split("sub_dir, model = sys.argv[1], sys.argv[2]")[0], ns)
strict_prob = ns["strict_prob"]
ns1 = {}; exec(open(os.path.join(HERE, "..", "pilot", "collect.py")).read().split("sub_dir, prompts_path")[0], ns1)
strict_node = lambda t: (lambda a: ns1["canon"](a) if a else None)(ns1["strict_answer"](t))
stage = sys.argv[2]
if stage == "closed":
    P = {p["prompt"]: p["id"] for p in json.load(open(os.path.join(HERE, "prompts_closed.json")))}; MODELS = ("opus",)
else:
    P = {p["prompt"]: p["id"] for p in json.load(open(os.path.join(HERE, "prompts_editor.json")))}; MODELS = ("opus",)
rows, unclean = [], collections.Counter()
import datetime
T0_EPOCH = datetime.datetime.strptime(T0, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc).timestamp()
for f in glob.glob(os.path.join(sys.argv[1], "**", "agent-*.jsonl"), recursive=True):
    if os.path.getmtime(f) < T0_EPOCH: continue   # speed: a transcript started after T0 was written after T0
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
    real = [x for x in models if x != "<synthetic>"]
    model = next((mo for mo in MODELS if real and all(mo in x for x in real)), None)
    if model is None: continue
    resp = handback if (handback or "").strip() else last
    if not (resp or "").strip(): continue
    clean = bool(commits) and all(c == "checkpoint" for c in commits) and status_clean
    if not clean: unclean[model] += 1; continue
    rows.append({"id": P[users[0]], "model": model, "t0": t0, "transcript": os.path.basename(f), "tools": tools, "audit_ok": not tools,
                 "prob": strict_prob(resp) if stage == "editor" else None, "node": strict_node(resp) if stage == "closed" else None})
by = collections.defaultdict(list)
for r in sorted(rows, key=lambda r: r["t0"]): by[(r["model"], r["id"])].append(r)
inv = {v: k for k, v in P.items()}
for mo in MODELS:
    out = [dict(rs[0], rep=1) for (m_, pid), rs in by.items() if m_ == mo]
    with open(os.path.join(HERE, f"raw_{stage}_{mo}.jsonl"), "w") as fh:
        for r in sorted(out, key=lambda r: r["id"]): fh.write(json.dumps(r) + "\n")
    need = [pid for pid in P.values() if (mo, pid) not in by]
    json.dump([{"id": f"{pid}#resume{i}", "prompt": inv[pid]} for i, pid in enumerate(need)], open(os.path.join(HERE, f"todo_resume_{stage}_{mo}.json"), "w"), indent=1, ensure_ascii=False)
    bad = "node" if stage == "closed" else "prob"
    print(stage, mo, "kept", len(out), "of", len(P), "| still needed", len(need), "| unclean excluded", unclean[mo],
          "| audit fails", sum(not r["audit_ok"] for r in out), "| parse fails", sum(r[bad] is None for r in out))
