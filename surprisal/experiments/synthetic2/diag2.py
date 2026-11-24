"""Decode forced-definition samples on gap (new DEF) and comb (known DEF) items to locate failures.
  python diag2.py ckpt/RW_s2000.pt [n_items]"""
import sys, collections
import numpy as np, torch
from common2 import generate, load, max_new
from world2 import EOS, PAD, N_MACRO_SYM

def render(w, toks):
    out = []
    for t in toks:
        t = int(t)
        if t == PAD: break
        if t == EOS: out.append("EOS"); break
        if t == w.DEF: out.append("DEF")
        elif w.mtok(0) <= t < w.mtok(N_MACRO_SYM): out.append(f"m{t - w.mtok(0)}")
        elif 6 <= t < 6 + 2 * w.cfg.d: r = t - 6; out.append(f"o{r}({w.op_spec[r]}{'+' if w.op_sign[r] > 0 else '-'})")
        elif t >= w.vtok(0, 0): j, v = divmod(t - w.vtok(0, 0), w.cfg.V); out.append(f"{v}" + ("|" if j == w.cfg.d - 1 else ""))
        else: out.append(str(t))
    return " ".join(out)

def first_error(w, s, t, T):
    """classify failure by first deviating event"""
    ok, cid, steps, st = w.verify(s, t, T[None])
    return st[0], steps[0]

def main(path, n_items=12):
    torch.manual_seed(0)
    model, w, ck = load(path)
    for typ in ["gap", "comb"]:
        mac_uses, n_steps, stc = [], [], collections.Counter()
        for k, (s, t) in enumerate(w.test[typ][:n_items]):
            cs = w.solving_set(s, t) if typ == "gap" else w.pstar_concepts(s, t)
            c = cs[0]
            q = w.query(s, t)
            pre = torch.tensor([q + w.def_tokens(c, 0)]).repeat(64, 1)
            G = generate(model, pre, max_new(w) - 4)
            T = np.concatenate([pre[:, len(q):].numpy(), G], 1)
            ok, _, steps, st = w.verify(s, t, T)
            dl = np.array(t) - np.array(s)
            stc.update(st.tolist())
            mac = [(row == w.mtok(0)).sum() for row in T[:, 4:]]
            need = w.uses(c, dl)
            mac_uses.append((np.mean(mac), need))
            if k < 3:
                print(f"\n[{typ}] s={s} t={t} delta={dl.tolist()} concept eff={w.cvec[c].tolist()} uses_needed={need} L={abs(dl).sum()} succ={ok.mean():.2f}")
                for i in range(4):
                    print(f"  st={st[i]}  ", render(w, T[i]))
        print(f"\n{typ}: status counts {dict(stc)}; mean macro uses written vs needed:",
              np.round(np.mean([a for a, _ in mac_uses]), 2), np.round(np.mean([b for _, b in mac_uses]), 2))

main(sys.argv[1], *(int(a) for a in sys.argv[2:]))
