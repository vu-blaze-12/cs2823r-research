"""Running example of discovery_distance.tex (RW2 gap item 21 of 40, world seed 0).

Recomputes every number the paper quotes for the example from stored files only (CPU; no model is loaded):
  experiments/synthetic2/world2b.py                      world, concepts, verifier, P_* concepts
  experiments/synthetic2/results/RW2_s{500,1000,2000,4000,8000}_items.csv, RW2_items.csv (12k)
                                                          columns pc_*, p_strat, S_strat, succ, N, p_def_solving
  experiments/synthetic2/results/trunc_RW2.csv            reachability under truncation
  experiments/synthetic2/results/novelty_tilt_eps0.01.csv RW2 class-tilt beta* at step 12000

Run from paper/v2:  ../../.venv/bin/python running_example.py > running_example.out
"""
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SYN = os.path.normpath(os.path.join(HERE, "..", "..", "experiments", "synthetic2"))
RES = os.path.join(SYN, "results")
sys.path.insert(0, SYN)
from world2b import World2b, World2bConfig  # noqa: E402

S0, T0 = (4, 4, 0, 4), (6, 6, 1, 7)
NAMES = "ABCD"
w = World2b(World2bConfig(seed=0))
dl = np.array(T0) - np.array(S0)


def cname(c):
    return "{" + ", ".join(NAMES[w.op_spec[r]] + ("+" if w.op_sign[r] > 0 else "-") for r in w.concepts[c]) + "}"


print("== Item and world (Section 2.2 box) ==")
gap40 = w.test["gap"][:40]
idx = [i for i, (s, t) in enumerate(gap40) if tuple(s) == S0 and tuple(t) == T0]
print(f"item: gap item {idx[0] + 1} of 40 in world seed 0;  s={S0}  t={T0}")
print("reaction effects:", ", ".join(f"o{r}={NAMES[w.op_spec[r]]}{'+' if w.op_sign[r] > 0 else '-'}" for r in range(8)))
print(f"residual {tuple(int(x) for x in dl)}, base length L={int(np.abs(dl).sum())}, budget K={w.cfg.K}")
print(f"concepts: {len(w.concepts)} total, {len(w.new)} new, {len(w.known)} known")
best_known = min(w.Lc(c, dl) for c in w.known)
print(f"fewest steps with any one known concept: {best_known};  P_* concepts for this item: {w.pstar_concepts(S0, T0)} (empty = gap)")
sol = w.solving_set(S0, T0)
cons = [c for c in w.new if all(w.cvec[c][j] == 0 or np.sign(w.cvec[c][j]) == np.sign(dl[j]) for j in range(4))]
print("solving new concepts:", [cname(c) for c in sol], " canonical DEF: DEF m " + " ".join(f"o{r}" for r in w.concepts[sol[0]]) + " SEP")
print("direction-consistent new concepts (%d):" % len(cons), [cname(c) for c in cons])
n_strings = math.factorial(len(w.concepts[sol[0]])) * 4  # all orderings of 3 distinct reactions x 4 names
print(f"solving DEF strings: {n_strings}")
print(f"uniform chance 1/{len(w.new)} = {1/len(w.new):.3f};  direction-aware chance {len(sol)}/{len(cons)} = {len(sol)/len(cons):.2f}")
print(f"chance in bits: B = -log2({len(cons)}/{len(w.new)}) = {-math.log2(len(cons)/len(w.new)):.2f};  "
      f"C = -log2({len(sol)}/{len(cons)}) = {-math.log2(len(sol)/len(cons)):.2f}")
toks = w._render(S0, sol[0], 0, [("m",), ("m",), ("o", 0), ("o", 2)])
ok, cid, steps, status = w.verify(S0, T0, np.array([toks]))
print(f"verifier on the printed solution (m, m, o0, o2): success={bool(ok[0])}, steps={int(steps[0])}")

print("\n== Model numbers, RW2 (Sections 2.5, 5.1, 6.1, 6.4) ==")
rows = {}
for step in [500, 1000, 2000, 4000, 8000, 12000]:
    f = os.path.join(RES, f"RW2_s{step}_items.csv" if step < 12000 else "RW2_items.csv")
    d = pd.read_csv(f)
    r = d[(d.type == "gap") & (d.s == str(S0)) & (d.t == str(T0))].iloc[0]
    pc = np.array([r[f"pc_{c}"] for c in range(len(w.concepts))])
    pnew, pcons, psol, p = pc[w.new].sum(), pc[cons].sum(), pc[sol].sum(), float(r.p_strat)
    rows[step] = dict(pnew=pnew, pcons=pcons, psol=psol, p=p, S=float(r.S_strat), succ=int(r.succ), N=int(r.N))
    A = -math.log2(pnew); B = -math.log2(pcons / pnew); C = -math.log2(psol / pcons); E = -math.log2(p / psol)
    print(f"step {step:>5}: P(any new DEF)={pnew:.3g}  A={A:.2f}  B={B:.2f} (filter {pcons/pnew:.2f})  "
          f"C={C:.2f} (within-filter {psol/pcons:.2f})  E={E:.2f} (forced success {p/psol:.2f})  "
          f"A+B+C+E={A+B+C+E:.2f}  S_strat={r.S_strat:.2f}  invention={-math.log2(psol):.2f}  "
          f"per-sample p={p:.3g}  cov1024={1-(1-p)**1024:.3f}  cov16384={1-(1-p)**16384:.3f}  unforced {r.succ}/{r.N}")
a, b = rows[500], rows[12000]
print(f"any-new probability fell by a factor of {a['pnew']/b['pnew']:.0f}, i.e. {math.log2(a['pnew']/b['pnew']):.2f} bits (500 -> 12k)")
N = b["N"]
print(f"naive sampling bound with 0/{N} successes: S > log2 {N} - log2 ln 20 = {math.log2(N) - math.log2(math.log(20)):.2f} bits")

print("\n== Truncation (Section 6.2) ==")
tr = pd.read_csv(os.path.join(RES, "trunc_RW2.csv"))
tr = tr[(tr.type == "gap") & (tr.s == str(S0)) & (tr.t == str(T0))]
for _, r in tr.iterrows():
    print(f"step {int(r.step):>5}: n_strings={int(r.n_strings)}  reachable top-p 0.95={bool(r['topp0.95'])}  "
          f"top-p 0.99={bool(r['topp0.99'])}  min-p 0.05={bool(r['minp0.05'])}")

print("\n== Class tilt at the final checkpoint (Section 6.4) ==")
t = pd.read_csv(os.path.join(RES, "novelty_tilt_eps0.01.csv"))
beta = float(t[(t.run == "RW2") & (t.step == 12000)].beta_star.iloc[0])
print(f"beta* = {beta} (RW2, step 12000, class tilt; novelty_tilt_eps0.01.csv)")
Z = 1 + (2 ** beta - 1) * b["pnew"]
pt = 2 ** beta * b["p"] / Z
print(f"Z = 1 + (2^beta - 1) * {b['pnew']:.3g} = {Z:.4f};  tilted per-sample success = {pt:.4f} "
      f"(step-500 untilted: {a['p']:.4f});  cov1024 tilted = {1-(1-pt)**1024:.3f} vs untilted {1-(1-b['p'])**1024:.3f}")
print(f"within-filter share at 12k (sharpness of the surviving preference): {b['psol']/b['pcons']:.2f}")
