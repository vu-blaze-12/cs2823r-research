"""Zero-disk sweep driver (used once free disk fell below the coordinator's 20 GB floor).
Each vintage = one gpulock-wrapped job that streams the HF checkpoint straight into MPS memory
(stream_fetch.stream_state_dict, validated bit-exact against the .bin path) and scores it.
Then the Qwen prompted-cutoff run. usage: python pipeline_stream.py 2006 2007 ...
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PY = os.path.join(ROOT, ".venv", "bin", "python")
LOCK = [PY, os.path.join(ROOT, "gpulock.py"), "--"]
RAW = os.path.join(HERE, "results", "raw")
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)
for y in sys.argv[1:]:
    for attempt in range(2):
        if os.path.exists(os.path.join(RAW, f"v{y}.jsonl")):
            break
        rc = subprocess.call(LOCK + [PY, os.path.join(HERE, "score.py"), "--weights", f"hf-stream:{y}", "--year", y], cwd=HERE)
        log(f"[stream-score] {y} rc={rc}")
log("VINTAGES DONE; missing:", [y for y in sys.argv[1:] if not os.path.exists(os.path.join(RAW, f"v{y}.jsonl"))])
if not os.path.exists(os.path.join(RAW, "q2024.jsonl")):
    rc = subprocess.call(LOCK + [PY, os.path.join(HERE, "score_qwen_prompted.py")], cwd=HERE)
    log("[qwen] rc", rc)
log("ALL DONE")
