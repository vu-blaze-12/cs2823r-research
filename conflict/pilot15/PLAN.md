# Pilot 15: out-of-sample test that real-conflict compression is a pure scale defect (pre-registered)

Written 2026-11-25, before any Pilot 15 response was collected.

**Why.** Pilots 11, 11b and 12 found recalibration slopes ≈ 2 against the editors' verdict on 40 persons. Post hoc follow-ups (`pilot12/followup/`) suggested:
- the compression is a global confidence *scale*, not a failure to use provenance information;
- a mechanical reader of the stated counts (q\*) is calibrated against editors but adds nothing beyond the model's forecast;
- a one-parameter logit stretch improves log loss.

All of this was found on the same 40 persons. This pilot tests it on fresh persons with the stretch factor **fixed in advance**.

**Items** (`make_prompts.py`, seed 20261125).
- The 95 Pilot 9 persons that meet Pilot 11's eligibility rule but were not sampled for Pilot 11: non-memorized by Sonnet closed-book, exactly one deprecated year.
- Both claims of each person, in two conditions:
  - **plain:** Pilot 11 verbal format;
  - **track:** Pilot 12 format, with leave-one-out editorial track records.
- 380 prompts, shuffled.
- Documents are byte-identical to Pilot 9's. Track records use Pilot 12's code unchanged.

**Subjects.** Sonnet 5.5 and Opus 5.5, 1 sample each, through the audited relay channel. Strict `PROB:` parse; unparseable answers count as missing. Duplicates: keep the earliest completed transcript.

**Measures.**
- Per person, the renormalised forecast q = P(acc) / (P(acc) + P(dep)), clipped to [0.02, 0.98].
- y = 1 for the editor-accepted claim.

**Fixed stretch factors** (fit on all Pilot 11/12 persons; one-parameter symmetric logistic, P = σ(k·logit q)):

| | plain | track |
|---|---|---|
| Sonnet | 2.129 | 2.316 |
| Opus | 2.413 | 2.247 |

**Confirmatory tests** (per model × condition, 8 tests; Holm within this study):
1. **Compression replicates.** The recalibration slope b (symmetric design, no intercept) exceeds 1. Test against the least favourable null of Proposition 9 (editors ~ Bernoulli(q)): parametric Monte Carlo, one-sided.
2. **Fixed-k recalibration transfers.** Mean per-person log loss is lower after σ(k·logit q) with the pre-fixed k. Sign-flip permutation test on the mean difference, one-sided.
   - *Amended before data:* the Wilcoxon test first drafted here tests a median shift. A simulation run before data showed it can "succeed" while mean log loss gets worse. It was replaced.

**Power** (simulation resampling the old forecasts, n = 95):
- At the old stretch: test 1 0.94–1.00, test 2 0.60–0.72.
- At half the excess (k halfway to 1): test 1 0.57–0.78, test 2 ≈ 0.15.

**Secondary (track condition), with predictions stated in advance.**
- (a) q\* (Laplace win rates, independent pairwise odds) has a slope against editors whose CI includes 1. Prediction: yes.
- (b) Encompassing regression logit P(acc) = b1·logit(q) + b2·logit(q\*). Prediction: the b2 bootstrap CI includes 0 or lies below it. "q\* adds nothing" is not testable as a confirmatory null at this n, so this is reported descriptively.

**Interpretation, fixed in advance.**
- If test 1 holds for both models and conditions, the compression replicates out of sample.
- If test 2 holds, a fixed confidence stretch learned on other persons helps, which supports "pure scale".
- If test 1 holds but test 2 fails, the compression replicates but its size is not stable enough to correct with a fixed factor.

`analyze.py` was written before data and dry-run only on simulated responses.

## Results: Sonnet (analysis run once, 2026-11-25, after Sonnet collection was complete; Opus still collecting)
- Coverage: 380/380 transcripts, 0 duplicates, 0 audit failures. 3 parse failures, counted as missing. Persons with both claims: plain 94, track 93.

| Condition | Slope [95% CI] | Test 1 p | Log loss raw → fixed k | Test 2 p |
|---|---|---|---|---|
| plain | 1.52 [0.83, 3.01] | .093 | 0.560 → 0.560 | .49 |
| track | 1.08 [0.71, 1.73] | .39 | 0.510 → 0.604 (worse) | .92 |

- **Neither confirmatory test holds for Sonnet. The compression does not replicate out of sample, and the fixed stretch does not transfer.**
- Secondary (track condition):
  - q\* slope vs editors is 0.64 [0.39, 1.02]. Prediction (CI includes 1) held, barely.
  - Encompassing: b2 = 0.31 [−0.29, 0.73]. Prediction (CI includes 0 or lies below it) held, but the point estimate is now positive.

## Results: Opus, and the study overall (analysis run once, after Opus collection was complete)
- Coverage: 380/380, 0 duplicates, 0 audit failures, 0 parse failures. 95 persons in each condition.

| Condition | Slope [95% CI] | Test 1 p | Log loss raw → fixed k | Test 2 p |
|---|---|---|---|---|
| plain | 2.37 [1.46, 4.07] | .0015 | 0.480 → 0.424 | .056 |
| track | 1.38 [0.94, 2.13] | .074 | 0.439 → 0.465 (worse) | .70 |

- Secondary (track condition):
  - q\* slope 0.66 [0.42, 1.06]. Prediction held.
  - Encompassing b2 = 0.07 [−0.77, 0.54]. Prediction held.
- **Holm over the 8 tests:** only Opus plain test 1 survives (adjusted p = .012). Every other test has adjusted p ≥ .39.

**Interpretation, using the rules fixed in advance.**
1. Without provenance statistics, Opus's compression replicates out of sample at nearly the same size (2.41 → 2.37). Sonnet's does not reach significance on the fresh sample (1.52, p = .093).
2. **With track records stated, the compression largely disappears on fresh persons** (Sonnet 1.08, Opus 1.38, neither significant). The earlier claim that "track records leave the underconfidence unchanged", which rested on the original 40 persons, does **not** replicate.
3. A fixed stretch learned on the old 40 does not transfer to the new persons in any of the four conditions. The "pure scale" claim therefore holds only in the weak sense that q\* adds no information beyond the model (both models). A stable correction factor is not supported.

**Exploratory pooled estimates over all 135 persons** (`pooled.py`, `pooled.json`). These are not independent of the discovery sample.

| | Plain | Track |
|---|---|---|
| Sonnet | 1.69 [1.10, 2.77] | 1.29 [0.91, 1.91] |
| Opus | 2.38 [1.69, 3.64] | 1.53 [1.15, 2.17] |

- The original 40 persons happened to show larger compression with track records (2.3) than the population does.

## Exploratory (post hoc, existing data): granular decisions vs stated beliefs on real conflicts
`granular_coherence.py`, `granular_coherence.json`.
- **Data.** Sonnet's Pilot 9 answers at λ = 4 (year 1.00 / decade 0.62 / century 0.23 / ABSTAIN) for 131 of the 135 persons, against Sonnet's own stated P(A) and P(D) (Pilot 11 verbal for 40 persons, Pilot 15 plain for 95; different sessions).
- **Belief bounds.** Beliefs about other years are unknown, so p_N is bounded by the claims N contains, plus at most the leftover mass 1 − P(A) − P(D).
- **Coherence.** 118/131 answers (90%) are optimal under some belief consistent with the stated probabilities.
- **Direction of deviations from the closed-world-optimal node.** 13 are less specific and 24 more specific (p = .10). There is no systematic direction.
- **Editor-proxy score.** Acting on the stated beliefs would beat the actual answer for 15 persons and lose for 22 (p = .32). The mean is 0.448 vs 0.358, driven by a few wrong year commitments.
- **Reading.** On real conflicts, Sonnet's granular decisions agree with its stated probabilities about as well as menus agreed with words in Pilot 11. Decisions and words share the same beliefs; the open question is whether those beliefs are calibrated.
