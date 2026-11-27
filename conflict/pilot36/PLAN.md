# Pilot 36: is the name cue a property of persons the model does not know? (pre-registered)

Written 2026-11-27 03:20 UTC, before any Pilot 36 response.

**Why.** Two results disagree:
- On Pilot 19's 131 persons, screened so that no model knew them closed-book, an invented name raises Opus's slope: it lowers confidence without changing accuracy (Pilot 28: +0.81, p = .016).
- On Pilot 16's 135 unscreened persons it does not (Pilot 35: −0.10, p = .57). There, accuracy fell too.

The explanation we want to test: a real name that the model recognises carries evidence, so the non-evidential effect exists only for persons the model does not know. This pilot tests that explanation two ways.

**Persons.**
- **Fresh:** all 230 eligible census persons (Pilot 19's filters) that no earlier pilot used.
- **P16:** Pilot 16's 135 persons, whose Pilot 35 responses already exist.

**Stage 1 (screen; clean channel).**
- Pilot 19's closed-book prompt (λ = 0) for all 365 persons, given to Sonnet and Opus 5.5 (730 prompts).
- A person is *known* if either model's audited closed-book answer is the accepted year.
- Haiku is not used: it called web search in 135/160 closed-book transcripts in Pilot 19.
- Parse and audit failures count as not known, as in Pilot 19.
- `analyze.py screen` writes the stage-2 list.

**Stage 2 (clean channel).**
- For fresh persons that neither model knows: the editor question with the real name ("named") and with an invented name ("invented"), built exactly as in Pilots 26 and 35 (seeded, no reuse of earlier names).
- Opus 5.5, 1 sample per prompt, both arms interleaved in every batch.

**Channel.** As in Pilots 28–35. Only transcripts started after T0 = 2026-11-27T03:20:35Z count.

**Confirmatory tests** (2; Holm within this study; paired person bootstrap, 4,000 draws, one-sided, α = .05):
- **T1:** on fresh screened persons complete in both arms, slope(invented) − slope(named) > 0.
- **T2:** on Pilot 16's persons that neither model knows (stage-1 screen), using the *already collected* Pilot 35 responses, slope(invented) − slope(named) > 0.
  - T2 is pre-specified on data that exist and whose pooled result has been seen (Pilot 35). The subset is fixed by the new screen, which has not been run.
  - T2 is therefore weaker than T1 and is reported as such.

**Descriptive.**
- Per arm: hit rate, confidence and log loss (fresh persons; Pilot 35 unknown and known subsets).
- Opus's named slope on fresh persons, with its parametric-null p-value.
- In the Pilot 35 known subset: hit and confidence per arm.

**Interpretation, fixed in advance.**
- **T1 supported:** the name cue replicates on a second screened set. The paper states the effect for persons the models do not know, with two sets.
- **T1 not supported:** the paper reports the name cue's slope effect as shown on one person set only, and weakens the claim accordingly.
- **T2 supported:** consistent with the knowledge explanation within Pilot 16's set.
- **T2 not supported:** no support for that explanation inside Pilot 16's set.
- If T1 and T2 disagree, both are reported, and the paper relies on T1 (fresh data).

`analyze.py` was dry-run only on simulated data (`analyze.py simulate`).

## Stage 1 (screen) results, recorded before any stage-2 response
- Coverage: 365/365 clean closed-book transcripts per model. 0 unclean.
- Audit failures: Opus 17 (tool use: web search, web fetch, Bash, Agent); Sonnet 0. Parse failures: Opus 2, Sonnet 7. All of these count as not known, as fixed above.
- Known closed-book:
  - **Fresh:** Opus 60, Sonnet 28; either model 60 of 230. **Kept: 170 persons (680 stage-2 prompts).**
  - **Pilot 16 set:** Opus 13, Sonnet 2; either model 13 of 135. **Unknown: 122** (the T2 subset).
- The T2 subset is now fixed by `screen.json`. No Pilot 35 response has been re-examined by subset.

**Interruption (recorded before any stage-2 analysis).**
- The 5-hour usage limit stopped the last two relay batches (e_09, e_10) at about 23:05 ET on 2026-11-26 (reset at 02:50 ET).
- The remaining prompts were re-queued from `todo_resume_editor_opus.json`, in the same clean channel.
- No stage-2 response has been examined.

## Results (stage-2 analysis run once, after collection was complete)
- Coverage: 680/680 clean stage-2 transcripts. 0 unclean, 0 audit failures, 0 parse failures. Fresh persons complete in both arms: 170.
- Pilot 35 subsets (by the stage-1 screen): unknown 121 (one unknown person lacks a complete named arm, Q105176257), known 13.

| | Fresh, named | Fresh, invented | P35 unknown, named | P35 unknown, invented |
|---|---|---|---|---|
| Slope [95% CI] | 1.58 [1.12, 2.29] | 2.23 [1.68, 3.11] | 2.76 [2.08, 3.97] | 2.83 [2.10, 4.03] |
| Mean confidence | 0.708 | 0.664 | 0.713 | 0.648 |
| Hit rate (ties half) | 78.2% | 80.3% | 84.3% | 80.2% |
| Log loss | 0.488 | 0.510 | 0.409 | 0.508 |

- **T1:** +0.66 [+0.13, +1.27], one-sided p = .0073, Holm .015. **Supported.**
- **T2:** +0.06 [−1.17, +1.17], p = .47. **Not supported.**
- Descriptive:
  - Fresh named slope 1.58: compressed (parametric null, p = .008).
  - Fresh confidence change −0.044 [−0.057, −0.032]; hit change +2.1 points [−3.2, +7.4].
  - P35 known (13 persons): hit 92% → 73% and confidence 0.82 → 0.69.

**Interpretation, using the rule fixed in advance.**
- The name cue replicates on a second screened set: the paper states it for persons the models do not know, with two sets (131 and 170 persons).
- T2 is not supported: the closed-book screen does not explain why Pilot 16's set behaves differently. Both results are reported, and the paper relies on T1.

**Exploratory** (`paper/discrimination.py`, run after the confirmatory analysis): AUC of the ranking of accepted vs deprecated, invented − named.
- Screened sets: P28 Opus +0.02, Sonnet +0.00, P34 Haiku +0.02, fresh +0.01. All CIs include 0.
- P35 unscreened: −0.06 [−0.12, −0.01]. Within it, the unknown subset −0.05 [−0.11, +0.00] and the known subset −0.16 [−0.39, −0.01].
- On screened persons the invented name lowers confidence but leaves discrimination intact. On Pilot 16's persons it also costs discrimination, even beyond those known closed-book: the name there carries usable information that exact-year recall does not capture.
