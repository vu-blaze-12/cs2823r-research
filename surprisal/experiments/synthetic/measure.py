"""Measurement primitives: batched sampling, vectorised exact verification, teacher forcing,
censored surprisal estimates."""
from __future__ import annotations

import math
import os

import numpy as np
import torch
from scipy.stats import beta

from model import GPT, GPTConfig
from world import EOS, L_MAX, PAD, World, WorldConfig

DEV = os.environ.get("SYN_DEVICE") or ("mps" if torch.backends.mps.is_available() else "cpu")
LN2 = math.log(2)


def load(path, device=DEV):
    ck = torch.load(path, map_location="cpu", weights_only=False)
    if ck.get("world") == "macro":
        from macro import MacroConfig, MacroWorld
        world = MacroWorld(MacroConfig(**ck["world_cfg"]))
    else:
        world = World(WorldConfig(**ck["world_cfg"]))
    model = GPT(GPTConfig(**ck["model_cfg"]))
    model.load_state_dict(ck["model"])
    return model.to(device).eval(), world, ck


@torch.no_grad()
def generate(model, prefixes, max_new, temp=1.0, device=DEV):
    """prefixes: LongTensor (n, P) (all same length). Returns np.int64 (n, max_new), PAD after EOS."""
    x = prefixes.to(device)
    n = x.shape[0]
    done = torch.zeros(n, dtype=torch.bool, device=device)
    out = []
    logits, cache = model.prefill(x)
    for i in range(max_new):
        logits = logits.float()
        if temp == 0:
            nxt = logits.argmax(-1)
        else:
            nxt = torch.multinomial(torch.softmax(logits / temp, -1), 1).squeeze(1)
        nxt = torch.where(done, torch.full_like(nxt, PAD), nxt)
        out.append(nxt)
        done |= nxt == EOS
        if bool(done.all()) or i == max_new - 1:
            break
        logits, cache = model.step(nxt, cache)
    G = torch.stack(out, 1).cpu().numpy()
    if G.shape[1] < max_new:
        G = np.concatenate([G, np.full((n, max_new - G.shape[1]), PAD)], 1)
    return G


STATUS = {0: "ok", 1: "wrong_end", 2: "malformed", 3: "invalid_edge", 4: "too_long"}


def verify_batch(world: World, A, B, T):
    """Exact verifier, vectorised over rows.
    A, B: int arrays (n,). T: (n, len) tokens *after* the trace's initial source token.
    Returns success (n,), steps (n,), status (n,) [codes in STATUS], last node (n,)."""
    n = T.shape[0]
    need = 2 * L_MAX + 2
    if T.shape[1] < need:
        T = np.concatenate([T, np.full((n, need - T.shape[1]), PAD)], 1)
    A, B = np.broadcast_to(A, (n,)), np.broadcast_to(B, (n,))
    x = A.copy()
    alive = np.ones(n, bool)
    succ = np.zeros(n, bool)
    steps = np.zeros(n, np.int64)
    status = np.full(n, 4)
    off_r, off_n = 6, 6 + world.cfg.R
    for s in range(L_MAX + 1):
        t0, t1 = T[:, 2 * s], T[:, 2 * s + 1]
        eos = alive & (t0 == EOS)
        good = eos & (x == B) & (steps > 0)
        succ |= good
        status[good] = 0
        status[eos & ~good] = 1
        alive &= ~eos
        if s == L_MAX:
            break
        well = (t0 >= off_r) & (t0 < off_n) & (t1 >= off_n)
        status[alive & ~well] = 2
        alive &= well
        r = np.where(well, t0 - off_r, 0)
        y = np.where(well, t1 - off_n, 0)
        valid = world.edge[x, r] == y
        status[alive & ~valid] = 3
        alive &= valid
        x = np.where(alive, y, x)
        steps += alive
    return succ, steps, status, x


@torch.no_grad()
def teacher_forced_bits(model, prefix, cont, device=DEV):
    """Per-token surprisal (bits) of `cont` given `prefix` (token lists), one forward pass."""
    toks = torch.tensor([prefix + cont], device=device)
    lp = torch.log_softmax(model(toks)[0, :-1].float(), -1)
    tgt = toks[0, 1:]
    bits = -(lp[torch.arange(len(tgt)), tgt] / LN2).cpu().numpy()
    return bits[len(prefix) - 1:]


@torch.no_grad()
def next_dist(model, prefixes, device=DEV):
    """Next-token probabilities for a batch of equal-length prefixes."""
    x = torch.as_tensor(np.asarray(prefixes), device=device)
    return torch.softmax(model(x)[:, -1].float(), -1).cpu().numpy()


def surprisal_ci(k, n, alpha=0.05):
    """Point estimate and Clopper-Pearson CI for S = -log2 p.  If k == 0 the point estimate is
    censored: we return the one-sided (1-alpha) lower bound on S and flag it."""
    lo = beta.ppf(alpha / 2, k, n - k + 1) if k > 0 else 0.0
    hi = beta.ppf(1 - alpha / 2, k + 1, n - k) if k < n else 1.0
    if k == 0:
        p_up = 1 - alpha ** (1 / n)  # one-sided upper bound on p
        return dict(S=-math.log2(p_up), S_lo=-math.log2(p_up), S_hi=math.inf, censored=True)
    return dict(S=-math.log2(k / n), S_lo=-math.log2(hi), S_hi=-math.log2(lo) if lo > 0 else math.inf,
                censored=False)


def log2_n_half(p):
    """log2 of best-of-N budget giving success prob 1/2."""
    if p <= 0:
        return math.inf
    if p >= 1:
        return 0.0
    return math.log2(max(1.0, LN2 / -math.log1p(-p)))
