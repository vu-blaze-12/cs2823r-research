"""Load Qwen weights directly onto the GPU (device_map) so host RAM stays small when several runs share a machine.
Applied to lm2.py in place; idempotent. Numerically identical: same fp32 weights, same delta arithmetic."""
import sys
p = sys.argv[1] if len(sys.argv) > 1 else "lm2.py"
s = open(p).read()
if "_DM = " in s:
    print("already patched"); sys.exit(0)
rep = [
    ("def load_model(dtype=torch.float32):\n    _need_model()\n    m = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=dtype)",
     "_DM = {\"device_map\": DEV} if DEV == \"cuda\" else {}\n\n\ndef load_model(dtype=torch.float32):\n    _need_model()\n    m = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=dtype, **_DM)"),
    ("    m32 = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=torch.float32)\n    ck = None",
     "    m32 = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION, dtype=torch.float32, **_DM)\n    ck = None"),
    ("                sd[k].add_(dv.float())\n    return m32.to(DEV).eval(), ck",
     "                sd[k].add_(dv.to(sd[k].device).float())\n    return m32.to(DEV).eval(), ck"),
]
for a, b in rep:
    assert s.count(a) == 1, ("patch anchor not found", a[:60])
    s = s.replace(a, b)
open(p, "w").write(s)
print("patched", p)
