# Is the per-source deprecation rate a reliability proxy? Mostly no.

| Comparison | n | Spearman ρ | p |
|---|---|---|---|
| Deprecation rate (negated) vs editor win rate in adjudicated conflicts (`natural/editor_adjudication.json`; sources with ≥ 5 conflicts) | 12 | 0.20 | .53 |
| Deprecation rate (negated) vs the model's revealed trust (Pilot 8 BT; Britannica unavailable) | 7 | 0.65 | .11 |

**Why.** Rates are tiny (0.06–1.2%) and reflect import volume, editor attention and bot cleanups as much as accuracy. For example, WikiTree and The Peerage have the *lowest* rates.

**Decision.** Pilot 8 and Pilot 9 use the *conditional* quantity, "who wins when two sources conflict and an editor adjudicates", not the unconditional deprecation rate.
