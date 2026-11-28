"""Cor 13.1(a), exact form: for a DEF line x = (x_1..x_L) after query q,
    -log2 p_T(x|q) = (1/T)(-log2 p(x|q)) + (1 - 1/T) * sum_k H_{1/T}(p(.|q, x_<k))      (Renyi entropy, bits)
Over training (ckpt A -> B) the tempered change therefore splits into the rescaled untempered change and the change
in summed Renyi entropy along the line.  For each gap item we take the model's most probable solving DEF line at
ckpt A, and report both terms (and verify the identity numerically against direct tempered teacher forcing).

  SYN_DEVICE=cpu python renyi_check.py --run RW2 --a 1000 --b 12000 --temps 1.5 2
"""
import argparse
import os

import numpy as np
import torch

from common2 import DEV, HERE, LN2, def_strings, load


@torch.no_grad()
def line_terms(model, q, x, T):
    t = torch.tensor([q + x], device=DEV)
    lg = model(t)[0, len(q) - 1:-1].float()                     # (L, V) logits predicting x_k
    lp = torch.log_softmax(lg, -1)
    tok = torch.tensor(x, device=DEV)
    lp_x = lp.gather(1, tok[:, None])[:, 0]
    a = 1.0 / T
    renyi = torch.logsumexp(a * lp, -1) / (1 - a)              # nats: H_a = log(sum p^a) / (1 - a)
    lpT = torch.log_softmax(lg / T, -1).gather(1, tok[:, None])[:, 0]
    return (-lp_x.sum() / LN2).item(), (renyi.sum() / LN2).item(), (-lpT.sum() / LN2).item()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="RW2"); ap.add_argument("--a", type=int, default=1000); ap.add_argument("--b", type=int, default=12000)
    ap.add_argument("--temps", type=float, nargs="+", default=[1.5, 2.0]); ap.add_argument("--max_items", type=int, default=40)
    a = ap.parse_args()
    ck = lambda s: os.path.join(HERE, "ckpt", f"{a.run}{'' if s == 12000 else f'_s{s}'}.pt")
    mA, w, _ = load(ck(a.a)); mB, _, _ = load(ck(a.b))
    ds = def_strings(w); strings = [x for x, _, _ in ds]; cid = np.array([c for _, c, _ in ds])
    from common2 import seq_log2p
    res = {T: [] for T in a.temps}
    for (s, t) in w.test["gap"][:a.max_items]:
        q = w.query(s, t)
        idx = np.nonzero(np.isin(cid, w.solving_set(s, t)))[0]
        lpA = seq_log2p(mA, q, [strings[i] for i in idx])
        x = strings[idx[int(np.argmax(lpA))]]
        for T in a.temps:
            SA, RA, STA = line_terms(mA, q, x, T); SB, RB, STB = line_terms(mB, q, x, T)
            res[T].append((SA, SB, RA, RB, STA, STB))
    for T, rows in res.items():
        r = np.array(rows)
        dS1 = r[:, 1] - r[:, 0]; dR = r[:, 3] - r[:, 2]; dST = r[:, 5] - r[:, 4]
        pred = dS1 / T + (1 - 1 / T) * dR
        print(f"T={T}: mean dS_1 {dS1.mean():+.2f}  dS_T measured {dST.mean():+.2f}  = dS_1/T {dS1.mean() / T:+.2f} "
              f"+ (1-1/T) dRenyi {((1 - 1 / T) * dR).mean():+.2f}   [identity max abs err {np.abs(pred - dST).max():.1e}]  "
              f"ratio dS_T/dS_1 {dST.mean() / dS1.mean():.2f} vs 1/T {1 / T:.2f}", flush=True)


if __name__ == "__main__":
    main()
