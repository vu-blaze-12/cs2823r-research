"""Model wrapper: prompts, prefix-forced sampling at T=1, teacher-forced surprisal."""
from __future__ import annotations

import math
import os

import mlx.core as mx
import numpy as np
from mlx_lm import load
from mlx_lm.models.cache import make_prompt_cache

MODELS = {
    "1.5b": "mlx-community/Qwen2.5-1.5B-Instruct-bf16",
    "0.5b": "mlx-community/Qwen2.5-0.5B-Instruct-bf16",
    "3b": "mlx-community/Qwen2.5-3B-Instruct-4bit",  # 4-bit (preliminary scale run)
    "3b16": "mlx-community/Qwen2.5-3B-Instruct-bf16",  # bf16 (idea-vs-execution test)
    "7b4": "mlx-community/Qwen2.5-7B-Instruct-4bit",  # 4-bit, optional third point
}

SYSTEM = "You are a helpful assistant that is good at arithmetic puzzles."

def build_user(nums, target, hint=None, style="short"):
    nums_str = ", ".join(str(x) for x in nums)
    u = (
        f"Using the numbers {nums_str}, create an expression that equals {target}. "
        "Use each number exactly once, with + - * / and parentheses.\n"
        "Work step by step. Each step combines two numbers with one operation and is "
        "written on its own line as \"a op b = c\". Use three steps, then write the final "
        "line as \"Answer: <expression>\" using the original numbers.\n"
        "Begin directly with the first step, no preamble.\n\n"
        "Example (numbers 3, 5, 7, 2; target 31):\n"
        "7 * 3 = 21\n5 * 2 = 10\n21 + 10 = 31\n"
        "Answer: 7 * 3 + 5 * 2\n\n"
        f"Now solve: numbers {nums_str}; target {target}."
    )
    if hint:
        u += f"\nHint: start with {hint}"
    return u


class LM:
    def __init__(self, key="1.5b"):
        self.repo = MODELS.get(key, key)
        # shared machine: cap MLX memory (GPU_MEM_GB exported by gpulock.py)
        gb = os.environ.get("COUNTDOWN_MEM_GB") or os.environ.get("GPU_MEM_GB", 8)
        mx.set_memory_limit(int(float(gb) * 1024**3))
        self.model, self.tok = load(self.repo)
        self.eos = set(self.tok.eos_token_ids)

    # ---------------- prompts
    def prompt_ids(self, user: str, prefix: str = "") -> list[int]:
        """Token ids of template(system, user) + assistant opener + prefix.

        The prefix is tokenised JOINTLY with the templated prompt (one encode of the
        full string), and we assert that the templated prompt's own tokens are a
        prefix of the result, so the hint tokens are a clean slice.
        """
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
        text = self.tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
        base = self.tok.encode(text, add_special_tokens=False)
        if not prefix:
            return base
        full = self.tok.encode(text + prefix, add_special_tokens=False)
        assert full[: len(base)] == base, "joint tokenisation crosses the prompt/hint boundary"
        return full

    # ---------------- sampling
    def sample(self, ids: list[int], n: int, max_tokens=256, temp=1.0, batch=64, seed=None):
        """n i.i.d. continuations of the token prefix `ids`, ancestral sampling at `temp`.

        Returns (texts, token_id_rows); rows include the terminating EOS if emitted.

        Own decode loop: prefill the shared prefix once (batch 1), tile the KV cache,
        then decode `batch` sequences in lockstep. Pure softmax sampling (no top-p/k),
        so samples follow exactly the distribution scored by `logprob_tokens`.
        """
        if seed is not None:
            mx.random.seed(seed)
        texts, toks = [], []
        for s in range(0, n, batch):
            k = min(batch, n - s)
            t, l = self._sample_batch(ids, k, max_tokens, temp)
            texts += t
            toks += l
        return texts, toks

    def _sample_batch(self, ids, B, max_tokens, temp):
        cache = make_prompt_cache(self.model)
        self.model(mx.array([ids[:-1]]), cache=cache)
        for c in cache:
            kk, vv = c.keys[..., : c.offset, :], c.values[..., : c.offset, :]
            c.keys = mx.repeat(kk, B, axis=0)
            c.values = mx.repeat(vv, B, axis=0)
        mx.eval([c.keys for c in cache] + [c.values for c in cache])
        eos = mx.array(sorted(self.eos))
        y = mx.array([[ids[-1]]] * B)
        done = mx.zeros((B,), dtype=mx.bool_)
        out = []
        for step in range(max_tokens):
            logits = self.model(y, cache=cache)[:, -1, :].astype(mx.float32)
            nxt = mx.random.categorical(logits / temp)
            nxt = mx.where(done, eos[0], nxt)
            done = done | (nxt[:, None] == eos[None, :]).any(axis=1)
            y = nxt[:, None]
            out.append(nxt)
            mx.eval(y, done)
            if step % 16 == 15 and bool(done.all()):
                break
        toks = np.array(mx.stack(out, axis=1)) if out else np.zeros((B, 0), int)
        texts, rows = [], []
        for row in toks:
            row = [int(t) for t in row]
            cut = next((i for i, t in enumerate(row) if t in self.eos), None)
            # keep the EOS token (it is part of the trajectory's probability)
            row = row[: cut + 1] if cut is not None else row
            texts.append(self.tok.decode([t for t in row if t not in self.eos]))
            rows.append(row)
        return texts, rows

    # ---------------- teacher forcing
    def logprob_tokens(self, ctx_ids: list[int], cont_ids: list[int]) -> np.ndarray:
        """Per-token natural-log probs of cont_ids given ctx_ids (T=1, full softmax)."""
        x = mx.array([ctx_ids + cont_ids])
        logits = self.model(x)[0].astype(mx.float32)
        lp = logits - mx.logsumexp(logits, axis=-1, keepdims=True)
        L = len(ctx_ids)
        idx = mx.array(cont_ids)
        sel = lp[L - 1 : L - 1 + len(cont_ids)]
        out = mx.take_along_axis(sel, idx[:, None], axis=-1)[:, 0]
        return np.array(out)

    def surprisal_bits(self, user: str, prefix: str, given: str = "") -> float:
        """S(prefix | q, given) in bits: -log2 P(prefix tokens | chat prompt + given)."""
        ctx = self.prompt_ids(user, given)
        full = self.prompt_ids(user, given + prefix)
        assert full[: len(ctx)] == ctx, "tokenization of given+prefix does not extend given"
        cont = full[len(ctx):]
        return float(-self.logprob_tokens(ctx, cont).sum() / math.log(2))
