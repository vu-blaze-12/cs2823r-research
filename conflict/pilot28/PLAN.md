# Pilot 28: clean-channel replication of the central real-conflict results (pre-registered)

Written 2026-11-26 08:00 UTC, before any Pilot 28 response.

**Why.** A mock review found, and `audit/channel_scan.py` confirmed, that every subject transcript in Pilots 1–27 received:
- a git-status snapshot of the repository, including its 5 most recent commit messages;
- the user's memory index.

From Pilot 15 on, those commit messages named the hypotheses and earlier results. For example, Pilot 25's Sonnet subjects saw "Pilot 24 (pre-registered): anonymising raises Opus's slope … confidence falls". Demand effects therefore cannot be excluded for the real-conflict results. This pilot re-runs the central contrasts in a channel without that context.

**Clean channel.**
- Each relay coordinator runs in an isolated git worktree. Before launching subjects it makes 6 empty commits with the message "checkpoint", so a subject's git snapshot shows a clean status and only "checkpoint" commits.
- The memory index was rewritten with neutral link titles before this pilot. It is still attached, as the harness requires.
- The collector checks every transcript and keeps only those whose snapshot lists exactly "checkpoint" commits (*clean*). The byte-identity, model, tool and parse audits are unchanged.

**Prompts** (byte-identical to earlier pilots), same 131 screened persons:
- **named:** Pilot 19's editor prompts;
- **invented:** Pilot 26's invented-name prompts (real name replaced by Pilot 20's invented name; document order unchanged).

**Design** (1,572 prompts). Named and invented are shuffled together within every relay batch, so they are concurrent.
- **Opus 5.5:** named × 2 samples, invented × 2 samples.
- **Sonnet 5.5:** named × 1 sample, invented × 1 sample.
- Replicates are assigned per prompt and model by start order. Only transcripts started after T0 = 2026-11-26T07:54:50Z count.

**Measures.** As before: renormalised q clipped to [0.02, 0.98]; symmetric slope with no intercept; equal-sample logit means within each contrast.

**Confirmatory tests** (3; Holm within this study):
1. **Opus named slope > 1** (2-sample mean; exact parametric null, one-sided). This is the core underconfidence claim, in a clean channel.
2. **Opus: slope(invented) − slope(named) > 0.** 2 vs 2 samples, paired person bootstrap (4,000 draws), one-sided.
3. **Sonnet: slope(invented) − slope(named) > 0.** 1 vs 1 sample, paired person bootstrap, one-sided. This is the first name-only test for Sonnet.

**Descriptive.**
- Hit rate, mean confidence, mean log loss and Brier per arm. Paired bootstrap CIs for the log-loss and Brier differences (invented − named).
- Clean vs earlier (exposed) estimates for the same prompts:
  - Opus named: Pilot 23 r1, r2 (1.66);
  - Opus invented: Pilot 26 (2.39);
  - Sonnet named: Pilot 25 (1.35).
- Persons excluded by the clean-channel check, if any.

**Interpretation, fixed in advance.**
- **Test 1 supported:** Opus's underconfidence about editors' decisions holds without exposure to hypotheses. Otherwise the paper reports that it did not survive the clean channel and withdraws it as a confirmed finding.
- **Test 2 or 3 supported:** the name effect holds in a clean, concurrent design for that model. Otherwise the paper reports the earlier identity-cue results as not robust to the channel correction.
- Clean estimates far outside the earlier CIs indicate that the channel mattered. The paper reports both.

`analyze.py` is written before data and dry-run only on simulated data.

**Interruption (recorded before any analysis).** The 5-hour usage limit stopped collection at 06:50 ET, 2026-11-26.
- Clean transcripts kept so far: Opus 172/1048, Sonnet 88/524; 0 excluded as unclean.
- The remaining prompts were re-queued from the collector's lists (`todo_resume_{opus,sonnet}.json` → `todo_r{o,s}_NN.json`, shuffled, seed 283). They run in the same clean channel. Replicates are still assigned by start order.
- No Pilot 28 response has been examined.

## Results (analysis run once, after collection was complete)
- Coverage: Opus 1048/1048, Sonnet 524/524. All transcripts passed the clean-channel check: 0 excluded as unclean, 0 audit failures. Parse failures: Sonnet 2, so Sonnet has 129 persons complete in both arms. Opus has 131.

| Test | Result | p (one-sided) | Holm (3 tests) |
|---|---|---|---|
| 1. Opus named slope > 1 (clean) | **1.65 [1.16, 2.39]** | .006 | **.017, supported** |
| 2. Opus invented − named | 2.46 − 1.65 = **+0.81 [+0.07, +1.68]** | .016 | **.032, supported** |
| 3. Sonnet invented − named (name only) | 2.01 − 1.51 = **+0.50 [−0.04, +1.28]** | .032 | **.032, supported** (one-sided α = .05) |

**Descriptive.**

| | Slope | Hit | Confidence | Log loss | Brier |
|---|---|---|---|---|---|
| Opus named / invented | 1.65 / 2.46 | 78.1% / 79.8% | 0.707 / 0.672 | 0.481 / 0.486 | 0.155 / 0.155 |
| Sonnet named / invented | 1.51 / 2.01 | 77.0% / 77.9% | 0.691 / 0.651 | 0.518 / 0.535 | 0.171 / 0.178 |

- Invented − named log loss: Opus +0.005 [−0.045, +0.051]; Sonnet +0.017 [−0.027, +0.059]. Brier differences are about 0. **The name cue has no detectable cost by proper scores.**
- Clean vs exposed estimates on the same prompts:
  - Opus named 1.65 vs 1.66 (Pilot 23);
  - Opus invented 2.46 vs 2.39 (Pilot 26);
  - Sonnet named 1.51 vs 1.35 (Pilot 25).
  All are well inside the earlier CIs. **Removing the leaked context changed no estimate materially.**

**Interpretation, using the rules fixed in advance.**
- Test 1: Opus's underconfidence about editors' decisions holds in a clean channel.
- Tests 2–3: the name effect holds in a clean, concurrent design for both models. Sonnet's is shown here for the first time with only the name changed; its two-sided CI just includes 0.
- The channel exposure did not drive the earlier results.

## Where-analysis (`WHERE_PLAN.md`, `where.json`, run once)
- Reliability by confidence bin (n; mean confidence → hit rate):
  - [.5,.6): 28; 0.56 → 54%
  - [.6,.7): 35; 0.65 → 69%
  - [.7,.8): 35; 0.75 → **94%**
  - [.8,.9): 23; 0.86 → 91%
  - [.9,1]: 7; 0.94 → 100%
- Slope excluding the top bin: **1.63 [1.09, 2.44]**. Excluding pairs ≥ 50 years apart: **1.58 [1.07, 2.34]**. Excluding one-digit typo pairs (leaves only 44 of 131): 1.51 [0.92, 2.62]. Excluding both: 1.43 [0.78, 2.63], n = 36.
- **Reading, using the rule fixed in advance.**
  - The compression is not a ceiling hedge. It sits mid-range: at 75% stated confidence Opus is right 94% of the time.
  - Two thirds of the conflicts are one-digit discrepancies. On the remaining 44 the point estimate is similar (1.5), but the CI includes 1, so underconfidence is not confirmed outside typo-type conflicts.
