"""Cor 13.1(c) on a pretrained LM: is a snapshot-gap discovery reachable at all under truncated decoding?

  PT_DEVICE=cpu python trunc_qwen.py --steps 0 50 100 200 500 1000

Qwen2.5-0.5B fine-tuned on the graph world (run Q05). Step 0 is the base model with the few-shot prompt, as in
evaluate.py. For each item, every relevant DEF line is teacher-forced: the solving concepts x 4 symbols on gap
items, and P_*'s concepts x 4 symbols on macro items. An item is reachable under a decoder iff some such line
keeps every token inside the truncation set: top-p in {0.9, 0.95, 0.99}, min-p in {0.02, 0.05, 0.1}.
Writes results/trunc_Q05.csv.
"""
from __future__ import annotations

import argparse
import os

import numpy as np
import pandas as pd
import torch

from evaluate import load_ckpt
from lm import DEV, load_tok
from textworld import N_MACRO_SYM, TextWorld

HERE = os.path.dirname(os.path.abspath(__file__))
TOPP = [0.9, 0.95, 0.99]
MINP = [0.02, 0.05, 0.1]


@torch.no_grad()
def survive(model, pre, conts):
    keep = {f"topp{t}": False for t in TOPP} | {f"minp{m}": False for m in MINP}
    for c in conts:
        x = torch.tensor([pre + c], device=DEV)
        p = torch.softmax(model(input_ids=x).logits[0, len(pre) - 1:-1].float(), -1)   # (L, V)
        tk = torch.tensor(c, device=DEV)
        pt = p.gather(1, tk[:, None])[:, 0]
        above = (p * (p > pt[:, None])).sum(-1)
        ratio = pt / p.max(-1).values
        for t in TOPP:
            keep[f"topp{t}"] |= bool((above < t).all())
        for m in MINP:
            keep[f"minp{m}"] |= bool((ratio >= m).all())
    return keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, nargs="+", default=[0, 50, 100, 200, 500, 1000])
    ap.add_argument("--n_items", type=int, default=30)
    a = ap.parse_args()
    tok = load_tok(); tw = TextWorld(tok); w = tw.w
    defs = {(c, m): tok.encode(tw.def_line(c, m)) for c in range(len(w.concepts)) for m in range(N_MACRO_SYM)}
    rows = []
    for step in a.steps:
        m32, _ = load_ckpt("Q05", step)
        fs = tw.fewshot_prompt() if step == 0 else ""
        for typ in ["gap", "macro"]:
            for (A, B) in w.mtest[typ][:a.n_items]:
                target = w.solving_set(A, B) if typ == "gap" else w.pstar_concepts(A, B)
                if not len(target):
                    continue
                pre = tok.encode(fs + tw.query(A, B))
                r = survive(m32, pre, [defs[(c, m)] for c in target for m in range(N_MACRO_SYM)])
                rows.append(dict(step=step, type=typ, A=A, B=B, n_target=len(target), **r))
        df = pd.DataFrame([r for r in rows if r["step"] == step])
        print(step, df.groupby("type")[[k for k in df.columns if k.startswith(("topp", "minp"))]].mean().round(3)
              .to_string(), flush=True)
        del m32
    pd.DataFrame(rows).to_csv(os.path.join(HERE, "results", "trunc_Q05.csv"), index=False)


if __name__ == "__main__":
    main()
