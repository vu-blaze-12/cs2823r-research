"""World-2 model: the world-1 GPT (experiments/synthetic/model.py, imported unchanged) plus learned
absolute position embeddings, and query roles for the start / target mixtures.

Why positions: in world 2 the next step depends on the *latest* mixture (written d tokens per step),
which needs recency; NoPE + token-shift (world 1, where the current node is always the previous
token) cannot express that reliably.  Every world-2 evaluation trace is within training lengths, so
position extrapolation (the reason for NoPE in world 1) is not an issue.
"""
from __future__ import annotations

import os
import sys

import torch
import torch.nn as nn

SYN1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "synthetic")
if SYN1 not in sys.path:
    sys.path.insert(0, SYN1)
from model import GPT, GPTConfig  # noqa: E402  (world-1 model, unchanged)

MAX_POS = 160


class GPT2W(GPT):
    def __init__(self, c: GPTConfig, n_species: int = 4):
        super().__init__(c)
        self.n_species = n_species
        self.pos = nn.Embedding(MAX_POS, c.d)
        nn.init.normal_(self.pos.weight, std=0.02)

    def _embed(self, idx):
        T = idx.shape[1]
        role = torch.zeros(T, dtype=torch.long, device=idx.device)
        d = self.n_species
        role[2:2 + d] = 1
        role[2 + d:2 + 2 * d] = 2
        return self.tok(idx) + self.role(role)[None] + self.pos(torch.arange(T, device=idx.device))[None]

    def step(self, tok, caches):
        t = caches[0]["k"].shape[2]  # position of the new token
        x = self.tok(tok)[:, None] + self.role.weight[0] + self.pos.weight[t]
        new = []
        for blk, c in zip(self.blocks, caches):
            x, c2 = blk(x, c)
            new.append(c2)
        return self.head(self.lnf(x[:, -1])), new
