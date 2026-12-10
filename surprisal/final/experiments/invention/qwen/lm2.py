"""LM primitives for the Qwen2.5 ladder (adapted from experiments/pretrained/lm.py): batched sampling with a
shared-prefix KV cache, exact teacher-forced log2-probabilities, and a one-pass scan of many short
continuations that returns log2 P and per-decoder truncation survival (top-p / min-p) for every string.

Checkpoints are bf16 DELTAS (fine-tuned - base) of the trainable (non-embedding) parameters; the released
Qwen2.5 weights are bf16, so base + delta is reconstructed in fp32 with only the delta rounded.

Model selection (invention ladder, 2026-12-08): set_size("0.5B" | "1.5B" | "3B") picks a pinned base model from
SIZES.  The 1.5B / 3B revisions are those of LADDER_PREREG_reference.md; the 0.5B revision is the snapshot of
Qwen/Qwen2.5-0.5B used locally for the pretrained2 arm (that arm did not pin one).  The teammate's RW_MODEL /
RW_REVISION environment variables still work and take effect when set_size() is not called.
Device: PT_DEVICE if set, else cuda > mps > cpu.
"""
from __future__ import annotations

import math
import os
from collections import defaultdict

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache

DEV = os.environ.get("PT_DEVICE") or ("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
LN2 = math.log(2)
SIZES = {
    "0.5B": ("Qwen/Qwen2.5-0.5B", "060db6499f32faf8b98477b0a26969ef7d8b9987"),
    "1.5B": ("Qwen/Qwen2.5-1.5B", "8faed761d45a263340a0528343f099c05c9a4323"),
    "3B": ("Qwen/Qwen2.5-3B", "3aab1f1954e9cc14eb9509a215f9e5ca08227a9b"),
    "7B": ("Qwen/Qwen2.5-7B", "d149729398750b98c0af14eb82c78cfe92750796"),   # PREREG Addendum D (untied embeddings)
}
MODEL_ID = os.environ.get("RW_MODEL")
MODEL_REVISION = os.environ.get("RW_REVISION")
HERE = os.path.dirname(os.path.abspath(__file__))


def set_size(size):
    """Select the pinned base model for a ladder size (module-global, read at call time by the loaders)."""
    global MODEL_ID, MODEL_REVISION
    MODEL_ID, MODEL_REVISION = SIZES[size]
    return MODEL_ID, MODEL_REVISION


def _need_model():
    if not MODEL_ID:
        raise RuntimeError("No model selected: call lm2.set_size(size) or set RW_MODEL / RW_REVISION")


def kv_elements_per_token(model):
    cfg = model.config
    head_dim = getattr(cfg, "head_dim", cfg.hidden_size // cfg.num_attention_heads)
    return cfg.num_hidden_layers * 2 * cfg.num_key_value_heads * head_dim
TOPP = [0.9, 0.95, 0.99]
MINP = [0.02, 0.05, 0.1]


def load_tok():
    _need_model()
    return AutoTokenizer.from_pretrained(MODEL_ID, revision=MODEL_REVISION)


_DM = {"device_map": DEV} if DEV == "cuda" else {}


def load_model(dtype=torch.float32):
    _need_model()
    m = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=dtype, **_DM)
    return m.to(DEV).eval()


def load_delta_model(ckpt_file=None):
    """fp32 model for teacher forcing: the pinned base, plus the bf16 delta of ckpt_file (None = base, step 0)."""
    _need_model()
    m32 = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=torch.float32, **_DM)
    ck = None
    if ckpt_file is not None:
        ck = torch.load(ckpt_file, map_location=DEV if DEV == "cuda" else "cpu", weights_only=False)
        sd = m32.state_dict()
        missing = [k for k in ck["delta"] if k not in sd]
        assert not missing, f"delta keys not in model: {missing[:3]}"
        with torch.no_grad():
            for k, dv in ck["delta"].items():
                sd[k].add_(dv.to(sd[k].device).float())
        ck["delta"] = None
    return m32.to(DEV).eval(), ck


def ckpt_path(name, step):
    return os.path.join(HERE, "ckpt", f"{name}_s{step}.pt")


def load_ckpt(name, step, sample_dtype=torch.bfloat16):
    """(fp32 model for teacher forcing, sampling model).  step 0 = the base model."""
    m32 = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=torch.float32)
    if step > 0:
        ck = torch.load(ckpt_path(name, step), map_location="cpu")
        sd = m32.state_dict()
        with torch.no_grad():
            for k, dv in ck["delta"].items():
                sd[k].add_(dv.float())
    m32 = m32.to(DEV).eval()
    if sample_dtype == torch.float32:
        return m32, m32
    m16 = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=sample_dtype)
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


def _rows_for(model, ctx_len, budget_gb=4.0, cap=512):
    """Batch rows such that the expanded KV cache stays within budget_gb."""
    b = next(model.parameters()).element_size()
    return int(max(16, min(cap, budget_gb * 2 ** 30 / (kv_elements_per_token(model) * b * max(ctx_len, 1)))))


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
def scan_trie(model, prefix, conts, budget_gb=2.0):
    """Same outputs as scan(), computed on the token trie of the continuations: every distinct prefix of the
    continuation set is forwarded exactly once (one token per trie level, re-using the parent's KV rows), and
    the next-token statistics are evaluated only for the trie's edges.  For the 2304 DEF lines this forwards
    ~2.6k tokens instead of ~21k.  Continuations are split into groups sharing their first g tokens, with g
    the smallest value that keeps the KV rows held for one trie level within budget_gb."""
    kv0, last = _prefill(model, prefix)
    n = len(conts)
    conts = [tuple(c) for c in conts]
    bpt = kv_elements_per_token(model) * next(model.parameters()).element_size()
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
    if DEV == "cuda":
        return dict(cuda_alloc_gb=torch.cuda.memory_allocated() / 2 ** 30,
                    cuda_peak_gb=torch.cuda.max_memory_allocated() / 2 ** 30)
    if DEV == "mps":
        return dict(mps_alloc_gb=torch.mps.current_allocated_memory() / 2 ** 30,
                    mps_driver_gb=torch.mps.driver_allocated_memory() / 2 ** 30)
    return dict()
