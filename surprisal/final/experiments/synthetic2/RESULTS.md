# World 2 (reaction world): does the imitation horizon generalise beyond graph navigation?

The design is in `DESIGN.md`.

**Code.**
- `world2b.py`: the world, exact P_*, and the verifier.
- `model2.py`: the world-1 GPT plus absolute positions.
- `train2.py`: the XM3 recipe.
- `evaluate2.py`: per-checkpoint measurements.
- `gate2.py`: the acceptance gate.
- `ngram2.py`: the counting baseline.
- `analyze2.py`: tables, CIs and the figure.
- `run_chain.sh`: the full pipeline.

v1 (`world2.py`, run RW) is kept for the record.

**Runs.** Each run is 3.47M params, AdamW with wd 0.1, cosine schedule, 12k steps, with checkpoints at 0.5k, 1k, 2k, 4k, 8k and 12k:
- RW2: world seed 0, model seed 0;
- RW2r1: replicate, world seed 1, model seed 1;
- RW2ls: label smoothing 0.05, otherwise as RW2.

**Evaluation.**
- 40 held-out items per type, N = 512 samples, 64 forced samples per solving DEF string.
- All CIs are paired item-bootstrap 95% intervals (4000 resamples).

![fig](figures/fig_W2_horizon_RW2_RW2ls_RW2r1.png)

## 1. Design in one paragraph

- **Mixtures.** A mixture is 4 species counts (0–9), written out in full after every step.
- **Base reactions.** There are 8 hidden base reactions, each changing one species by ±1.
- **Primitives.**
  - A primitive is a multiset of 2–3 reactions (120 in all), defined by `DEF m o_x o_y [o_z] SEP`.
  - It is executed explicitly as `m o_x S1 o_y S2 [o_z S3]` and counts as one step.
  - The step budget is K = 5.
- **Known and new.**
  - NEW is the structural class of all 28 compositions that touch both species 0 and 1. The corpus never composes this pair.
  - The 92 KNOWN compositions are all used by P_*.
- **The corpus process P_*.**
  - P_* is a uniformly random shortest normal-form derivation: compound steps first, then unit steps in random order.
  - Its probabilities are exact.
- **Item types.**
  - Gap items (S_* = ∞) need a new composition.
  - Comb items need a known one.
  - Base items need none.

## 2. Acceptance gate: passes (v2); failed in v1

| | forced known DEF on comb | forced solving new DEF on gap | ratio | placebo new DEF on gap | irrelevant new DEF on base (vs. unforced) |
|---|---|---|---|---|---|
| v1 RW, 1k | 0.51 | 0.14 | 0.28 [0.18, 0.41] | 0 | 0.23 (0.87) |
| v1 RW, 2k | 0.73 | 0.14 | **0.19** | 0 | 0.27 (0.96) |
| **v2 RW2, 1k** (`gate2.py`, 30 + 30 items) | 0.86 | 0.76 | **0.88** | **0** | 0.03 (0.89) |

**v1.** In v1 (32 pair concepts, 16 known and 16 new at random), the model executed new macros correctly but under-used them: 2.18 uses against 3.0 needed, while for known macros it wrote exactly the 2.42 needed. It then hit its learned length prior. This is world 1's failure: corpus macros are memorised tokens, not read definitions.

**v2.** v2 combines a large per-paper pool, a held-out structural class and the normal form. The gate passes at 0.88.

**Placebos never help.** Placebo definitions give 0 on gap items, structurally. On base items an irrelevant definition hurts.

**Along training** (from `evaluate2.py`, 40 items), the gate ratio drifts down:

| run | 0.5k | 1k | 2k | 4k | 8k | 12k |
|---|---|---|---|---|---|---|
| RW2 | 0.89 | 0.89 | 0.71 | 0.71 | 0.59 | 0.54 |
| RW2r1 | — | 0.74 | — | 0.59 | — | **0.40** |

Using a new definition stays good but slowly degrades. RW2r1 drops below the gate at 12k, so a weak exploitation horizon appears late.

## 3. Results (RW2, replicate RW2r1 in brackets where given)

Per-item means, in bits:

| step | base S | comb S | gap S | invention | exploitation | S_strat (exact weighted, censored LB) | any-new | selection (chance 4.73) | KL gap | KL comb |
|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 1.81 | 3.39 | 7.98 | 5.75 | 2.24 | 8.19 | 5.11 | 0.64 | 56.4 | 4.5 |
| 1k | 0.17 | 0.92 | 8.68 | 8.07 | 0.62 | 8.71 | 7.33 | 0.74 | 53.9 | 1.6 |
| 2k | 0.06 | 0.27 | 12.42 | 11.04 | 1.37 | 12.66 | 9.81 | 1.23 | 78.8 | 0.8 |
| 4k | 0.03 | 0.35 | 15.09 | 13.98 | 1.11 | 15.12 | 11.56 | 2.42 | 82.8 | 1.0 |
| 8k | 0.01 | 0.02 | 15.33 | 13.48 | 1.85 | 15.79 | 10.93 | 2.55 | 112.4 | 0.08 |
| 12k | 0.002 | 0.008 | **18.16** | **16.03** | 2.13 | 19.59 | 13.96 | 2.07 | 111.6 | 0.02 |

At most 7.5% of gap items are censored at any checkpoint, in either the exploitation term or S_strat.

**(a) Gap distance rises while combinational distance falls. Yes, in both seeds.**

| | RW2 | RW2r1 |
|---|---|---|
| gap S, 1k → 12k | **+9.5 [+8.1, +10.8]**, 39/40 items rising | **+6.4 [+5.1, +7.7]**, 37/40 rising |
| exact weighted S_strat | +10.9 [+8.8, +13.2] | +7.6 [+6.3, +9.0] |
| comb S | **−0.91 [−1.19, −0.65]**, 0/40 rising | −1.05 [−1.55, −0.66] |
| base S | −0.17 [−0.25, −0.10] | −0.08 [−0.10, −0.06] |
| gap − comb contrast | +10.4 [+9.0, +11.8] | +7.4 [+6.1, +8.8] |

From step 500, comb S falls 3.4 → 0.01 bits.

**(b) Is the rise mostly invention? Mostly, but not entirely.**

| | RW2 | RW2r1 |
|---|---|---|
| invention, 1k → 12k | **+8.0 [+6.8, +9.2]** (84% of the rise), 38/40 items | +4.3 [+3.2, +5.4] (67%) |
| exploitation, 1k → 12k | +1.5 [+0.8, +2.3] | +2.1 [+1.1, +3.1] |

- **Any-new vs selection** (RW2, 1k → 12k): any-new +6.6 [+5.5, +7.8] and selection +1.3 [+0.9, +1.7]. RW2r1: +3.9 and +0.35 [−0.09, +0.97].
- So most of the rise comes from writing *any* never-used composition less often.
- Unhinted gap success falls from 1.1% (500) to exactly 0 from 4k on.
- **Breadth** (RW2 at 12k; 40 gap items × (28 new + 56 known) DEFs; 64 samples each):
  - only solving definitions ever help: precision 1.0, with 0 successes in 3,317 placebo or known cells;
  - recall is 0.79 and AUC 0.90 (p ≈ 1e-192). In world 1 these were 0.23 and 0.62.

**(c) Does label smoothing remove the late rise? Yes, but with a severe confound.**
- Invention from 4k to 12k: RW2 +2.05 [+1.22, +2.83] vs RW2ls +0.39 [−0.03, +0.82]. The difference is +1.66 [+0.85, +2.50].
- At 12k, RW2ls is 4.8 [3.9, 5.7] bits closer to gap discoveries.
- **Confound:** base success under smoothing is 0.35 vs 0.999. Long traces (~40 tokens) accumulate the smoothed mass.
  - Even so, at matched base success (RW2 at step 500, base p 0.38), RW2 had 5.7 invention bits vs 11.3 for RW2ls at 12k.
  - So smoothing does not make the model more inventive at matched competence.
- **No reliable late acceleration in the interpolating runs.**
  - RW2's rate per doubling is +2.3, +3.0, +2.9, −0.5, +4.4 across the successive intervals. Late − early: −1.7 [−2.3, −1.1].
  - RW2r1: late − early +0.6 [−0.1, +1.3].
  - Of the world-1 "late acceleration" claim, only the 8k → 12k jump recurs.
- **Counting baseline** (Witten–Bell trigram): invention recedes at **1.85 bits per doubling**, at a level ~25 bits higher (34.0 → 42.5).
  - RW2 averages 2.2 bits per doubling from 1k to 12k; RW2r1 averages 1.2.
  - So the transformer's rate is not clearly above counting.

**(d) Is selection among new primitives above chance? Yes, far above, but degrading.**
- Selection bits are −log2 P(solving | any new DEF). At step 500 they are 0.64 against a chance level of 4.73 (P ≈ 0.64 vs 0.04). At 12k they are 2.07, still 2.7 [2.3, 3.0] bits better than chance.
- RW2r1 is 3.2 [2.5, 3.7] bits better than chance at 12k.
- When the model does write a new composition, it usually picks the right one. Training erodes this by +1.3 bits (RW2).
- This is the opposite of world 1, where selection started at chance and ended 5.7 bits worse.

**(e) Does the forced-definition gate pass here? Yes.**
- The ratio is 0.88 at 1k (gate2) and 0.54–0.89 along RW2 training.
- RW2r1 falls to 0.40 at 12k.
- In world 1 it failed at every checkpoint (≈0.13).

**KL(P_*‖P_M) on gap queries.**
- It rises strongly: RW2 +57.7 [+50.5, +65.0] bits from 1k to 12k, 40/40 items.
- It is U-shaped, with a shallow dip in RW2 (56 → 54 → 112) and a clear one in RW2r1 (47 → 32 → 79).
- On comb and base queries it falls to ≈0.02 bits.
- The absolute values are large because P_*'s gap traces are over-budget base derivations (8–10 steps), which the model learns never to write. These are Monte Carlo estimates (128 P_* traces per item), with standard error < 1 bit.

## 4. Honest comparison with world 1 (XM3 family)

| | world 1 (graph, XM3) | world 2 (reactions, RW2 / RW2r1) |
|---|---|---|
| Forced-definition gate | fails (≈0.08 / 0.63) | **passes** (0.88 early; 0.54 / 0.40 at 12k) |
| Gap S, 1k → 12k | +11.5 [+9.3, +13.8] | +9.5 [+8.1, +10.8] / +6.4 [+5.1, +7.7] |
| Share of the rise that is invention | ≈95% (exploitation n.s.) | 84% / 67% (exploitation also rises, +1.5 / +2.1) |
| Selection | chance, then 5.7 bits worse | far above chance (P ≈ 0.64), eroding by 1.3 bits |
| Breadth (precision / recall / AUC) | 1.0 / 0.23 / 0.62 | 1.0 / 0.79 / 0.90 |
| Off-support KL | U-shaped, 9.6 → 7.4 → 16.5 | rising, shallow-to-clear U; 50 → 110 (the scale is set by long P_* gap traces) |
| Label smoothing, 4k → 12k invention | +1.2 vs +7.0 | +0.4 vs +2.05 (base p 0.35: worse confound) |
| Trigram counting rate | 2.0 bits per doubling | 1.85 bits per doubling |
| Late acceleration beyond counting | present in some runs | not reliable (RW2 late < early) |

**What generalises.**
- The core imitation horizon holds in a world where the definition is sufficient for use. Distance to snapshot-gap discoveries rises by 6–10 bits while combinational and base distance fall to ≈0, carried mainly by the vanishing probability of writing any never-used composition.
- So world 1's result is not an artefact of its exploitation gap.

**What does not generalise.**
- Selection does not collapse to chance: the model "knows" which new composition fits, and only stops proposing new ones.
- The rate is smaller and closer to the counting baseline. The "late acceleration / hardening beyond counting" claim is not supported here.
- A weaker exploitation horizon appears late: the gate ratio falls 0.89 → 0.54 / 0.40.

**Caveats.**
- Two seeds and one model size.
- 40 items per type.
- The structural class (species 0 × 1) is a single choice.
- The label-smoothing control is badly confounded by its low base success.
- v1's failure shows that the gate depends on the corpus primitive inventory being large and varied.
