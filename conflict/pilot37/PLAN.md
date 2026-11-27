# Pilot 37: clean-channel re-run of Pilot 22 for Opus (is tool-free Opus Bayes-optimal?) (pre-registered)

Written 2026-11-27 08:07 UTC, before any Pilot 37 response.

**Why.** A NeurIPS-style review (2026-11-27) noted that the abstract relies on an exposed-channel result that was never re-run: Opus is ideal on 149/150 of its tool-free answers to Pilot 22's pivotal stated-process prompts. Pilot 30 re-ran Pilot 22 cleanly for Sonnet only. This pilot re-runs it for Opus.

**Design.**
- Pilot 22's 180 byte-identical "think" prompts: corrections, namesakes and reliability strata, 60 each.
- Opus 5.5, 1 sample.
- Clean channel as in Pilots 28–36. Only transcripts started after T0 = 2026-11-27T08:07:54Z count.
- Audits as in Pilot 22. Any tool use fails the audit, and the transcript is not retried. In Pilot 22, Opus used Bash in 30/180 transcripts.

**Confirmatory tests** (2; Holm within this study; exact one-sided McNemar against Pilot 22's best heuristic, ignore-corrections, on Pilot 22's gold):
- **T1:** on all 180 prompts, with tool use and missing or unparsed answers scored non-ideal (Pilot 22's primary test).
- **T2:** on tool-free answered prompts only. In Pilot 22 this was descriptive (149/150; 25 vs 1).

**Fixed caveat.** The tool-free subset is chosen by the model, which may use tools on harder items. T2 is therefore a statement about Opus's tool-free answers, not about a random subset. Per-stratum counts will be reported.

**Interpretation, fixed in advance.**
- **T2 supported:** the paper's "tool-free Opus is ideal" claim is clean-replicated.
- **T2 not supported:** the paper drops the claim.
- **T1:** reported as is. If it is not supported (as in Pilot 22), the abstract keeps saying that Opus's primary test failed.

`analyze.py` was dry-run only on simulated data.

**Deviations (recorded before any analysis).**
- After the 3 relay batches finished, 179/180 transcripts were kept. The missing prompt is p22-nam35-L1-think: its relay reported copying it with an extra blank line, so the byte-identity audit excludes that transcript.
- It was re-queued once (`todo_q_00.json`) in the same clean channel. If it fails again, it is scored as missing (non-ideal in T1, absent from T2), as fixed above.
- No Pilot 37 response has been examined.
- Final relay: the re-queued prompt was kept. Collection closed at 180/180.

## Results (analysis run once, after collection was complete)
- Coverage: 180/180 clean transcripts. 0 unclean, 0 unparsed. Audit failures: 8, all Bash (Pilot 22, exposed: 30).

| Test | Clean (this pilot) | Exposed (Pilot 22) | p (one-sided) | Holm (2) |
|---|---|---|---|---|
| **T1:** all 180, tool use = failure | **171/180** vs heuristic 146; 30 vs 5 | 149/180; 25 vs 22, p = .39 | 1.1e-5 | **supported** |
| **T2:** tool-free only | **171/172** vs 142; 30 vs 1 | 149/150; 25 vs 1 | 1.5e-8 | **supported** |

- By stratum (T1): corrections 53/60 (all 7 misses are tool-use transcripts), namesakes 59/60, reliability 59/60.

**Interpretation, using the rule fixed in advance.**
- T2 supported: "tool-free Opus is ideal" is clean-replicated.
- T1 is also supported. In the clean channel Opus wrote code in only 8/180 transcripts, so it beats the best heuristic even when tool use counts as failure. Pilot 22's failed primary test does not recur.
- The paper reports the clean result and keeps Pilot 22's failure on record.
