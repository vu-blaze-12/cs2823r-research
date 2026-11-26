# Pilot 31: clean-channel re-run of Pilot 17 (Opus's bets) (pre-registered)

Written 2026-11-26 17:45 UTC, before any Pilot 31 response.

**Why.** Pilot 17 found that Opus's compression about editors' decisions also shows in its decisions: the revealed slope from bet-or-abstain menus is 1.77 against a grid-calibrated null of 0.91 (p = .017). That pilot ran in the exposed channel. This pilot re-runs it unchanged in the clean channel of Pilots 28–30.

**Design.**
- Pilot 17's 600 byte-identical menu prompts: 60 persons × 2 claims × 5 thresholds.
- Opus 5.5, 1 sample.
- Clean channel: worktree coordinators with "checkpoint" commits and a neutral memory index. The collector keeps only clean transcripts. Only transcripts started after T0 = 2026-11-26T17:40:36Z count.

**Analysis.** `analyze.py` is Pilot 17's analysis with only its paths changed:
- gold from Pilot 17;
- responses from this pilot;
- the stated beliefs used for the null and for test 2 come from **Pilot 30's clean Opus answers** to the same Pilot 16 prompts, instead of the exposed Pilot 16 answers.

It was checked to run on Pilot 17's existing data before any Pilot 31 response.

**Confirmatory tests** (as Pilot 17; 2, Holm within this study):
1. The revealed slope exceeds the grid-calibrated null. Calibrated decisions are simulated from the stated beliefs, 4,000 draws, one-sided.
2. Said vs done: revealed vs stated bin, sign test, two-sided.

**Interpretation, fixed in advance.**
- Test 1 supported: Opus's compression in decisions holds in a clean channel.
- Not supported: the paper says the bets result did not survive the clean channel and stops relying on it.
- Test 2 is reported as in Pilot 17.

**Deviations and interruption (recorded before any analysis).**
- One relay coordinator mis-copied one prompt (p17-Q21459178-acc-T4: an extra blank line). The byte-identity audit excludes that transcript, so the prompt is re-queued.
- The 5-hour usage limit stopped collection at about 16:00 ET. 514/600 clean transcripts were kept, 0 unclean.
- The remaining 86 prompts were re-queued from `todo_resume_opus.json` into `todo_r_NN.json` (same clean channel).
- No Pilot 31 response has been examined.

## Results (analysis run once, after collection was complete)
- Coverage: 600/600 clean transcripts. 0 unclean, 0 audit failures, all menu answers parsed. 120/120 claims are complete; 0 non-monotone λ-sweeps.

| Test | Clean (this pilot) | Exposed (Pilot 17) | p | Holm (2 tests) |
|---|---|---|---|---|
| 1. Revealed slope > grid-calibrated null | **2.29 [1.42, 5.03]**, null median 0.96 | 1.77 [1.14, 3.57], null 0.91 | .0035 (one-sided) | **.007, supported** |
| 2. Said vs done (revealed above vs below stated bin) | 16 vs 27 (77/120 same bin) | 20 vs 25 | .13 (two-sided) | .13, not significant |

- Exploratory: on the same 60 persons, the slope of the clean stated beliefs (Pilot 30) is 2.44.

**Interpretation, using the rule fixed in advance.**
- Opus's compression in its decisions holds in the clean channel, and is larger than in the exposed run.
- Decisions and words agree: there is no significant offset, as in Pilot 17.
