"""Minimal decoder-only transformer.

Length-invariant by construction: no positional embeddings (NoPE) in attention; local order comes
from a learned causal token-shift (x_t mixed with x_{t-1}) in every block, and the two query slots
(source, target) get a role embedding.  This removes position extrapolation as a confound when
derivations longer than any training derivation are tested (k > k_train).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import torch
import torch.nn as nn
import torch.nn.functional as Fn

from world import Q


@dataclass
class GPTConfig:
    vocab_size: int = 212
    d: int = 256
    n_layer: int = 6
    n_head: int = 8
    mlp_mult: int = 4
    dropout: float = 0.0


class Block(nn.Module):
    def __init__(self, c: GPTConfig):
        super().__init__()
        self.ln1 = nn.LayerNorm(c.d)
        self.shift = nn.Linear(c.d, c.d, bias=False)  # token-shift: local order information
        self.qkv = nn.Linear(c.d, 3 * c.d, bias=False)
        self.proj = nn.Linear(c.d, c.d, bias=False)
        self.ln2 = nn.LayerNorm(c.d)
        self.mlp = nn.Sequential(nn.Linear(c.d, c.mlp_mult * c.d), nn.GELU(), nn.Linear(c.mlp_mult * c.d, c.d))
        self.n_head = c.n_head
        self.drop = c.dropout
        nn.init.zeros_(self.shift.weight)

    def forward(self, x, cache=None):
        """cache: None (full causal pass) or dict with k, v, last_h from earlier positions;
        when given, x holds only the new positions.  Returns (x, new_cache)."""
        B, T, C = x.shape
        h = self.ln1(x)
        first_prev = cache["last_h"][:, None] if cache is not None else torch.zeros_like(h[:, :1])
        prev = torch.cat([first_prev, h[:, :-1]], 1)
        hs = h + self.shift(prev)
        q, k, v = self.qkv(hs).split(C, dim=2)
        q, k, v = (t.view(B, T, self.n_head, C // self.n_head).transpose(1, 2) for t in (q, k, v))
        if cache is not None:
            k = torch.cat([cache["k"], k], 2)
            v = torch.cat([cache["v"], v], 2)
            assert T == 1, "incremental decoding is one token at a time"
            a = Fn.scaled_dot_product_attention(q, k, v)
        else:
            a = Fn.scaled_dot_product_attention(q, k, v, is_causal=True,
                                                dropout_p=self.drop if self.training else 0.0)
        x = x + self.proj(a.transpose(1, 2).reshape(B, T, C))
        return x + self.mlp(self.ln2(x)), {"k": k, "v": v, "last_h": h[:, -1]}


class GPT(nn.Module):
    def __init__(self, c: GPTConfig):
        super().__init__()
        self.c = c
        self.tok = nn.Embedding(c.vocab_size, c.d)
        self.role = nn.Embedding(3, c.d)  # 0 other, 1 query source, 2 query target
        self.blocks = nn.ModuleList(Block(c) for _ in range(c.n_layer))
        self.lnf = nn.LayerNorm(c.d)
        self.head = nn.Linear(c.d, c.vocab_size, bias=False)
        self.head.weight = self.tok.weight
        self.apply(self._init)
        for n, p in self.named_parameters():
            if n.endswith("proj.weight") or n.endswith("mlp.2.weight"):
                nn.init.normal_(p, std=0.02 / math.sqrt(2 * c.n_layer))

    @staticmethod
    def _init(m):
        if isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, std=0.02)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, std=0.02)

    def n_params(self):
        return sum(p.numel() for p in self.parameters())

    def _embed(self, idx):
        role = torch.zeros_like(idx)
        if idx.shape[1] > 3:
            is_q = (idx[:, 1] == Q).long()
            role[:, 2] = is_q
            role[:, 3] = 2 * is_q
        return self.tok(idx) + self.role(role)

    def forward(self, idx):
        x = self._embed(idx)
        for blk in self.blocks:
            x, _ = blk(x)
        return self.head(self.lnf(x))

    def prefill(self, idx):
        """Full pass over a prefix (length >= 4); returns last-position logits and a KV cache."""
        x = self._embed(idx)
        caches = []
        for blk in self.blocks:
            x, c = blk(x)
            caches.append(c)
        return self.head(self.lnf(x[:, -1])), caches

    def step(self, tok, caches):
        """One incremental decoding step for tokens tok (n,) (role 0: never a query slot)."""
        x = self.tok(tok)[:, None] + self.role.weight[0]
        new = []
        for blk, c in zip(self.blocks, caches):
            x, c2 = blk(x, c)
            new.append(c2)
        return self.head(self.lnf(x[:, -1])), new
