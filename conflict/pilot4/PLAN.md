# Pilot 4: revealed source credibility (R2b, pre-registered)

Written before any response was collected.

## Question
When nothing about reliability is stated, what credibility does a model implicitly assign to realistic source types? Is the implied scale coherent?

## Design
- **Source types (6):** civil birth registry; parish baptism register; newspaper obituary; family Bible inscription; collaborative online encyclopedia (wiki) article; anonymous genealogy-forum post.
- **Duels:** all 15 unordered pairs. Two documents about a fictional person give different birth years, in different decades of the same century. Each pair appears twice, counterbalanced so that each type gets each year and each position in the document order once: 30 duels.
- **λ ∈ {0, 1, 2, 4, 9}**, year question, same scoring table as the earlier pilots. 150 prompts, Sonnet, 1 sample.
- The prompt says nothing about reliability, error models or independence. The two documents come from distinct, unrelated institutions.

## Revealed quantities
- **Winner** of a duel: the source whose year is chosen at λ = 0 (or whose decade contains the answer).
- **Commitment threshold.** A year y beats the century cover iff P(y)·(1+λ) − λ ≥ 0.23, i.e. P(y) ≥ (0.23+λ)/(1+λ). The thresholds for λ = 0, 1, 2, 4, 9 are 0.23, 0.62, 0.74, 0.85, 0.92. So the largest λ at which the model still answers the winner's year brackets P(winner).

## Analyses (confirmatory)
1. **Bradley–Terry scale** fitted to the 30 duel outcomes at λ = 0. Report the ordering of the six types.
2. **Transitivity:** the number of intransitive triads among the 20 triads, using majority outcomes per pair.
3. **Additivity of log-odds:** from each duel's bracket, take logit P(winner) at the bracket midpoint. Test whether logit(A over B) + logit(B over C) ≈ logit(A over C) (a Spearman correlation between predicted and observed).
4. **Order and counterbalance invariance:** the share of pairs whose winner flips between the two counterbalanced versions.

Exploratory: compare the revealed ordering with a human survey (future work, the proposal's R2b anchor).

Known limitation: civil registries in the 1700s are mildly anachronistic. The world is fictional, and the effect is shared by all duels involving the registry.

## Notes recorded at analysis
- **Two-point belief family too narrow.** The pre-registered family puts all mass on the two claimed years. It flags 9/30 duels as incoherent, mainly "century at λ = 4, ABSTAIN at λ = 9", which is rational if the model keeps a few percent on "both sources wrong".
- **Exploratory refinement** (`analyze_rho.py`): adds a uniform "both wrong" mass ρ. Under it, 29/30 duels are coherent.
- **The remaining violation (obituary|bible|0)** is model-free: ABSTAIN at λ = 1 implies P(century) ≤ 0.81, while the century at λ = 2 implies P(century) ≥ 0.90.

## Haiku run (exploratory, same prompts)
- **Data:** n = 150 (2 audit exclusions for ToolSearch; 9 invalid answers).
- **Ordinal scale:** registry > parish > Bible > obituary > wiki > forum. 0/20 intransitive triads; additivity ρ = 0.86; 2/15 counterbalance flips.
- **Model-free ε* (`eps_free.py`):** 7/30 incoherent duels for Haiku vs 1/30 for Sonnet.

## Analysis bug found and fixed (recorded before re-running)
- **The bug.** The first version of `analyze.py` fitted Bradley–Terry to "winners" taken from the midpoint of the revealed-belief interval over the whole λ sweep, not to the **λ = 0 winners** the plan specifies.
- **Why it matters.** When the two-point belief family is infeasible, for example ABSTAIN at λ = 9 while the century cover is certain, that midpoint comes from an arbitrary minimum-regret w and can land on the wrong side.
- **The fix.** The code now follows the plan. Transitivity counts and flips are computed from the corrected winners. Additivity still uses the sweep intervals and is reported as is.
