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
