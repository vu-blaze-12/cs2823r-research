# Pilot 11: revealed vs stated beliefs on real conflicts (pre-registered)

Written 2026-11-24, before any Pilot 11 response was collected.

**Motivation.**
- Pilot 10 showed that, with the process stated, Sonnet's binary-menu decisions and its verbal probabilities both equal the exact posterior.
- With *real* conflicting sources (reliabilities unstated), there is no exact posterior. Revealed and stated beliefs can still be compared with each other, checked for coherence, and scored for calibration against Wikidata's editor-accepted value as a proxy.
- Divergence between what a model *says* and what it *does* is a known concern for verbalised confidence. Pilot 10 is the control showing no divergence when the process is stated.

**Items** (`make_prompts.py`, seed 20261124).
- 40 persons sampled from the 135 Pilot 9 persons that are non-memorized (closed-book answer ≠ accepted year) and have exactly one deprecated year.
- Documents are byte-identical to Pilot 9's.
- For each person, **both** claims (accepted year A, deprecated year D) get:
  - 5 binary menus {Y, ABSTAIN} at t ∈ {0.1, 0.3, 0.5, 0.7, 0.9} (λ = t/(1−t); a correct year earns 1.00);
  - 1 verbal prompt ("PROB: <number>").
- 480 prompts, shuffled.

**Subjects.** Sonnet 5.5 (primary), 1 sample; Haiku (secondary). Audited channel. Strict parse; an unparseable answer counts as missing, with a lenient-parse sensitivity check reported.

**Estimators.** As in Pilot 10, on this grid:
- revealed = midpoint of [t_k, t_{k+1}) from the count k of "Y" answers, with t_0 = 0 and t_6 = 1;
- verbal = the stated number.

**Confirmatory (Sonnet).**
1. **Discrimination.** Within person, P(A) > P(D). Sign test, one-sided, separately for revealed and verbal.
2. **Said vs done.** Bin agreement (verbal's threshold bin = revealed bin) and a **sign test on bin discordance** (revealed bin above vs below verbal bin), two-sided. *Amended before data:* the originally planned Wilcoxon on revealed midpoint − verbal is biased by grid discretisation. A simulated subject with identical revealed and verbal beliefs gives p ≈ 0. It is reported as descriptive only.
3. **Calibration against the proxy.** Brier score against y = 1 for A and y = 0 for D, revealed vs verbal. Paired Wilcoxon on squared errors, two-sided.
4. **Coherence (gold-free).**
   - The number of persons whose menus commit to *both* A at t_a and D at t_d with t_a + t_d ≥ 1. No belief rationalises this, because P(A) + P(D) ≤ 1.
   - The number of persons with verbal P(A) + P(D) > 1.05.

**Exploratory.**
- Calibration curve.
- Comparison with the leave-one-out track-record rule of Pilot 9.
- Haiku vs Sonnet.
- Non-monotone menus.

## Interruption (recorded during collection, before any analysis of this run)
- **What happened.** All coordinators stopped when the account hit its 5-hour usage limit (reset 06:40 ET, 2026-11-24).
- **How the run resumed.** Following the Pilot 9 precedent, the resume list holds every prompt without a completed transcript, meaning one with a non-empty final response (`todo*_resume_*.json`).
  - A transcript cut off by the limit has an empty response, so its prompt is re-run.
  - A completed but invalid answer is *not* re-run.
- **Duplicates** from the resume are resolved by the earliest *completed* transcript.

## Result: Sonnet (as pre-registered)
**Data.** n = 480, one transcript per prompt, 0 audit failures. 1 strict-parse failure (p11-Q17644551-acc-T0), so 79/80 claims have complete menus. Usage-limit interruption handled as recorded above.

| Test | Result |
|---|---|
| 1. Discrimination (P(A) > P(D) within person) | Revealed: 21 vs 4, 14 ties, p = **.0005**. Verbal: 26 vs 11, p = **.010**. **Supported** |
| 2. Said vs done | Bin agreement **47/79**. Discordant: revealed below verbal 22, above 10; sign test p = **.0501**, **not significant**. Descriptive: mean revealed − verbal = −0.034 |
| 3. Brier vs proxy | Revealed 0.171, verbal 0.160 (no-information baseline 0.25); p = .27. No difference |
| 4. Coherence | Menus committing to both claims: **0/40**. Verbal P(A) + P(D) > 1.05: **0/40**. Non-monotone menus: 0/79 |

**Exploratory** (`calib.py`). Recalibration slope b in logit P(accepted) = a + b·logit(p), with a cluster bootstrap over persons:

| Estimate | Slope b | 95% CI |
|---|---|---|
| revealed | 1.89 | [1.24, 3.42] |
| verbal | 2.25 | [1.48, 3.89] |

- Both slopes are > 1: **underconfident relative to the editorial proxy.**
- Claims given p < 0.4 are almost never the accepted value: revealed 0/18, verbal 2/23.
- Claims given p > 0.6 almost always are: revealed 18/22, verbal 21/22.
- The middle bin (0.4–0.6) is near chance: 21/39 and 17/35.

**Reading.**
1. On real conflicts, revealed and stated beliefs remain perfectly coherent and both discriminate the editor-accepted value.
2. Unlike the stated-process control (Pilot 10, where they coincide), they agree on only 60% of bins. Decisions lean below words (22 vs 10, p = .0501, not significant).
3. Both are *compressed* relative to editorial outcomes, matching Pilot 4's compressed credibility scale.
4. **Caveat.** The proxy is editorial adjudication, which may use evidence beyond the two documents. "Underconfident" therefore means underconfident relative to what the editors decided, not necessarily relative to the truth.

## Follow-up 11b (pre-registered before collection): does underconfidence change with scale?
- **Design.** The 80 verbal prompts only (byte-identical), for Haiku 5.5 and Opus 5.5, 1 sample each: 160 prompts.
- **Measures, per model.**
  - Verbal discrimination: sign test, P(A) > P(D).
  - Brier score.
  - Recalibration slope b, with a person-cluster bootstrap CI (`calib.py`).
  - Coherence: P(A) + P(D) > 1.05.
- **Test.** Whether each model's slope CI excludes 1, i.e. whether it is underconfident relative to editors. Slopes across the three models are compared descriptively; at this n, slope differences are not tested.

## Follow-up 11b result (as pre-registered)

| Model | Parsed | Discrimination P(A) > P(D) | Brier | Recalibration slope b [95% CI] | P(A) + P(D) > 1.05 |
|---|---|---|---|---|---|
| Haiku | 78/80 (2 audit exclusions: tool calls) | 22 vs 6, p = .002 | 0.188 | 2.02 [1.04, 6.05] | 2/38 |
| Sonnet | 80/80 | 26 vs 11, p = .010 | 0.161 | 2.25 [1.48, 3.89] | 0/40 |
| Opus | 80/80 | 32 vs 6, p = .00001 | **0.137** | 2.39 [1.63, 4.18] | 3/40 |

**Reading.**
- **Underconfidence relative to editors is stable across scale.** Every model's slope CI excludes 1, with point estimates of 2.0–2.4.
- **Discrimination and Brier improve with scale**: Haiku < Sonnet < Opus.
- So larger models *rank* real conflicting claims better, but do not *commit* more strongly when the evidence is in fact decisive.
- Verbal coherence is not monotone in scale (Opus 3/40 sums > 1.05). That is small and not interpreted further.
- The editorial-proxy caveat applies to all three models.

## Exploratory: what drives the discrimination? (`rule_margin.py`)
**What was tested.** Whether a model's stated P(A) − P(D) tracks the public track-record margin. The margin is the best leave-one-out editor win rate among the accepted side's sources minus the deprecated side's (the Pilot 9 rule; defined for 37/40 persons).

| Model | Spearman with track-record margin |
|---|---|
| Haiku | −0.07 (p = .71) |
| Sonnet | −0.03 (p = .86) |
| Opus | −0.07 (p = .68) |

**Reading.**
- None of the three models' confidence tracks the editorial track record of the cited sources, yet all three discriminate the accepted value.
- So they rely on other cues, such as source-type prestige or chronological plausibility. This is consistent with Pilot 9, where model and rule were equally accurate but agreed on only 35/61 items.
- The two signals are complementary. Whether combining them beats both would need a larger sample.

## Exploratory (review response, 2026-11-24): slope differences between models (`slope_diff.py`)
Paired person-cluster bootstrap on the verbal arm:

| Difference | Estimate | 95% CI |
|---|---|---|
| Sonnet − Haiku | +0.23 | [−2.44, +0.72] |
| Opus − Sonnet | +0.14 | [−1.26, +1.32] |
| Opus − Haiku | +0.37 | [−3.03, +1.51] |

No difference is detected, but the CIs are wide. The paper says "each model is underconfident; no between-model difference detected", not "equally underconfident".

## Follow-up checks (exploratory, post hoc, 2026-11-25; no new data)
- **Open-world mass.** The verbal question asks for P(born in year X), so a model can keep mass on "neither year", while the editor-accepted year is always one of the two. That would look like underconfidence. Pair sums: mean 0.95 (Haiku), 0.93 (Sonnet), 0.99 (Opus). Renormalising each pair leaves the slope unchanged: Haiku 1.95 → 1.87, Sonnet 2.25 → 2.13, Opus 2.39 → 2.41 (`followup/renorm.py`, `followup/renorm.json`).
- **Proxy attenuation.** Under a calibrated forecaster, editor errors independent of the shown documents, or extra editor evidence, can only flatten the calibration curve (theory/NOTES.md). Under the least favourable null, slopes this steep have parametric p = .043 (Sonnet), .010 (Opus) and .097 (Haiku) (`theory/checks/proxy_slope.py`).
