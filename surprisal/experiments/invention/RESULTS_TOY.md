# Invention over time: toy grid results

**Pre-registered:** `PREREG.md` (frozen 2026-12-09 03:24 UTC, before any transformer run; hashes in `PREREG_FROZEN.sha256`).

**Runs:** 12 toy runs, arms A0/A1/A2 × split seeds 0–3, model seed 0, on one C3 L40 (job `job_1796787877300_57w3gp97nunt`, 03:44–05:16 UTC, 2026-12-09).

**Outputs:**
- per-run class evaluations: `results/{ARM}_sp{S}_s{STEP}_classes.csv` (40 items × 8 types, 6 checkpoints);
- counting baseline: `results/count_*.csv`;
- analysis: `analyze.py` → `results/analysis.json`, `results/trajectories.csv`, `results/recognition.csv`, `figures/fig_invention_classbits.png`;
- raw job artifacts (checkpoints, logs): `c3runs/toy_grid/`.

## Stop rule (spec step 7)

The rule: gap-H class bits must rise from 1k to 12k in A0. They rose by +3.94, +3.87, +4.55 and +5.02 bits on splits 0–3. **Passed:** the class split did not break the main result.

## Primary tests (Holm over T1–T3; item bootstrap B = 10,000, splits averaged)

| test | statistic | estimate [95% CI] | Holm p | per split (0, 1, 2, 3) | verdict |
|---|---|---|---|---|---|
| **T1** Ideas not yet invented recede, even in an inventing corpus | A1 pre-debut slope of B_Dk, D3 and D4 averaged, bits per doubling | **+1.18 [+1.00, +1.36]** | < 0.001 | +0.56, +1.19, +1.49, +1.48 | **supported** |
| **T2** Watching invention protects A+B beyond counting | [B_H(A1) − B_H(A0)] transformer − counting, gap-H, 12k | **−2.80 [−3.56, −2.05]** | < 0.001 | −4.20, −2.68, −2.21, −2.11 | **supported** |
| **T3** The main result survives an inventing corpus | A1 B_H(12k) − B_H(1k), gap-H | **+1.10 [+0.39, +1.82]** | 0.002 | −0.31, +0.89, +1.54, +2.29 | **supported, split-dependent** (split 0 negative) |

A bootstrap p of 0 means no resample fell on the null side; it is reported as < 0.001.

## Secondary (no correction)

- **T1 against counting.** The transformer's pre-debut drift exceeds the trigram's by **+1.69 bits per doubling [+1.52, +1.87]**.
  - By cohort, the transformer gives D3 +1.27 and D4 +1.09.
  - The trigram gives D3 +0.23 and D4 −1.26. Its D4 bits fall when D1–D3 debut, because a trigram can assemble a D4 definition from pieces it has now seen.
- **Ongoing invention against plain variety.** B_H(A1) − B_H(A2) at 12k is **−0.08 bits [−0.74, +0.57]** for the transformer, against +0.13 for counting. There is no detectable difference between a corpus that keeps inventing and one that uses the same concepts from step 0.
- **Distance at debut** (A1, gap-Dk bits at the last checkpoint before each debut): D1 9.7, D2 11.5, D3 13.1, D4 12.6. Later debuts start further away, but these numbers mix debut time with the falling learning rate (spec, Risks).
- **Adoption.** Once a cohort debuts, its gap-Dk bits fall to about 0 by the next checkpoint (D3: 13.1 → 0.13; D4: 12.6 → 0.08). As the spec anticipated, adoption is effectively instant.
- **Never-invented drift.** B_U on gap-U items, 1k → 12k: A0 8.1 → 15.1, A1 8.1 → 11.7, A2 6.6 → 11.3.
- **Recognition at 12k** (solving share minus chance), by arm:

  | arm | gap-H | gap-U | debut cohorts |
  |---|---|---|---|
  | A0 | +0.19 | +0.27 | +0.43 to +0.59 (never used) |
  | A1 | +0.40 | +0.52 | +0.85 (after debut) |
  | A2 | +0.48 | +0.52 | +0.85 |

- **Low mass.** Gap-H items with class mass below 2⁻²⁰ at 12k: 3–6 of 40 per A0 split; 0–2 in A1 and A2.
- **Coverage and tilt at 12k** (gap-H; `results/toy_coverage_tilt.csv`; the main experiment's class tilt with β chosen on comb and base to retain ≥ 99%):

  | arm | coverage, N = 1,024 | with tilt | gain | coverage, N = 16,384 |
  |---|---|---|---|---|
  | A0 | 0.025 | 0.454 | +0.43 | 0.149 |
  | A1 | 0.216 | 0.772 | +0.56 | 0.448 |
  | A2 | 0.206 | 0.805 | +0.60 | 0.495 |

  The β\* range is 7–10. A varied corpus keeps about 8× more gap-H discoveries reachable at N = 1,024, and the tilt recovers a large share in every arm.

### Class bits by checkpoint (transformer, mean over splits)

| arm | type | 500 | 1k | 2k | 4k | 8k | 12k |
|---|---|---|---|---|---|---|---|
| A0 | gap-H | 7.40 | 10.95 | 11.64 | 12.79 | 13.94 | 15.30 |
| A1 | gap-H | 7.40 | 10.95 | 11.43 | 12.02 | 12.09 | 12.06 |
| A2 | gap-H | 6.71 | 8.45 | 9.89 | 10.77 | 11.40 | 12.14 |
| A1 | gap-D3 (debut 6k) | 7.94 | 10.54 | 11.96 | 13.08 | 0.13 | 0.03 |
| A1 | gap-D4 (debut 10k) | 7.23 | 9.31 | 10.14 | 11.18 | 12.58 | 0.08 |
| A1 | gap-U | 5.44 | 8.12 | 9.38 | 10.16 | 11.44 | 11.74 |

Counting (trigram) on gap-H: A0 23.8 → 27.4 bits, A1 23.8 → 26.9 (1k → 12k). The trigram rises at exactly 1 bit per doubling.

## Reading (from the pre-written readings)

- **T1 supported.** While the model watches new ideas appear, it still moves away from the ones nobody has written yet. The rate is about 1.2 bits per doubling of training, and the excess over a trigram copier is positive, so the drift goes beyond what a copier does.
  - This is the strongest answer to "your data never invents".
- **T2 supported.** A corpus that uses more distinct concepts (A1, and equally A2) protects even the never-invented A+B class, by about 2.8 bits more than counting predicts.
- **T3 supported, but split-dependent.** In the inventing corpus, A+B still recedes from 1k to 12k (+1.1 bits). Most of the rise is between 1k and 2k, though, and B_H is flat after 4k (12.0–12.1 bits); split 0 is slightly negative. The main result survives in attenuated form.
- **A1 against A2: no difference.** The protection of A+B comes from variety in the data (64 used concepts instead of 36), not from new ideas arriving. In the spec's terms, A1 does not protect A+B more than A2.

## Deviations and notes

- **Main-experiment evaluation partly re-run.** `evaluate2.py` (coverage and tilt; secondary only) ran out of GPU memory on the shared L40 for 5 of the 12 runs (A1_sp0, A1_sp1, A1_sp3, A2_sp1, A2_sp3). They were re-run locally (Apple MPS) from the saved final checkpoints, with identical settings, into `c3runs/toy_grid/results_local_eval2/`. All 5 completed.
  - The class evaluations (`eval_inv.py`), which carry every pre-registered test, completed for all 72 run × checkpoint pairs.
- **One model seed per split,** as specified. The intervals reflect item uncertainty within splits, not seed variance.

## Addendum A: fourth arm A3 (double invention rate; pre-registered in PREREG.md before any A3 run)

A3 uses A1's debut schedule at 0.8% of documents per debuted concept. By step 10k, 22.4% of documents use a debut concept, against 11.2% in A1. There are four runs (splits 0–3, model seed 0), with the same model, training, evaluation and statistics as A0–A2. The tests are a separate Holm family over R1–R3.

| Test | Estimate | 95% CI | Holm p | Per split (0/1/2/3) | Verdict |
|---|---|---|---|---|---|
| R1: A3 pre-debut slope, D3+D4 (bits per doubling) | +1.08 | [0.86, 1.30] | <0.001 | 0.22 / 1.41 / 1.60 / 1.09 | **supported** |
| R2: [B_H(A3) − B_H(A1)] transformer − counting, gap-H, 12k | +0.09 | [−0.44, 0.65] | 0.63 | −0.52 / 0.54 / −0.03 / 0.36 | not supported |
| R3: A3 B_H(12k) − B_H(1k), gap-H | +1.05 | [0.33, 1.78] | 0.004 | −0.85 / 1.24 / 1.34 / 2.46 | **supported, split-dependent** |

**Secondary:**
- **Excess over counting.** R1 exceeds counting by +1.67 bits per doubling [1.45, 1.88].
- **A3 − A1 at 12k.** B_H(A3) − B_H(A1) on gap-H is −0.05 [−0.58, 0.48] for the transformer and −0.14 for counting.
- **Dose response.** B_H on gap-H at 12k, by D-document share at step 12k:

  | Arm | D-document share | Transformer | Trigram |
  |---|---|---|---|
  | A0 | 0% | 15.30 | 27.37 |
  | A1 | 11.2% | 12.06 | 26.93 |
  | A2 | 11.2%, from step 0 | 12.14 | 26.80 |
  | A3 | 22.4% | 12.00 | 26.78 |

- **Distance at debut (A3).** D1 9.69, D2 10.31, D3 13.25, D4 11.42 bits. The A1 values are 9.69, 11.54, 13.08 and 12.58.
- **Low mass.** At 12k, gap-H items with mass_H < 2⁻²⁰ number 0, 1, 0 and 3 on splits 0–3.

**A3 class bits by checkpoint** (transformer / trigram, mean over splits):

| Type | 500 | 1k | 2k | 4k | 8k | 12k |
|---|---|---|---|---|---|---|
| gap-H | 7.40 / 22.8 | 10.95 / 23.8 | 10.95 / 24.6 | 11.95 / 25.4 | 11.32 / 26.3 | 12.00 / 26.8 |
| gap-D3 (debut 6k) | 7.94 / 10.2 | 10.54 / 10.5 | 11.68 / 10.7 | 13.25 / 10.9 | 0.08 / 7.3 | 0.02 / 6.8 |
| gap-D4 (debut 10k) | 7.23 / 16.9 | 9.31 / 17.6 | 9.81 / 15.3 | 11.56 / 15.4 | 11.42 / 12.9 | 0.06 / 8.3 |
| gap-U | 5.44 / 6.4 | 8.12 / 6.4 | 8.84 / 6.4 | 10.31 / 6.3 | 11.01 / 6.2 | 10.92 / 6.2 |

**Reading.**
- **R1 and R3.** At twice the invention rate, ideas not yet invented still recede, at the same rate as in A1 (1.08 against 1.18 bits per doubling). A+B still recedes in attenuated, split-dependent form, as in A1.
- **R2 not supported: protection is a step, not a dose.**
  - A corpus that uses more distinct concepts protects A+B by about 3.2 bits at 12k relative to A0.
  - Doubling the invention rate from 11% to 22% of documents adds nothing measurable.
  - Whether the variety arrives over time or from step 0 (A1 against A2) does not matter either.
  - Together with A1 ≈ A2, the protection tracks whether the corpus contains varied concepts at all, not how many new ones arrive or when.

## Addendum B: model-seed replication (pre-registered in PREREG.md before any seed-1 run)

These are A0 and A1 × splits 0–3 with model seed 1, which changes the initialisation and the document order. The tests are the same as T1–T3, with Holm over the three.

| Test | Seed 0 (pre-registered) | Seed 1 | Seed 1 per split (0/1/2/3) | Both seeds averaged | Replicates |
|---|---|---|---|---|---|
| T1 | +1.18 [1.00, 1.36] | +1.04 [0.84, 1.24], Holm p < 0.001 | 0.65 / 0.66 / 1.90 / 0.97 | +1.11 [0.96, 1.26] | **yes** |
| T2 | −2.80 [−3.56, −2.05] | −3.62 [−4.35, −2.91], Holm p < 0.001 | −6.13 / −5.50 / −0.75 / −2.11 | −3.21 [−3.82, −2.61] | **yes** |
| T3 | +1.10 [0.39, 1.82] | +1.98 [1.36, 2.57], Holm p < 0.001 | 1.23 / 0.55 / 3.87 / 2.27 | +1.54 [0.98, 2.09] | **yes** |

- **Stop rule, seed 1.** In A0, B_H on gap-H rises 1k → 12k by +7.4, +6.3, +5.4 and +5.0 bits on splits 0–3. Seed 0 rose by 3.9–5.0.
- **T3 at seed 1 is not split-dependent.** All four splits are positive. The seed-0 split-0 reversal (−0.31) does not recur at seed 1 (+1.23).
- **Seed variance exceeds the item-bootstrap intervals.** This is exploratory and was not pre-registered.
  - Between seeds, the per-split estimates differ with SD 0.46 (T1), 1.92 (T2) and 1.27 (T3) bits.
  - The seed-0 item-bootstrap half-widths are 0.18, 0.75 and 0.71.
  - So the pre-registered intervals describe item uncertainty given a run, not run-to-run uncertainty.
  - A run-level t interval over all 8 (split, seed) runs, which carries split and seed variance, still excludes zero for every test:

    | Test | Mean | 95% t interval | p | Runs with the predicted sign |
    |---|---|---|---|---|
    | T1 | 1.11 | [0.70, 1.52] | 0.0004 | 8 of 8 positive |
    | T2 | −3.21 | [−4.78, −1.65] | 0.002 | 8 of 8 negative |
    | T3 | 1.54 | [0.47, 2.61] | 0.011 | 7 of 8 positive |

  - **Recommendation for the paper:** report the run-level intervals next to the item-bootstrap ones.
- **Secondary evaluation.** `evaluate2` (coverage and tilt) ran out of GPU memory on the shared L40 for A1_sp1_ms1 and A1_sp2_ms1. Both were re-run locally into `c3runs/toy_ms1/results_local_eval2/`.
