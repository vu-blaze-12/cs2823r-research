# Pilot 29: fiction cue or unfamiliarity? A pseudonym note (pre-registered)

Written 2026-11-26 12:40 UTC, before any Pilot 29 response.

**Why.** Pilot 28 confirmed, in a clean channel, that an invented name ("Edrin Sallowmere") lowers Opus's and Sonnet's confidence without changing accuracy. Pilot 27 could not tell the two explanations apart:
- **(a) fiction cue:** the model suspects the record is fictional or unreliable;
- **(b) unfamiliarity:** confidence rests on recognising the named person.

Pilot 27 failed because swapped real names also lowered accuracy.

**Manipulation.** The invented-name prompts of Pilots 26 and 28 get one added sentence after the intro: "Note: to protect privacy, the person's name in these entries has been replaced by a pseudonym. The person is real, and the entries are otherwise unchanged." The documents and question are byte-identical to the invented-name prompts.
- Under (a), the note should restore confidence toward the named level.
- Under (b), it should not: the name is still unrecognisable.

**Design** (clean channel as in Pilot 28: worktree coordinators with "checkpoint" commits; the collector keeps only clean transcripts).
- Opus 5.5, same 131 persons:
  - **note** arm: 2 samples × 262 prompts;
  - **invented** arm: 2 new samples × 262 prompts (Pilot 26's invented-name prompts), run concurrently.
- 1,048 prompts, shuffled together. Only transcripts started after T0 = 2026-11-26T12:35:53Z count. Replicates are assigned by start order within each arm.
- **Named reference:** Pilot 28's clean Opus named arm (2 samples, same day, same channel).

**Confirmatory tests** (2; Holm within this study; 2-sample logit means, paired person bootstrap, 4,000 draws, one-sided):
1. **Note restores confidence:** slope(invented, new) − slope(note) > 0.
2. **A residual name effect remains:** slope(note) − slope(named, Pilot 28) > 0.

**Interpretation, fixed in advance.**
- 1 yes, 2 no: the effect is a fiction or plausibility cue. Being told the person is real removes it.
- 1 no, 2 yes: the effect is unfamiliarity. Being told the person is real does not help.
- Both yes: both contribute.
- Neither: unresolved. The paper says so.

**Descriptive.** Mean confidence and hit rate per arm, log loss, and the new invented arm vs Pilot 28's invented arm (replication of the name effect).

`analyze.py` is written before data and dry-run only on simulated data.

**Interruption (recorded before any analysis).** The 5-hour usage limit stopped collection at about 11:00 ET, 2026-11-26.
- Clean transcripts kept so far: 436/1048; 0 unclean.
- The remaining 612 prompts were re-queued from `todo_resume_opus.json` into `todo_q_NN.json` (shuffled, seed 291). They run in the same clean channel, and replicates are still assigned by start order.
- No Pilot 29 response has been examined.

## Results (analysis run once, after collection was complete)
- Coverage: 1048/1048 clean transcripts (2 per prompt and arm). 0 unclean, 0 audit failures, 0 parse failures. All 131 persons are complete. Named reference: Pilot 28 clean Opus named arm.

| Test | Result | p (one-sided) | Holm (2 tests) |
|---|---|---|---|
| 1. Note restores confidence: slope(invented) − slope(note) | 2.49 − 2.52 = **−0.03 [−0.41, +0.33]** | .59 | .59, **not supported** |
| 2. Residual name effect: slope(note) − slope(named) | 2.52 − 1.65 = **+0.87 [+0.16, +1.70]** | .008 | **.016, supported** |

**Descriptive.**

| Arm | Slope [95% CI] | Hit | Confidence | Log loss |
|---|---|---|---|---|
| Named (Pilot 28) | 1.65 [1.16, 2.39] | 78.1% | 0.707 | 0.481 |
| Invented (new) | 2.49 [1.84, 3.45] | 79.8% | 0.668 | 0.491 |
| Invented + pseudonym note | 2.52 [1.87, 3.51] | 79.1% | 0.677 | 0.472 |

- The invented-name effect replicates a third time (2.49 vs 2.46 in Pilot 28 and 2.39 in Pilot 26).

**Interpretation, using the rule fixed in advance (1 no, 2 yes).**
- The effect is **unfamiliarity, not a fiction cue**: telling Opus that the person is real and the name a pseudonym does not restore its confidence.
- Caveat: we cannot verify that the note was believed. The note changed neither confidence (0.677 vs 0.668) nor slope, so it had no detectable effect.
