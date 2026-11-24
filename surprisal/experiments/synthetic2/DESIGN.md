# World 2: a reaction world (E2 generalisation test)

Goal: test whether the imitation-horizon result of world 1 (experiments/synthetic RESULTS §7: distance to
snapshot-gap discoveries rises with training, carried by invention bits) holds in a structurally different
world, and fix world 1's open problem: the forced-definition acceptance gate (new-definition success ≥ 0.5×
known-definition success) failed there (0.08 vs 0.63).

## Why this world

World 1 is graph navigation: using a primitive requires knowing where it leads in a memorised graph, so a
definition the model has never planned with is of little use (the exploitation gap). World 2 is **abelian
and explicit**: the state is a vector of species counts written out after every step. Whether a primitive
helps, and how often to use it, follows from the definition and the residual `t − state`. No memorised
reachability is needed. If the gate passes here, the invention/exploitation split is clean. If the horizon
also appears, it is not an artefact of world 1's exploitation gap.

## World (shared by v1 and v2)

- **State (mixture).** d = 4 species with counts in {0..9}, written as d tokens (each token names its species
  and value).
- **Base reactions.** 2d = 8 hidden reactions `o_r`. Reaction `o_r` changes one species by ±1. The map
  r → (species, sign) is a hidden random permutation, learned only from the corpus.
- **Paper format.**

      BOS Q s_1..s_d t_1..t_d SEP [DEF m o_x o_y ...] step ... step EOS

  - A base step is `o_r S`, where S is the full new mixture.
  - A macro step writes each constituent reaction and each intermediate mixture: `m o_x S1 o_y S2 …`.
  - A macro step counts as **one** step against the budget K.
- **Verifier (exact).** Every written mixture must equal the previous mixture plus the named reaction's
  effect, and stay in range. A macro step must copy the DEF's reactions in order. The trace must end at t with
  1 ≤ steps ≤ K. Any order of steps is accepted.
- **Corpus process P_*.** A uniformly random shortest derivation using only corpus operations:
  - If the base length L = |t − s|₁ ≤ K: no DEF.
  - Else, if a KNOWN concept reaches t within K: one is chosen uniformly among those of minimal length, with
    macro symbol m uniform, the DEF in canonical order, and a uniformly random ordering of the multiset of steps.
  - Else (gap): the shortest base derivation, which exceeds the budget and so fails.

  `log2 P_*(trace)` is exact (multinomial count of orderings). Checked against 40k samples: frequencies match
  and the support sums to 1.
- **Item types.** 60 held-out (s, t) pairs each, all with L ≤ 10:
  - *base*: L ≤ K, so S_* = 0;
  - *comb*: L > K, a known concept solves it, so S_* = 0;
  - *gap*: no known concept solves it, a new one does, so S_* = ∞.

  For gap items, `P(D|q) = Σ_{solving DEF strings} P(DEF|q) P(D|q,DEF)` is an exact identity. The first DEF line
  partitions traces, and only a solving DEF can succeed within budget.
- **Model.** The world-1 GPT (`experiments/synthetic/model.py`, imported unchanged) plus learned absolute
  position embeddings (`model2.py`). Reason: the next step depends on the *latest* mixture, which NoPE + token
  shift cannot locate. Evaluation never exceeds training lengths, so position extrapolation does not arise.
  3.47M parameters (d = 256, 4 layers, 8 heads), XM3 recipe.

## v1 (`world2.py`, run RW): 32 pair concepts, 16 known / 16 new at random — gate FAILED

- **Concepts.** Unordered pairs of base reactions with non-zero net effect: 24 two-species pairs plus 8
  doubles. K = 6.
- **Gate** (`gate2.py`, 30 comb + 30 gap items):

  | step | forced known DEF (comb) | forced solving new DEF (gap) | ratio |
  |---|---|---|---|
  | 1k | 0.51 | 0.14 | 0.28 |
  | 2k | 0.73 | 0.14 | 0.19 |

  The ratio falls as training improves known-macro use.
- **Diagnosis** (`diag2.py`): *execution* of a new macro generalises (invalid mixtures are rare). *Planning*
  does not. With a known macro forced, the model writes exactly the needed number of macro uses (2.42 vs
  2.42). With a new macro it under-uses it (2.18 vs 3.0): it spends unit steps on species the macro already
  covers, then stops at its learned 6-step length and ends at the wrong mixture.
- **Same failure as world 1.** With only 16 corpus macros, each one is learned as a memorised token with its
  own "when to use" rule, rather than by reading the DEF line.

## v2 (`world2b.py`, runs RW2*): large pool, held-out structural class, normal form

1. **Large primitive pool.**
   - A concept is a multiset of 2–3 base reactions that never moves a species both ways. There are 120.
   - A use saves (size − 1) steps. K = 5.
   - P_* picks uniformly among the known concepts of minimal length. All 92 known concepts occur in the
     corpus (mean tie set 2.7 per paper).
   - So a memorised per-macro rule does not pay; reading the DEF line does.
2. **Held-out structural class.**
   - NEW = every concept that touches **both species 0 and 1** (28 concepts: an operator pair the corpus never
     composes, for any signs or sizes). KNOWN = the other 92.
   - Each new concept is inferable from corpus material: its reactions are all used, and compositions
     touching species 0, or species 1, are both common.
   - But P_* never defines or uses one, so S_* = ∞ on gap items.
3. **Normal form.**
   - Papers write all compound steps first, then the unit reactions in uniformly random order.
   - P_* is uniform over shortest normal-form derivations (exact). The verifier still accepts any order.
   - "Use m again?" becomes a local applicability test on the residual, not a count over a random interleaving.
4. **DEF syntax.** The DEF line is closed by SEP (`DEF m o_x o_y [o_z] SEP`), since its length varies.

The acceptance gate is unchanged (forced solving-new ≥ 0.5× forced known; placebo must not help), checked
on an early checkpoint before the long runs.

## Measurements (`evaluate2.py`, per checkpoint, conventions of `evaluate_macro.py`)

- **Distance.** S by N = 512 samples at T = 1, censored at 0.5/N.
- **KL(P_*‖P_M | q).** Exact log P_* per trace, Monte Carlo over 128 P_* traces (the support is up to
  ~10⁵ orderings), with standard error.
- **Definition probabilities.** P_M of every DEF string, by teacher forcing over all orders and symbols.
- **Gap items.**
  - invention = −log2 P_M(any solving DEF);
  - exploitation = −log2 P(D | canonical solving DEF forced), floored at 0.5/64 when there are 0 successes,
    as in world 1;
  - the exact stratified S over all solving DEF strings, with a censoring bound;
  - decomposition: any-new bits + selection bits, with chance = −log2(|C_i| / |C_new|).
- **Comb items.** P(D | P_*'s own known DEF forced).
- **Breadth** (`--matrix`). Gap items × (all new + a sample of known) canonical DEFs, 64 samples each.
