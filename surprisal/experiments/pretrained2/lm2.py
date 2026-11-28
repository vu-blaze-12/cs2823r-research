"""LM primitives for Qwen2.5-0.5B (adapted from experiments/pretrained/lm.py): batched sampling with a
shared-prefix KV cache, exact teacher-forced log2-probabilities, and a one-pass scan of many short
continuations that returns log2 P and per-decoder truncation survival (top-p / min-p) for every string.

Checkpoints are bf16 DELTAS (fine-tuned - base) of the trainable (non-embedding) parameters; the released
Qwen2.5-0.5B weights are bf16, so base + delta is reconstructed in fp32 with only the delta rounded.
"""
from __future__ import annotations

import math
import os
from collections import defaultdict

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache

DEV = os.environ.get("PT_DEVICE") or ("mps" if torch.backends.mps.is_available() else "cpu")
LN2 = math.log(2)
MODEL_ID = "Qwen/Qwen2.5-0.5B"
HERE = os.path.dirname(os.path.abspath(__file__))
KV_BYTES_PER_TOKEN = 24 * 2 * 2 * 64   # layers x (K,V) x kv-heads x head-dim, per element byte
TOPP = [0.9, 0.95, 0.99]
MINP = [0.02, 0.05, 0.1]


def load_tok():
    return AutoTokenizer.from_pretrained(MODEL_ID)


def load_model(dtype=torch.float32):
    m = AutoModelForCausalLM.from_pretrained(MODEL_ID, dtype=dtype)
    return m.to(DEV).eval()


def ckpt_path(name, step):
    return os.path.join(HERE, "ckpt", f"{name}_s{step}.pt")


def load_ckpt(name, step, sample_dtype=torch.bfloat16):
    """(fp32 model for teacher forcing, sampling model).  step 0 = the base model."""
    m32 = AutoModelForCausalLM.from_pretrained(MODEL_ID, dtype=torch.float32)
    if step > 0:
        ck = torch.load(ckpt_path(name, step), map_location="cpu")
        sd = m32.state_dict()
        with torch.no_grad():
            for k, dv in ck["delta"].items():
                sd[k].add_(dv.float())
    m32 = m32.to(DEV).eval()
    if sample_dtype == torch.float32:
        return m32, m32
    m16 = AutoModelForCausalLM.from_pretrained(MODEL_ID, dtype=sample_dtype)
    m16.load_state_dict({k: v.to(sample_dtype) for k, v in m32.state_dict().items()})
    return m32, m16.to(DEV).eval()


@torch.no_grad()
def _prefill(model, prefix):
    x = torch.tensor([prefix], device=DEV)
    cache = DynamicCache()
    out = model(input_ids=x, past_key_values=cache, use_cache=True, logits_to_keep=1)
    kv = [(l.keys, l.values) for l in cache.layers]
    return kv, out.logits[0, -1].float()


def _cache_from(kv, n):
    c = DynamicCache()
    for i, (k, v) in enumerate(kv):
        c.update(k.expand(n, -1, -1, -1).contiguous(), v.expand(n, -1, -1, -1).contiguous(), i)
    return c


def _rows_for(model, ctx_len, budget_gb=1.5, cap=512):
    """Batch rows such that the expanded KV cache stays within budget_gb."""
    b = next(model.parameters()).element_size()
    return int(max(16, min(cap, budget_gb * 2 ** 30 / (KV_BYTES_PER_TOKEN * b * max(ctx_len, 1)))))


class Sampler:
    """Samples continuations of `prefix` (+ an optional equal-length forced chunk per row).  A trace ends with
    the newline closing the Path line: 2 newlines if it starts with "Define", else 1."""

    def __init__(self, model, tok):
        self.model, self.tok = model, tok
        V = len(tok)
        nl = np.zeros(max(V, model.config.vocab_size), bool)
        for i in range(V):
            if "\n" in tok.decode([i]):
                nl[i] = True
        self.nl = torch.tensor(nl, device=DEV)
        self.define_id = tok.encode("Define")[0]

    @torch.no_grad()
    def sample(self, prefix, n, forced=None, max_new=160, temp=1.0, bs=None):
        kv, last = _prefill(self.model, prefix)
        flen = len(forced[0]) if forced is not None else 0
        bs = bs or _rows_for(self.model, len(prefix) + flen + max_new)
        texts = []
        for s in range(0, n, bs):
            b = min(bs, n - s)
            cache = _cache_from(kv, b)
            if forced is not None and flen:
                f = torch.tensor(forced[s:s + b], device=DEV)
                logits = self.model(input_ids=f, past_key_values=cache, use_cache=True, logits_to_keep=1).logits[:, -1].float()
                first_is_def = torch.tensor([r[0] == self.define_id for r in forced[s:s + b]], device=DEV)
                nl = self.nl[f].sum(1)
            else:
                f = None
                logits = last[None].expand(b, -1)
                first_is_def = None
                nl = torch.zeros(b, dtype=torch.long, device=DEV)
            out = []
            done = torch.zeros(b, dtype=torch.bool, device=DEV)
            for i in range(max_new):
                probs = torch.softmax(logits / temp, -1)
                nxt = torch.multinomial(probs, 1)[:, 0]
                out.append(nxt)
                if first_is_def is None:
                    first_is_def = nxt == self.define_id
                nl = nl + self.nl[nxt].long()
                done |= (nl >= 2) | ((nl >= 1) & ~first_is_def)
                if bool(done.all()):
                    break
                logits = self.model(input_ids=nxt[:, None], past_key_values=cache, use_cache=True).logits[:, -1].float()
            G = torch.stack(out, 1).cpu().numpy()
            for j in range(b):
                pre = self.tok.decode(forced[s + j]) if f is not None else ""
                texts.append(pre + self.tok.decode(G[j]))
            del cache
        return texts


@torch.no_grad()
def seq_log2p(model, prefix, conts, bs=None):
    """log2 P(cont | prefix) for many token-list continuations (exact, teacher forcing)."""
    kv, last = _prefill(model, prefix)
    lp_last = torch.log_softmax(last, -1)
    out = np.zeros(len(conts))
    groups = defaultdict(list)
    for i, c in enumerate(conts):
        groups[len(c)].append(i)
    for L, idx in groups.items():
        b = bs or max(4, min(_rows_for(model, len(prefix) + L, 1.0, 256), int(2 ** 28 / (L * model.config.vocab_size * 4))))
        for s in range(0, len(idx), b):
            ii = idx[s:s + b]
            x = torch.tensor([conts[i] for i in ii], device=DEV)
            cache = _cache_from(kv, len(ii))
            lg = model(input_ids=x, past_key_values=cache, use_cache=True).logits[:, :-1].float()
            lp = (lg.gather(2, x[:, 1:, None])[..., 0] - torch.logsumexp(lg, -1)).sum(1)
            del lg, cache
            lp = lp + lp_last[x[:, 0]]
            out[ii] = lp.cpu().numpy() / LN2
    return out


@torch.no_grad()
def scan(model, prefix, conts, bs=None):
    """For short continuations (DEF lines): log2 P(cont | prefix) and, per decoder, whether EVERY token of the
    continuation survives the truncation (top-p keeps the smallest prefix of the sorted distribution with mass
    >= p, so a token is kept iff the mass strictly above it is < p; min-p keeps tokens with prob >= p * max).
    Returns (log2p array, dict decoder -> bool array)."""
    kv, last = _prefill(model, prefix)
    out = np.zeros(len(conts))
    keep = {f"topp{t}": np.zeros(len(conts), bool) for t in TOPP} | {f"minp{m}": np.zeros(len(conts), bool) for m in MINP}
    groups = defaultdict(list)
    for i, c in enumerate(conts):
        groups[len(c)].append(i)
    V = model.config.vocab_size
    for L, idx in groups.items():
        b = bs or max(4, min(_rows_for(model, len(prefix) + L, 1.0, 256), int(2 ** 29 / (L * V * 4))))
        for s in range(0, len(idx), b):
            ii = idx[s:s + b]
            x = torch.tensor([conts[i] for i in ii], device=DEV)
            cache = _cache_from(kv, len(ii))
            lg = model(input_ids=x, past_key_values=cache, use_cache=True).logits[:, :-1].float()
            lg = torch.cat([last[None, None].expand(len(ii), 1, -1), lg], 1)        # (n, L, V): dist of token k
            del cache
            lpt = lg.gather(2, x[..., None])[..., 0] - torch.logsumexp(lg, -1)       # (n, L), no underflow
            out[ii] = lpt.sum(1).cpu().numpy() / LN2
            p = torch.softmax(lg, -1); del lg
            pt = p.gather(2, x[..., None])[..., 0]
            above = (p * (p > pt[..., None])).sum(-1)
            ratio = torch.exp(lpt - torch.log(p.max(-1).values))
            del p
            for t in TOPP:
                keep[f"topp{t}"][ii] = (above < t).all(1).cpu().numpy()
            for m in MINP:
                keep[f"minp{m}"][ii] = (ratio >= m).all(1).cpu().numpy()
    return out, keep


def _gather_kv(kv, idx):
    """kv: list of (K, V) with batch dim 0; returns a DynamicCache holding rows idx (a LongTensor on DEV)."""
    c = DynamicCache()
    for i, (k, v) in enumerate(kv):
        c.update(k.index_select(0, idx), v.index_select(0, idx), i)
    return c


def _edge_stats(logits, rows, toks, E=256):
    """logits (R, V) fp32; edges (rows[i], toks[i]).  Returns log p (nats), mass strictly above, p / max p."""
    lse = torch.logsumexp(logits, -1)
    r = torch.tensor(rows, device=logits.device); c = torch.tensor(toks, device=logits.device)
    lp = logits[r, c] - lse[r]
    lmax = logits.max(-1).values - lse
    p = torch.softmax(logits, -1)
    pc = p[r, c]
    above = torch.empty(len(rows), device=logits.device)
    for s in range(0, len(rows), E):
        pr = p.index_select(0, r[s:s + E])
        above[s:s + E] = (pr * (pr > pc[s:s + E, None])).sum(-1)
    ratio = torch.exp(lp - lmax[r])
    return lp.cpu().numpy(), above.cpu().numpy(), ratio.cpu().numpy()


@torch.no_grad()
def scan_trie(model, prefix, conts, budget_gb=1.0):
    """Same outputs as scan(), computed on the token trie of the continuations: every distinct prefix of the
    continuation set is forwarded exactly once (one token per trie level, re-using the parent's KV rows), and
    the next-token statistics are evaluated only for the trie's edges.  For the 2304 DEF lines this forwards
    ~2.6k tokens instead of ~21k.  Continuations are split into groups sharing their first g tokens, with g
    the smallest value that keeps the KV rows held for one trie level within budget_gb."""
    kv0, last = _prefill(model, prefix)
    n = len(conts)
    conts = [tuple(c) for c in conts]
    bpt = KV_BYTES_PER_TOKEN * next(model.parameters()).element_size()
    maxlen = max(map(len, conts))
    ctx = len(prefix) + maxlen
    edge = {}   # (node, child token) -> (lp, above, ratio)

    def add_edges(logits, nodes, children):
        rows = [i for i, u in enumerate(nodes) for _ in children[u]]
        toks = [t for u in nodes for t in children[u]]
        lp, ab, ra = _edge_stats(logits, rows, toks)
        for j, (i, t) in enumerate(zip(rows, toks)):
            edge[(nodes[i], t)] = (lp[j], ab[j], ra[j])

    children = defaultdict(set)
    for c in conts:
        for d in range(len(c)):
            children[c[:d]].add(c[d])
    children = {u: sorted(v) for u, v in children.items()}
    add_edges(last[None], [()], children)

    def kept_width(groups):   # max number of internal nodes at one depth (whose KV rows are kept) within a group
        w = 0
        for g in groups.values():
            for d in range(1, maxlen):
                w = max(w, len({c[:d] for c in g if len(c) > d + 1}))
        return w

    for gl in range(1, maxlen + 1):
        groups = defaultdict(list)
        for c in conts:
            groups[c[:gl]].append(c)
        if kept_width(groups) * ctx * bpt <= budget_gb * 2 ** 30:
            break
    R = max(1, int(budget_gb * 2 ** 30 / (ctx * bpt)))
    for g in groups.values():
        level_kv, row_of = kv0, {(): 0}
        for d in range(1, maxlen):
            nodes = sorted({c[:d] for c in g if len(c) > d})          # internal nodes at depth d
            if not nodes:
                break
            keep_next = any(len(c) > d + 1 for c in g)
            pidx = torch.tensor([row_of[u[:-1]] for u in nodes], device=DEV)
            toks = torch.tensor([u[-1] for u in nodes], device=DEV)
            new_kv = []
            for s in range(0, len(nodes), R):
                cache = _gather_kv(level_kv, pidx[s:s + R])
                lg = model(input_ids=toks[s:s + R, None], past_key_values=cache, use_cache=True).logits[:, -1].float()
                add_edges(lg, nodes[s:s + R], children)
                del lg
                if keep_next:
                    new_kv.append([(l.keys, l.values) for l in cache.layers])
                del cache
            if not keep_next:
                break
            level_kv = [(torch.cat([ch[i][0] for ch in new_kv]), torch.cat([ch[i][1] for ch in new_kv]))
                        for i in range(len(new_kv[0]))] if len(new_kv) > 1 else new_kv[0]
            row_of = {u: i for i, u in enumerate(nodes)}
            del new_kv
    out = np.zeros(n)
    keep = {f"topp{t}": np.ones(n, bool) for t in TOPP} | {f"minp{m}": np.ones(n, bool) for m in MINP}
    for i, c in enumerate(conts):
        for d in range(len(c)):
            lp, ab, ra = edge[(c[:d], c[d])]
            out[i] += lp
            for t in TOPP:
                keep[f"topp{t}"][i] &= bool(ab < t)
            for m in MINP:
                keep[f"minp{m}"][i] &= bool(ra >= m)
    return out / LN2, keep


def mps_mem_gb():
    if DEV != "mps":
        return dict()
    return dict(mps_alloc_gb=torch.mps.current_allocated_memory() / 2 ** 30,
                mps_driver_gb=torch.mps.driver_allocated_memory() / 2 ** 30)
