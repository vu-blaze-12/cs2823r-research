# Invention over time on the reaction world: results

**Spec:** `new-experiment.pdf` (Dec 8, 2026).
**Pre-registration:** `PREREG.md`, with frozen hashes in `PREREG_FROZEN.sha256` and `prereg_frozen/`.
**Compute:** Cambridge Compute Co. (C3) L40 and H100 GPUs, 2026-12-09.

Toy-grid detail is in `RESULTS_TOY.md`. The raw per-checkpoint and per-item CSVs (432 files) are packed in `data/`; run `data/unpack.sh` before re-running the analyses. The paper text is in `paper_section.tex`, inserted into `paper/main.tex` (§7 `sec:invention`, App. `app:invention` in `paper/appendix_invention.tex`) and `paper/v2/discovery_distance.tex` (§`sec:invention`). Analysis outputs are in `results/analysis.json` (toy) and `results/ladder_analysis.json` (ladder). Figures: `figures/fig_invention_classbits` and `figures/fig_ladder_classbits` (trajectories, from `analyze.py` / `analyze_ladder.py`); `figures/fig_invention_{design,variety,window,runs,qwen_classbits}` (corpus design, variety vs arrival, window control, run-level robustness, every Qwen run class by class; from `make_fig_invention_extra.py`).

## What was run

| Stage | Runs | Status |
|---|---|---|
| Built-in checks, splits 0–3 (arms A0–A3) | — | pass |
| Counting baseline (trigram), toy | 16 (A0–A3 × 4 splits) | done |
| Counting baseline (trigram), ladder schedule | 2 (A0, A1; split 0) | done |
| Toy grid A0/A1/A2 × splits 0–3, model seed 0 | 12 | done |
| Addendum A: toy A3 (rate 0.008) × splits 0–3 | 4 | done |
| Addendum B: toy A0/A1 × splits 0–3, model seed 1 | 8 | done |
| Qwen2.5 ladder 0.5B/1.5B/3B × A0/A1 × seeds 0/1 | 12 | done |
| Addendum C: Qwen A2 at 0.5B/1.5B × seeds 0/1 | 4 | done |
| Addendum D: Qwen2.5-7B A1, seed 0 (H200) | 1 | done (second attempt; the first was killed while downloading the model) |
| Addendum E: Qwen2.5-7B A0, seed 0 (H200) | 1 | done |

Nothing in the spec's cut order was cut. The optional fourth arm also ran.

## 1. Toy grid: pre-registered T1–T3

Holm is applied over T1–T3. The item bootstrap uses B = 10,000, splits are averaged, and these are the seed-0 runs as pre-registered.

| Test | Estimate | 95% CI | Holm p | Verdict |
|---|---|---|---|---|
| T1: ideas not yet invented recede (A1 pre-debut slope, D3+D4, bits per doubling) | +1.18 | [1.00, 1.36] | <0.001 | **supported** |
| T2: invention protects A+B beyond counting ([B_H(A1) − B_H(A0)] transformer − trigram, 12k) | −2.80 | [−3.56, −2.05] | <0.001 | **supported** |
| T3: main result survives an inventing corpus (A1 B_H 12k − 1k) | +1.10 | [0.39, 1.82] | 0.002 | **supported, split-dependent at seed 0** |

- **Stop rule.** A0 gap-H B_H rises from 1k to 12k on every split: +3.9 to +5.0 bits at seed 0 and +5.0 to +7.4 at seed 1.
- **T1 beyond counting.** The excess over counting is +1.69 [1.52, 1.87].

**Robustness:**

- **Model seed (Addendum B).** All three tests replicate at model seed 1: T1 +1.04, T2 −3.62, T3 +1.98, each with Holm p < 0.001. T3 at seed 1 is positive on all four splits.
- **Run-level uncertainty (exploratory).** Seed-to-seed variation per split is 2–3 times the item-bootstrap half-width.
  - A t interval over the 8 (split, seed) runs still excludes zero for every test.
  - T1: 1.11 [0.70, 1.52], with 8 of 8 runs positive.
  - T2: −3.21 [−4.78, −1.65], with 8 of 8 runs negative.
  - T3: 1.54 [0.47, 2.61], with 7 of 8 runs positive.
- **Arrival against variety (secondary).** B_H(A1) − B_H(A2) at 12k is −0.08 [−0.74, 0.57]. A corpus that uses the same concepts from step 0 protects A+B just as much.
- **Dose (Addendum A, A3 = double invention rate).**
  - R1 is supported: +1.08 [0.86, 1.30].
  - R3 is supported but split-dependent: +1.05 [0.33, 1.78].
  - R2 is not supported: A3 − A1 beyond counting is +0.09 [−0.44, 0.65].
  - B_H at 12k is 15.30 (A0), 12.06 (A1), 12.14 (A2) and 12.00 (A3). The protection is a step (variety or not), not a dose.

## 2. Qwen2.5 ladder: pre-registered L1–L3

Seeds 0 and 1 are averaged per item, the first 30 items per type are used, and Holm is applied within each size. Verdicts are reported per size; no trend with size is claimed.

| Size | L1: A1 pre-debut slope, D3+D4 | L2: B_H(A1) − B_H(A0) at 2k | L3: A1 B_H 2k − 50 |
|---|---|---|---|
| 0.5B | +0.06 [−0.15, 0.28], p_holm 0.31: not supported | −3.85 [−4.86, −2.82], p_holm < 0.001: **supported** | +5.64 [4.45, 6.96], p_holm < 0.001: **supported** |
| 1.5B | −0.11 [−0.30, 0.11], p_holm 0.86: not supported | −3.56 [−4.59, −2.62], p_holm < 0.001: **supported** | +2.81 [1.87, 3.72], p_holm < 0.001: **supported** |
| 3B | +0.03 [−0.13, 0.20], p_holm 0.38: not supported | −5.24 [−6.84, −3.65], p_holm < 0.001: **supported** | +4.58 [3.52, 5.74], p_holm < 0.001: **supported** |

**Per seed** (seed 0 / seed 1):

| Size | L1 | L2 | L3 |
|---|---|---|---|
| 0.5B | −0.16 / +0.28 | −3.87 / −3.82 | +6.59 / +4.68 |
| 1.5B | −0.17 / −0.06 | −2.78 / −4.35 | +4.12 / +1.51 |
| 3B | +0.03 / +0.03 | −2.16 / −8.31 | +6.18 / +2.98 |

L2 and L3 have the predicted sign in all 6 (size, seed) cells.

**Counting comparison** (secondary; trigram on the world tokens of the same document mix):
- The trigram's L1 slope is −0.23: D4 moves closer as D1 and D2 debut, because they share token pieces with it.
- The trigram's L2 is −0.04 bits.
- L2 beyond counting is −3.80 (0.5B), −3.52 (1.5B) and −5.19 (3B), all with CIs below 0.
- L1 beyond counting is +0.28 [0.08, 0.51] (0.5B), +0.11 [−0.08, 0.33] (1.5B) and +0.25 [0.10, 0.43] (3B).

**Window control** (exploratory, not pre-registered): the L1 slope over the same pre-debut windows in A0, where D3 and D4 are never used.

| Size | A0 slope | A1 slope | A1 − A0 |
|---|---|---|---|
| 0.5B | +0.49 [0.28, 0.72] | +0.06 | −0.44 [−0.59, −0.28] |
| 1.5B | +0.16 [−0.02, 0.36] | −0.11 | −0.27 [−0.48, −0.07] |
| 3B | +0.86 [0.60, 1.13] | +0.03 | −0.84 [−1.05, −0.61] |

On the toy grid, A1 − A0 on the same statistic is −0.41 [−0.62, −0.19] at seed 0 and −0.93 [−1.14, −0.71] at seed 1.

So in both model families, watching invention **slows** the drift away from ideas not yet invented, relative to a corpus that never invents. The residual drift under invention is positive in the toy models (T1) and about zero in Qwen within 2,000 fine-tuning steps (L1). The L1 null is therefore not a lack of drift in the setup: in A0, the same concepts recede over the same windows at 0.5B and 3B.

**Trajectories** (figure; every class with intervals in §5): in A0, every never-used class rises from step 50 to 2k at every size. At 0.5B most of the rise falls between 1k and 2k; at 3B it is spread over training; at 7B, U, D1, D2 and D3 have stopped rising by 1k. In A1 the rise is smaller for H and for U.

## 3. Addendum C: Qwen A2 (static variety) at 0.5B and 1.5B

This was pre-registered before any A2 run. Seeds are averaged per item, and Holm is applied over C1 and C2 within each size.

| Size | C1: B_H(A2) − B_H(A0), 2k | C2: B_H(A1) − B_H(A2), 2k (two-sided) |
|---|---|---|
| 0.5B | −5.29 [−6.61, −4.05], p_holm < 0.001: **supported** | +1.44 [0.45, 2.48], p_holm 0.003: **difference** (A2 protects more) |
| 1.5B | −3.98 [−5.07, −2.91], p_holm < 0.001: **supported** | +0.42 [−0.42, 1.18], p_holm 0.30: no difference |

**Per seed** (seed 0 / seed 1):

| Size | C1 | C2 |
|---|---|---|
| 0.5B | −4.29 / −6.28 | +0.42 / +2.46 |
| 1.5B | −3.56 / −4.41 | +0.78 / +0.05 |

B_H at 2k, averaged over seeds:

| Size | A0 | A1 | A2 |
|---|---|---|---|
| 0.5B | 14.05 | 10.20 | 8.76 |
| 1.5B | 13.40 | 9.84 | 9.42 |

**Reading.**
- Static variety alone protects A+B in Qwen at both sizes (C1).
- Arrival never protects more than static variety: C2 ≥ 0 in all four size × seed cells.
- At 0.5B, static variety protects *more*. This is consistent with A2's larger cumulative exposure to D documents: 11.2% of documents from step 0, against a ramp in A1.
- As on the toy grid (A1 − A2 = −0.08 [−0.74, 0.57]), the active ingredient is variety in the corpus, not the arrival of new ideas.

## 4. Addenda D and E: Qwen2.5-7B, one seed per arm

Budget allowed one 7B run (A1, split 0, model seed 0; learning rate 3e-5 carried over from 3B; input and output embeddings frozen, so 6.53B parameters train; one H200).
- **Training:** 1.38 s per step, peak GPU memory 126.5 GB, held-out cross-entropy 1.81 → 0.052 nats.
- **Cost:** £11.52, plus £0.52 for a first attempt killed while downloading the model.
- **Addendum E** added A0 at 7B (same protocol; £11.5; run 2026-12-10 after a night waiting for H200 capacity), so Holm is over L1–L3 as at the smaller sizes. A0 and A1 agree exactly at steps 50 and 100, as they must: same seed, same data before the first debut at step 150.

| Test | Estimate | 95% CI | Holm p | Verdict |
|---|---|---|---|---|
| L1: A1 pre-debut slope, D3+D4 (bits per doubling) | −0.22 | [−0.45, +0.01] | 0.97 | not supported |
| L2: B_H(A1) − B_H(A0) at 2k | −2.92 | [−4.06, −1.76] | <0.001 | **supported** |
| L3: A1 B_H 2k − 50 | +2.21 | [+1.17, +3.21] | <0.001 | **supported** |

With L1 and L3 alone (Addendum D, before A0 existed) the L3 interval was [+1.15, +3.19]. It moved because the bootstrap now draws L2 first; the three-test family is the one reported.

- **L2:** B_H at step 2,000 is 12.13 bits in A0 against 9.21 in A1. Beyond the trigram: −2.87 [−4.01, −1.70]. The protection of the held-out class now holds at every size from 0.5B to 7B.
- **Window control (exploratory):** in A0 the D3/D4 concepts recede over their pre-debut windows at +1.11 [+0.89, +1.33] bits per doubling, the fastest of any size, and A1 − A0 is −1.33 [−1.62, −1.06]. So the 7B L1 null is a removal of drift, as at 0.5B–3B, not an insensitive measurement.

- **L1:** D3 −0.17, D4 −0.27. The trigram's slope on the same stream is −0.23, so 7B tracks counting exactly (excess +0.01 [−0.23, +0.23]). As at 0.5B–3B, not-yet-invented concepts do not recede before their debut. The window control (A0 at 7B, Addendum E, below) shows the drift is otherwise present.
- **L3:** B_H on gap-H items goes 7.01 (step 50), 7.10, 7.76, 6.81, 10.96, 9.21 (step 2,000). The held-out class recedes at 7B too. The rise is smaller than the seed-0 values at 0.5B–3B (+6.59, +4.12, +6.18) but inside the range of all ladder cells (+1.51 to +6.59).
- **Debuts:** after their debuts D3 and D4 collapse to about 1 bit, as at every size. The never-invented class U rises from 4.99 to 9.13 bits.

## 5. Every Qwen run, class by class (exploratory)

Figure: `figures/fig_invention_qwen_classbits` (`python make_fig_invention_extra.py classbits`). It shows class bits on each class's own gap items at every checkpoint, rows = size, columns = arm. Seeds are averaged per item (first 30 items), with 95% item-bootstrap bands. Step 0 (few-shot base-model evaluation) is left out. Nothing here was pre-registered.

**A0: everything unseen recedes together.** H, U and D1–D4 each rise 4.4–9.8 bits from step 50 to 2,000.

| Size | Mean cohort rise, 50→2k | Share of each class's rise in 1k→2k |
|---|---|---|
| 0.5B | +7.8 | 0.53–0.94 |
| 1.5B | +7.0 | 0.29–0.72 |
| 3B | +7.6 | 0.09–0.53 |
| 7B | +5.7 | U, D1–D3 ≤ 0 (finished by 1k); H 0.32, D4 0.44 |

**A1: a debut is absorbed at once.** Each cohort is 5.9–8.5 bits away at its last checkpoint before its debut. It is 0.7–3.3 bits away at the first checkpoint after (50, 200, 300 and 800 steps after the D1–D4 debuts). By step 2k every cohort is at most 1.3 bits away at every size. Before its debut a cohort stays level (L1). In A2 the cohorts fall together, from 5.8 (0.5B) and 6.4 (1.5B) bits at step 50 to 0.9 and 1.1 bits at 2k.

**Variety protects U too.** Item bootstrap, seeds averaged:

| Size | B_U(A1) − B_U(A0), 2k | A1: B_U 2k − 50 | B_U(A2) − B_U(A1), 2k |
|---|---|---|---|
| 0.5B | −6.82 [−8.00, −5.59] | +1.36 [0.29, 2.52] | −0.50 [−1.64, 0.61] |
| 1.5B | −6.61 [−8.41, −4.75] | +1.47 [0.62, 2.39] | +0.72 [−0.37, 1.72] |
| 3B | −6.10 [−7.40, −4.82] | +2.88 [2.09, 3.69] | not run |
| 7B | −1.86 [−3.27, −0.57] | +4.15 [3.17, 5.14] | not run |

So the protection is not specific to the A+B class: a varied corpus keeps the whole never-invented region closer, and static variety (A2) does as well as arrival. U still recedes under invention, more at larger sizes. At 0.5B–3B, U's protection is larger than H's (L2: −3.85, −3.56, −5.24); at 7B it is smaller (−1.86 against −2.92).

**7B A1 H at 1k.** B_H in 7B A1 reads 6.81, 10.96 and 9.21 bits at 500, 1k and 2k. With one seed a transient cannot be told from noise. The pre-registered tests use only steps 50 and 2k.

## Reading

1. **Does the model still move away from ideas nobody has written down yet, while watching new ones appear?**
   - **Toy models: yes.** T1 is supported, replicates across model seeds, holds at double the invention rate, and exceeds counting.
   - **Qwen2.5 (0.5B–7B) fine-tuned for 2,000 steps: no.** L1 is not supported at any size, including 7B (one seed). Against the same model on a non-inventing corpus, invention removes the drift that would otherwise be there.
   - Across both families, the consistent effect is that invention in the data *slows* the recession of future ideas. Whether a residual recession remains depends on the model and training regime.
   - The paper should state the toy result and the Qwen null side by side and not generalise T1 to pretrained LMs.
2. **Does watching invention protect the never-invented A+B class beyond what a counting model predicts?**
   - **Yes, in both families, at every size.** T2 gives −2.8 bits (toy). L2 beyond counting gives −2.9 to −5.2 bits (Qwen 0.5B–7B).
   - The protection comes from variety in the corpus, not from new ideas arriving.
   - Toy: A1 ≈ A2, and doubling the invention rate adds nothing (A3 ≈ A1).
   - Qwen (Addendum C): static variety alone protects A+B at 0.5B and 1.5B, at least as much as arrival, and more at 0.5B.
3. **Does the paper's main result survive an inventing corpus?**
   - **Yes, attenuated.** A+B still recedes in A1: T3 +1.1 to +2.0 bits (toy); L3 +2.8 to +5.6 bits (Qwen 0.5B–3B) and +2.2 bits at 7B (one seed).
   - The protection only slows the drift.

## Deviations (full list in PREREG.md)

- **Git commit after the runs.** Committing needed the user's permission, so SHA-256 hashes of the pre-registration and code were frozen before each family of runs instead; the files were committed afterwards.
- **Hardware.** H100 for 3B and 0.5B seed 0. L40 for 1.5B and 0.5B seed 1 (H100 deploys timed out). A GPU-memory patch was applied; it changes no arithmetic.
- **Toy `evaluate2` reruns.** The main-experiment evaluation (coverage and tilt only) ran out of memory on shared L40s for 5 + 1 + 2 runs. These were re-run locally with identical settings.
- **Addenda A, B and C** (fourth arm, model-seed replication, Qwen A2) were each pre-registered before their runs.
  - Addendum C's first submission failed before training on an arm whitelist in `run_ladder.sh` and was resubmitted unchanged.
- **Lane logger bug.** The lane logger always recorded exit 0. Every run was verified from its result files instead: 72 ladder CSVs with 240 rows each, and 48 + 24 + 72 toy class CSVs.
- **Window control and run-level intervals** are exploratory and labelled as such.
