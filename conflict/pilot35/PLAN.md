# Pilot 35: does the name cue generalise to a different set of persons? (pre-registered)

Written 2026-11-26 23:10 UTC, before any Pilot 35 response.

**Why.** Every name-cue test so far (Pilots 24–29 and 34) used the same 131 persons, Pilot 19's screened set. This pilot tests the effect on a different set: Pilot 16's 135 persons. There, Opus's named slope is larger: 2.97 exposed, 2.71 clean (Pilot 30).

**Design.**
- **Named arm:** Pilot 16's 270 byte-identical editor prompts.
- **Invented arm:** the same prompts with the real name replaced by an invented one everywhere (`make_prompts.py`). The method is exactly as in Pilot 26: Pilot 20's name lists, a new seed, no reuse of Pilot 20 names, name-bearing source labels relabelled, and document order and description unchanged.
- Opus 5.5, 1 sample per prompt (540 prompts), both arms interleaved in every batch.
- Clean channel as in Pilots 28–34. Only transcripts started after T0 = 2026-11-26T23:01:44Z count.

**Confirmatory test** (1):
- **T1:** slope(invented) − slope(named) > 0, on persons complete in both arms. Paired person bootstrap, 4,000 draws, one-sided, α = .05.

**Descriptive.**
- Confidence, hit rate and log loss per arm.
- The named slope compared with Pilot 30's 2.71.

**Interpretation, fixed in advance.**
- T1 supported: the name cue generalises beyond the original 131 persons.
- Not supported: the paper says the effect is shown on one person set only.

`analyze.py` was dry-run only on simulated data.

**Interruption (recorded before any analysis).**
- The 5-hour usage limit stopped three relay batches (n_03–n_05) partway, at about 18:30 ET. At that point 260/540 clean transcripts were kept, with 0 unclean, 0 audit failures and 0 parse failures.
- The remaining 280 prompts were re-queued from `todo_resume_opus.json` into `todo_q_NN.json`, in the same clean channel.
- No Pilot 35 response has been examined.
- After the resume batches, 537/540 were kept. The 3 missing prompts all belong to one person (Q105176257). Their prompts cite a Czech title containing "českoslovanského". Every relay autocorrected it to "československého", so the byte-identity audit dropped each launch. Only the prompt text was compared, not the answers.
- One final relay (`todo_q_08.json`) was told to copy that word exactly. The subject's prompt is unchanged.
- If any of the 3 still fails, that person is not complete in both arms and drops out of T1, as the plan's "persons complete in both arms" rule already specifies.
- Final relay: 2 of the 3 were kept. One still failed and, per the rule above, Q105176257 drops out of T1. Collection closed at 539/540.

## Results (analysis run once, after collection was complete)
- Coverage: 539/540 clean transcripts. 0 unclean, 0 audit failures, 0 parse failures. Persons complete in both arms: 134 (Q105176257 dropped, as above).

| | Named | Invented |
|---|---|---|
| Slope [95% CI] | 2.75 [2.08, 3.86] | 2.65 [1.99, 3.59] |
| Mean confidence | 0.723 | 0.652 |
| Hit rate (ties excluded) | 85.6% | 82.6% |
| Log loss | 0.394 | 0.509 |

- **T1:** slope(invented) − slope(named) = **−0.10 [−1.23, +0.95]**, one-sided p = .57. **Not supported.**
- Descriptive: the named slope, 2.75, matches Pilot 30's clean 2.71 on the same prompts.

**Exploratory** (`exploratory.py`, not pre-registered; paired person bootstrap):
- Confidence falls by 0.071 [0.053, 0.090].
- Hit rate (ties counted as half) falls by 5.6 points [−11.9, +0.4].
- 13 persons go from right to wrong, against 4 from wrong to right.

**Interpretation, using the rule fixed in advance.**
- The paper says the slope effect is shown on one person set only.
- Exploratory reading: Pilot 19's set was screened so that no model knew any person closed-book; Pilot 16's was not. Here, the invented name lowers confidence by more than on the screened set (0.071 vs 0.035) but also lowers accuracy, so the slope does not move. A recognisable real name carries evidence, and removing it is not a pure confidence cue.
