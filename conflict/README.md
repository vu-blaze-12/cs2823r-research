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
Cleanup rule and record: [CLEANUP.md](CLEANUP.md).

**Channel disclosure (2026-11-26).** A post hoc scan (`audit/channel_scan.py`, `audit/channel_scan.md`) found that every subject transcript also received the repository's git status, including the 5 most recent commit messages, and the user's memory index. From Pilot 15 on, those commit messages named hypotheses and earlier results, so demand effects cannot be excluded for Pilots 15–27. Pilot 28 re-runs the central real-conflict contrasts in a clean channel: worktree coordinators with neutral commits, and a neutral memory index. **Result: it reproduces them.** Opus named slope 1.65 [1.16, 2.39], p = .006. The invented-name effect holds for Opus (+0.81, p = .016) and for Sonnet with only the name changed (+0.50, p = .032). The clean estimates match the exposed ones. **Pilot 30** re-runs two more exposed headline results cleanly. Sonnet's aggregation scores 162/180 (exposed 170/180) against a best heuristic of 146 (p = .006). Opus's editor-question slope on Pilot 16's persons is 2.71 [1.88, 4.32] (exposed 2.97). **Pilot 31** re-runs Opus's bets cleanly: the revealed slope is 2.29 [1.42, 5.03] against a grid null of 0.96 (p = .0035); exposed was 1.77. **Pilot 32** re-runs the feedback fix cleanly against a same-day baseline: Opus's own calibration record lowers the slope from 2.54 to 1.77 (p = .003), while a stated scoring rule does not. **Pilot 33** re-runs Pilot 21's menus cleanly. Decisions show the closed-world bias (Sonnet 27 vs 2, Opus 33 vs 0). Sonnet's cautious offset replicates (25 vs 2); Opus's does not reach significance (14 vs 6, p = .12). Every result the paper relies on now has a clean replication. **Pilot 34:** the name cue also reaches Haiku, but more weakly (+0.20, p = .038). Haiku is not compressed with real names (0.83). **Pilot 35 (pre-registered, clean): the slope effect does not generalise to Pilot 16's unscreened persons.** On 134 persons, the invented name lowers Opus's confidence (0.72 → 0.65) but also its accuracy (85.6% → 82.6%), so the slope is unchanged (−0.10 [−1.23, +0.95], p = .57). A recognisable name carries evidence, so the non-evidential effect is shown only on persons no model knows. **Pilot 36 (pre-registered, clean): it replicates on a second, fresh screened set** (170 persons no model knows closed-book: +0.66 [+0.13, +1.27], p = .007; named slope 1.58, p = .008). Excluding the 13 persons a model knows from Pilot 16's set does *not* restore it (+0.06, p = .47). Exploratory: the swap leaves discrimination (AUC) unchanged on every screened set but lowers it on Pilot 16's set (−0.06), so the name there carries usable information beyond exact recall (`paper/discrimination.py`). **Pilot 37 (pre-registered, clean): Pilot 22 for Opus.** It is ideal on 171/180 even counting tool use as failure (30 vs 5 against the best heuristic, p = 1e-5; it wrote code in only 8/180, against 30/180 exposed) and on 171/172 tool-free answers. The failed primary test of Pilot 22 does not recur. **Pilot 38 (pre-registered, clean): underconfidence beyond typos.** On 171 census conflicts that are not one-digit typos (20th-century persons, the only unused eligible ones), Opus's editor-question slope is 2.58 [2.05, 3.49], and 2.46 on the 139 it cannot recall. Both p < .001, surviving global Holm. **Exploratory, downstream cost** (`paper/decision_cost.py`): on 607 clean-channel persons, choosing the λ-optimal granular answer from cross-fitted recalibrated probabilities instead of Opus's stated ones raises the realised score by 0.036 [0.012, 0.060] per question at λ = 1 and 0.073 [0.020, 0.124] at λ = 4. Every changed answer is a year where Opus hedged with a decade, century or abstention. Bets showed no such cost. **Pilot 39 (pre-registered, clean) confirms it with Opus's actual choices.** On 341 persons at λ = 1 and 4, Opus hedges (decade, century or abstain) on 46% and 71% of questions. Answering from its cross-fitted recalibrated probabilities hedges on 19% and 53% and scores +0.14 [+0.08, +0.21] per question more (p < .001, surviving global Holm). **Pilot 40** (pre-registered): the same gap holds on Pilot 19's persons for Opus (+0.17) and Sonnet (+0.11). **Pilot 41** (pre-registered, matched target: which year the *editors* kept) shows the gap is mostly a change of target, not caution. With the editor target, Opus's answers follow its stated beliefs (+0.01, n.s.) and score +0.08 [+0.02, +0.15] more than its true-year answers. Underconfidence proper costs +0.055 [+0.011, +0.102] per question. **Pilot 42** (the same control for Sonnet): Sonnet differs. Its matched-target answers still fall +0.16 [+0.04, +0.28] short of its stated beliefs (p = .002), with no target effect. That is a genuine words–decisions offset, like its menu offset in Pilots 21 and 33. Also exploratory: pooled pre-1900 non-typo persons give a slope of 1.67 [1.18, 2.45] (`paper/nontypo_pre1900.py`).

Every confirmatory test was pre-registered (128 tests; Holm-corrected table in the paper). Exploratory results are labelled. Gold is exact unless marked as a proxy.

| | Finding | Key numbers |
|---|---|---|
| **Aggregation** | With the evidence process stated, Sonnet is Bayes-optimal, also on items where corrections, namesakes and reliabilities are pivotal (Pilot 22) | 71/72 contested items; pivotal items: Sonnet 94% (all 60 correction-pivotal), Opus 149/150 tool-free, Haiku 85% (≈ heuristic) |
| **Beliefs from decisions** | Menu decisions recover the exact posterior; stated probabilities are exact | ρ = 0.98, 0/21 inconsistent menus; verbal error 0.0005. Validated against gold. **Without a stated posterior (Pilot 21), menus still reveal the known closed-world bias (28 vs 1, 32 vs 0 above exact; ρ = 0.95), slightly more cautiously than words** |
| **Source assumptions** | Unstated credibility is ordered but compressed. Copies are ignored; independent corroboration is discounted | parish > registry > Bible ≈ obituary > wiki > forum, max 0.88; copies 0/48; revealed weight on independent papers ≈ 0–0.25 |
| **Real Wikidata conflicts** (proxy: editors) | All three models favour the editor-accepted value. Sonnet's and Opus's probabilities are compressed relative to editors (Haiku's CI includes 1). Because editors commit to one value, the slope needs an exact-gold check (Prop. 8). **For P(editors kept X), which has exact gold, Opus is compressed in every pre-registered test, in words and in bets, including on 131 fresh persons no model can recall.** Sonnet and Haiku are not significantly compressed, but the **pre-registered test that Opus differs from them failed** (Pilot 19). Its own calibration record halves Opus's compression; a stated log scoring rule does not detectably change it | Editor question: Opus 2.97 (135 persons), **1.59 [1.09, 2.36] on 131 fresh unmemorized persons** (p = .01); bets 1.77 (p = .017). Sonnet 1.18 / 1.34, Haiku 1.20 / 1.04 (n.s.). Opus − Sonnet +0.24 [−0.26, +0.78] (n.s.). Feedback: 3.19 → 1.65 (p < .001). **Memory controls (Pilot 20):** anonymised names → Opus 2.44 [1.77, 3.41], accuracy unchanged (80% vs 79%); with years swapped, Opus follows the documents for 87/127. **Test–retest (Pilot 23):** 3 more Opus samples per prompt agree (mean pairwise r = 0.94); per-sample slopes 1.50–1.70; slope of the 4-sample mean 1.65 [1.15, 2.38] (p = .006). **Identity cues (Pilot 24):** anonymising raises Opus's slope on the same persons to 2.38 (+0.73 [+0.02, +1.53], p = .023); confidence 0.71 → 0.67, accuracy unchanged. **Sonnet (Pilot 25, same session):** 1.35 named → 1.99 anonymised (+0.64 [+0.05, +1.37], p = .016). **The name alone carries it (Pilot 26):** an invented name with documents unchanged gives 2.39 vs 1.66 named (p = .035), equal to full anonymisation (−0.01 [−0.28, +0.24]); dropping the description does nothing. **Unfamiliar vs fictional: unfamiliarity (Pilot 29, clean).** A pseudonym note ("the person is real") leaves Opus's invented-name slope unchanged (2.52 vs 2.49) and above the named slope (+0.87, p = .008). Earlier, Pilot 27 was inconclusive. Another real person's name gives an intermediate 1.98; neither pre-registered contrast is significant (confidence as low as invented, accuracy lower) |
| **Provenance** | A stated track record is used and improves Brier. With track records the compression is no longer significant on fresh persons, but it did not fall on the first 40. A mechanical reader of the counts is calibrated or slightly overconfident (slope 0.64–0.79) and adds no significant information beyond the models | ρ with track record 0 → 0.75. Brier −24 to −27% (first 40), −9 to −12% (fresh 95). Fresh 95 with track records: Sonnet 1.08, Opus 1.38 (n.s.) |
| **Mechanism controls** | With a stated process, models are exact even with frequency-only reliabilities and real source names. An unstated process causes the *opposite* bias (closed-world) | error ≤ 0.001; unstated: P(A) + P(B) = 0.87–0.95 vs 0.69 |
| **Long context** (≤ 123k tokens) | Possibly: Haiku is hurt when dependent facts are **dispersed** (the replication fell just short). Sonnet fails on deep rule chains at any length. Opus solves the hardest fully tested tier | Haiku: discovery +23 pp (Tier 3c); pre-registered replication +12 pp [−2, +26], p = .054 (not confirmed); pooled +16 pp [+4, +27]. Sonnet Tier 6: 60–70% at every length. Opus: 20/20 on Tier 6 (short and 123k) and Tier 7 short |

**Reading.** Frontier models no longer fail at Bayesian aggregation. What remains:
- what they *assume* about sources they are not told about;
- how far they *commit* on real conflicts;
- possibly, for smaller models, *gathering* dispersed evidence (not confirmed).

## What did not hold up (reported in the paper)
- **Seven findings failed pre-registered replication:**
  - a near-tie "margin effect";
  - "chance once memory is removed";
  - "track records leave the compression unchanged";
  - Sonnet's real-conflict compression on fresh persons;
  - a fixed ×2.2 stretch correction ([pilot15/PLAN.md](pilot15/PLAN.md));
  - Opus being more compressed than Sonnet and Haiku, and more accurate without being more confident ([pilot19/PLAN.md](pilot19/PLAN.md)).
- **Did not generalise:** the name cue's slope effect on an unscreened person set ([pilot35/PLAN.md](pilot35/PLAN.md)), also after excluding known persons ([pilot36/PLAN.md](pilot36/PLAN.md), T2).
- **Not confirmed:** Haiku's dispersion effect. A pre-registered replication on fresh samples gave p = .054 ([longctx/PLAN8.md](longctx/PLAN8.md)).
- **One trap label was wrong:** "last-in-file amendment" (list order ≠ file order). The claim built on it is withdrawn.
- **Not established:** that dispersion matters less for Sonnet than for Haiku (interaction +17 pp, CI [−6, +39]).
- **The proposal's own errors:** several of its consistency checks and propositions are false as stated. See [EXPERIMENTS.md](EXPERIMENTS.md).

## Open (needs a decision)
- Other model families via API (cost approval).
- A human credibility survey.
- Gold for real conflicts, to separate "distrust of real provenance" from "editors herd on the shown cues". Editors' extra evidence and independent editor error are ruled out (Proposition 8). National authority files are not independent gold, because they sit upstream of the deprecated values ([natural/authority/PLAN.md](natural/authority/PLAN.md)).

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
