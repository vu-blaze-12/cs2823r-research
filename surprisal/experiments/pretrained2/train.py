"""Fine-tune Qwen2.5-0.5B (base) on the text-rendered reaction world (world2b v2, world_seed 0) corpus process P_*.

  python train.py --name QRW0 --seed 0 --steps 2000 --save_at 50,100,200,500,1000,2000

Adapted from experiments/pretrained/train.py.  Data exactly as world2b.Sampler2b: a uniformly drawn corpus
(train) pair with a fresh P_* derivation, rendered by textworld2.py (40% base / 60% comb pairs).  Loss on the
trace only (DEF line + Path line), not on the query, as in the synthetic runs.

Memory (target: peak MPS driver memory <= 8 GB; the earlier Q05 full fine-tune with fp32 AdamW on ALL 494M
parameters needed > 12.5 GB):
  * all 24 transformer blocks + final norm are trained in fp32 with AdamW (358M parameters);
  * the tied input/output embedding (136M parameters, 28% of the model) is FROZEN.  This removes its fp32 grad +
    two Adam moments (1.6 GB) and is the only departure from full fine-tuning.  Not LoRA: every block weight moves.
  * activation (gradient) checkpointing, micro-batches of 4 with gradient accumulation (batch 32), bf16 autocast
    on MPS without the weight-cast cache, logits only at trained positions.
  Budget: fp32 weights 1.98 GB + grads 1.43 + Adam moments 2.86 = 6.3 GB static, + ~0.7 GB logits at micro 4.
Run with PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.45 (hard cap ~8.0 GB: an overrun raises instead of swapping).

Checkpoints: ckpt/{name}_s{step}.pt = bf16 delta (fine-tuned - base) of the trainable parameters (~0.72 GB each;
the base weights are bf16, so base + delta is accurate to the delta's own bf16 rounding).  Step 0 = base model,
no file.  Resumable from ckpt/{name}_latest.pt (fp32 trainable params + optimizer, ~4.3 GB, deleted at the end
and before the final save so that one seed never holds more than ~8 GB of checkpoints).
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import time

import numpy as np
import torch
import torch.nn.functional as Fn

from lm2 import DEV, HERE, load_model, load_tok, mps_mem_gb
from textworld2 import TextWorld2


class TextSampler:
    def __init__(self, tw: TextWorld2, seed, pairs=None):
        self.tw = tw
        self.pairs = pairs if pairs is not None else tw.w.train_pairs
        self.rng = np.random.default_rng(seed)
        self.pad = tw.tok.pad_token_id if tw.tok.pad_token_id is not None else tw.tok.eos_token_id

    def batch(self, bs):
        tw, w, rng, tok = self.tw, self.tw.w, self.rng, self.tw.tok
        seqs, los = [], []
        for _ in range(bs):
            s, t = self.pairs[rng.integers(len(self.pairs))]
            q = tok.encode(tw.query(s, t))
            seqs.append(q + tok.encode(tw.render_trace(s, w.sample_pstar(s, t, rng)))); los.append(len(q))
        L = max(map(len, seqs))
        X = np.full((bs, L), self.pad, np.int64); M = np.zeros((bs, L), np.float32)
        for j, (s, lo) in enumerate(zip(seqs, los)):
            X[j, :len(s)] = s; M[j, lo:len(s)] = 1
        return torch.from_numpy(X), torch.from_numpy(M)


def loss_on(model, X, M, micro, ntok, backward):
    """Summed CE over trained positions / ntok, by micro-batches (logits only where the mask is on)."""
    tot = 0.0
    for mb in range(0, len(X), micro):
        x, m = X[mb:mb + micro].to(DEV), M[mb:mb + micro].to(DEV)
        with torch.autocast(DEV if DEV != "cpu" else "cpu", dtype=torch.bfloat16, enabled=DEV == "mps",
                            cache_enabled=False):   # no cached bf16 weight copies (~1 GB)
            h = model.model(input_ids=x[:, :-1]).last_hidden_state
            sel = m[:, 1:] > 0
            logits = model.lm_head(h[sel])
        ce = Fn.cross_entropy(logits.float(), x[:, 1:][sel], reduction="sum") / ntok
        if backward:
            ce.backward()
        tot += ce.item()
        del h, logits, ce
    return tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="QRW0")
    ap.add_argument("--steps", type=int, default=2000)
    ap.add_argument("--stop_after", type=int, default=None, help="smoke test: stop after this many steps, no final save")
    ap.add_argument("--bs", type=int, default=32)
    ap.add_argument("--micro", type=int, default=4)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--wd", type=float, default=0.1)
    ap.add_argument("--warm", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--save_at", default="50,100,200,500,1000,2000")
    ap.add_argument("--eval_every", type=int, default=100)
    ap.add_argument("--resume_every", type=int, default=500)
    ap.add_argument("--train_embed", action="store_true", help="also train the tied embedding (needs > 8 GB)")
    args = ap.parse_args()
    torch.manual_seed(args.seed)
    tok = load_tok(); tw = TextWorld2(tok); w = tw.w
    model = load_model(dtype=torch.float32); model.train()
    model.config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    if not args.train_embed:
        model.model.embed_tokens.weight.requires_grad_(False)   # tied with lm_head
    named = [(n, p) for n, p in model.named_parameters() if p.requires_grad]
    base = {n: p.detach().to("cpu", torch.bfloat16).clone() for n, p in named}   # exact: Qwen2.5 weights are bf16
    n_train = sum(p.numel() for _, p in named); n_all = sum(p.numel() for p in model.parameters())
    print(f"trainable {n_train / 1e6:.1f}M of {n_all / 1e6:.1f}M parameters on {DEV}", flush=True)
    sampler = TextSampler(tw, args.seed + 1000)
    # fixed held-out monitor: P_* traces of the 60 + 60 held-out base / comb items (never trained on)
    mon = TextSampler(tw, 12345, pairs=w.test["base"] + w.test["comb"])
    Xh, Mh = mon.batch(64)
    decay = [p for n, p in named if p.dim() >= 2]
    no_decay = [p for n, p in named if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": args.wd}, {"params": no_decay, "weight_decay": 0.0}],
                            lr=args.lr, betas=(0.9, 0.98), foreach=False)
    lr_at = lambda s: args.lr * min(1.0, s / args.warm)   # constant after warm-up, as Q05
    ck = os.path.join(HERE, "ckpt"); os.makedirs(ck, exist_ok=True); os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    latest = os.path.join(ck, f"{args.name}_latest.pt")
    save_at = {int(s) for s in args.save_at.split(",") if s}
    logp = os.path.join(HERE, "logs", f"{args.name}_train.jsonl")
    start = 1
    if os.path.exists(latest):
        st = torch.load(latest, map_location="cpu", weights_only=False)
        with torch.no_grad():
            for n, p in named:
                p.copy_(st["params"][n].to(DEV))
        opt.load_state_dict(st["opt"])
        sampler.rng.bit_generator.state = st["rng"]; start = st["step"] + 1
        del st
        print("resumed at", start, flush=True)
    logf = open(logp, "a" if start > 1 else "w")
    peak = dict(mps_driver_gb=0.0, mps_alloc_gb=0.0)

    def track():
        for k, v in mps_mem_gb().items():
            peak[k] = max(peak[k], v)

    def heldout():
        model.eval()
        with torch.no_grad():
            v = loss_on(model, Xh, Mh, args.micro, Mh[:, 1:].sum().to(DEV), False)
        model.train(); return v

    if start == 1:
        rec = dict(step=0, heldout_ce=heldout(), args=vars(args), n_trainable=n_train)
        print(json.dumps(rec), flush=True); logf.write(json.dumps(rec) + "\n"); logf.flush()
    t0, ema, tstep = time.time(), None, []
    last_step = args.steps if args.stop_after is None else min(args.steps, start - 1 + args.stop_after)
    for step in range(start, last_step + 1):
        ts = time.time()
        X, M = sampler.batch(args.bs)
        opt.zero_grad(set_to_none=True)
        loss = loss_on(model, X, M, args.micro, M[:, 1:].sum().to(DEV), True)
        track()
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        torch.nn.utils.clip_grad_norm_([p for _, p in named], 1.0)
        opt.step()
        track()
        if DEV == "mps":
            torch.mps.synchronize()
        tstep.append(time.time() - ts)
        ema = loss if ema is None else 0.95 * ema + 0.05 * loss
        if step % 10 == 0 or step == last_step:
            print(f"step {step} loss {ema:.4f} s/step {np.mean(tstep[-10:]):.2f} peak {peak} t={time.time() - t0:.0f}s", flush=True)
        if step in save_at:
            if step == args.steps and os.path.exists(latest):
                os.remove(latest)   # disk: never hold resume state and all checkpoints at once
            delta = {n: (p.detach().to("cpu", torch.float32) - base[n].float()).to(torch.bfloat16) for n, p in named}
            f = os.path.join(ck, f"{args.name}_s{step}.pt")
            torch.save(dict(step=step, name=args.name, seed=args.seed, args=vars(args), delta=delta), f + ".tmp")
            os.replace(f + ".tmp", f)
            del delta
        if step % args.eval_every == 0 or step in save_at or step == last_step:
            rec = dict(step=step, loss=ema, heldout_ce=heldout(), time=time.time() - t0,
                       s_per_step=float(np.mean(tstep[-args.eval_every:])), **{f"peak_{k}": v for k, v in peak.items()},
                       maxrss_gb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 30)
            print(json.dumps(rec), flush=True); logf.write(json.dumps(rec) + "\n"); logf.flush()
        if args.resume_every and step % args.resume_every == 0 and step < args.steps:
            if os.path.exists(latest):
                os.remove(latest)
            torch.save(dict(params={n: p.detach().cpu() for n, p in named}, opt=opt.state_dict(),
                            rng=sampler.rng.bit_generator.state, step=step), latest + ".tmp")
            os.replace(latest + ".tmp", latest)
    if last_step == args.steps and os.path.exists(latest):
        os.remove(latest)
    print("done", time.time() - t0, "peak", peak, flush=True)


if __name__ == "__main__":
    main()
