"""Class-level measures for one Qwen ladder checkpoint on the invention world (World2bDebut, text rendering).

Lean port of ../eval_inv.py (the toy-model evaluator) to the Qwen pipeline: for the first --max_items items of
EVERY test type (base, comb, gap = gap-H, gapU, gapD1..gapD4) the exact probability of every first-line DEF
string (the 2,304 lines of textworld2.def_lines(), teacher forced by lm2.scan_trie, as the teammate's
evaluate.py) is summed per concept (pc_<c>) and per class:
    mass_X = P(first line defines a concept in X | q),   X in C, D1..D4, U, H;   B_X = -log2 mass_X.
For gap types, the solving concepts of the item's own class give the recognition share
    rec = sum_{c in sol} pc_c / mass_X   against chance |sol| / |X|.
Columns follow eval_inv.py exactly (type,item,s,t,step,p_def_any,p_def_zero,mass_*, cls,n_solving,class_size,
sol_mass,rec,rec_chance, pc_0..pc_119); run metadata (name,size,arm,split_seed,seed,fewshot,t_item) is appended
after the pc_ columns.  No free sampling, forced sampling or KL (not used by the pre-registered L1-L3 tests).

Step 0 is the base model with the teammate's 8-document few-shot prompt (fewshot on by default at step 0 only);
fine-tuned checkpoints are queried zero-shot.  The few-shot prompt and the test items depend on the split seed
only, so step 0 is the same for both arms and both seeds of a size.

  python eval_classes.py --size 0.5B --ckpt OUT/ckpt/NAME_s500.pt --out OUT/results/NAME_s500_classes.csv
  python eval_classes.py --size 0.5B --step 0 --arm A1 --out OUT/results/NAME_s0_fs_classes.csv
"""
from __future__ import annotations

import argparse
import json
import os
import time

import numpy as np
import pandas as pd
import torch

import lm2
from lm2 import DEV, mps_mem_gb, scan_trie
from textworld2 import QWEN_DEBUT_STEPS, TextWorld2

CLASSES = ["C", "D1", "D2", "D3", "D4", "U", "H"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", required=True, choices=sorted(lm2.SIZES))
    ap.add_argument("--ckpt", default=None, help="bf16 delta checkpoint from train.py; omit for the base model")
    ap.add_argument("--step", type=int, default=None, help="must be 0 when --ckpt is omitted")
    ap.add_argument("--arm", default=None, help="world arm (read from the checkpoint; needed only for step 0)")
    ap.add_argument("--split_seed", type=int, default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max_items", type=int, default=30)
    ap.add_argument("--types", default=None, help="comma list; default every type in w.test")
    ap.add_argument("--fewshot", type=int, default=None, help="default: on for step 0, off otherwise")
    ap.add_argument("--budget_gb", type=float, default=2.0, help="scan_trie KV budget (speed only, not results)")
    args = ap.parse_args()
    model_id, revision = lm2.set_size(args.size)
    t0 = time.time()
    torch.manual_seed(0)
    if args.ckpt is None:
        assert args.step in (None, 0), "--step > 0 needs --ckpt"
        model, ck = lm2.load_delta_model(None)
        step, name, seed = 0, "base", None
        world = dict(split_seed=args.split_seed if args.split_seed is not None else 0, arm=args.arm or "A1",
                     debut_steps=QWEN_DEBUT_STEPS)
    else:
        model, ck = lm2.load_delta_model(args.ckpt)
        cw = ck["world"]
        assert cw["model_id"] == model_id and cw["revision"] == revision, (cw, model_id, revision)
        step, name, seed = int(ck["step"]), ck["name"], ck["seed"]
        assert args.step in (None, step), (args.step, step)
        world = dict(split_seed=cw["split_seed"], arm=cw["arm"], debut_steps=tuple(cw["debut_steps"]), rate=cw["rate"])
        for k, v in (("arm", args.arm), ("split_seed", args.split_seed)):
            assert v is None or v == world[k], f"--{k} {v} disagrees with the checkpoint's {world[k]}"
        del ck["delta"]
    fewshot = (step == 0) if args.fewshot is None else bool(args.fewshot)
    tok = lm2.load_tok()
    tw = TextWorld2(tok, **world); w = tw.w
    fs = tw.fewshot_prompt() if fewshot else ""
    print(f"loaded {model_id}@{revision[:8]} step {step} on {DEV} in {time.time() - t0:.0f}s, world {tw.wcfg}, "
          f"fewshot {fewshot} {mps_mem_gb()}", flush=True)
    dl = tw.def_lines()
    lines = [tok.encode(x[0]) for x in dl]
    s_cid = np.array([x[3] for x in dl])
    nC = len(w.concepts)
    onehot = np.zeros((len(lines), nC))
    ok = s_cid >= 0
    onehot[np.nonzero(ok)[0], s_cid[ok]] = 1.0
    members = {X: w.class_members(X) for X in CLASSES}
    types = args.types.split(",") if args.types else list(w.test)
    rows, t_items = [], []
    for typ in types:
        tt = time.time()
        for i, (s, t) in enumerate(w.test[typ][:args.max_items]):
            ti = time.time()
            pre = tok.encode(fs + tw.query(s, t))
            ld, _ = scan_trie(model, pre, lines, budget_gb=args.budget_gb)
            pd_ = 2.0 ** ld
            pc = pd_ @ onehot
            row = dict(type=typ, item=i, s=str(tuple(s)), t=str(tuple(t)), step=step,
                       p_def_any=float(pd_.sum()), p_def_zero=float(pd_[s_cid == -2].sum()))
            for X in CLASSES:
                row[f"mass_{X}"] = float(pc[members[X]].sum())
            X = w.type_class(typ)
            if X:
                sol = w.solving_set_class(s, t, X)
                row.update(cls=X, n_solving=len(sol), class_size=len(members[X]),
                           sol_mass=float(pc[sol].sum()),
                           rec=float(pc[sol].sum() / max(row[f"mass_{X}"], 1e-300)),
                           rec_chance=len(sol) / len(members[X]))
            for c in range(nC):
                row[f"pc_{c}"] = float(pc[c])
            t_items.append(time.time() - ti)
            row.update(name=name, size=args.size, arm=world["arm"], split_seed=world["split_seed"], seed=seed,
                       fewshot=fewshot, t_item=t_items[-1])
            rows.append(row)
        print(f"{typ}: {min(args.max_items, len(w.test[typ]))} items in {time.time() - tt:.1f}s "
              f"({np.mean(t_items[-args.max_items:]):.2f} s/item)", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    df = pd.DataFrame(rows)
    base_cols = ["type", "item", "s", "t", "step", "p_def_any", "p_def_zero"] + [f"mass_{X}" for X in CLASSES] + \
                ["cls", "n_solving", "class_size", "sol_mass", "rec", "rec_chance"]
    meta = ["name", "size", "arm", "split_seed", "seed", "fewshot", "t_item"]
    df = df[[c for c in base_cols if c in df] + [f"pc_{c}" for c in range(nC)] + meta]
    df.to_csv(args.out + ".tmp", index=False)
    os.replace(args.out + ".tmp", args.out)
    if fewshot:
        with open(os.path.splitext(args.out)[0] + "_fewshot_prompt.txt", "w") as f:
            f.write(fs)
    summ = dict(out=args.out, step=step, n_rows=len(df), s_per_item=float(np.mean(t_items)), secs=time.time() - t0,
                device=DEV, **{k: v for k, v in mps_mem_gb().items()})
    print(json.dumps(summ), flush=True)


if __name__ == "__main__":
    main()
