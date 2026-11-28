# Pretrained reaction world (Qwen2.5-0.5B): final results, two seeds

Pre-registration: `PREREG.md`, including the dated Addendum (S1–S4, interim rule, pre-written readings) and the dated deviations. The 25 Nov evaluation deviations changed estimators before any fine-tuned data existed; the 26 Nov ones are engineering-only (memory caps, micro-batch).
Sources:
- `logs/analyze.out`: `analyze.py --runs QRW0 QRW1`, P1–P4, Holm over four, items averaged over seeds as pre-registered;
- `logs/secondary_final.out`: `secondary.py`, S1–S4 per seed;
- `results/QRW{0,1}_s*_items.csv`: 30 items per type per checkpoint.

The seed-0 interim report (`RESULTS_INTERIM.md`) is kept unchanged, as the interim rule requires.

## Pre-registered tests (P1–P4; both seeds; Holm)

| test | estimate [95% CI] | verdict |
|---|---|---|
| P1: new-class DEF bits on gap queries rise, step 50 → 2000 | +5.70 [+4.40, +7.02] | **supported** |
| P2: within-filter recognition − direction-aware chance at step 2000 | +0.46 [+0.34, +0.57] | **supported** |
| P3a: gap reachability under top-p 0.95 falls, 50 → 2000 | 0.87 [0.78, 0.93] | holds |
| P3b: comb reachability ≥ 0.95 at every fine-tuned checkpoint (seed-averaged) | min 0.95 | holds |
| P3 (compound) | — | **supported** |
| P4: class-tilt gain in gap coverage at N = 1024, step 2000 (β\* = 3.25, 4.25) | +0.32 [+0.27, +0.38] | **supported** |

Further checks:
- P1 measured from step 0 (few-shot): +3.37 [+2.04, +4.75].
- Spearman correlation of new-DEF bits with log step: +0.72 [+0.56, +0.85].
- **P3's control is met exactly at its threshold.** Each seed alone dips to 28/30 once (seed 0 at step 50, seed 1 at step 200), both before the model has learned the world. The seed-averaged minimum, 0.95, is at step 200. From step 500 on, comb reachability is 0.97–1.00 in both seeds.
- **The interim seed-0 verdict on P3 was "not supported"**: the comb control was 0.933 at step 50 for seed 0 alone. That verdict stands as the interim record. The pre-registered test is defined on seed-averaged data, and on two seeds P3 is supported.

## Secondary analyses (S1–S4; fixed before any fine-tuned checkpoint existed)

| | QRW0 | QRW1 |
|---|---|---|
| S1: label-free concept-absent tilt, cov1024 gain at step 2000 | +0.21 [+0.14, +0.28] (0.42 → 0.63) | +0.22 [+0.15, +0.29] (0.20 → 0.42) |
| (reference) class tilt, cov1024 gain | +0.24 (→ 0.66) | +0.41 (→ 0.60) |
| S2: execution gate at 500 / 1000 | 0.96 / 0.94, pass | 0.88 / 0.65, pass |
| S3: cov1024 by step 50 / 100 / 200 / **500** / 1000 / 2000 | 0.01 / 0.15 / 0.81 / **0.96** / 0.66 / 0.42 | 0.01 / 0.08 / 0.73 / **0.77** / 0.38 / 0.20 |
| S3: peak | step 500 (as predicted) | step 500 (as predicted) |
| S4: need ratio at 2000 | 11.7× (log2 [1.80, 5.46]) | 4.5× (log2 [0.26, 4.58]) |

## Trajectory, seed 1 (seed 0 is in `RESULTS_INTERIM.md`)

| step | any-new bits (gap) | within-filter recognition | gap S_strat | comb success | gap reachable, top-p 0.95 | cov1024 → class tilt |
|---|---|---|---|---|---|---|
| 500 | 7.81 | 0.79 | 9.30 | 0.56 | 0.37 | 0.77 → 0.95 |
| 1000 | 9.97 | 0.76 | 12.18 | 0.67 | 0.13 | 0.38 → 0.66 |
| 2000 | 11.79 | 0.70 | 14.22 | 0.74 | 0.00 | 0.20 → 0.60 |

## Reading (the pre-written reading for this outcome)

P1–P4 hold, the P4 gain is ≥ 0.2 at N = 1024, S1 also helps, and S2 passes. So the from-scratch findings transfer to a pretrained 0.5B model fine-tuned on the snapshot:
- proposal suppression;
- recognition that is learned and then persists;
- yield collapse after an early peak;
- the truncation wall;
- tilt rescue, including the label-free version.

Caveats:
- Two seeds share initial weights and differ only in data order.
- The tied embedding was frozen.
- Step 0 is a few-shot baseline with a prompting confound, so the primary contrasts start at step 50.

## Exploratory (not pre-registered): from the coverage peak (step 500) to step 2000

`explore_500_2000.py` → `logs/explore_500_2000.out`. Items averaged over seeds; item-bootstrap CIs.

The pre-registered contrasts start at step 50, before the model has learned the world. At steps 0 and 50, recognition and need detection are at chance, so both are *learned from the snapshot*, not inherited from pretraining, and gap distance is U-shaped. The cleaner evidence for recession is therefore from the peak onward:

| change, step 500 → 2000 | estimate [95% CI] |
|---|---|
| gap distance S_strat | +5.20 [+3.83, +6.79] bits |
| any-new bits (proposal; about 78% of the rise) | +4.07 [+2.87, +5.38] |
| exploitation bits | +0.53 [+0.03, +1.03] |
| gap reachability, top-p 0.95 | −0.42 [−0.55, −0.28] |
| within-filter recognition | −0.08 [−0.17, 0.00] (slight erosion) |
| execution gate (seed 0 / seed 1) | 0.96 / 0.88 → 0.69 / 0.59 (late exploitation decay) |

## Extension (not pre-registered): a third seed, QRW2

Launched after the two-seed pre-registered analysis was complete (`run_seed2.sh`; `PREREG.md` "Extension"). It does not enter Q1–Q4. The same scripts, applied to this seed alone: `logs/analyze_ext_QRW2.out` and `logs/secondary_ext_QRW2.out`.

| quantity | QRW2 alone |
|---|---|
| Q1: new-class DEF bits rise, step 50 → 2000 | +6.14 [+4.26, +8.06] |
| Q2: within-filter recognition − chance at step 2000 | +0.33 [+0.20, +0.46] |
| Q3a: gap reachability under top-p 0.95 falls | 0.57 [0.33, 0.77] |
| Q3b: comb reachability, minimum over fine-tuned steps | 0.90 at step 50 (before the model learns the world; 0.97–1.00 from step 200); this seed alone would not meet the 0.95 control |
| Q4: class-tilt cov1024 gain at step 2000 (β\* = 4.25) | +0.12 [+0.06, +0.20]; below the 0.2 "material" bar |
| S1: label-free tilt gain, N = 1024 / 16384 | +0.06 [+0.02, +0.11] / +0.16 [+0.08, +0.24] |
| S2: gate at 500 / 1000 | 0.72 / 0.83, pass |
| S3: cov1024 by step 50 / 100 / 200 / 500 / 1000 / 2000 | 0.00 / 0.08 / **0.94** / 0.76 / 0.42 / 0.12 (peak at 200) |
| S4: need ratio at 2000 | 16.8× (log2 [2.18, 5.98]) |

**Reading.**
- The third seed agrees in direction on every quantity: suppression, recognition above chance, an early coverage peak followed by a sharper collapse, reachability loss and need detection.
- Its tilt rescue is smaller (+0.12; +0.06 label-free at N = 1024). Its coverage collapses further (0.12 at step 2000), and a fixed β\* then recovers less.
- Its comb-reachability control dips to 0.90 only at step 50, before learning.
- None of this changes the pre-registered two-seed verdicts, but it qualifies the size of the rescue.

### Extension seed QRW3 (not pre-registered; `logs/analyze_ext_QRW3.out`, `logs/secondary_ext_QRW3.out`)

| quantity | QRW3 alone |
|---|---|
| Q1: new-class DEF bits rise, 50 → 2000 | +3.23 [+1.87, +4.71] |
| Q2: within-filter recognition − chance at 2000 | +0.41 [+0.29, +0.53] |
| Q3a / Q3b: reachability drop / comb minimum | 0.87 [0.73, 0.97] / 0.933 (step 50) |
| Q4: class-tilt cov1024 gain (β\* = 3.5) | +0.25 [+0.16, +0.34] |
| S1: label-free tilt gain, N = 1024 / 16384 | +0.22 [+0.14, +0.31] / +0.07 [+0.02, +0.13] |
| S2: gate at 500 / 1000 | 0.86 / 1.04, pass |
| S3: cov1024 by step 50 / 100 / 200 / 500 / 1000 / 2000 | 0.01 / 0.30 / 0.81 / 0.84 / **0.89** / 0.53 (peak at 1000; the N = 16384 peak is at 500) |
| S4: need ratio at 2000 | 17.7× |

Class-tilt gain at N = 1024 across the seeds so far: 0.24, 0.41 (pre-registered seeds), 0.12, 0.25 (extensions). Label-free: 0.21, 0.22, 0.06, 0.22.

### Extension seed QRW4 (not pre-registered; PARTIAL: stopped at wrap-up, 2026-11-27 ~12:55, with steps 500 / 1000 / 2000 evaluated)

The early checkpoints (50, 100, 200) were not evaluated, so the Q1/Q3 contrasts from step 50 cannot be computed. Values are from the stored item files (inline computation recorded in LOG.md iteration 64):
- any-new bits 6.67 / 8.20 / 11.45 at 500 / 1000 / 2000;
- within-filter recognition − chance at 2000: +0.50 [+0.39, +0.60];
- reachability under top-p 0.95: 0.47 / 0.27 / 0.07;
- cov1024: 0.43 / **0.65** / 0.45 (peak at 1000);
- class tilt at 2000 (β\* = 3.25): +0.24 [+0.16, +0.33]; label-free (β\* = 2.75): +0.21 [+0.14, +0.29];
- need ratio 3.9×.

## Rescue size across all five seeds (N = 1024, step 2000)

| | QRW0 | QRW1 | QRW2 | QRW3 | QRW4 |
|---|---|---|---|---|---|
| class tilt | +0.24 | +0.41 | +0.12 | +0.25 | +0.24 |
| label-free (concept-absent) tilt | +0.21 | +0.22 | +0.06 | +0.22 | +0.21 |

QRW0 and QRW1 are the pre-registered seeds. Four of five seeds give a label-free rescue of about +0.21; QRW2, whose coverage collapsed furthest, is the exception.
