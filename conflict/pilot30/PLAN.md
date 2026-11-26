# Pilot 30: clean-channel re-run of two exposed headline results (pre-registered)

Written 2026-11-26 17:25 UTC, before any Pilot 30 response.

**Why.** A mock review noted that two headline results ran only in the exposed channel, where subjects saw commit messages naming hypotheses:
- **Pilot 22:** Sonnet is Bayes-optimal on 170/180 pivotal stated-process prompts (in the abstract).
- **Pilot 16:** Opus's largest editor-question slope, 2.97 on 135 persons.

This pilot re-runs both, unchanged, in the clean channel of Pilots 28–29.

**Design.** Clean channel: worktree coordinators with "checkpoint" commits and a neutral memory index. The collector keeps only transcripts whose git snapshot lists only "checkpoint" commits. Same audits as before.
- **Arm A:** Sonnet 5.5, Pilot 22's 180 "think" prompts (byte-identical), 1 sample.
- **Arm B:** Opus 5.5, Pilot 16's 270 editor-question prompts (byte-identical, 135 persons), 1 sample.
- 450 prompts. Arms are queued separately because each coordinator launches one model. Only transcripts started after T0 = 2026-11-26T17:19:34Z count.

**Confirmatory tests** (2; Holm within this study):
1. **Arm A:** Sonnet's ideal answers exceed those of Pilot 22's best heuristic (ignore-corrections, 146/180), using Pilot 22's gold and its exact one-sided McNemar test. Missing or audit-failed answers count as non-ideal, as in Pilot 22.
2. **Arm B:** Opus's editor-question slope > 1, using Pilot 16's estimator (renormalised pairs, clipped to [0.02, 0.98], symmetric, no intercept) and exact parametric null, one-sided.

**Descriptive.** Sonnet's ideal count (exposed: 170/180) and per-stratum counts; Opus's slope and CI (exposed: 2.97 [2.24, 4.23]), hit rate and confidence.

**Interpretation, fixed in advance.**
- Each test supported: that result holds in a clean channel, and the paper marks it as clean-replicated.
- Not supported: the paper reports that the exposed result did not survive the clean channel and stops relying on it.
- A clean estimate outside the exposed CI is reported as a channel or session difference.

`analyze.py` is written before data and dry-run only on simulated data.

## Results (analysis run once, after collection was complete)
- Coverage: Sonnet 180/180 and Opus 270/270 clean transcripts. 0 unclean, 0 audit failures. Parse failures: Sonnet 3, counted non-ideal as in Pilot 22; Opus 0. Opus has all 135 persons.

| Test | Clean result | Exposed (original) | p (one-sided) | Holm (2 tests) |
|---|---|---|---|---|
| A. Sonnet ideal > best heuristic (146/180) | **162/180** (26 vs 10 discordant) | 170/180 (Pilot 22) | .006 | **.006, supported** |
| B. Opus editor-question slope > 1 | **2.71 [1.88, 4.32]** | 2.97 [2.24, 4.23] (Pilot 16) | < .00025 | **supported** |

- Sonnet by stratum: corrections 52/60, namesakes 55/60, reliability 55/60. Opus: hit rate 87.9%, mean confidence 0.717.

**Interpretation, using the rule fixed in advance.** Both results hold in the clean channel. Opus's clean slope lies inside the exposed CI. Sonnet's ideal count is 8 lower than the exposed run but still well above the best heuristic. The paper marks both as clean-replicated.
