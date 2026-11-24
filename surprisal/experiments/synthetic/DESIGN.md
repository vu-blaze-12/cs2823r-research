# E2 design: discoveries that need a never-used primitive (macro world)

Goal: build items where the corpus process `P_*` has success probability exactly 0 (`S_* = ∞`,
a *conceptual gap*), next to items where `S_* = 0` (*combinational*), in one world where both
`P_*` and the model are known exactly.  Then test theory.md v2 §5 T-A:

- **imitation sandwich**: `S_* − E_{P_M(·|D)} log2 P_M/P_* ≤ S_M(D) ≤ S_* + E_{P_*(·|D)} log2 P_*/P_M`;
- **gap lemma**: if `P_*(D|q) = 0` then `P_M(D|q) ≤ TV(P_M,P_*) ≤ sqrt(KL(P_*‖P_M)/2)`, i.e.
  `S_M ≥ ½·log2(2/KL_nats)`;
- **prediction (inverse scaling for conceptual leaps)**: as imitation improves (training steps, size),
  `S_M` on combinational items falls towards `S_* = 0`, while `S_M` on gap items rises or stays flat.

## Status / revision (v2, implemented)

v1 (as first written below: macro step `m Y`, implicit two-hop lookup, 12 known concepts) was trained to 8k steps
and failed the acceptance test: with the correct *new* definition forced, gap success was 0.00 (59% invalid
edges) versus 0.48 for a forced corpus definition on macro items. It measured "cannot execute an unseen
composition in one forward pass" (cf. Wang et al. 2024, grokked implicit reasoning does not generalise OOD), not
a conceptual gap. **v2** decouples *using* a definition from *inventing* it: a macro step is written `m Z Y` with
the intermediate node explicit (two ordinary edge lookups; still ONE step against the budget K), and
|C_known| = |C_new| = 18 so the DEF mechanism is meta-learned on more concepts. The leap is only the decision to
write `DEF m r_x r_y` for an unused composition, which `P_*` never does, so `S_* = ∞` is preserved.
`diagnose_macro.py` is the acceptance test. All results in RESULTS.md use v2 (`--explicit_mid --n_known 18`).

## World

Same hidden graph as E1 (n = 200, out-degree b = 3, R = 6 labels).  Two additions:

1. **Step budget K = 4.** A derivation is accepted only if it has at most K steps.  Every corpus
   trace has ≤ K steps, so the budget is part of the corpus process, not a test-time trick.
2. **Macros (the primitive).** A *concept* is a composition `c = (r_x, r_y)` of two relations
   (36 possible).  A paper may begin its reasoning with a definition line `DEF m r_x r_y`, where
   `m ∈ {m0..m3}` is a fresh symbol chosen uniformly at random per paper.  After the definition,
   the step `m Y` from node `X` is valid iff `edge(edge(X, r_x), r_y) = Y`, and counts as ONE step.
   Format: `BOS Q A B SEP [DEF m r_x r_y] A (r|m) node ... EOS`, at most one DEF line.

Concepts are split into `C_known` (12 compositions, used in the corpus) and `C_new` (24, never
defined, never used, never named anywhere in the corpus).

## Corpus process `P_*` (exactly computable)

For a query (A, B) with base distance d:

- d ≤ K: a uniformly random shortest base path, no DEF (identical to the E1 corpus).
- d > K: let `C_ok = {c ∈ C_known : d_c(A,B) ≤ K}` where `d_c` is the shortest-path length in the
  graph augmented with c-edges.  If `C_ok ≠ ∅`: pick c uniformly from the c's of minimal `d_c`, write
  `DEF m c` (m uniform), then a uniformly random shortest augmented path.
- If `C_ok = ∅` (the snapshot has no concept that solves it): write the shortest base path anyway
  (which exceeds the budget, so it fails).  This makes `P_*(D|q) = 0` exact for gap items while
  `P_*` remains a full-support-on-its-own-outputs distribution, so `KL(P_*‖P_M)` is defined and
  exactly computable by enumerating `P_*`'s outputs and teacher-forcing them through M.

Corpus pairs: all eligible pairs with d ≤ 8 that are not held out, subsampled at rate p_train;
macro papers therefore teach (i) the DEF syntax, (ii) how to execute a defined composition, and
(iii) when a definition is needed (budget), on 12 concepts.

## Item types (held out from the corpus)

- **E1-type** (d ≤ K, no macro needed): `S_* = 0`.
- **Combinational macro items** (d > K, `C_ok ≠ ∅`): `S_* = 0`.
- **Gap items** (d > K, `C_ok = ∅`, but some `c ∈ C_new` has `d_c ≤ K`): `S_* = ∞`.  Each gap item
  is tagged with its *solving set* `C_i ⊆ C_new`.

## Desiderata from the review, and how they are met

| Requirement | Mechanism |
|---|---|
| Primitive never used by `P_*` on the test items | `C_new` never appears in the corpus; on gap items `P_*` provably fails (budget). |
| Inferable in principle from corpus structure, not an unseen edge | `c ∈ C_new` is a composition of relations whose edges are all in the corpus; the DEF mechanism is learned from `C_known`.  An unbiased "theorist" with the corpus could construct it. |
| Leakage control: definition consistent with ≥ 2 answers | `DEF m r_x r_y` names a relation, not a path or a target; it is consistent with every query and, for each gap item, typically with several valid ≤K paths.  Count of distinct valid paths given the definition is logged per item. |
| Breadth / column structure | One definition `c` helps every gap item with `c ∈ C_i` (tens of items per concept); placebo = a `C_new` definition with `c ∉ C_i`; in-corpus hints (waypoints on base paths, `C_known` definitions) as the "available material" ladder. |
| Exact `S_*`, gap lemma | `P_*` enumerable ⇒ per-query `KL(P_*‖P_M)` exact; plot `S_M` vs `½·log2(2/KL)`. |

## Measurements

For checkpoints along training (steps 1k … end) and for 2–3 model sizes:

1. `S_M(D|q)` for the three item types (N = 4096 samples, T = 1, Clopper–Pearson, censored bounds).
2. `S_M(D|q, h)` for hints: (a) forced `DEF m c` with `c ∈ C_i` (the concept), (b) placebo `c ∉ C_i`,
   (c) a `C_known` definition, (d) in-corpus waypoint prefixes along the shortest base path.
   Residual `R = S(D | q, H_avail)` with `H_avail` = best in-corpus hint; value of the concept
   `V(N | A)`.
3. Item × definition value matrix `V[i, c]` over gap items × `C_new`, column breadth
   `b_c = #{i : V̂[i,c] > τ}` with confidence; compare to the ground-truth solving sets (AUC).
4. Per-query `KL(P_*‖P_M)` (bits and nats) and held-out loss on `P_*` derivations, against `S_M`
   on gap items (gap lemma), and the upper sandwich `S_M ≤ KL` on `S_* = 0` items.
5. Mass on off-corpus behaviour: `P_M(trace starts with DEF c, c ∈ C_new)` by teacher forcing,
   summed over `c` and m — the mechanism of any gap-item success.

## Predictions and falsifiers

- Combinational items (E1-type and macro): `S_M` decreases with steps/size, approaching 0.
- Gap items: `S_M` is high, and rises (or stays flat) with steps/size as the off-corpus mass
  `P_M(DEF c ∈ C_new)` shrinks; *falsified* if `S_M` on gap items falls with imitation quality as fast
  as on combinational items.
- Forcing the right definition collapses gap residuals (`S(D|q, DEF c) ≈ S` of a combinational item);
  placebo definitions do not; in-corpus waypoint hints leave the residual high (they cannot reduce
  the step count).
- `V[i, c]` is column-structured (block per concept), recovering `C_i` with AUC near 1.

## Known pitfalls

- *Planning at the first token*: the model must choose the definition before writing the path
  (Bachmann & Nagarajan 2024, "The pitfalls of next-token prediction").  Teacher forcing makes later
  path tokens easy and can starve the DEF decision of signal; this inflates `S_M` on combinational
  macro items too.  We report the DEF-choice accuracy separately.
- *Smoothing vs. generalisation*: a model may put mass on unseen `DEF c` purely from embedding
  smoothing of the relation tokens; that is exactly the off-corpus mass T-A says imitation removes,
  so it is the quantity of interest, not a confound.
- *Executing an unseen composition*: even given `DEF c`, using `m` requires a 2-hop lookup the
  model has only practised for `C_known`; failure here is "cannot use a definition" and is measured
  by `S(D|q, DEF c)` on the gap items.
