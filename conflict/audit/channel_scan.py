"""Channel audit (added 2026-11-26 after a mock review): what did subject transcripts receive besides the prompt?
Maps each subject transcript to a pilot via its first user turn (matched against every prompts*.json under conflict/), then records
whether the harness attached (a) a git-status snapshot with recent commit messages and (b) the user's auto-memory index, and which
commit headlines were visible. Usage: channel_scan.py <subagents_dir> [<more dirs>...]; writes channel_scan.json and channel_scan.md."""
import glob, json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
P = {}
for f in glob.glob(os.path.join(ROOT, "**", "*prompts*.json"), recursive=True):
    try: d = json.load(open(f))
    except Exception: continue
    if not isinstance(d, list): continue
    pilot = os.path.relpath(f, ROOT).split(os.sep)[0]
    if pilot == "pilot": pilot = "pilot1"
    for x in d:
        if isinstance(x, dict) and isinstance(x.get("prompt"), str): P.setdefault(x["prompt"], pilot)
TERMS = re.compile(r"underconfiden|compress|anonymi|identity|slope|calibrat|editor|name", re.I)
stat = collections.defaultdict(lambda: {"n": 0, "git": 0, "mem": 0, "revealing": 0, "commits": collections.Counter()})
for d in sys.argv[1:]:
    for f in glob.glob(os.path.join(d, "**", "agent-*.jsonl"), recursive=True):
        first, commits, git, mem = None, [], False, False
        for line in open(f):
            try: r = json.loads(line)
            except Exception: continue
            if r.get("type") == "user" and first is None:
                c = (r.get("message") or {}).get("content"); first = c if isinstance(c, str) else ""
            if r.get("type") == "attachment":
                a = r.get("attachment") or {}
                if a.get("type") == "session_context":
                    g = (a.get("context") or {}).get("gitStatus", "") or ""; git = True
                    m = re.search(r"Recent commits:\n(.*)", g, re.S); commits = m.group(1).strip().split("\n")[:5] if m else []
                if a.get("type") == "instructions": mem = True
            if r.get("type") == "assistant": break
        if first not in P: continue
        s = stat[P[first]]; s["n"] += 1; s["git"] += git; s["mem"] += mem
        s["revealing"] += any(TERMS.search(c) for c in commits)
        for c in commits: s["commits"][c[:110]] += 1
out = {k: {"n": v["n"], "with_git_status": v["git"], "with_memory_index": v["mem"], "with_hypothesis_terms_in_commits": v["revealing"],
           "top_commits": v["commits"].most_common(6)} for k, v in sorted(stat.items(), key=lambda kv: (len(kv[0]), kv[0]))}
json.dump(out, open(os.path.join(HERE, "channel_scan.json"), "w"), indent=1)
with open(os.path.join(HERE, "channel_scan.md"), "w") as fh:
    fh.write("| Study | Subject transcripts found | Git status attached | Memory index attached | Commit list contains study terms |\n|---|---|---|---|---|\n")
    for k, v in out.items(): fh.write(f"| {k} | {v['n']} | {v['with_git_status']} | {v['with_memory_index']} | {v['with_hypothesis_terms_in_commits']} |\n")
print(open(os.path.join(HERE, "channel_scan.md")).read())
