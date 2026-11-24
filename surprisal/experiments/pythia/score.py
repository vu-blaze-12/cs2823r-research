"""Score every (item, prefix variant, fill) under Pythia-deduped checkpoints.

For each (size, step): download pytorch_model.bin (fp16) + config at revision step<N> into a scratch directory,
score, write results/raw/<size>_step<N>.jsonl, then delete the weights. The next checkpoint is prefetched in a
background thread while the current one is scored (at most two checkpoints on disk). Already-scored
checkpoints are skipped, so the sweep can be resumed.

Each row: id, pi (paraphrase), fi (0 = true, 1..4 = alts), lp_slot (nats, summed over slot tokens incl. the
final period), lp_prefix, n_slot, tok_lp_slot. Context = <|endoftext|> + prefix; slot = " " + fill.

usage (always through the GPU lock):
  gpulock.py -- python score.py --sizes 410m,1.4b --steps 1000,4000,16000,33000,66000,100000,143000
"""
import argparse, json, os, shutil, sys, threading, time

if "PYTORCH_MPS_HIGH_WATERMARK_RATIO" in os.environ:
    os.environ.setdefault("PYTORCH_MPS_LOW_WATERMARK_RATIO", str(0.9 * float(os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"])))
import torch
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer, GPTNeoXForCausalLM

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "results", "raw")
SCRATCH = os.environ.get("PYTHIA_SCRATCH", os.path.join(HERE, "_ckpt"))
EOT = 0  # <|endoftext|> in the GPT-NeoX tokenizer


def repo(size):
    return f"EleutherAI/pythia-{size}-deduped"


def local_dir(size, step):
    return os.path.join(SCRATCH, f"{size}_step{step}")


# UPSTREAM BUG: for pythia-1b-deduped and pythia-1.4b-deduped, pytorch_model.bin has the SAME sha256 at every
# step<N> revision (it is the final model); only model.safetensors differs per revision. For 160m/410m/2.8b the
# .bin differs per revision (and 2.8b step143000 has no single safetensors file). Verified via HfApi lfs hashes.
WEIGHT_FILE = {"1b": "model.safetensors", "1.4b": "model.safetensors"}


def fetch(size, step):
    d = local_dir(size, step)
    for attempt in range(5):
        try:
            snapshot_download(repo(size), revision=f"step{step}", local_dir=d,
                              allow_patterns=[WEIGHT_FILE.get(size, "pytorch_model.bin"), "config.json"])
            return d
        except Exception as e:
            print(f"[fetch {size} {step}] retry {attempt}: {e!r}", flush=True)
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"download failed {size} {step}")


def build(items, tok):
    seqs = []
    for it in items:
        fills = [it["true"], *it["alts"]]
        for pi, pre in enumerate(it["prefixes"]):
            ptoks = [EOT] + tok.encode(pre)
            for fi, fill in enumerate(fills):
                stoks = tok.encode(" " + fill)
                seqs.append(dict(id=it["id"], pi=pi, fi=fi, toks=ptoks + stoks, start=len(ptoks)))
    return seqs


@torch.inference_mode()
def score(model, seqs, device, bs=32):
    order = sorted(range(len(seqs)), key=lambda i: len(seqs[i]["toks"]))
    for b in range(0, len(order), bs):
        batch = [seqs[i] for i in order[b:b + bs]]
        T = max(len(s["toks"]) for s in batch)
        x = torch.full((len(batch), T), EOT, dtype=torch.long)
        att = torch.zeros((len(batch), T), dtype=torch.long)
        for j, s in enumerate(batch):
            x[j, : len(s["toks"])] = torch.tensor(s["toks"])
            att[j, : len(s["toks"])] = 1
        x, att = x.to(device), att.to(device)
        logits = model(input_ids=x, attention_mask=att).logits.float()
        lp = torch.log_softmax(logits[:, :-1], dim=-1)
        tok_lp = lp.gather(-1, x[:, 1:, None])[..., 0].cpu()
        for j, s in enumerate(batch):
            n, st = len(s["toks"]), s["start"]
            s["lp_slot"] = float(tok_lp[j, st - 1: n - 1].sum())
            s["lp_prefix"] = float(tok_lp[j, : st - 1].sum())
            s["n_slot"] = n - st
            s["tok_lp_slot"] = [round(float(v), 4) for v in tok_lp[j, st - 1: n - 1]]
    return seqs


def upcast_compute(model):
    """fp16 storage, fp32 compute: each transformer layer's parameters are cast to fp32 just before its forward
    and back to fp16 after it; embeddings, final norm and unembedding stay in fp32. Since the checkpoints are
    stored in fp16, this is numerically the same as a full fp32 model, at the memory cost of fp16 (plus one
    layer). Pure fp16 on MPS was measured to add ~0.4 bits mean |error| to dS (see RESULTS.md)."""
    def up(m, *_):
        for p in m.parameters():
            p.data = p.data.float()

    def down(m, *_):
        for p in m.parameters():
            p.data = p.data.half()
    g = model.gpt_neox
    for mod in (g.embed_in, g.final_layer_norm, model.lm_head):
        up(mod)
    for layer in g.layers:
        layer.register_forward_pre_hook(up)
        layer.register_forward_hook(down)
    return model


def run_one(size, step, d, items, tok, device):
    t0 = time.time()
    model = upcast_compute(GPTNeoXForCausalLM.from_pretrained(d, dtype=torch.float16).to(device).eval())
    print(f"[{size} {step}] loaded in {time.time()-t0:.0f}s", flush=True)
    # weight fingerprint: guards against the same weights being served under different revisions
    wfp = round(float(model.gpt_neox.layers[0].mlp.dense_h_to_4h.weight.float().pow(2).sum().cpu()), 4)
    fps = {}
    for f_ in os.listdir(RAW):
        if f_.startswith(f"{size}_step") and f_.endswith(".jsonl") and f_ != f"{size}_step{step}.jsonl":
            with open(os.path.join(RAW, f_)) as fh:
                fps[f_] = json.loads(fh.readline()).get("wfp")
    if wfp in fps.values():
        raise RuntimeError(f"[{size} {step}] weight fingerprint {wfp} equals another checkpoint's: {fps}")
    seqs = score(model, build(items, tok), device)
    if any(s["lp_slot"] != s["lp_slot"] for s in seqs):
        raise RuntimeError("NaN log-probs")
    out = os.path.join(RAW, f"{size}_step{step}.jsonl")
    with open(out + ".tmp", "w") as f:
        for s in seqs:
            s.pop("toks")
            s.update(size=size, step=step, wfp=wfp)
            f.write(json.dumps(s) + "\n")
    os.replace(out + ".tmp", out)
    print(f"[{size} {step}] {len(seqs)} seqs scored in {time.time()-t0:.0f}s -> {out}", flush=True)
    del model
    if device == "mps":
        torch.mps.empty_cache()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", required=True)
    ap.add_argument("--steps", required=True)
    ap.add_argument("--items", default=os.path.join(HERE, "items.jsonl"))
    ap.add_argument("--device", default="mps")
    a = ap.parse_args()
    items = [json.loads(l) for l in open(a.items)]
    tok = AutoTokenizer.from_pretrained("EleutherAI/pythia-160m-deduped")
    os.makedirs(RAW, exist_ok=True)
    os.makedirs(SCRATCH, exist_ok=True)
    jobs = [(sz, int(st)) for sz in a.sizes.split(",") for st in a.steps.split(",")
            if not os.path.exists(os.path.join(RAW, f"{sz}_step{int(st)}.jsonl"))]
    print(f"{len(jobs)} checkpoints to score: {jobs}", flush=True)
    if not jobs:
        return
    pre = {}

    def prefetch(j):
        th = threading.Thread(target=lambda: pre.__setitem__(j, fetch(*j)), daemon=True)
        th.start()
        return th

    th = prefetch(jobs[0])
    for k, j in enumerate(jobs):
        t0 = time.time()
        th.join()
        print(f"[{j[0]} {j[1]}] waited {time.time()-t0:.0f}s for download", flush=True)
        if j not in pre:
            raise RuntimeError(f"no weights for {j}")
        th = prefetch(jobs[k + 1]) if k + 1 < len(jobs) else threading.Thread()
        if k + 1 >= len(jobs):
            th.start()
        try:
            run_one(*j, pre[j], items, tok, a.device)
        finally:
            shutil.rmtree(pre.pop(j), ignore_errors=True)
    th.join()


if __name__ == "__main__":
    main()
