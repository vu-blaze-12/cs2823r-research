# Tier 7: a tier that stresses Opus (pre-registration draft)

**Written before any Tier 7 response.** Design only; no results.

**Motivation.** Opus 5.5 solves Tier 6 at 160 lines and at 123k tokens (20/20 each; PLAN6, follow-ups 6b/6c). To keep the long-context arm informative at the frontier, Tier 7 deepens every dependency.

## Items (`gen_long7.py`, seed 20261127; 20 accepted of 518)
- **Reference chains up to depth 6.** 17/20 items cite a depth-6 volume.
- **Withdrawals and reinstatements.** A dated withdrawal cites an amendment's id. A dated *reinstatement* cites a withdrawal's id and cancels it, but only if dated **after** the withdrawal. Some reinstatements are dated before their withdrawal and have no effect; this rule is stated in the prompt.
- **Shelf-mark concordance.** About half of the target entries cite "Old shelf N". A separate Concordance entry maps each shelf mark to a volume, and 6 unused shelf marks act as distractors.
- **Alias chains.** birth name → married name (register entry 1) → Latin form of the married name (register entry 2). Two thirds of items have the full chain.
- **Size and margins.** 28–40 target entries (median 35). Reliabilities are drawn from 0.1–0.7, and decade claims are 2/3 of entries. The λ = 0 margin is ≥ 0.08 (median 0.23), and the posterior max is ≤ 0.95.
- **Traps.** ≥ 3 answer-flipping reliability or alias traps per item, ≥ 1 of them a new type. Counts on the short archives (min 4 per item):

| Trap | Items |
|---|---|
| decoy counted | 20 |
| missed alias | 17 |
| concordance dropped | 11 |
| ignore amendments | 10 |
| ignore withdrawals | 10 |
| alias chain stopped at one hop | 10 |
| ignore reinstatements | 8 |
| shallow references | 6 |
| early reinstatement honoured | 5 |
| earliest-dated | 5 |
| first-in-file | 5 |
| last-in-file | 3 |

- **Trap provenance.** Every trap is computed by parsing the rendered file (`make_prompts7.file_answers`). The parser's correct resolution is asserted to reproduce gold on all 60 archives.

## Conditions (`make_prompts7.py`)
- 20 items × {scattered (~125k tokens), clustered (identical line multiset, asserted), short (~210 lines, ~4.5k tokens)}, λ = 0.
- `todo7.json` has all 60 prompts, shuffled. `todo7_short.json` has the 20 short prompts.

## Phase A: difficulty calibration
- Opus 5.5 on the 20 short prompts, 1 sample.
- **Proceed to Phase B only if Opus short ≤ 16/20.** Otherwise Tier 7 does not stress Opus, and the next step is a harder generator, not long reads.

## Phase B: the dispersion test at the frontier
- Opus on the 20 scattered and 20 clustered prompts.
- **Tests** (Opus, paired McNemar, one-sided):
  1. scattered < short;
  2. scattered < clustered.
- **Exploratory.** File-order trap captures by condition; error-rule matching.

**Optional (secondary).** Haiku and Sonnet on the short prompts, to place Tier 7 on the three-model ladder.

**Audit and analysis.** Same channel and audit as Tiers 3–6. Earliest completed transcript kept. `analyze7.py` returns 20/20 per condition for a simulated ideal responder and 0/20 for a trap follower.

## Phase A result (as pre-registered)
**Data.** Opus 20/20 matched, Sonnet 20/20; 0 audit failures, 0 invalid answers.

| Tier 7 short (~210 lines) | Ideal |
|---|---|
| **Opus** | **20/20** |
| Sonnet | 16/20 |
| Haiku | 18/20 (1 invalid, 1 error matching no trap) |

Sonnet's errors match one rule each: last-in-file, concordance dropped, ignore withdrawals, first-in-file.

**Gate.** Opus short = 20/20 > 16/20, so **Phase B is not run.**

**Reading.**
- Deepening rule structure stops discriminating at the top of the family. Opus has now been perfect on Tier 6 (short and 123k), and on Tier 7 short with:
  - depth-6 reference chains;
  - reinstatements with date conditions;
  - concordances;
  - two-hop aliases;
  - 28–40 entries.
- Rule depth alone is not where Opus's limits lie, so a harder generator would need a different axis, not more depth.
- We stop the difficulty escalation here. The benchmark's value at the frontier is as a diagnostic ladder, not a leaderboard.

**Exploratory: Haiku vs Sonnet on short archives, pooled over Tiers 6 and 7** (paired by item).
- With invalid answers counted as wrong (the standard rule): Haiku-only 8, Sonnet-only 4; p = .39. **Not significant.**
- With Haiku's invalid answers dropped: 8 vs 1; p = .039.
- That second contrast conditions on Haiku answering. If Haiku omits the answer line selectively on hard items, it is biased in Haiku's favour.
- So the ladder is *not shown* to be monotone in rule application: Sonnet is not better than Haiku on these items. But a Haiku advantage is not established either.
