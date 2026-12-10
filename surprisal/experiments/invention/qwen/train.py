"""Fine-tune a Qwen2.5 base model (ladder: 0.5B / 1.5B / 3B) on the text-rendered reaction world with invention
over time (World2bDebut, run spec new-experiment.pdf "Qwen size ladder").

  python train.py --size 1.5B --arm A1 --split_seed 0 --seed 0 --name Q1.5B_A1_seed0 --out OUTDIR

Invention-ladder port (2026-12-08).  Changes from the teammate's world2b ladder train.py; the recipe below is
otherwise unchanged:
  * world = World2bDebut(split_seed, arm, debut_steps = (150, 300, 700, 1200), rate 0.004)  (textworld2.py);
    each document is drawn at its training step by World2bDebut.draw_doc(rng, step): 40% base pairs, a debut
    document with probability 0.004 x n_debuted(step) (a debuted concept, a pair from its pool, written with
    that concept by sample_with_concept), otherwise a comb pair solved with a shortest C concept (P_*);
  * --size picks the pinned base model (lm2.SIZES); learning rate defaults to 1e-4 at 0.5B / 1.5B and 3e-5 at
    3B (the teammate's pre-registered 3B pilot selected 3e-5); --lr overrides;
  * checkpoints / resume state go to OUTDIR/ckpt, the training log to OUTDIR/logs/{name}_train.jsonl;
  * the private `qualia` metrics table is removed: everything it received is in the jsonl log.
Device: PT_DEVICE if set, else cuda > mps > cpu; bf16 autocast on cuda and mps.

Original notes (teammate's train.py, written for 0.5B on MPS):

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

Checkpoints: OUTDIR/ckpt/{name}_s{step}.pt = bf16 delta (fine-tuned - base) of the trainable parameters (~0.72 GB each;
the base weights are bf16, so base + delta is accurate to the delta's own bf16 rounding).  Step 0 = base model,
no file.  Resumable from OUTDIR/ckpt/{name}_latest.pt (fp32 trainable params + optimizer, ~4.3 GB, deleted at the end
and before the final save so that one seed never holds more than ~8 GB of checkpoints).
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
import resource
import shutil
import sys
import time

import numpy as np
import torch
import torch.nn.functional as Fn

import lm2
from lm2 import DEV, load_model, load_tok, mps_mem_gb
from textworld2 import QWEN_DEBUT_STEPS, TextWorld2

DEFAULT_LR = {"0.5B": 1e-4, "1.5B": 1e-4, "3B": 3e-5, "7B": 3e-5}   # 7B: Addendum D, carried over from 3B (no pilot)


class TextSampler:
    """pairs=None: the training corpus, each document drawn at its step by World2bDebut.draw_doc.
    pairs=list: uniform over the list with P_* traces (the fixed held-out monitor)."""

    def __init__(self, tw: TextWorld2, seed, pairs=None):
        self.tw = tw
        self.pairs = pairs
        self.rng = np.random.default_rng(seed)
        self.pad = tw.tok.pad_token_id if tw.tok.pad_token_id is not None else tw.tok.eos_token_id
        self.kinds = {"base": 0, "comb": 0, "debut": 0}

    def batch(self, bs, step=None):
        tw, w, rng, tok = self.tw, self.tw.w, self.rng, self.tw.tok
        seqs, los = [], []
        for _ in range(bs):
            if self.pairs is not None:
                s, t = self.pairs[rng.integers(len(self.pairs))]
                tr = w.sample_pstar(s, t, rng)
            else:
                s, t, kind, c = w.draw_doc(rng, step)
                self.kinds[kind] += 1
                tr = w.sample_with_concept(s, t, c, rng) if kind == "debut" else w.sample_pstar(s, t, rng)
            q = tok.encode(tw.query(s, t))
            seqs.append(q + tok.encode(tw.render_trace(s, tr))); los.append(len(q))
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
        with torch.autocast(DEV if DEV != "cpu" else "cpu", dtype=torch.bfloat16, enabled=DEV in ("mps", "cuda"),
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
    ap.add_argument("--size", required=True, choices=sorted(lm2.SIZES))
    ap.add_argument("--arm", required=True, choices=["A0", "A1", "A2"])   # A2: Addendum C (static variety)
    ap.add_argument("--split_seed", type=int, default=0)
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", required=True, help="output directory: ckpt/ and logs/ are created inside")
    ap.add_argument("--steps", type=int, default=2000)
    ap.add_argument("--stop_after", type=int, default=None, help="smoke test: stop after this many steps, no final save")
    ap.add_argument("--bs", type=int, default=32)
    ap.add_argument("--micro", type=int, default=4)
    ap.add_argument("--lr", type=float, default=None, help="default: 1e-4 at 0.5B / 1.5B, 3e-5 at 3B")
    ap.add_argument("--wd", type=float, default=0.1)
    ap.add_argument("--warm", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--save_at", default="50,100,200,500,1000,2000")
    ap.add_argument("--eval_every", type=int, default=100)
    ap.add_argument("--print_every", type=int, default=10)
    ap.add_argument("--resume_every", type=int, default=500)
    ap.add_argument("--train_embed", action="store_true", help="also train the tied embedding (needs > 8 GB)")
    args = ap.parse_args()
    if args.lr is None:
        args.lr = DEFAULT_LR[args.size]
    model_id, revision = lm2.set_size(args.size)
    torch.manual_seed(args.seed)
    tok = load_tok(); tw = TextWorld2(tok, split_seed=args.split_seed, arm=args.arm, debut_steps=QWEN_DEBUT_STEPS); w = tw.w
    world = dict(size=args.size, model_id=model_id, revision=revision, **tw.wcfg)
    model = load_model(dtype=torch.float32); model.train()
    model.config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    is_tied = model.model.embed_tokens.weight.data_ptr() == model.lm_head.weight.data_ptr()
    assert is_tied == bool(model.config.tie_word_embeddings), "Embedding tie status does not match model config"
    if not args.train_embed:
        model.model.embed_tokens.weight.requires_grad_(False)
        if not is_tied:
            # Addendum D (7B, untied): freeze the separate output embedding too, so that, as at 0.5B-3B where the
            # frozen tied embedding is also the output layer, every transformer block + final norm is trained and
            # both the input and output embeddings are frozen.
            model.lm_head.weight.requires_grad_(False)
    named = [(n, p) for n, p in model.named_parameters() if p.requires_grad]
    base = {n: p.detach().to(torch.bfloat16).clone() for n, p in named}   # GPU-resident (patch_qwen_gpu_mem)   # exact: Qwen2.5 weights are bf16
    n_train = sum(p.numel() for _, p in named); n_all = sum(p.numel() for p in model.parameters())
    print(f"{model_id}@{revision[:8]}: trainable {n_train / 1e6:.1f}M of {n_all / 1e6:.1f}M parameters on {DEV}, "
          f"lr {args.lr}, world {tw.wcfg}", flush=True)
    sampler = TextSampler(tw, args.seed + 1000)
    # fixed held-out monitor: P_* traces of the 60 + 60 held-out base / comb items (never trained on)
    mon = TextSampler(tw, 12345, pairs=w.test["base"] + w.test["comb"])
    Xh, Mh = mon.batch(64)
    decay = [p for n, p in named if p.dim() >= 2]
    no_decay = [p for n, p in named if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": args.wd}, {"params": no_decay, "weight_decay": 0.0}],
                            lr=args.lr, betas=(0.9, 0.98), foreach=False)
    lr_at = lambda s: args.lr * min(1.0, s / args.warm)   # constant after warm-up, as Q05
    ck = os.path.join(args.out, "ckpt"); os.makedirs(ck, exist_ok=True); os.makedirs(os.path.join(args.out, "logs"), exist_ok=True)
    latest = os.path.join(ck, f"{args.name}_latest.pt")
    save_at = {int(s) for s in args.save_at.split(",") if s}
    logp = os.path.join(args.out, "logs", f"{args.name}_train.jsonl")
    start = 1
    if os.path.exists(latest):
        st = torch.load(latest, map_location="cpu", weights_only=False)
        with torch.no_grad():
            for n, p in named:
                p.copy_(st["params"][n].to(DEV))
        opt.load_state_dict(st["opt"])
        sampler.rng.bit_generator.state = st["rng"]; start = st["step"] + 1
        sampler.kinds = st.get("kinds", sampler.kinds)
        del st
        print("resumed at", start, flush=True)
    logf = open(logp, "a" if start > 1 else "w")
    peak = {}

    def track():
        for k, v in mps_mem_gb().items():
            peak[k] = max(peak.get(k, 0.0), v)

    def heldout():
        model.eval()
        with torch.no_grad():
            v = loss_on(model, Xh, Mh, args.micro, Mh[:, 1:].sum().to(DEV), False)
        model.train()
        if not math.isfinite(v):
            logf.write(json.dumps(dict(event="nonfinite", heldout_ce=v)) + "\n"); logf.flush()
            raise FloatingPointError("Non-finite held-out loss; existing checkpoints retained")
        return v

    def require_disk_space(required_bytes, reclaim_path=None):
        free_bytes = shutil.disk_usage(ck).free
        reclaim_bytes = os.path.getsize(reclaim_path) if reclaim_path and os.path.exists(reclaim_path) else 0
        if free_bytes + reclaim_bytes < required_bytes + 2 * 2 ** 30:
            logf.write(json.dumps(dict(event="insufficient_disk", free_bytes=free_bytes, required_bytes=required_bytes)) + "\n"); logf.flush()
            raise OSError("Insufficient disk for the next checkpoint; previous files retained")

    def optimizer_is_finite():
        checks = [torch.isfinite(p).all() for _, p in named]
        checks.extend(torch.isfinite(state[key]).all() for state in opt.state.values()
                      for key in ("exp_avg", "exp_avg_sq") if key in state)
        return bool(torch.stack(checks).all())

    if start == 1:
        rec = dict(step=0, heldout_ce=heldout(), args=vars(args), world=world, n_trainable=n_train, device=DEV)
        print(json.dumps(rec), flush=True); logf.write(json.dumps(rec) + "\n"); logf.flush()
    t0, ema, tstep = time.time(), None, []
    last_step = args.steps if args.stop_after is None else min(args.steps, start - 1 + args.stop_after)
    for step in range(start, last_step + 1):
        ts = time.time()
        sampler_state_before_batch = copy.deepcopy(sampler.rng.bit_generator.state)
        X, M = sampler.batch(args.bs, step)
        opt.zero_grad(set_to_none=True)
        loss = loss_on(model, X, M, args.micro, M[:, 1:].sum().to(DEV), True)
        track()
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        grad_norm = float(torch.nn.utils.clip_grad_norm_([p for _, p in named], 1.0))
        if not math.isfinite(loss) or not math.isfinite(grad_norm):
            diagnostic = os.path.join(ck, f"{args.name}_nonfinite_step{step}.pt")
            torch.save(dict(params={n: p.detach().cpu() for n, p in named}, opt=opt.state_dict(),
                            rng=sampler_state_before_batch, step=step - 1, failed_step=step,
                            loss=loss, grad_norm=grad_norm), diagnostic + ".tmp")
            os.replace(diagnostic + ".tmp", diagnostic)
            logf.write(json.dumps(dict(step=step, event="nonfinite", loss=loss, grad_norm=grad_norm)) + "\n"); logf.flush()
            print(f"Stopping at step {step}: non-finite loss or gradient norm; last valid state saved to {diagnostic}", flush=True)
            raise FloatingPointError("Non-finite training loss or gradient norm")
        opt.step()
        track()
        if DEV == "mps":
            torch.mps.synchronize()
        elif DEV == "cuda":
            torch.cuda.synchronize()
        tstep.append(time.time() - ts)
        ema = loss if ema is None else 0.95 * ema + 0.05 * loss
        if step % args.print_every == 0 or step == last_step:
            print(f"step {step} loss {loss:.4f} ema {ema:.4f} s/step {np.mean(tstep[-10:]):.2f} peak {peak} t={time.time() - t0:.0f}s", flush=True)
        if (step % args.eval_every == 0 or step in save_at or step == last_step) and not optimizer_is_finite():
            logf.write(json.dumps(dict(step=step, event="nonfinite", component="optimizer_or_parameters")) + "\n"); logf.flush()
            raise FloatingPointError("Non-finite parameter or optimizer state; previous checkpoints retained")
        if step in save_at:
            require_disk_space(2 * n_train, latest if step == args.steps else None)
            if step == args.steps and os.path.exists(latest):
                os.remove(latest)   # disk: never hold resume state and all checkpoints at once
            delta = {n: (p.detach().float() - base[n].float()).to(torch.bfloat16) for n, p in named}
            f = os.path.join(ck, f"{args.name}_s{step}.pt")
            torch.save(dict(step=step, name=args.name, seed=args.seed, args=vars(args), world=world, delta=delta), f + ".tmp")
            os.replace(f + ".tmp", f)
            del delta
        if step % args.eval_every == 0 or step in save_at or step == last_step:
            rec = dict(step=step, loss=ema, last_loss=loss, heldout_ce=heldout(), time=time.time() - t0,
                       lr=lr_at(step), grad_norm=grad_norm, n_debuted=len(w.debuted(step)), doc_kinds=dict(sampler.kinds),
                       s_per_step=float(np.mean(tstep[-args.eval_every:])), **{f"peak_{k}": v for k, v in peak.items()},
                       maxrss_gb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2 ** 20 if sys.platform == "linux" else 2 ** 30))
            print(json.dumps(rec), flush=True); logf.write(json.dumps(rec) + "\n"); logf.flush()
        if args.resume_every and step % args.resume_every == 0 and step < args.steps:
            require_disk_space(12 * n_train, latest)
            if os.path.exists(latest):
                os.remove(latest)
            torch.save(dict(params={n: p.detach().cpu() for n, p in named}, opt=opt.state_dict(),
                            rng=sampler.rng.bit_generator.state, kinds=dict(sampler.kinds), step=step), latest + ".tmp")
            os.replace(latest + ".tmp", latest)
    if last_step == args.steps and os.path.exists(latest):
        os.remove(latest)
    print("done", time.time() - t0, "peak", peak, flush=True)


if __name__ == "__main__":
    main()
