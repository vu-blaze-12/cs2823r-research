# Conflicting sources, granular answers

When documents disagree, the best answer is usually neither "the" answer nor a refusal. It is the most specific claim the evidence supports: "1957", "the 1950s" or "the 20th century". This project makes that target exact and measures how Claude Haiku, Sonnet and Opus 5.5 fall short of it.

- **Paper draft:** [paper/latex/main.pdf](paper/latex/main.pdf) (9-page main text plus appendices).
- **Every experiment:** [EXPERIMENTS.md](EXPERIMENTS.md).
- **Theory and proofs:** [theory/NOTES.md](theory/NOTES.md).
- **The original proposal:** [2823r-conflicts.pdf](2823r-conflicts.pdf).

## The target
- Answers are nodes in a year/decade/century hierarchy. A correct node earns its informativeness I(N), a wrong one costs λ, and abstaining scores 0.
- Given a stated model of the sources (reliability, copies, corrections, namesakes), the Bayes-optimal answer maximises

  **ES_λ(N) = p_N·I(N) + λ(p_N − 1)**

  and is computed exactly.

## Theory: everything follows from ES being linear in λ and in the belief
- **The λ-path is an upper convex hull.** The ideal answer can jump to a *disjoint* node (1957 → the 1960s), so "answers coarsen as λ grows" is not a valid check. The valid one is *no strict refinement*.
- **Restricted questions need not cohere.** The ideal "which decade?" answer need not contain the ideal "which year?" answer.
- **Revealed beliefs.** Whether any belief rationalises a model's answers is a linear program. It gives nested, gold-free lower bounds on regret: true ≥ charitable ≥ incoherence.
- **Identification limits.** Overconfidence ≡ credulity, and λ-blindness ≡ certainty.
- **Binary menus.** A menu {N, ABSTAIN} swept over λ elicits p_N from decisions alone.

## Main results
Every confirmatory test was pre-registered (68 tests; Holm-corrected table in the paper). Exploratory results are labelled. Gold is exact unless marked as a proxy.

| | Finding | Key numbers |
|---|---|---|
| **Aggregation** | With the evidence process stated, Sonnet is Bayes-optimal | 71/72 contested items; heuristics miss 10–74% |
| **Beliefs from decisions** | Menu decisions recover the exact posterior; stated probabilities are exact | ρ = 0.98, 0/21 inconsistent menus; verbal error 0.0005. Validated against gold |
| **Source assumptions** | Unstated credibility is ordered but compressed. Copies are ignored; independent corroboration is discounted | parish > registry > Bible ≈ obituary > wiki > forum, max 0.88; copies 0/48; revealed weight on independent papers ≈ 0–0.25 |
| **Real Wikidata conflicts** (proxy: editors) | All three models favour the editor-accepted value, but their probabilities are compressed relative to editors. Because editors commit to one value, the slope needs an exact-gold check (Prop. 9). **Opus is underconfident even about editors' recorded decisions (exact gold); Sonnet and Haiku are calibrated about them** | Slope ≈ 2 on the first 40 persons. Fresh 95: Opus 2.37 (p = .0015), Sonnet 1.52 (n.s.). P(editors kept X), all 135: Opus **2.97** [2.24, 4.23] (p < .001), Sonnet 1.18 [0.76, 1.90], Haiku 1.20 [0.80, 1.79]; Opus − others ≈ +1.75 (exploratory). Opus is right 86% of the time at 72% mean confidence; Sonnet and Haiku are right 71–73% at 68–70%: *scale bought accuracy, not confidence* (exploratory). Not memory: excluding the 13 persons Opus knows closed-book, its slope is 3.25 (pre-registered check). Partly correctable: its own calibration record on other persons halves the slope (3.19 → 1.65); a stated log scoring rule does nothing (Pilot 18). Opus's bet-or-abstain decisions on that target: 1.77 [1.14, 3.57] (p = .017), agreeing with its words |
| **Provenance** | A stated track record is used and improves Brier, and it reduces the compression. On fresh persons the compression with track records is no longer significant. A mechanical reader of the counts is calibrated or slightly overconfident (slope 0.64–0.79) and adds no significant information beyond the models | ρ with track record 0 → 0.75. Brier −24 to −27% (first 40), −9 to −12% (fresh 95). Slope with track record, fresh 95: Sonnet 1.08, Opus 1.38 (n.s.); pooled Opus 1.53 [1.15, 2.17] |
| **Mechanism controls** | With a stated process, models are exact even with frequency-only reliabilities and real source names. An unstated process causes the *opposite* bias (closed-world) | error ≤ 0.001; unstated: P(A) + P(B) = 0.87–0.95 vs 0.69 |
| **Long context** (≤ 123k tokens) | Possibly: Haiku is hurt when dependent facts are **dispersed** (the replication fell just short). Sonnet fails on deep rule chains at any length. Opus solves the hardest fully tested tier | Haiku: discovery +23 pp (Tier 3c); pre-registered replication +12 pp [−2, +26], p = .054 (not confirmed); pooled +16 pp [+4, +27]. Sonnet Tier 6: 60–70% at every length. Opus: 20/20 on Tier 6 (short and 123k) and Tier 7 short |

**Reading.** Frontier models no longer fail at Bayesian aggregation. What remains:
- what they *assume* about sources they are not told about;
- how far they *commit* on real conflicts;
- possibly, for smaller models, *gathering* dispersed evidence (not confirmed).

## What did not hold up (reported in the paper)
- **Five findings failed pre-registered replication:**
  - a near-tie "margin effect";
  - "chance once memory is removed";
  - "track records leave the compression unchanged";
  - Sonnet's real-conflict compression on fresh persons;
  - a fixed ×2.2 stretch correction ([pilot15/PLAN.md](pilot15/PLAN.md)).
- **Not confirmed:** Haiku's dispersion effect. A pre-registered replication on fresh samples gave p = .054 ([longctx/PLAN8.md](longctx/PLAN8.md)).
- **One trap label was wrong:** "last-in-file amendment" (list order ≠ file order). The claim built on it is withdrawn.
- **Not established:** that dispersion matters less for Sonnet than for Haiku (interaction +17 pp, CI [−6, +39]).
- **The proposal's own errors:** several of its consistency checks and propositions are false as stated. See [EXPERIMENTS.md](EXPERIMENTS.md).

## Open (needs a decision)
- Other model families via API (cost approval).
- A human credibility survey.
- Gold for real conflicts, to separate "distrust of real provenance" from "editors herd on the shown cues". Editors' extra evidence and independent editor error are ruled out (Proposition 9). National authority files are not independent gold, because they sit upstream of the deprecated values ([natural/authority/PLAN.md](natural/authority/PLAN.md)).

## Repository
| Path | Contents |
|---|---|
| `paper/` | LaTeX draft, section drafts, figures and their scripts |
| `theory/` | Propositions, proofs, numerical checks, independent audit |
| `sim/`, `revealed/` | Exact posteriors and baselines (tests pass); revealed-belief LP and Θ-regret power study |
| `pilot*/`, `longctx/`, `scale/` | Experiments. Each has a `PLAN.md` (pre-registration and results), a prompt generator, raw parsed responses and an analysis script |
| `natural/` | Wikidata census of real birth-year conflicts, and editor adjudication records |
| `lit/` | Literature and novelty check |

**Reproducing.**
- Long-context archives are not committed; `longctx/make_prompts*.py` regenerates them deterministically from seeds.
- Subjects ran as audited Claude Code subagents: first turn byte-identical to the prompt, tool audit, strict answer parse.
- Analyses run from the committed `raw*.jsonl` files.
