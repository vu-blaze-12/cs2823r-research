"""Pack the project's bulk data into one archive so the repository tree holds only code, pre-registrations, results,
notes and the paper. Nothing is deleted: `data/conflict_data.tar.xz` holds every packed file at its original path, and
`bash data/unpack.sh` restores them, after which every script runs unchanged.

Packed (data, not results):
  - model responses: every *.jsonl (raw transcripts' parsed answers, per pilot);
  - stimuli and gold: prompts*.json, gold*.json, design.json, items*.json;
  - Wikidata / authority-file pulls: natural/**/conflicts.json, raw.json, raw_wikidata.json, detail_rows.json, cand.json,
    ids.json, shard_log.json, everything under a raw/ directory, and natural/**/*.log query logs.
Kept as files: all code (*.py, *.sh, *.rq), every PLAN.md / README / notes, all analysis*.json and other result files,
the paper and figures. Usage: python3 audit/pack_data.py   (run from conflict/)."""
import os, re, subprocess, tarfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
files = subprocess.run(["git", "ls-files", "."], capture_output=True, text=True).stdout.split()
NAMES = re.compile(r"^(prompts|gold|design|items)[^/]*\.json$|^(conflicts|raw|raw_wikidata|detail_rows|cand|ids|shard_log)\.json$")
def packed(f):
    b = os.path.basename(f)
    return (f.endswith(".jsonl") or bool(NAMES.match(b)) or "/raw/" in f
            or (f.startswith("natural/") and f.endswith(".log")))
sel = sorted(f for f in files if packed(f) and os.path.exists(f))
os.makedirs("data", exist_ok=True)
with tarfile.open("data/conflict_data.tar.xz", "w:xz") as t:
    for f in sel: t.add(f)
open("data/MANIFEST.txt", "w").write("\n".join(sel) + "\n")
mb = sum(os.path.getsize(f) for f in sel) / 1e6
print(len(sel), "files packed,", round(mb, 1), "MB raw ->", round(os.path.getsize("data/conflict_data.tar.xz") / 1e6, 1), "MB archive")
