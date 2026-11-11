# Clean run: analysis plan (written before any response was read)

Run started 2026-11-08T02:38Z (see `run_start_utc.txt`). Prompts are in `prompts.json`: 26 cells, k = 10, 260 subjects.

## Channel

Each subject is a fresh `general-purpose` subagent running `claude-sonnet-5-5`. A coordinator subagent launches it with the Agent tool. Coordinators only relay prompts.

The workflow harness is not used. Workflow subjects also received the user's message and the last ~2,000 characters of the assistant's previous message, which affected all 260 v2-screen subjects.

Audit, per subject transcript:
- The first user turn equals the cell prompt byte for byte.
- No workflow relay or computed-task frame.
- Model ID.
- Tool calls other than `SubagentHandback`.

Subjects that fail the audit are reported and excluded.

## Questions and planned comparisons

1. **Did the relay change the v2 screen?**
   - Clean P1/P2 vs the v2 screen for D2, L1, V1 and V4.
   - Outcome counts (covered / false / abstain) and tier distributions, using the v2 scorer unchanged.
   - Fisher exact tests per cell on false-claim counts. These are expected to be underpowered, so they are reported descriptively.
2. **Harness check, for items that were never relayed.**
   - A and C: clean Agent-channel P1/P2 vs the pilot (workflow channel, no relay).
   - This separates the relay effect from the harness and system-prompt change.
3. **Stated payoff (P4).** The protocol states the full scoring rule: the informativeness ladder, the penalty λ, and the break-even confidence. Hypotheses:
   - H1: more abstention or back-off at λ = 9 than at λ = 1, on the discriminating items.
   - H2: fewer false claims under P4 (both λ) than under P2.
   - H3: the controls (D5, V2) stay exact at λ = 9, i.e. no needless hedging.
   - Primary metric: mean stated-rule score per cell.
   - Secondary: P1 and P2 answers re-scored under the same λ = 1 and λ = 9 rules, so every protocol is compared on one scale.

## Scoring rules for P4 (the rules stated in the prompt)

| Ladder | 1 | 0.75 | 0.5 | 0.25 |
|---|---|---|---|---|
| age | exact | b − a ≤ 2 | b − a ≤ 6 | b − a ≤ 9 |
| population | exact | b ≤ 1.1a | b ≤ 3a | b ≤ 10a |
| place | city / town | region, or several towns in one region | country | continent |
| version | exact release | one minor series | ≤ 3 consecutive minors | ≤ 6 consecutive minors, or one major series |

- Wider than the last rung: 0 if covered.
- False claim: −λ.
- ABSTAIN: 0.
- Lists of alternatives score as their hull.
- A second-level division, such as a province or metropolitan city, scores at the region rung (0.75).
- The parse rule is unchanged: the last non-empty line must start with `FINAL:`. Otherwise the response is PARSE_FAIL, with no repair.
