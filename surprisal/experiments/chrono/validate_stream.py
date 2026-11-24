"""Check that a stream_fetch.py bf16 safetensors copy reproduces the scores of the original fp32 .bin path.
usage: python validate_stream.py WEIGHTS.safetensors YEAR   (compares against results/raw/v<YEAR>.jsonl)
"""
import json, os, sys
import numpy as np, tiktoken
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score  # sets MPS watermark env before torch import
from chrono_model import load_chrono

HERE = os.path.dirname(os.path.abspath(__file__))
path, year = sys.argv[1], sys.argv[2]
items = [json.loads(l) for l in open(os.path.join(HERE, "items.jsonl"))]
model = load_chrono(path, "mps")
seqs = score.score(model, score.build(items, tiktoken.get_encoding("gpt2")), "mps")
new = {(s["id"], s["pi"], s["fi"]): s["lp_slot"] for s in seqs}
old = {(r["id"], r["pi"], r["fi"]): r["lp_slot"] for r in map(json.loads, open(os.path.join(HERE, "results", "raw", f"v{year}.jsonl")))}
d = np.array([new[k] - old[k] for k in old])
res = dict(n=len(d), max_abs_diff=float(np.abs(d).max()), mean_abs_diff=float(np.abs(d).mean()))
print(json.dumps(res))
json.dump(res, open(os.path.join(HERE, "results", f"stream_validation_{year}.json"), "w"))
