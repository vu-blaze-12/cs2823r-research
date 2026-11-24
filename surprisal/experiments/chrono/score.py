"""Score every (item, prefix variant, fill) under one ChronoGPT vintage.

Writes one row per sequence to results/raw/<tag>.jsonl with the summed log-prob (nats) of the slot
tokens and of the prefix tokens. Optional --prompt_years runs the E8 "prompted cutoff" condition:
the context is prefixed by a dateline header for each requested year.

usage: python score.py --weights weights/chrono-gpt-v1-2012.bin --year 2012
       python score.py --weights weights/chrono-gpt-v1-2024.bin --year 2024 --prompt_years 1999-2024
Plain condition -> results/raw/v<year>.jsonl ; prompted conditions -> results/raw/p<year>.jsonl
"""
import argparse, json, os, sys, time

# gpulock.py exports PYTORCH_MPS_HIGH_WATERMARK_RATIO (e.g. 0.45) as an OOM guard; torch requires
# low <= high and its default low ratio is 1.4, so set a compatible low watermark before importing torch.
if "PYTORCH_MPS_HIGH_WATERMARK_RATIO" in os.environ:
    os.environ.setdefault("PYTORCH_MPS_LOW_WATERMARK_RATIO", str(0.9 * float(os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"])))
import torch, tiktoken

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chrono_model import load_chrono

HERE = os.path.dirname(os.path.abspath(__file__))
EOT = 50256
PROMPT_TEMPLATE = "The following was written in the year {y}.\n\n"


def build(items, enc, header=""):
    seqs = []
    for it in items:
        fills = [it["true"], *it["alts"]]
        for pi, pre in enumerate(it["prefixes"]):
            ptoks = [EOT] + enc.encode(header + pre)
            for fi, fill in enumerate(fills):
                stoks = enc.encode(" " + fill)
                seqs.append(dict(id=it["id"], pi=pi, fi=fi, toks=ptoks + stoks, start=len(ptoks)))
    return seqs


@torch.inference_mode()
def score(model, seqs, device, bs=24):
    order = sorted(range(len(seqs)), key=lambda i: len(seqs[i]["toks"]))
    for b in range(0, len(order), bs):
        batch = [seqs[i] for i in order[b:b + bs]]
        T = max(len(s["toks"]) for s in batch)
        x = torch.full((len(batch), T), EOT, dtype=torch.long)
        for j, s in enumerate(batch):
            x[j, : len(s["toks"])] = torch.tensor(s["toks"])
        x = x.to(device)
        lp = torch.log_softmax(model(x)[:, :-1], dim=-1)                 # predicts x[:, 1:]
        tok_lp = lp.gather(-1, x[:, 1:, None])[..., 0].float().cpu()     # (B, T-1)
        for j, s in enumerate(batch):
            n, st = len(s["toks"]), s["start"]
            s["lp_slot"] = float(tok_lp[j, st - 1: n - 1].sum())
            s["lp_prefix"] = float(tok_lp[j, : st - 1].sum())
            s["n_slot"] = n - st
            s["tok_lp_slot"] = [round(float(v), 4) for v in tok_lp[j, st - 1: n - 1]]
    return seqs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", default="")
    ap.add_argument("--year", default="")
    ap.add_argument("--items", default=os.path.join(HERE, "items.jsonl"))
    ap.add_argument("--prompt_years", default="")
    ap.add_argument("--device", default="mps")
    ap.add_argument("--bs", type=int, default=24)
    ap.add_argument("--delete", action="store_true", help="delete each weights file after it is scored")
    ap.add_argument("--worker", default="", help="comma list of years: score every downloaded, unscored one "
                    "(re-checking after each), delete its weights, exit when none is ready")
    ap.add_argument("--prompt_year", default="2024", help="worker mode: year that also gets --prompt_years 1999-2024")
    a = ap.parse_args()
    if a.worker:
        W, RAW = os.path.join(HERE, "weights"), os.path.join(HERE, "results", "raw")
        done = lambda y: os.path.exists(os.path.join(RAW, f"v{y}.jsonl")) and (
            y != a.prompt_year or os.path.exists(os.path.join(RAW, f"p{y}.jsonl")))
        tried = set()
        while True:
            wfile = lambda y: next((os.path.join(W, f"chrono-gpt-v1-{y}{ext}") for ext in (".safetensors", ".bin")
                                    if os.path.exists(os.path.join(W, f"chrono-gpt-v1-{y}{ext}"))), None)
            ready = [y for y in a.worker.split(",") if y not in tried and not done(y) and wfile(y)]
            if not ready:
                return
            y = ready[0]
            tried.add(y)
            a.weights, a.year = wfile(y), y
            a.prompt_years = "1999-2024" if y == a.prompt_year else ""
            try:
                run_one(a)
                os.remove(a.weights)
            except Exception as e:  # keep weights for a retry
                print(f"[{y}] FAILED: {e!r}", flush=True)
            if torch.backends.mps.is_available():
                torch.mps.empty_cache()
    ws, ys = a.weights.split(","), a.year.split(",")
    for w, y in zip(ws, ys):
        a.weights, a.year = w, y
        run_one(a)
        if a.delete:
            os.remove(w)
        if torch.backends.mps.is_available():
            torch.mps.empty_cache()


def run_one(a):

    items = [json.loads(l) for l in open(a.items)]
    enc = tiktoken.get_encoding("gpt2")
    t0 = time.time()
    model = load_chrono(a.weights, a.device)
    print(f"[{a.year}] loaded in {time.time() - t0:.1f}s", flush=True)

    os.makedirs(os.path.join(HERE, "results", "raw"), exist_ok=True)
    jobs = [("v", [("none", "")])]
    if a.prompt_years:
        lo, hi = map(int, a.prompt_years.split("-"))
        jobs.append(("p", [(str(y), PROMPT_TEMPLATE.format(y=y)) for y in range(lo, hi + 1)]))
    for kind, conds in jobs:
        out = os.path.join(HERE, "results", "raw", f"{kind}{a.year}.jsonl")
        n = 0
        with open(out + ".tmp", "w") as f:
            for cond, header in conds:
                seqs = score(model, build(items, enc, header), a.device, a.bs)
                for s in seqs:
                    s.pop("toks")
                    s.update(year=int(a.year), cond=cond)
                    f.write(json.dumps(s) + "\n")
                n += len(seqs)
        os.replace(out + ".tmp", out)
        print(f"[{a.year}] {kind}: {n} seqs, t={time.time() - t0:.1f}s -> {out}", flush=True)

if __name__ == "__main__":
    main()
