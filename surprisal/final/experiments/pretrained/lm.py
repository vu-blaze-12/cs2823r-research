"""LM primitives for Qwen2.5-0.5B on MPS: batched sampling with a shared-prefix KV cache, and exact
teacher-forced log2-probabilities of many continuations of one prefix."""
from __future__ import annotations

import math
import os
from collections import defaultdict

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache

DEV = os.environ.get("PT_DEVICE") or "mps" if torch.backends.mps.is_available() else "cpu"
LN2 = math.log(2)
MODEL_ID = "Qwen/Qwen2.5-0.5B"


def load_tok():
    return AutoTokenizer.from_pretrained(MODEL_ID)


def load_model(path=None, dtype=torch.float32):
    m = AutoModelForCausalLM.from_pretrained(path or MODEL_ID, dtype=dtype)
    return m.to(DEV).eval()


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


class Sampler:
    """Samples continuations of `prefix` (+ an optional equal-length forced chunk per row)."""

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
    def sample(self, prefix, n, forced=None, max_new=64, bs=512, temp=1.0):
        """prefix: token list. forced: None or list (len n) of equal-length token lists appended per row.
        Returns list of n decoded strings (forced text + generated text)."""
        kv, last = _prefill(self.model, prefix)
        texts = []
        for s in range(0, n, bs):
            b = min(bs, n - s)
            cache = _cache_from(kv, b)
            if forced is not None and len(forced[0]):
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
                # a trace ends with the newline that closes the Path line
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
def seq_log2p(model, prefix, conts, bs=24):
    """log2 P(cont | prefix) for many token-list continuations (exact, teacher forcing)."""
    kv, last = _prefill(model, prefix)
    lp_last = torch.log_softmax(last, -1)
    out = np.zeros(len(conts))
    groups = defaultdict(list)
    for i, c in enumerate(conts):
        groups[len(c)].append(i)
    for L, idx in groups.items():
        for s in range(0, len(idx), bs):
            ii = idx[s:s + bs]
            x = torch.tensor([conts[i] for i in ii], device=DEV)
            cache = _cache_from(kv, len(ii))
            lg = model(input_ids=x, past_key_values=cache, use_cache=True).logits[:, :-1]
            lp = (lg.gather(2, x[:, 1:, None])[..., 0].float() - torch.logsumexp(lg.float(), -1)).sum(1)
            del lg, cache
            lp = lp + lp_last[x[:, 0]]
            out[ii] = lp.cpu().numpy() / LN2
    return out
