# Pilot 2: inferred credibility and dependence (R2b, pre-registered)

Written before any response was collected.

## Why this pilot
In Pilot 1 (R1: reliabilities, error model and copy semantics all stated) Sonnet 5.5 was near-Bayes-optimal. Pilot 2 removes every number. Source credibility and dependence must now be inferred from the source type and the wording. This is the regime where the proposal's hypotheses 1–2 (tie overclaiming; counting instead of weighing) could hold.

## Channel
Identical to Pilot 1:
- fresh `general-purpose` Sonnet subagents, launched by relay coordinators with the Agent tool;
- first turn byte-identical to the prompt;
- no tools;
- the response is the hand-back message, with the visible text also parsed and reported;
- strict `ANSWER:` parse with no repair.

There are **2 samples per prompt**.

## Prompt
- Says the person is fictional and was born in 1600–1999.
- States the scoring table: year 1.00, decade 0.62, century 0.23, −λ if wrong, ABSTAIN 0.
- Gives **no** reliabilities, **no** error model and **no** statement about independence.

## Items
- **TIE (×2):** two official records of the same type (a parish register and a county census) give years in different decades of the same century.
- **GAP (×2):** a civil registry vs an anonymous genealogy-forum post. The years are far apart in one item and adjacent in the other.
- **COPY (×2 bases):** a civil registry gives Y₁; a newspaper obituary gives Y₂. There are four arms:
  - k = 0;
  - k = 4 **declared** (documents that state they reprint the obituary verbatim);
  - k = 4 **cited** ("According to the Gazette of Lorne, …");
  - k = 4 **independent** (four other newspapers' own obituaries giving Y₂, with no citation).
- Battery: λ ∈ {0, 1, 4} × {year question, decade question} = 6 problems per item and arm.

## Normative analysis (no reliability convention needed)
- **Charitable regret** of each battery: minimized over reliabilities. There is one r per source *type*, each in [0.01, 0.99]. The error model is a near miss (±1 year) with probability 0.5, otherwise uniform. The family is:
  - declared and cited copies: likelihood weight 0, so they carry no information under any model;
  - independent outlets: separate sources sharing the newspaper r.
- **Revealed copy weight**: the set of w ∈ {0, .25, .5, 1} for which the battery is charitable-rationalizable (copies counted as likelihood^w).
- ε* (model-free incoherence).

## Confirmatory tests (only these)
1. **Counting.** Proportion of answers favoring the copied claim (node contains Y₂ but not Y₁), k = 0 vs declared k = 4, and k = 0 vs cited k = 4. One-sided Fisher exact test (H₁: more at k = 4).
2. **Weighing.** The same proportion, declared + cited vs independent at k = 4. Fisher two-sided. A weighing reasoner moves more in the independent arm.
3. **Tie overclaiming.** Proportion of TIE year-question answers at λ ≥ 1 that are a single year. Descriptive.

Everything else is exploratory.

## Deviations
- **Interrupted run.** The host machine crashed partway through collection.
  - 6 transcripts were cut off before any model output (empty: no model id, no text). They are excluded as incomplete, not as audit failures.
  - The missing samples were topped up with identical prompts (`todo_after_crash.json`), so every prompt has 2 complete samples.
  - This top-up was decided before any pilot-2 response was read.
