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
