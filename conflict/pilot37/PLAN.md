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
