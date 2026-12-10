"""ChronoGPT architecture (modded-nanoGPT variant), adapted from manelalab's ChronoGPT_inference.py (MIT).

Differences from the reference file: no KV cache / HF hub mixin; parameters are held in bf16 (the
reference casts every Linear weight and both embeddings to bf16 inside forward anyway, so outputs are
identical); rotary tables stay fp32 as in the reference.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


def norm(x):
    return F.rms_norm(x, (x.size(-1),))


class CastedLinear(nn.Linear):
    def __init__(self, i, o):
        super().__init__(i, o, bias=False)

    def forward(self, x):
        return F.linear(x, self.weight.type_as(x))


class Rotary(nn.Module):
    def __init__(self, dim, max_seq_len=4096):
        super().__init__()
        f = (1 / 1024) ** torch.linspace(0, 1, steps=dim // 4, dtype=torch.float32)
        f = torch.cat([f, f.new_zeros(dim // 4)])
        t = torch.arange(max_seq_len, dtype=torch.float32)
        th = torch.einsum("i,j -> ij", t, f)
        self.register_buffer("cos", th.cos(), persistent=False)
        self.register_buffer("sin", th.sin(), persistent=False)

    def forward(self, x):
        cos, sin = self.cos[None, : x.size(-3), None, :], self.sin[None, : x.size(-3), None, :]
        x1, x2 = x.float().chunk(2, dim=-1)
        return torch.cat((x1 * cos + x2 * sin, x1 * (-sin) + x2 * cos), 3).type_as(x)


class Attn(nn.Module):
    def __init__(self, dim, nh):
        super().__init__()
        self.nh, self.hd = nh, dim // nh
        self.c_q, self.c_k, self.c_v, self.c_proj = (CastedLinear(dim, dim) for _ in range(4))
        self.lambdas = nn.Parameter(torch.tensor([0.5, 0.5]))
        self.rotary = Rotary(self.hd)

    def forward(self, x, ve):
        B, T = x.shape[:2]
        q = self.c_q(x).view(B, T, self.nh, self.hd)
        k = self.c_k(x).view(B, T, self.nh, self.hd)
        v = self.c_v(x).view(B, T, self.nh, self.hd)
        v = self.lambdas[0] * v + (self.lambdas[1] * ve.view_as(v) if ve is not None else 0)
        q, k = self.rotary(norm(q)), self.rotary(norm(k))
        y = F.scaled_dot_product_attention(q.transpose(1, 2), k.transpose(1, 2), v.transpose(1, 2), is_causal=True)
        return self.c_proj(y.transpose(1, 2).contiguous().view(B, T, -1))


class MLP(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.c_fc, self.c_proj = CastedLinear(dim, 4 * dim), CastedLinear(4 * dim, dim)

    def forward(self, x):
        return self.c_proj(F.relu(self.c_fc(x)).square())


class Block(nn.Module):
    def __init__(self, dim, nh):
        super().__init__()
        self.attn, self.mlp = Attn(dim, nh), MLP(dim)
        self.lambdas = nn.Parameter(torch.tensor([1.0, 0.0]))

    def forward(self, x, ve, x0):
        x = self.lambdas[0] * x + self.lambdas[1] * x0
        x = x + self.attn(norm(x), ve)
        return x + self.mlp(norm(x))


class ValueEmbedding(nn.Module):
    def __init__(self, V, dim):
        super().__init__()
        self.embed = nn.ModuleList([nn.Embedding(V, dim) for _ in range(3)])


class ChronoGPT(nn.Module):
    def __init__(self, vocab_size=50304, num_layers=52, num_heads=12, model_dim=1536):
        super().__init__()
        self.embed = nn.Embedding(vocab_size, model_dim)
        self.blocks = nn.ModuleList([Block(model_dim, num_heads) for _ in range(num_layers)])
        self.value_embeds = ValueEmbedding(vocab_size, model_dim)
        self.lm_head = CastedLinear(model_dim, vocab_size)
        self.n_enc = num_layers // 2
        self.n_dec = num_layers - self.n_enc
        self.skip_weights = nn.Parameter(torch.ones(self.n_dec))

    @torch.inference_mode()
    def forward(self, idx):
        # idx: (B, T) long. Returns fp32 logits (B, T, V) with the model's tanh soft-cap.
        x0 = norm(self.embed(idx).bfloat16())
        x = x0
        base = [e(idx).bfloat16() for e in self.value_embeds.embed]
        h = self.n_enc
        ve = [base[i] if i < 3 else None for i in range(h)] + [base[i - (h - 3)] if i >= h - 3 else None for i in range(h)]
        skips = []
        for i in range(self.n_enc):
            x = self.blocks[i](x, ve[i], x0)
            skips.append(x)
        for i in range(self.n_dec):
            x = x + self.skip_weights[i] * skips.pop()
            x = self.blocks[h + i](x, ve[h + i], x0)
        logits = self.lm_head(norm(x)).float()
        return 15 * torch.tanh(logits / 15)


def load_chrono(path, device="mps"):
    """Build on the meta device (no random init), assign bf16 copies of the checkpoint tensors directly
    on `device`, then rebuild the fp32 rotary tables (non-persistent buffers)."""
    with torch.device("meta"):
        m = ChronoGPT()
    if path.startswith("hf-stream:"):   # zero-disk: stream the HF checkpoint straight to the device
        from stream_fetch import stream_state_dict
        sd = stream_state_dict(path.split(":", 1)[1], device=device)
    elif path.endswith(".safetensors"):   # bf16 copy written by stream_fetch.py
        from safetensors import safe_open
        with safe_open(path, framework="pt", device="cpu") as f:
            sd = {k: f.get_tensor(k).to(device=device, dtype=torch.bfloat16) for k in f.keys()}
    else:
        sd = torch.load(path, map_location="cpu", mmap=True, weights_only=True)
        sd = {k: v.to(device=device, dtype=torch.bfloat16) for k, v in sd.items()}
    missing, unexpected = m.load_state_dict(sd, strict=False, assign=True)
    assert not unexpected and not missing, (missing, unexpected)
    del sd
    for mod in m.modules():
        if isinstance(mod, Rotary):
            r = Rotary(m.blocks[0].attn.hd)
            mod.cos, mod.sin = r.cos.to(device), r.sin.to(device)
    return m.eval()
