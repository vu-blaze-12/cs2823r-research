# Reconciling Pilots 7 and 8 (exploratory)

**Question.** Pilot 8 shows the model's trust in real sources is aligned with the editor record (ρ = +0.75), but Pilot 7 shows its per-item choices on real conflicts are at chance once memory is removed. How do the two fit?

**Test.** For each Pilot 7 item (documents, λ = 0, answer on one side), take the best leave-one-out editor win rate among each side's cited sources. "Leave-one-out" means computed from the other 349 people in the Wikidata pull, with a Laplace prior.

| Subset | n | Source rule picks accepted | Model picks accepted | Model follows the rule |
|---|---|---|---|---|
| all | 33 | 27 (82%) | 24 (73%) | 22 (p = .08) |
| not memorized | 23 | 19 (83%) | 14 (61%) | 14 (p = .41) |

**Reading.** The model's trust ordering is right in aggregate, but it is not applied consistently item by item. "Trust the source with the better public track record" would beat it on unknown items.

**Caveats.**
- The n is very small.
- The rates come from the same Wikidata population and query, though leave-one-out.
- Ties and multi-source sides were simplified (best source per side).

Treat this as a hypothesis for a larger natural study, not a result.

## Update: not replicated (Pilot 9, pre-registered, n = 150 from a full census)
- **Rule vs model.** On 61 decidable unknown items, the model picks the accepted side 46 times and the track-record rule 44 times (McNemar one-sided p = .72).
- **Side-taking.** Non-memorized side-taking is well above chance: 59 vs 21.
- **Conclusion.** The Pilot 7 pattern was a small-sample artifact of a biased (first-rows) sample. There is no aggregate-vs-item gap to explain.
