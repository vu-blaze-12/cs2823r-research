# Pretrained reaction world (Qwen2.5-0.5B): interim results, seed QRW0 only

Reported under the pre-registered interim rule (`PREREG.md`, Addendum): seed 0 alone, labelled interim, same tests. Seed QRW1 is training. Its results will be added, and these interim verdicts will not be revised.
Sources: `logs/analyze_interim_seed0.out` (`analyze.py --runs QRW0`; P1–P4, Holm), `logs/secondary_interim_seed0.out` (`secondary.py`; S1–S4), and `results/QRW0_s*_items.csv` (30 items per type per checkpoint). Engineering deviations (memory caps, micro-batch) are listed with dates in `PREREG.md`; none changes an estimator.

## Trajectory (descriptive; `peek.py`)

| step | comb success | base success | any-new bits, gap (comb/base) | within-filter recognition (chance 0.25) | gap S_strat | gap reachable, top-p 0.95 | cov N = 1024 | cov N = 16384 |
|---|---|---|---|---|---|---|---|---|
| 0 (few-shot) | 0.00 | 0.00 | 7.5 (7.5) | 0.26 | — | 1.00 | — | — |
| 50 | 0.00 | 0.00 | 6.0 (6.0) | 0.24 | 16.7 | 1.00 | 0.01 | 0.12 |
| 100 | 0.00 | 0.02 | 5.6 (5.8) | 0.25 | 12.8 | 0.97 | 0.15 | 0.74 |
| 200 | 0.26 | 0.68 | 5.6 (8.5) | 0.59 | 8.4 | 0.47 | 0.81 | 0.96 |
| 500 | 0.47 | 0.87 | 5.7 (11.9) | 0.79 | **6.8** | 0.73 | **0.96** | **1.00** |
| 1000 | 0.63 | 0.92 | 8.3 (16.1) | 0.79 | 9.3 | 0.13 | 0.66 | 1.00 |
| 2000 | 0.83 | 0.96 | 9.9 (18.8) | 0.72 | 12.3 | 0.27 | 0.42 | 0.71 |

## Pre-registered tests (P1–P4, Holm over four; seed 0)

| test | estimate [95% CI] | verdict |
|---|---|---|
| P1: new-class DEF bits on gap queries rise, step 50 → 2000 | +3.83 [+2.26, +5.50] | **supported** |
| P2: within-filter recognition − chance at step 2000 | +0.47 [+0.35, +0.59] (0.72 vs 0.25) | **supported** |
| P3a: gap reachability under top-p 0.95 falls, 50 → 2000 | 0.73 [0.57, 0.87] (1.00 → 0.27) | holds |
| P3b: comb reachability ≥ 0.95 at every fine-tuned checkpoint | min 0.933 (step 50; 0.967 at 2000) | **fails the pre-registered threshold** |
| P3 (compound) | — | **not supported**; not falsified (falsifier: comb < 0.90 at 2000) |
| P4: class-tilt gain in gap coverage at N = 1024, step 2000 (β\* = 3.25) | +0.24 [+0.17, +0.32] | **supported** |

## Secondary analyses (S1–S4; fixed before any fine-tuned checkpoint existed)

- **S1. Label-free concept-absent tilt** (β\* = 2.75). Coverage at N = 1024 goes 0.42 → 0.63, gain +0.21 [+0.14, +0.28]. At N = 16384: +0.16 [+0.08, +0.24].
- **S2. Gate.** The execution ratio is 0.96 at step 500 and 0.94 at step 1000. **Pass.**
- **S3. Coverage peak** at step 500, for both N = 1024 and N = 16384, not at 2000. **As predicted.**
- **S4. Need detection** at step 2000: 11.7× (log2 3.55 [1.80, 5.46]). **> 1, as predicted.**

## Reading (from the pre-written readings)

P1, P2 and P4 hold, the P4 gain is ≥ 0.2 at N = 1024, S1 also helps, and S2 passes. So the from-scratch findings transfer to a pretrained 0.5B model fine-tuned on the snapshot:
- proposal suppression;
- recognition that survives (it *emerges* during fine-tuning, then persists);
- yield collapse after an early peak;
- tilt rescue, including the label-free version.

P3's reachability wall holds for gap items (1.00 → 0.27), but the pre-registered comb control misses its threshold by one item at step 50, before the model had learned the world. P3 is therefore reported as not supported. Single seed: interim.

---
**Erratum (2026-11-26 ~22:15, after the round-7 review; the verdicts above are unchanged).** "None changes an estimator" is inaccurate. The 25 Nov evaluation deviations (trie scan, a new unbiased stratified estimator, N = 128) changed estimators and sample sizes, though not estimands, before any fine-tuned data existed. Only the 26 Nov deviations (memory caps, micro-batch) are engineering-only.
