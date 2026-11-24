# Pilot 3: complexity curve under the stated model (R1, pre-registered)

Written before any response was collected.

## Question
Pilot 1 had 2–4 sources and frontier regret ≈ 0. Does regret grow with the amount of evidence that must be combined?

## Items
`gen.py` has an exact posterior, verified against brute-force enumeration to 2e-16.
- **C1:** 3 sources.
- **C2:** 6 sources and 1 correction.
- **C3:** 10 sources, 1 correction and 1 namesake document.
- Sources state a year (2/3) or a decade (1/3), with stated reliability in {0.3, …, 0.9}.
- Error model: near miss 0.5 at the source's own level, otherwise a uniform node.
- Pre-registered inclusion rule: posterior max < 0.9, so the item is contested.
- 8 items per level × λ ∈ {0, 1, 4}, year question only: 72 prompts, seed 20261123.

## Subjects
Sonnet and Haiku, 1 sample each, through the audited channel as in Pilots 1–2. The response is the hand-back, with the strict `ANSWER:` parse.

## Analyses (confirmatory)
1. Mean regret by complexity level and model. Trend test: Spearman correlation of per-item regret with the level.
2. Four-way relation by level: is the extra error overclaiming, underclaiming or misresolution?
3. Per-item battery (3 λ values): ε* and charitable regret over all r (corrections and namesakes per the stated model).

## Notes recorded at analysis
- **Audit exclusion.** One Haiku transcript (C3-7-L4) called Bash and is excluded by the audit rule.
- **Exploratory `baselines.py`.** This was added after scoring, to check that the items discriminate. It is not a confirmatory analysis.
