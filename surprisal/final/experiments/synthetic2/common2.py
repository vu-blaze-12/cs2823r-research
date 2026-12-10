"""Shared helpers for world 2: loading, sampling (world-1 `measure.generate`), teacher forcing."""
from __future__ import annotations

import os
import sys
from collections import defaultdict

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
SYN1 = os.path.join(HERE, "..", "synthetic")
if SYN1 not in sys.path:
    sys.path.insert(0, SYN1)
from measure import DEV, LN2, generate, surprisal_ci  # noqa: E402,F401  (world-1 code, unchanged)
from model import GPTConfig  # noqa: E402

from model2 import GPT2W  # noqa: E402
from world2 import World2, World2Config  # noqa: E402


def make_world(wcfg: dict):
    if wcfg.get("version") == "v2debut":
        from world2d import make_world2d
        return make_world2d(wcfg)
    if wcfg.get("version") == "v2":
        from world2b import World2b, World2bConfig
        wcfg = dict(wcfg); wcfg["new_pair"] = tuple(wcfg["new_pair"])
        return World2b(World2bConfig(**wcfg))
    return World2(World2Config(**wcfg))


def load(path, device=DEV):
    ck = torch.load(path, map_location="cpu", weights_only=False)
    world = make_world(ck["world_cfg"])
    model = GPT2W(GPTConfig(**ck["model_cfg"]), n_species=world.cfg.d)
    model.load_state_dict(ck["model"])
    return model.to(device).eval(), world, ck


@torch.no_grad()
def seq_log2p(model, prefix, conts, device=DEV, bs=2048):
    """log2 P_M(cont | prefix) for many continuations (grouped by length)."""
    out = np.zeros(len(conts))
    groups = defaultdict(list)
    for i, c in enumerate(conts):
        groups[len(c)].append(i)
    for L, idx in groups.items():
        for s in range(0, len(idx), bs):
            ii = idx[s:s + bs]
            x = torch.tensor([prefix + conts[i] for i in ii], device=device)
            lp = torch.log_softmax(model(x)[:, :-1].float(), -1)
            tok = lp.gather(2, x[:, 1:, None])[..., 0][:, len(prefix) - 1:]
            out[ii] = tok.sum(1).cpu().numpy() / LN2
    return out


@torch.no_grad()
def seq_log2p_pairs(model, seqs, plen, device=DEV, bs=1024):
    """log2 P_M(seq[plen:] | seq[:plen]) for full sequences of possibly different prefixes."""
    out = np.zeros(len(seqs))
    groups = defaultdict(list)
    for i, c in enumerate(seqs):
        groups[len(c)].append(i)
    for L, idx in groups.items():
        for s in range(0, len(idx), bs):
            ii = idx[s:s + bs]
            x = torch.tensor([seqs[i] for i in ii], device=device)
            lp = torch.log_softmax(model(x)[:, :-1].float(), -1)
            tok = lp.gather(2, x[:, 1:, None])[..., 0][:, plen - 1:]
            out[ii] = tok.sum(1).cpu().numpy() / LN2
    return out


def max_new(world):
    c = world.cfg
    ms = getattr(c, "max_size", 2)
    return (3 + ms) + c.K * (1 + ms * (1 + c.d)) + 2 * (1 + c.d) + 1   # a full-budget macro trace plus slack


def def_strings(w):
    """All DEF lines: list of (tokens, concept id or -2, canonical?)."""
    if hasattr(w, "all_def_strings"):
        return w.all_def_strings()
    from world2 import N_MACRO_SYM
    out = []
    for x in range(2 * w.cfg.d):
        for y in range(2 * w.cfg.d):
            c = w._eff2c.get(tuple(int(v) for v in w.op_vec[x] + w.op_vec[y]), -2)
            for m in range(N_MACRO_SYM):
                out.append(([w.DEF, w.mtok(m), w.otok(x), w.otok(y)], c, c >= 0 and (x, y) == w.concepts[c]))
    return out


def forced(model, w, s, t, defs, n):
    """Sample n continuations after each forced DEF line (token lists, possibly of different lengths).
    Returns success (len(defs), n) and status (len(defs), n)."""
    q = w.query(s, t)
    succ = np.zeros((len(defs), n), bool); stat = np.zeros((len(defs), n), np.int64)
    groups = defaultdict(list)
    for i, dt in enumerate(defs):
        groups[len(dt)].append(i)
    chunk = max(1, int(os.environ.get("FORCED_ROWS", "4096")) // n)  # bound MPS memory; results unchanged
    for L, idx_all in groups.items():
        for c0 in range(0, len(idx_all), chunk):
            idx = idx_all[c0:c0 + chunk]
            pre = torch.tensor([q + defs[i] for i in idx]).repeat_interleave(n, 0)
            G = generate(model, pre, max_new(w) - L)
            ok, _, _, st = w.verify(s, t, np.concatenate([pre[:, len(q):].numpy(), G], 1))
            succ[idx] = ok.reshape(len(idx), n); stat[idx] = st.reshape(len(idx), n)
    return succ, stat
