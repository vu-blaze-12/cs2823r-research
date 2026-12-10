"""Train a tiny GPT on the synthetic corpus.

  python train.py --name m256 --d 256 --layers 6 --steps 30000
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

from measure import DEV, generate, verify_batch
from model import GPT, GPTConfig
from macro import MacroConfig, MacroSampler, MacroWorld
from world import L_MAX, CorpusSampler, World, WorldConfig

HERE = os.path.dirname(os.path.abspath(__file__))


@torch.no_grad()
def quick_eval(model, world, rng, n_pairs=200):
    """Edge-fact accuracy (greedy) and T=1 single-sample success on train / test pairs."""
    model.eval()
    from world import BOS, F
    # fact recall: P(correct target | BOS F u r) greedy over all edges
    us, rs, vs = [], [], []
    for u in range(world.cfg.n):
        for i in range(world.cfg.b):
            us.append(u); rs.append(world.rel[u, i]); vs.append(world.succ[u, i])
    pre = torch.tensor([[BOS, F, world.ntok(u), world.rtok(r)] for u, r in zip(us, rs)])
    pred = model(pre.to(DEV))[:, -1].argmax(-1).cpu().numpy()
    fact_acc = float(np.mean(pred == np.array([world.ntok(v) for v in vs])))
    out = {"fact_acc": fact_acc}
    sets = {"train": [world.train_pairs[i] for i in rng.choice(len(world.train_pairs), n_pairs)]}
    for k, prs in world.test_pairs.items():
        sets[f"test_k{k}"] = prs
    for name, prs in sets.items():
        A = np.array([a for a, _ in prs]); B = np.array([b for _, b in prs])
        pre = torch.tensor([world.query_tokens(a, b) for a, b in prs])
        G = generate(model, pre.repeat(4, 1), 2 * L_MAX + 2)
        s, *_ = verify_batch(world, np.tile(A, 4), np.tile(B, 4), G)
        out[name] = float(s.mean())
    model.train()
    return out


@torch.no_grad()
def quick_eval_macro(model, world):
    model.eval()
    out = {}
    for t, prs in world.mtest.items():
        A = np.array([a for a, _ in prs]); B = np.array([b for _, b in prs])
        pre = torch.tensor([world.mquery(a, b) for a, b in prs]).repeat(8, 1)
        G = generate(model, pre, 48)
        s, cid, *_ = verify_batch_macro(world, np.tile(A, 8), np.tile(B, 8), G)
        out[t] = float(s.mean())
        if t == "gap":
            out["gap_def_new"] = float(np.isin(cid, world.new).mean())
    model.train()
    return out


def verify_batch_macro(world, A, B, G):
    """Row-wise wrapper (each row may have its own query)."""
    res = [world.mverify(a, b, G[i:i + 1]) for i, (a, b) in enumerate(zip(A, B))]
    return tuple(np.concatenate([r[j] for r in res]) for j in range(4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--d", type=int, default=256)
    ap.add_argument("--layers", type=int, default=6)
    ap.add_argument("--heads", type=int, default=8)
    ap.add_argument("--steps", type=int, default=30000)
    ap.add_argument("--bs", type=int, default=256)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--wd", type=float, default=0.1)
    ap.add_argument("--schedule", default="cosine", choices=["cosine", "constant"], help="constant = closer to the theorem assumptions (with --wd 0)")
    ap.add_argument("--label_smoothing", type=float, default=0.0, help="control for the interpolation mechanism (theorems.md Thm 8)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--world_seed", type=int, default=0)
    ap.add_argument("--k_train", type=int, default=4)
    ap.add_argument("--p_train", type=float, default=0.5)
    ap.add_argument("--eval_every", type=int, default=2000)
    ap.add_argument("--ckpt_every", type=int, default=1000)
    ap.add_argument("--world", default="base", choices=["base", "macro"])
    ap.add_argument("--n_known", type=int, default=12, help="macro world: number of corpus concepts")
    ap.add_argument("--explicit_mid", action="store_true", help="macro world v2: write macro steps as 'm Z Y'")
    ap.add_argument("--full_explicit", action="store_true", help="macro world v3: write macro steps as 'm r_x Z r_y Y'")
    ap.add_argument("--save_at", type=str, default="", help="comma list of extra steps to snapshot")
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    if args.world == "macro":
        wcfg = MacroConfig(seed=args.world_seed, p_train=args.p_train, n_known=args.n_known,
                           explicit_mid=args.explicit_mid, full_explicit=args.full_explicit)
        world = MacroWorld(wcfg)
    else:
        wcfg = WorldConfig(seed=args.world_seed, k_train=args.k_train, p_train=args.p_train)
        world = World(wcfg)
    mcfg = GPTConfig(vocab_size=world.vocab_size, d=args.d, n_layer=args.layers, n_head=args.heads)
    dev = DEV  # set SYN_DEVICE=cpu to train on CPU
    model = GPT(mcfg).to(dev)
    print(f"params={model.n_params():,} train_pairs={len(world.train_pairs)}", flush=True)
    sampler = (MacroSampler if args.world == "macro" else CorpusSampler)(world, seed=args.seed + 1000)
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
    ckdir = os.path.join(HERE, "ckpt"); os.makedirs(ckdir, exist_ok=True)
    logpath = os.path.join(HERE, "logs", f"{args.name}.jsonl")
    rng = np.random.default_rng(0)
    final_path = os.path.join(ckdir, f"{args.name}.pt")
    latest_path = os.path.join(ckdir, f"{args.name}_latest.pt")
    if os.path.exists(final_path):
        print("already finished:", final_path); return
    start = 1
    if os.path.exists(latest_path):  # resume
        ck = torch.load(latest_path, map_location="cpu", weights_only=False)
        model.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"])
        sampler.rng.bit_generator.state = ck["sampler_rng"]
        torch.set_rng_state(ck["torch_rng"])
        start = ck["step"] + 1
        print(f"resumed from step {ck['step']}", flush=True)
    logf = open(logpath, "a" if start > 1 else "w")

    def save(path, full=False):
        d = {"model": model.state_dict(), "model_cfg": asdict(mcfg), "world_cfg": asdict(wcfg), "world": args.world,
             "args": vars(args), "step": step}
        if full:
            d.update(opt=opt.state_dict(), sampler_rng=sampler.rng.bit_generator.state, torch_rng=torch.get_rng_state())
        torch.save(d, path + ".tmp"); os.replace(path + ".tmp", path)

    t0 = time.time(); ema = None
    for step in range(start, args.steps + 1):
        X, M = sampler.batch(args.bs)
        X = torch.from_numpy(X).to(dev); M = torch.from_numpy(M).to(dev)
        logits = model(X[:, :-1])
        loss = (Fn.cross_entropy(logits.reshape(-1, logits.shape[-1]), X[:, 1:].reshape(-1), reduction="none", label_smoothing=args.label_smoothing)
                * M[:, 1:].reshape(-1)).sum() / M[:, 1:].sum()
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        ema = loss.item() if ema is None else 0.98 * ema + 0.02 * loss.item()
        if step % args.eval_every == 0 or step == args.steps:
            ev = quick_eval_macro(model, world) if args.world == "macro" else quick_eval(model, world, rng)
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
