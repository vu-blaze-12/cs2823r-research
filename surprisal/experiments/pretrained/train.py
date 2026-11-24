"""Full fine-tune of Qwen2.5-0.5B (base) on the text-rendered XM3 corpus process P_* plus edge facts.

  python train.py --name Q05 --steps 2000 --save_at 50,100,200,500,1000,2000

Data exactly as experiments/synthetic/macro.py:MacroSampler (fraction `fact_frac` edge facts, else a
uniformly drawn corpus pair with a fresh P_* derivation), rendered by textworld.py. Loss on the trace
only (not on the query), as in the synthetic runs. Checkpoints are bf16 state dicts in ckpt/.
Resumable from ckpt/{name}_latest.pt (fp32 model + optimizer).
"""
from __future__ import annotations

import argparse
import json
import os
import time

import numpy as np
import torch
import torch.nn.functional as Fn

from lm import DEV, load_model, load_tok
from textworld import TextWorld

HERE = os.path.dirname(os.path.abspath(__file__))


class TextSampler:
    def __init__(self, tw: TextWorld, fact_frac, seed):
        self.tw, self.ff = tw, fact_frac
        self.rng = np.random.default_rng(seed)
        self.pad = tw.tok.pad_token_id if tw.tok.pad_token_id is not None else tw.tok.eos_token_id

    def batch(self, bs):
        tw, w, rng, tok = self.tw, self.tw.w, self.rng, self.tw.tok
        seqs, los = [], []
        for _ in range(bs):
            if rng.random() < self.ff:
                u, i = rng.integers(w.cfg.n), rng.integers(w.cfg.b)
                ids = tok.encode(tw.fact(u, i)); lo = 1
            else:
                A, B = w.train_pairs[rng.integers(len(w.train_pairs))]
                q = tok.encode(tw.query(A, B))
                ids = q + tok.encode(tw.render_trace(w.sample_pstar(A, B, rng))); lo = len(q)
            seqs.append(ids); los.append(lo)
        L = max(map(len, seqs))
        X = np.full((bs, L), self.pad, np.int64); M = np.zeros((bs, L), np.float32)
        for j, (s, lo) in enumerate(zip(seqs, los)):
            X[j, :len(s)] = s; M[j, lo:len(s)] = 1
        return torch.from_numpy(X), torch.from_numpy(M)


@torch.no_grad()
def edge_acc(model, tw):
    """Greedy accuracy of the target name over all n*b edge facts."""
    tok, w = tw.tok, tw.w
    pres, tg = [], []
    for u in range(w.cfg.n):
        for i in range(w.cfg.b):
            pres.append(tok.encode(tw.fact(u, i, upto_target=True)))
            tg.append(tok.encode(" " + tw.names[w.succ[u, i]])[0])
    hit = 0
    by_len = {}
    for p, t in zip(pres, tg):
        by_len.setdefault(len(p), []).append((p, t))
    for L, grp in by_len.items():
        for s in range(0, len(grp), 300):
            g = grp[s:s + 300]
            x = torch.tensor([p for p, _ in g], device=DEV)
            pred = model(input_ids=x).logits[:, -1].argmax(-1).cpu().numpy()
            hit += int((pred == np.array([t for _, t in g])).sum())
    return hit / len(pres)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="Q05")
    ap.add_argument("--steps", type=int, default=2000)
    ap.add_argument("--bs", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--wd", type=float, default=0.1)
    ap.add_argument("--micro", type=int, default=16)
    ap.add_argument("--warm", type=int, default=20)
    ap.add_argument("--fact_frac", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--save_at", default="50,100,200,500,1000,2000")
    ap.add_argument("--eval_every", type=int, default=250)
    ap.add_argument("--resume_every", type=int, default=1000)
    args = ap.parse_args()
    torch.manual_seed(args.seed)
    tok = load_tok(); tw = TextWorld(tok)
    model = load_model(dtype=torch.float32); model.train()
    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    sampler = TextSampler(tw, args.fact_frac, args.seed + 1000)
    decay = [p for n, p in model.named_parameters() if p.dim() >= 2]
    no_decay = [p for n, p in model.named_parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": args.wd}, {"params": no_decay, "weight_decay": 0.0}],
                            lr=args.lr, betas=(0.9, 0.98), foreach=False)
    lr_at = lambda s: args.lr * min(1.0, s / args.warm)  # constant after warm-up: checkpoints are "snapshots along training"
    ck = os.path.join(HERE, "ckpt"); os.makedirs(ck, exist_ok=True)
    latest = os.path.join(ck, f"{args.name}_latest.pt")
    save_at = {int(s) for s in args.save_at.split(",") if s}
    logp = os.path.join(HERE, "logs", f"{args.name}_train.jsonl")
    start = 1
    if os.path.exists(latest):
        st = torch.load(latest, map_location="cpu", weights_only=False)
        model.load_state_dict(st["model"]); opt.load_state_dict(st["opt"])
        sampler.rng.bit_generator.state = st["rng"]; start = st["step"] + 1
        print("resumed at", start, flush=True)
    logf = open(logp, "a" if start > 1 else "w")
    if start == 1:
        model.eval(); ea = edge_acc(model, tw); model.train()
        rec = dict(step=0, edge_acc=ea); print(json.dumps(rec), flush=True); logf.write(json.dumps(rec) + "\n"); logf.flush()
    t0, ema = time.time(), None
    for step in range(start, args.steps + 1):
        X, M = sampler.batch(args.bs)
        X, M = X.to(DEV), M.to(DEV)
        opt.zero_grad(set_to_none=True)
        ntok = M[:, 1:].sum()
        tot = 0.0
        for mb in range(0, args.bs, args.micro):  # micro-batches; logits only at trained positions (memory)
            x, m = X[mb:mb + args.micro], M[mb:mb + args.micro]
            with torch.autocast("mps", dtype=torch.bfloat16):
                h = model.model(input_ids=x[:, :-1]).last_hidden_state
                sel = m[:, 1:] > 0
                logits = model.lm_head(h[sel])
            ce = Fn.cross_entropy(logits.float(), x[:, 1:][sel], reduction="sum") / ntok
            ce.backward()
            tot += ce.item()
            del h, logits, ce
        loss = torch.tensor(tot)
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        ema = loss.item() if ema is None else 0.95 * ema + 0.05 * loss.item()
        if step % 25 == 0:
            print(f"step {step} loss {ema:.4f} t={time.time() - t0:.0f}s", flush=True)
        if step in save_at:
            sd = {k: v.detach().to(torch.bfloat16).cpu() for k, v in model.state_dict().items()}
            torch.save(sd, os.path.join(ck, f"{args.name}_s{step}.pt.tmp"))
            os.replace(os.path.join(ck, f"{args.name}_s{step}.pt.tmp"), os.path.join(ck, f"{args.name}_s{step}.pt"))
        if step % args.eval_every == 0 or step in save_at:
            model.eval(); ea = edge_acc(model, tw); model.train()
            rec = dict(step=step, loss=ema, edge_acc=ea, time=time.time() - t0)
            print(json.dumps(rec), flush=True); logf.write(json.dumps(rec) + "\n"); logf.flush()
        if step % args.resume_every == 0 and step < args.steps:
            if os.path.exists(latest):  # overwrite in place (disk: model + optimizer state is ~5.5 GB)
                os.remove(latest)
            torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), rng=sampler.rng.bit_generator.state,
                            step=step), latest)
    if os.path.exists(latest):
        os.remove(latest)
    print("done", time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
