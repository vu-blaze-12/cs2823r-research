"""E8 contrast with a modern (leaky) model: Qwen2.5-1.5B-Instruct (MLX, used as a raw LM, no chat template).

Same items, same slot scoring, same dateline header "The following was written in the year {y}.\\n\\n"
for y in 1999..2024, plus the no-header condition. Output rows match score.py so analyze.py can reuse them:
results/raw/q2024.jsonl (cond = 'none' or the prompted year).
"""
import json, os, time
import mlx.core as mx
from mlx_lm import load

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT_TEMPLATE = "The following was written in the year {y}.\n\n"
MODEL = "mlx-community/Qwen2.5-1.5B-Instruct-bf16"


def main():
    items = [json.loads(l) for l in open(os.path.join(HERE, "items.jsonl"))]
    mx.set_memory_limit(int(float(os.environ.get("GPU_MEM_GB", "6")) * 2**30))
    model, tok = load(MODEL)
    pad = tok.eos_token_id
    conds = [("none", "")] + [(str(y), PROMPT_TEMPLATE.format(y=y)) for y in range(1999, 2025)]
    out = os.path.join(HERE, "results", "raw", "q2024.jsonl")
    t0 = time.time()
    with open(out + ".tmp", "w") as f:
        for cond, header in conds:
            seqs = []
            for it in items:
                for pi, pre in enumerate(it["prefixes"]):
                    p = tok.encode(header + pre, add_special_tokens=False)
                    for fi, fill in enumerate([it["true"], *it["alts"]]):
                        s = tok.encode(" " + fill, add_special_tokens=False)
                        seqs.append(dict(id=it["id"], pi=pi, fi=fi, toks=p + s, start=len(p)))
            seqs.sort(key=lambda s: len(s["toks"]))
            for b in range(0, len(seqs), 32):
                batch = seqs[b:b + 32]
                T = max(len(s["toks"]) for s in batch)
                x = mx.array([s["toks"] + [pad] * (T - len(s["toks"])) for s in batch])
                logits = model(x).astype(mx.float32)
                lp = logits[:, :-1] - mx.logsumexp(logits[:, :-1], axis=-1, keepdims=True)
                tlp = mx.take_along_axis(lp, x[:, 1:, None], axis=-1)[..., 0]
                tlp = tlp.tolist()
                for j, s in enumerate(batch):
                    n, st = len(s["toks"]), s["start"]
                    s["lp_slot"] = float(sum(tlp[j][st - 1:n - 1]))
                    s["lp_prefix"] = float(sum(tlp[j][:st - 1]))
                    s["n_slot"] = n - st
            for s in seqs:
                s.pop("toks")
                s.update(year=2024, cond=cond)
                f.write(json.dumps(s) + "\n")
            print(f"cond {cond} done t={time.time() - t0:.0f}s", flush=True)
    os.replace(out + ".tmp", out)


if __name__ == "__main__":
    main()
