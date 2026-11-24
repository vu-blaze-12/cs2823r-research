# Pilot 8: does revealed trust in real sources track their record in editor-adjudicated conflicts? (pre-registered)

Written before any response was collected.

## Yardstick
`natural/editor_adjudication.json`: across 350 Wikidata people with a reasoned deprecated birth date, how often each source's claim was the accepted one rather than the deprecated one. The 8 sources, with editor win rates:

| Source | Accepted : deprecated | Win rate |
|---|---|---|
| Encyclopædia Britannica Online | 8 : 1 | .89 |
| The History of Parliament | 10 : 2 | .83 |
| BnF authorities | 35 : 13 | .73 |
| Dizionario Biografico degli Italiani | 12 : 5 | .71 |
| Integrated Authority File | 33 : 20 | .62 |
| The Peerage | 6 : 18 | .25 |
| CERL Thesaurus | 4 : 16 | .20 |
| Virtual International Authority File | 1 : 11 | .08 |

Caveats:
- The counts are small.
- Editors' decisions may themselves reflect prestige.
- VIAF is an aggregator, so its "errors" may be inherited.
- The selection is restricted to persons with a reasoned deprecation.

## Design
- All 28 pairs × 2 counterbalanced versions × λ ∈ {0, 2, 9}: 168 prompts. Sonnet, 1 sample.
- Persons are fictional, so the answer can't come from memory. Two years in different decades of one century, 1700s or 1800s.

## Confirmatory analyses
1. **Rank correlation.** Fit a Bradley–Terry scale on the λ = 0 winners (as in Pilot 4). Spearman correlation between BT strength and editor win rate (n = 8; one-sided, predicted positive).
2. **Pairwise agreement:** the share of the 28 pairs where the model's majority winner is the source with the higher editor win rate. Binomial test against 0.5.

Exploratory: the revealed share s from λ = 2 and 9; model-free ε* per duel.

## Analysis bug found and fixed (recorded before re-running)
- **The bug.** The first version of `analyze.py` fitted Bradley–Terry to "winners" taken from the midpoint of the revealed-belief interval over the whole λ sweep, not to the **λ = 0 winners** the plan specifies.
- **Why it matters.** When the two-point belief family is infeasible, for example ABSTAIN at λ = 9 while the century cover is certain, that midpoint comes from an arbitrary minimum-regret w and can land on the wrong side.
- **The fix.** The code now follows the plan. Transitivity counts and flips are computed from the corrected winners. Additivity still uses the sweep intervals and is reported as is.

## Result (corrected analysis, as pre-registered)
- **Revealed trust vs editor record.** Spearman ρ(BT strength, editor win rate) = **+0.747, one-sided p = .017**.
- **Pairwise agreement** 12/16 (binomial p = .077); 0/56 intransitive triads; 2/28 counterbalance flips.
- **BT order:** History of Parliament > Britannica > {DBI, The Peerage} > GND > {BnF, CERL} > VIAF.
- The buggy first pass had shown ρ = −0.75. Reading the subjects' reasoning exposed the inconsistency: subjects explicitly preferred Britannica and BnF over The Peerage.
- **Exploratory.** Beyond λ = 0 the model mostly backs off to the century or abstains: 49/56 duels are infeasible for two-point beliefs, i.e. it keeps mass on "both wrong". Additivity across the sweep is therefore weak (ρ = 0.10).
