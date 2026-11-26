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
