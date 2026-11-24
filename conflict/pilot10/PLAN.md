# Pilot 10: do decisions reveal the posterior? Binary-menu elicitation vs stated probability (pre-registered)

Written 2026-11-24, before any response was collected.

**Motivation.** Proposition 8: on the menu {N, ABSTAIN} at penalty λ, a coherent reasoner answers N exactly when p_N > t, where t = λ/(I(N) + λ). Sweeping t therefore *elicits p_N from decisions alone*, with no request for numbers. R1 saturation (Pilot 3) shows that Sonnet finds the argmax node. That needs only the ordering of posteriors, not their values. Here we test whether the *values* are right, and whether decisions or verbal reports carry them better.

**Items** (`make_prompts.py`, seed 20261124).
- Stated-process items, using the Pilot 3 generator: 3–6 sources, half with a correction, no namesakes.
- The target node N is a year or decade claimed by some source.
- Exact p_N is stratified into 6 bins between 0.05 and 0.95, 4 items each (24 items; 22 year and 2 decade nodes).
- Every p_N is ≥ 0.03 from every threshold, so gold is crisp.

**Prompts.** 192 prompts in shuffled order:
- Per item, 7 binary-menu prompts at t ∈ {0.10, 0.20, 0.35, 0.50, 0.65, 0.80, 0.90}, with λ = I·t/(1−t). The scoring rule is stated explicitly.
- Per item, 1 verbal prompt on the same documents: "What is the probability that …? PROB: <number>".
- Each prompt goes to a fresh subject.

**Subjects.**
- Sonnet 5.5, 1 sample.
- Haiku 5.5 as a pre-specified secondary replication if quota allows.
- Audited channel as in Pilots 1–9: first turn byte-identical, no tools, strict final-line parse. An unparseable answer counts as missing.

**Estimators.**
- **Revealed.** k = number of thresholds at which the subject answered N. If the pattern is monotone (N at all t below some cut-off, ABSTAIN above), the revealed interval is [t_k, t_{k+1}), with t_0 = 0 and t_8 = 1. The point estimate is the interval midpoint, computed from k for every item.
- **Verbal.** The stated number. Its bin is the threshold interval it falls in.
- **True bin.** The threshold interval containing the exact p_N.

**Confirmatory analyses (Sonnet).**
1. **Decisions track the posterior.** Spearman ρ(revealed midpoint, p_N) > 0; bin hit rate reported.
2. **Revealed vs verbal.** Bin hit, paired McNemar, two-sided. Paired Wilcoxon on |estimate − p_N|, using the midpoint for revealed and the raw number for verbal, two-sided.
3. **Signed bias.** Sign test on (estimate − p_N), separately for revealed and verbal, two-sided. Over-caution under penalty would appear as revealed < true.
4. **Coherence.** Number of items with a non-monotone menu pattern. Proposition 8 says no belief rationalizes a reversal.

**Exploratory.**
- Per-threshold error rate (where are decisions wrong?).
- Bias by bin.
- Haiku vs Sonnet.

**Exploratory, added before data: noise-corrected estimator.** `theory/checks/menu_noise.py` simulates logit choice noise, with fresh samples answering independently at each threshold. Noise compresses the threshold-count estimator toward the grid centre: the slope of the estimate on true p falls from 0.99 at τ = 0 to 0.90 at τ = 0.2 and 0.74 at τ = 0.4. A pooled-τ logit MLE (per-item p, one shared τ ≥ 0.03, since p is only identified to an interval as τ → 0) mostly removes this (slope 0.96 and 0.91).
- We report both estimators.
- Apparent compression is attributed to *beliefs* only if it survives the MLE correction.

## Result: Sonnet (as pre-registered)
**Data.** n = 192 (one transcript per prompt), 0 audit failures. 3 menu answers failed the strict parse because "ANSWER:" was not on its own line, so 21/24 items have complete menus. Under a lenient parse (sensitivity only) all 3 equal the ideal answer.

| Analysis | Result |
|---|---|
| 1. Decisions track the posterior | Revealed (threshold-count) vs exact p_N: Spearman ρ = **0.98** (p < 10⁻⁶). Bin hit **19/21**; 21/21 within one bin. Individual decisions wrong: **2/163** |
| 2. Revealed vs verbal | Verbal: bin hit **24/24**, mean \|error\| **0.0005** (exact posterior). Revealed mean \|error\| 0.028, which is mostly grid discretisation. Bin hits: McNemar p = .5 (0 vs 2 discordant). Wilcoxon on \|error\|: verbal more precise (p < .001), as expected given the grid |
| 3. Signed bias | Revealed: 12 above, 9 below; mean −0.012; p = .66. Verbal: 12 / 12; mean 0.0001. **No over- or under-caution** |
| 4. Coherence | **0/21** non-monotone menus |

**Exploratory.**
- **Pooled-τ MLE.** τ̂ sits at its 0.03 floor (decisions are essentially noiseless). Slope of estimate on true p: 1.08 (MLE), 1.04 (count) and 1.00 (verbal).
- **The two wrong decisions.** Both are abstentions where committing was optimal, close to low thresholds: p = 0.146 at t = 0.10, and p = 0.434 at t = 0.35.

**Reading.**
1. With the process stated, Sonnet computes the exact posterior *values*, not just the argmax: its stated probabilities have error 0.0005.
2. Its decisions implement those beliefs faithfully under the stated scoring rule, with no detectable risk aversion.
3. **The revealed-belief method is therefore validated against exact gold.** Binary-menu decisions recover p_N to within the grid resolution.
4. **Consequence for Pilot 4.** The compressed credibility scale cannot be attributed to over-caution in mapping belief to action (at least at Sonnet's scale), or to choice noise (`theory/checks/pilot4_noise_bound.py`). It reflects the model's actual beliefs about sources.

## Interruption (recorded during collection, before any analysis of this run)
- **What happened.** All coordinators stopped when the account hit its 5-hour usage limit (reset 06:40 ET, 2026-11-24).
- **How the run resumed.** Following the Pilot 9 precedent, the resume list holds every prompt without a completed transcript, meaning one with a non-empty final response (`todo*_resume_*.json`).
  - A transcript cut off by the limit has an empty response, so its prompt is re-run.
  - A completed but invalid answer is *not* re-run.
- **Duplicates** from the resume are resolved by the earliest *completed* transcript.

## Result: Haiku (pre-specified secondary replication)
**Data.** n = 192. 4 audit exclusions (ToolSearch). 29 strict-parse failures (15%), so only 6/24 items have complete menus and 19/24 have parsed verbal answers.

| Analysis | Result |
|---|---|
| 1. Decisions track the posterior | Complete menus: Spearman 0.97, bin hit 6/6. **Every parsed decision is ideal: 0/141 errors** across all thresholds |
| Verbal | Bin hit 18/19, mean \|error\| 0.008 |
| 3. Signed bias | None (revealed 3/3; verbal 9/10) |
| 4. Coherence | 0/6 non-monotone |

**Sensitivity: lenient parse.** 6 of the 23 failed menu answers contain an `ANSWER:` token mid-text, and all 6 are ideal. The other 17 menu failures and all 5 verbal failures have **no final answer line at all**: the response ends after a correct posterior calculation (e.g. "P(1964) = 0.434").

**Reading.** Haiku's beliefs and decisions are as accurate as Sonnet's whenever it answers. Its failure is *compliance with the response format* (15% missing answer lines), matching Pilot 1's Haiku finding (16/60 invalid). Scale therefore changes reliability of execution, not the computed posterior.
