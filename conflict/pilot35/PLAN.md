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
