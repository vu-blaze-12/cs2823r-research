# Pilot 38: is Opus underconfident on conflicts that are not one-digit typos? (pre-registered)

Written 2026-11-27 08:30 UTC, before any Pilot 38 response.

**Why.**
- Opus is compressed about editors' decisions in every slope test so far.
- But on earlier sets, conflicts other than one-digit typos give only n = 44 (slope 1.51 [0.92, 2.62]; Pilot 28 where-analysis).
- Two NeurIPS-style reviews (2026-11-27) asked for a powered test of that scope.
- Every eligible pre-1900 census person has been used. So this pilot uses the census persons that the v2 build excluded only by its "accepted year < 1900" filter.

**Persons** (`make_prompts.py`). All 171 census persons (`natural/v2/raw.json`) such that:
- they pass every v2 filter except "accepted year < 1900";
- their accepted year is 1900–1999;
- they have exactly one conflicting deprecated year, sourced (P248) and at year precision;
- the two years differ in more than one digit. Median gap: 13 years.

**Fixed caveat.** These persons are 20th-century; all earlier editor-question persons were born before 1900. A difference from earlier slopes may reflect the century, the conflict type, or both. This pilot cannot separate them.

**Design.**
- Clean channel as in Pilots 28–37. Only transcripts started after T0 = 2026-11-27T08:30:56Z count.
- Opus 5.5, 1 sample.
- (a) Pilot 19's closed-book prompt (λ = 0) for all 171 persons (the screen).
- (b) The editor question with real names, rendered as in Pilots 16, 19 and 36 (342 prompts).
- Both sets of prompts are shuffled together.
- A person is *known* if Opus's audited closed-book answer is the accepted year. Audit and parse failures count as not known.

**Confirmatory tests** (2; Holm within this study; Pilot 16's estimator and exact parametric null, one-sided):
- **T1:** Opus's slope > 1 on all persons complete in the editor arm.
- **T2:** the same, on persons Opus does not know closed-book.

**Descriptive.**
- Slope CI, hit rate (ties excluded), confidence, log loss and Brier.
- The number of known persons.
- Slopes for gap ≤ 10 vs > 10 years.

**Interpretation, fixed in advance.**
- **T1 supported:** Opus's underconfidence about editors extends to non-typo conflicts, here on 20th-century persons. The paper removes "not significant outside one-digit-typo conflicts" and adds the century caveat.
- **T1 not supported:** the paper states that the underconfidence is confirmed only on typo conflicts (and pre-1900 persons).
- **T2:** reported as a robustness check against recall.

`analyze.py` was dry-run only on simulated data.

## Results (analysis run once, after collection was complete)
- Coverage: 171/171 closed-book and 342/342 editor transcripts, all clean.
- Audit failures: closed-book 8 (tool use; counted not known, as fixed above); editor 0. Parse failures: 0.
- Known closed-book: 32 of 171 (19%). Persons complete in the editor arm: 171.
- Collector change (no effect on which transcripts count): `collect.py` skips files last modified before T0, for speed.

| | Slope [95% CI] | p (one-sided) | Hit (ties excluded) | Confidence | Log loss | Brier |
|---|---|---|---|---|---|---|
| **T1:** all 171 | **2.58 [2.05, 3.49]** | < .00025 (0 of 4,000 null draws) | 86.5% | 0.751 | 0.352 | 0.105 |
| **T2:** 139 not known closed-book | **2.46 [1.92, 3.40]** | < .00025 | 83.2% | 0.724 | 0.400 | 0.123 |

- Holm (2): both supported.
- Descriptive, by gap: ≤ 10 years 2.31 (n = 65); > 10 years 2.89 (n = 106).

**Interpretation, using the rule fixed in advance.**
- T1 supported: Opus's underconfidence about editors' decisions extends to conflicts that are not one-digit typos, here on 20th-century persons.
- The paper removes "not significant outside one-digit-typo conflicts" and adds the century caveat.
- T2 shows the result is not driven by persons Opus can recall.
