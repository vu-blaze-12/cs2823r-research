"""Keep large tensors off the host so several Qwen runs fit inside a C3 container's memory limit.

  python patch_qwen_gpu_mem.py QWEN_DIR      (idempotent; patches lm2.py and train.py in place)

lm2.py:   load weights straight to the GPU (device_map, needs accelerate); load checkpoint deltas onto the GPU.
train.py: keep the bf16 copy of the base weights on the GPU and compute checkpoint deltas there; torch.save then
          serialises the GPU tensors one at a time instead of building an fp32 copy of the model on the host.
Numerically identical: the same bf16 base, the same fp32 subtraction, the same bf16 delta.
"""
import os
import sys

d = sys.argv[1] if len(sys.argv) > 1 else "."


def patch(path, reps, marker):
    s = open(path).read()
    if marker in s:
        print("already patched", path); return
    for a, b in reps:
        assert s.count(a) == 1, ("patch anchor not found", path, a[:70])
        s = s.replace(a, b)
    open(path, "w").write(s)
    print("patched", path)


patch(os.path.join(d, "lm2.py"), [
    ("def load_model(dtype=torch.float32):\n    _need_model()\n    m = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=dtype)",
     "_DM = {\"device_map\": DEV} if DEV == \"cuda\" else {}\n\n\ndef load_model(dtype=torch.float32):\n    _need_model()\n    m = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=dtype, **_DM)"),
    ("    m32 = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=torch.float32)\n    ck = None",
     "    m32 = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=torch.float32, **_DM)\n    ck = None"),
    ("        ck = torch.load(ckpt_file, map_location=\"cpu\", weights_only=False)",
     "        ck = torch.load(ckpt_file, map_location=DEV if DEV == \"cuda\" else \"cpu\", weights_only=False)"),
    ("                sd[k].add_(dv.float())\n    return m32.to(DEV).eval(), ck",
     "                sd[k].add_(dv.to(sd[k].device).float())\n        ck[\"delta\"] = None\n    return m32.to(DEV).eval(), ck"),
], "_DM = ")

patch(os.path.join(d, "train.py"), [
    ("    base = {n: p.detach().to(\"cpu\", torch.bfloat16).clone() for n, p in named}",
     "    base = {n: p.detach().to(torch.bfloat16).clone() for n, p in named}   # GPU-resident (patch_qwen_gpu_mem)"),
    ("            delta = {n: (p.detach().to(\"cpu\", torch.float32) - base[n].float()).to(torch.bfloat16) for n, p in named}",
     "            delta = {n: (p.detach().float() - base[n].float()).to(torch.bfloat16) for n, p in named}"),
], "GPU-resident (patch_qwen_gpu_mem)")
