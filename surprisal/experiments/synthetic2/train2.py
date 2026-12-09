"""Train the world-2 model (same recipe as world-1 XM3: AdamW betas (0.9, 0.98), wd 0.1, lr 1e-3,
500 warm-up steps, cosine to 5%, batch 256, grad clip 1, loss on derivation tokens only).

  python train2.py --name RW --steps 12000 --save_at 500,1000,2000,4000,8000
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from dataclasses import asdict

import numpy as np
import torch
import torch.nn.functional as Fn

from common2 import DEV, GPT2W, GPTConfig, World2, World2Config, generate, max_new
from world2 import Sampler2

HERE = os.path.dirname(os.path.abspath(__file__))


@torch.no_grad()
def quick_eval(model, w, n_items=20, n=8):
    model.eval()
    out = {}
    for typ, prs in w.test.items():
        prs = prs[:n_items]
        pre = torch.tensor([w.query(s, t) for s, t in prs]).repeat_interleave(n, 0)
        G = generate(model, pre, max_new(w))
        ok, cid = [], []
        for i, (s, t) in enumerate(prs):
            r = w.verify(s, t, G[i * n:(i + 1) * n])
            ok.append(r[0]); cid.append(r[1])
        out[typ] = float(np.concatenate(ok).mean())
        if typ == "gap":
            out["gap_def_new"] = float(np.isin(np.concatenate(cid), w.new).mean())
    model.train()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--d", type=int, default=256)
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--heads", type=int, default=8)
    ap.add_argument("--steps", type=int, default=12000)
    ap.add_argument("--bs", type=int, default=256)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--wd", type=float, default=0.1)
    ap.add_argument("--label_smoothing", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--world_seed", type=int, default=0)
    ap.add_argument("--eval_every", type=int, default=1000)
    ap.add_argument("--ckpt_every", type=int, default=500)
    ap.add_argument("--version", default="v1", choices=["v1", "v2", "v2debut"],
                    help="v2 = world2b (large pool, structural held-out class); v2debut = world2d (invention over time)")
    ap.add_argument("--arm", default="A1", choices=["A0", "A1", "A2", "A3"], help="v2debut: corpus arm (A3 = A1 schedule at rate 0.008)")
    ap.add_argument("--split_seed", type=int, default=0, help="v2debut: class split seed")
    ap.add_argument("--ckdir", default=None, help="checkpoint directory (default ./ckpt)")
    ap.add_argument("--logdir", default=None, help="log directory (default ./logs)")
    ap.add_argument("--normal_form", action="store_true", help="world-2 v2: compound steps first")
    ap.add_argument("--save_at", type=str, default="500,1000,2000,4000,8000")
    ap.add_argument("--schedule", default="cosine", choices=["cosine", "constant"], help="constant: warmup then flat lr")
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    if args.version == "v2debut":
        from world2d import Sampler2bDebut, World2bDebut, World2dConfig
        wcfg = World2dConfig(world_seed=args.world_seed, split_seed=args.split_seed, arm=args.arm)
        w = World2bDebut(wcfg)
    elif args.version == "v2":
        from world2b import Sampler2b, World2b, World2bConfig
        wcfg = World2bConfig(seed=args.world_seed)
        w = World2b(wcfg)
    else:
        wcfg = World2Config(seed=args.world_seed, normal_form=args.normal_form)
        w = World2(wcfg)
    mcfg = GPTConfig(vocab_size=w.vocab_size, d=args.d, n_layer=args.layers, n_head=args.heads)
    model = GPT2W(mcfg, n_species=w.cfg.d).to(DEV)
    print(f"params={model.n_params():,} train_pairs={len(w.train_pairs)} device={DEV}", flush=True)
    if args.version == "v2debut":
        sampler = Sampler2bDebut(w, seed=args.seed + 1000)
    else:
        sampler = (Sampler2b if args.version == "v2" else Sampler2)(w, seed=args.seed + 1000)
    step_aware = args.version == "v2debut"
    decay = [p for n, p in model.named_parameters() if p.dim() >= 2]
    no_decay = [p for n, p in model.named_parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": args.wd},
                             {"params": no_decay, "weight_decay": 0.0}], lr=args.lr, betas=(0.9, 0.98))
    warm = 500

    def lr_at(s):
        if s < warm:
            return args.lr * s / warm
        if args.schedule == "constant":
            return args.lr
        return args.lr * (0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * (s - warm) / (args.steps - warm))))

    save_at = {int(s) for s in args.save_at.split(",") if s}
    ckdir = args.ckdir or os.path.join(HERE, "ckpt"); os.makedirs(ckdir, exist_ok=True)
    logdir = args.logdir or os.path.join(HERE, "logs"); os.makedirs(logdir, exist_ok=True)
    logpath = os.path.join(logdir, f"{args.name}.jsonl")
    final_path = os.path.join(ckdir, f"{args.name}.pt")
    latest_path = os.path.join(ckdir, f"{args.name}_latest.pt")
    if os.path.exists(final_path):
        print("already finished:", final_path); return
    start = 1
    if os.path.exists(latest_path):
        ck = torch.load(latest_path, map_location="cpu", weights_only=False)
        model.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"])
        sampler.rng.bit_generator.state = ck["sampler_rng"]
        torch.set_rng_state(ck["torch_rng"])
        start = ck["step"] + 1
        print(f"resumed from step {ck['step']}", flush=True)
    logf = open(logpath, "a" if start > 1 else "w")
    step = start

    def save(path, full=False):
        dct = {"model": model.state_dict(), "model_cfg": asdict(mcfg), "world_cfg": asdict(wcfg),
               "args": vars(args), "step": step}
        if full:
            dct.update(opt=opt.state_dict(), sampler_rng=sampler.rng.bit_generator.state, torch_rng=torch.get_rng_state())
        torch.save(dct, path + ".tmp"); os.replace(path + ".tmp", path)

    t0 = time.time(); ema = None
    for step in range(start, args.steps + 1):
        X, M = sampler.batch(args.bs, step) if step_aware else sampler.batch(args.bs)
        L = int((X != 0).sum(1).max())
        X = torch.from_numpy(X[:, :L]).to(DEV); M = torch.from_numpy(M[:, :L]).to(DEV)
        logits = model(X[:, :-1])
        loss = (Fn.cross_entropy(logits.reshape(-1, logits.shape[-1]), X[:, 1:].reshape(-1), reduction="none",
                                 label_smoothing=args.label_smoothing)
                * M[:, 1:].reshape(-1)).sum() / M[:, 1:].sum()
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        ema = loss.item() if ema is None else 0.98 * ema + 0.02 * loss.item()
        if step % args.eval_every == 0 or step == args.steps or step in (100, 250):
            ev = quick_eval(model, w)
            rec = {"step": step, "loss": ema, "time": time.time() - t0, **ev}
            print(json.dumps(rec), flush=True)
            logf.write(json.dumps(rec) + "\n"); logf.flush()
        if step in save_at:
            save(os.path.join(ckdir, f"{args.name}_s{step}.pt"))
        if step % args.ckpt_every == 0:
            save(latest_path, full=True)
    save(final_path)
    if os.path.exists(latest_path):
        os.remove(latest_path)
    print("done", time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
