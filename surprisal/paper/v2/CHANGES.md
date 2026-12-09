# Version 2 (`discovery_distance.tex`): what changed and why

Source of truth for content: `paper/full_writeup.tex` (Round 19, final; 60 pp). Style reference: `paper/readable.tex`
(typography and box style reused; numbers **not** copied from it, since it predates QRW2–QRW4 and several rewordings).
Build: `latexmk -pdf discovery_distance.tex` in `paper/v2/` (uses `../refs.bib`, `../figures/`). Result: 56 pages,
single column, 11 pt; 0 undefined references or citations; one overfull box of 0.58 pt (in the proofs appendix);
all five figures render. No other file in the repository was modified.

## 1. Inventory of numbered statements and definitions in `full_writeup.tex`

Legend: **(a)** used by a reported result or the thesis → kept; **(b)** used only by material that is cut;
**(c)** unused. New numbers are those in v2.

### Propositions, lemmas, theorems, corollaries

| full_writeup | status | decision | v2 | reason |
|---|---|---|---|---|
| Prop. `prop:pmi` (hint value is PMI; known) | (b) | dropped, one-sentence mention + citation | — | only Countdown/graph-world hint measurements (cut) used it; forcing a prefix is kept as a plain definition |
| Lemma `lem:A` (hint value certifies route cost) | (b) | dropped | — | used only by the Countdown sanity check (cut) |
| Prop. `prop:exchange` (best-of-N exchange) | (a) | kept, reduced | Prop. 1 "Distance is compute" | justifies measuring in bits and defines coverage; the hint-exchange part (ΔlogN = V + δ) is dropped |
| Eq. `eq:sandwich` (Jensen sandwich) | (b) | dropped | — | used only for the graph-world E1 check (S ≤ KL), cut |
| Gap lemma (paragraph, unnumbered) | (a) | kept, promoted | Prop. 2 | thesis; event form linked to the any-new term |
| Prop. `prop:rational` (rational horizon) | (a) | kept | Prop. 3 | rational baselines, rate comparison |
| Cor. `cor:decode` (decoding) | (a) | kept | Cor. 5 | temperature/Rényi test and truncation wall |
| Prop. `prop:supp` (suppression without forgetting, incl. (e) optimiser shape) | (a) | kept | Prop. 4 (+ optimiser shape in text and App. A) | recognition vs proposal; weight-decay test |
| Thm. `thm:mm` (max-margin horizon, informal) | (b) | reduced to one paragraph with pointer | §3.5 | no headline result depends on it (transformers violate its assumptions; ρ = 0.26) |
| Thm. `thm:horizon`, Cor. `cor:gd`, Thm. `thm:unify`, Cor. `cor:noescape`, Lemma `lem:norm`, Prop. `prop:homog` | (b) | dropped (pointer to full write-up) | — | full max-margin closure apparatus; only the minimal-model and concept-world checks (cut) used it |
| Thm. `thm:checker`, Cor. `cor:cv`, Def. "Search world", Thm. `thm:cut`, Thm. `thm:minimax`, Prop. `prop:hetero` | (b)/(c) | dropped | — | search-with-checkers theory; used only by graph-world idea search and checker-search numerics (cut) |
| Predictions P1–P4 | (a) | kept | §3.6 box | organise §5–§6; labelled not pre-registered |

### Definitions and notation

| item | status | decision | v2 |
|---|---|---|---|
| M as whole sampling process; q; z; D; S(·) = −log2 P | (a) | kept | §2.1, Def. 1 (distance) |
| hint t; value V(E); necessity ν(E) | (b) | dropped (V, ν); "forcing a prefix" kept as plain text | §2.4 |
| P*, S*, snapshot gap, combinational | (a) | kept | Def. 3 |
| coverage | (a) | kept, now formal | Def. 2 |
| invention / exploitation identity (Eq. invexp) | (a) | kept | Eq. (1) |
| stratified estimator S_strat, censoring bound | (a) | kept, stated exactly | §2.5 |
| canonical estimator S | (a, one number) | reduced to a footnote | used only for seed-level gap−comb +8.57 |
| any-new / selection bits; uniform chance | (a) | kept | Eq. (2) |
| direction filter, within-filter selection, direction-aware chance; granular A/B/C/E | (a) | kept, merged into one definition | Def. 4 |
| need detection | (a) | kept | Def. 5 |
| reachability under truncation | (a) | kept, now formal | Def. 6 |
| novelty tilt D_β, β*, class vs absent tilt | (a) | kept | §6.4 |
| effective order, PPM-C, Witten–Bell counters | (a) | kept | §5.4 |
| Rényi entropy H_{1/T} | (a) | kept | Cor. 5 |
| KL(P*‖P_M) off-support | (a) | kept briefly | §5.6, Table 16 |
| inferability scores I1, I2, I3 | (a, pre-registered) | kept briefly | §5.6 |
| Pythia ΔS, F, L, scale slope, P(true∣set) | (a) | kept | §7.2 |
| graph world D_short, D_any, E1–E4, ladder, heterogeneity H | (b) | dropped | — |
| Countdown S_sem, S_string, V_int/V_obs; ChronoGPT W, J2, pre_drop | (b) | dropped | — |
| macros `\todo`, `\pending`, `\nub`, `\R` | (c) | dropped | — |

### Material reduced or dropped

| material | decision | reason |
|---|---|---|
| Search-with-checkers theorems, minimax bound, heterogeneity identity, checker numerics (`tb_*`) | dropped | no current headline result depends on them |
| Max-margin closure apparatus, minimal model (Table "minimal"), out-of-window closure test, concept-world log-linear model | reduced to one paragraph (§3.5) | the transformers do not show the mechanism; it only identifies *which* discoveries recede, already given by the gap lemma |
| Hint value / Lemma A, best-of-N hint exchange | reduced to one sentence | measurement section needs only "forcing a prefix" |
| Graph world (E1–E4, XM2 history, mechanism table, label-smoothing/size/wd details, idea-search escape) | reduced to a short §8 | not central; kept: recession, failed gate (second horizon), selection worse than chance, yield, pre-registered Qwen graph-world arm |
| Countdown and ChronoGPT studies | dropped (one sentence in App. B) | they validate hint/cutoff tools that the v2 results do not use |
| Analytic hybrid estimator | dropped | biased (noted in full write-up); only sampled hybrid reported |
| Checker figure, E1/E3/E4 figures, Pythia per-size/item figures, chrono figures, XM3wd5 figure | dropped | belong to cut material; `fig_horizon_revised.pdf` not needed for the short graph section |
| NeurIPS checklist, "about this document", "appendix for space" structure | dropped | not venue-formatted |

### Added
- A running example (RW2 gap item 21: s = (4,4,0,4) → t = (6,6,1,7), solving `DEF m o2 o5 o6 SEP`), used in §2, §5.1, §6.1, §6.2, §6.4. Its numbers are not in any pre-existing results file. They are computed by `paper/v2/running_example.py` (CPU only, no model loaded; run from `paper/v2` with `../../.venv/bin/python running_example.py`), which reads `world2b.py` (world seed 0), `synthetic2/results/RW2_s{500,…,8000}_items.csv` and `RW2_items.csv` (columns `pc_*`, `p_strat`, `S_strat`, `succ`, `N`), `trunc_RW2.csv` and `novelty_tilt_eps0.01.csv` (β* = 8.0), and checks the printed solution with the world's verifier. Its output is saved in `paper/v2/running_example.out`. Every printed value was checked against the text: all match; one rounding was harmonised (§5.1 "costing another 1.8 bits" → "1.79 bits", the value in the step-12k row of the example table). Appendix D's running-example row points to the script and its output.
- A "Why ...?" justification at each design choice (bits, verifier, stratified estimator, synthetic world, structural and second class, gate, large primitive pool, item/seed intervals, counting baselines, constant-LR weight-decay arms, reachability, β* on comb/base items, pre-registration, frozen embedding and few-shot step 0 with their costs, Pythia zero-count items and the ΔS contrast).
- Summary boxes per major section, a one-paragraph box, a glossary.

## 2. Calibrations kept (from reviews rounds 5–7)
No size trend claimed (matched-seed table); Q3 met exactly at threshold, seed-0 interim "not supported" kept as the record, per-seed dips explained; tilt recovers "part" of the lost yield (57–79% / 39–94%), not "most"; tilt tests Prop. 4 "only in part"; Pythia "no approach, not recession", failed prediction stated; recognition erodes slowly under unbounded suppression (0.66 → 0.57); weight-decay plateau stated with its slope CI and one-seed limit, and that the pre-registration post-dates the first 12k steps of the wd 0.1 run (excluded from its window); class tilt uses the held-out-class label, absent tilt is label-free, β* chosen without gap labels for both; five-seed rescue table; deviations described as "change estimators and sample sizes, not estimands" (25 Nov) and "memory and batching only" (26 Nov).

## 3. Source discrepancies and choices
1. **Tilt decomposition table.** `full_writeup.tex` cites RW2Lr1 in the text ("up to 0.28 (RW2Lr1, … 32×)") but its table omits the RW2Lr1 column. v2 adds the column from `synthetic2/results/tilt_decomp.csv` (0.60 / 0.39 / 0.32 / 0.10 / 0.03; need 32×); all other cells match the CSV.
2. **Truncation table rounding.** `DECODING.md` rounds some cells down; v2 uses the full write-up's half-up rounding of `trunc_*.csv` counts (REVISION_NOTES Round 7).
3. **Gate 0.88 vs 0.89 (RW2, 1k).** Both correct: `gate2.py` (30 + 30 items) vs `evaluate2.py` (40 items); both shown, labelled.
4. **Temperature table T = 1 cells** (`temp_summary.csv`) differ slightly from the main estimator (e.g. RW2 12k gap distance 19.4 vs 19.6); noted under Table 19.
5. **Wording outside `paper/`.** `experiments/synthetic2/DECODING.md` and `pretrained2/RESULTS.md` have since been corrected by their owner; `RESULTS_INTERIM.md` deliberately keeps its original sentence with a dated erratum (interim record). `synthetic/RESULTS.md`'s 26.2-bit idea-search figure is superseded by 29.0 and not used in v2. v2 follows the versions REVISION_NOTES marks as current.

## Round 2 (review): response to `REVIEW_readability.md`

All newly computed numbers come from `paper/v2/v2_checks.py` (CPU only, no model loaded; output in
`v2_checks.out`), which is cited in Appendix D. The running-example numbers come from `running_example.py`
(`running_example.out`). Build after this round: 58 pages; 0 undefined references or citations; one 0.58 pt
overfull box.

### Top-10 edits (all applied)
1. **Need detection.** Def. 5 no longer claims that bits and ratios are equivalent. The primary measure is now
   bits (difference of mean log masses; 11.9–17.4 bits at 12k, i.e. 2^12–2^17). The ratio of mean masses
   (10–48×; RW2S 2,104×) is a labelled secondary, with the median per-item ratio (216–322,095×) beside it.
   Table 9 gains rows for need in bits, the ratio of means and the median ratio. The RW2tr1 explanation is
   re-checked: it is the weakest run by bits (11.9) and by median ratio (216×). The old "about 10×" was not
   distinctive, since RW2t also has 10×.
2. **Pythia, everywhere** (abstract, one-paragraph box, §1.2, §1.4, §7.2, Fig. 5 caption, §7 box, §9, §11,
   App. B):
   - On the pre-registered summed ΔS, zero-count COMB findings do come closer: F −3.47 [−5.68, −1.29],
     L −0.53 [−0.89, −0.18], late slope −0.25 [−0.43, −0.09].
   - They do so at about half the seen rate: COMB − seen L +0.69 [+0.07, +1.30]. This is from `analysis.txt`
     and echoed by `v2_checks.py`. Scale does not help.
   - NEWCONCEPT shows no significant change.
   - P(true|set) stays at 0.10–0.17, below the 0.2 chance level.
   - "Not approached" and "plateau" are removed. Table 13 now shows the late-slope CIs, the ΔP(true|set) CIs
     and a COMB − seen row.
   - S(alts) = −log2 mean_j 2^{−S_j} and the 2 prefix paraphrases are defined. "Zero count" is qualified as
     exact strings in a three-word context.
   - The Pythia hypotheses are renamed Py1–Py4.
3. **Abstract** rewritten for outsiders: fewer undefined terms, 180–1,900-fold budget gloss, and percentages.
   - Weight decay is reconciled: "under a constant learning rate, weight decay makes this suppression level
     off".
   - Tilt recovery is now measured against each run's **best** checkpoint as the primary: 56/60/66/63% at
     N = 16,384 and 38/42/63/54% at N = 1,024, from `v2_checks.py`. The step-500 reference is secondary and
     labelled: 57/60/70/79% and 38/42/94/84%. RW2's 38.5% is now printed as 38%, not 39%.
   - "About 98%" is replaced by "under 2 percentage points" (drops of 1.3–1.9 points; `v2_checks.py`), and
     the 99% pooled β\* rule is distinguished from it.
4. **One name per quantity.**
   - B is renamed "right direction" in Def. 4, the text, Table 3's discussion and the example table. Fig. 2's
     caption notes that the legend still says "which class", because the figure file is outside v2.
   - "Recognition" now means the within-filter share only. Prop. 4 uses "selection".
   - Any-new bits is the single name for A; "proposal term" is no longer used as a definition.
   - "Discovery yield" is removed from the Fig. 3 caption.
   - The glossary gains entries for recognition, censored item, β\* and need, and the letters A–E are tied to
     their names.
5. **Forward references in §2 removed.**
   - New §2.1 "The setting in one paragraph" describes the world, P\*, the A–B held-out class and RW2.
   - Def. 3 (P\*) now precedes the running-example box, and the box's world description is shortened to a
     reminder.
   - §4.4 now describes the architecture, including what the token shift is, and gives the training-set size
     (20,000 questions, ≈154 passes) with a reason.
   - The selection of the running example is explained: it was picked by inspection among 35/40 eligible
     items, and its rise is half the RW2 mean.
6. **Four wrong sentences fixed.**
   - §5.5(iv): the main runs end close to the ≈12.9 plateau, and only RW2 is above it. The plateau is from one
     seed of one world.
   - §6.3: temperature raises late-checkpoint coverage but never beats the best T = 1 checkpoint except at 1k.
   - §5.1: the example's execution improves, unlike the average item (+2.9 bits).
   - Fig. 1(a): in RW2, selection is worse than the direction-aware level at 4k–8k. The dotted line is now
     explained, and the panel (c) labelling is fixed.
7. **One estimator.**
   - The seed-level rise is now the stratified +8.55 [+6.04, +11.06] (`v2_checks.py`), replacing the canonical
     gap − comb +8.57. The canonical footnote is gone.
   - Table 2 is compacted: the selection, share and gate columns are removed (the gate is in Table 14).
   - Table 16 loses its canonical columns.
8. **Conventions stated once** (§4.4 "Measurement conventions"):
   - the 1k→12k vs step-500 windows and why;
   - means of bits vs medians (RW2: 8.27 → 18.05);
   - sample sizes and the 0.046 resolution;
   - why the budgets are N = 1,024 and 16,384;
   - the direction of the censoring bias on coverage.
9. **Dead material cut and clashes fixed.**
   - The hint/PMI parenthetical and the 2^V remark are deleted; the citation is kept.
   - §3.5 (interpolating limit) is now a footnote.
   - Prop. 3(c) has moved to App. A as a remark, and Cor. 5(b) is reduced to one clause.
   - Weight-decay hypotheses are renamed WD1–WD4 and Pythia hypotheses Py1–Py4. The S1–S4 labels are dropped
     in favour of descriptive names.
   - Notation: the definition string is now u, the top-p threshold p_top, the next-token distribution π, the
     amount of data n in App. A, and the model width d_model.
   - I2/I3 are described in words. The inferability analysis is renamed "by concept kind", with the kinds
     defined.
10. **§7.1 trimmed and references fixed.**
    - The exploratory 500→2,000 table, the secondary-analysis table, the extension-seed table and the
      deviations paragraph moved to the new App. C.7. One sentence each remains in §7.1.
    - The five-seed rescue table stays in §7.1.
    - Fig. 4, Fig. 5 and Tables 10, 12 and 13 are now referenced.
    - The TOC now fits on page 2 (footnotesize, no extra spacing).
    - The graph world's +12.5 [+10.0, +15.0] is now traced to the per-item files and recomputed by
      `v2_checks.py`. The bootstrap with seed 0 reproduces the published CIs for XM3 and XM3L; the XM3r1 and
      XM3wd5 CIs differ by 0.1 at one endpoint. `synthetic/RESULTS.md`'s +11.5 uses an earlier estimator, as
      REVISION_NOTES Round 2 records.
    - Censoring on 11–20 of 30 items is stated in §8.

### Section A–E items
- **Applied:**
  - A: A4, A5, A7, A8, A9 (informal version before Prop. 4), A10, A11, A12 (mapping sentence in §4), A13,
    A14, A15, A16.
  - B: B1, B2, B3, B4, B5, B9, B11, B12, B13, B14 (P3 now testable), B16, B17, B18, B19, B20 (label-free tilt
    defined in the Table 12 and Table 23 captions), B21–B24.
  - C: C1–C9, C10, C11, C12 (estimator described as exact only in its rare part; probabilities down to 10^-14),
    C13 (scaled-count counters match the saturated regime), C14 (rate clause dropped from P2), C15 (one unit;
    the isolated-offset rate is 1.44 bits per 1k steps, from `v2_checks.py`), C16, C17, C18, C19, C20, C21,
    C22, C23, C24, C25 (partly), C26, C27.
  - D: D1, D2, D3, D4, D5 (the LR is the graph-world recipe's; 1e-3 was not tried), D6, D7 (thresholds and
    windows), D8, D9 (rationale given), D10, D11, D12, D13, D14, D15, D18.
  - E: E1, E2 (partly), E4 (the graph-gate item reworded), E5 (partly), E8, E12 (Table 7 now has one column
    per run), E13, E14.
- **Declined, with reasons:**
  - **E10 / E11 / E9 (re-plotting Figs. 3–5) and renaming the Fig. 2 legend.** The figure files and their
    scripts live in `paper/figures/`, outside `paper/v2/`; captions were corrected instead.
  - **D9, re-running β\* calibration on a fresh split.** It would need new computation over model outputs that
    are not stored; the rationale and the limitation are stated.
  - **E7, folding §8 into §4.** The requested structure keeps a short graph-world section, which now also
    carries the architecture provenance.
  - **E3, shortening §1.4.** It is already five bullets; the overlap with §11 is intentional (pointer vs
    detail).
  - **E6 (cutting §3.5).** It was moved to a footnote rather than cut.
  - **E15 (a section column in the glossary).** Definitions are cross-referenced in the text instead.
  - **B10 (dropping S\*).** It is kept because Def. 3 needs a name.
  - **D16 (full Pythia design reasons).** Reasons that are recorded are given (post-2020 findings,
    three-word window, LLM-written alternatives as a caveat). Unrecorded reasons, such as the choice of sizes,
    are not invented.
  - **D17 (moving label smoothing to the appendix).** It is already a short paragraph that says it is
    uninformative.

## Addendum (2026-12-09): invention over time

Added `\subsection{A corpus that keeps inventing (pre-registered)}` (`sec:invention`, end of §6) with `tab:invention` and
`fig:invention-ladder` (`../figures/fig_ladder_classbits.pdf`), one abstract sentence, one sentence in the introduction's
"Real models" paragraph, an "Invention in the data" limitations paragraph, and a revised Outlook. Source:
`experiments/invention/paper_section.tex`; every number is from `experiments/invention/RESULTS.md`. Build: 61 pages,
0 undefined references, the same single 0.58 pt overfull box.
