# Review: readability and precision of `discovery_distance.pdf` (Version 2)

Reviewer brief: readable for ML researchers outside the niche; no dead definitions; every claim precise; every
methodological choice motivated. Page numbers are PDF pages (56 in total). Section numbers follow the PDF.
"Verified" means I recomputed the number from the stored result files (read-only; list in C.0).

Issue counts: **A 16 · B 24 · C 27 · D 18 · E 15** (F is the ranked top-10 drawn from these).

---

## A. Reader's experience

**Overall.** The paper is much easier to read than a typical paper in this area. The "Why ...?" paragraphs,
summary boxes and the running example are real strengths. The question appears on p.4 (§1.1), the answer
on pp.4–5 (§1.2) and why it matters in §1.1, so the intro does its job within two pages of starting. A
non-specialist gets lost in four places: (i) the abstract, which packs eleven numbers and five undefined terms;
(ii) §2.2–2.6, where the reaction world, run names and the pair class are used before §4 defines them;
(iii) the vocabulary, which uses several names for the same quantity; (iv) §7.1, which is five pages of
pre-registration bookkeeping.

**A1. Abstract (p.1) is too dense for an outsider.** It uses "within-filter selection", "direction-aware chance
level", "held-out classes", "corpus-absent definitions", "zero count in context" and "verifier-guided
best-of-16,384" before defining any of them, and it gives 11 numeric ranges. Suggested rewrite of the middle
part: *"...small transformers keep preferring the right never-used idea when they do propose one (2–3 times more
often than a model that only reads which quantities must move), but training teaches them to stop proposing any
new idea. Distance to such discoveries grows by 7.5–10.9 bits (a 180- to 1,900-fold larger search budget) while
recombinations of known ideas become nearly free. As a result, best-of-16,384 search solves 87–98% of these
problems early in training but only 19–53% at the end, and top-p or min-p decoding makes nearly all of them
unreachable..."* Move the Qwen and Pythia sentences to one line each.

**A2. The "paper in one paragraph" box (p.2) is the best entry point, but it overclaims Pythia.** It says
findings absent from the data are "simply never approached". See C6. Suggested: "in Pythia, findings with zero
count in the training data are not learned to be preferred, while findings in the data are."

**A3. A TOC overflow wastes p.3.** Four TOC lines spill onto p.3, then `\clearpage`. Use
`\setcounter{tocdepth}{0}` for appendices, or `\small` → `\footnotesize` for the TOC, or drop the `\clearpage`.

**A4. §1.2 "What the theory says" (p.4): "j bits per doubling of data for a move unseen at j levels of context"
needs backoff vocabulary the reader does not have yet.** Rewrite: "a counting imitator that looks at the last
few tokens loses about one bit per doubling of data for each level of context at which the move has never been
seen, so the rate depends on how much context it uses."

**A5. The running example (§2.2, p.8) helps a lot, but it arrives before the world is defined and before
`P_*` is defined.** The box uses `P_*(D|q)=0` (defined in §2.3, after the box), "the held-out new class" (§4.3)
and "RW2 runs" (§4.4). A reader meets the world twice (box on p.8, §4.2 on p.15), described differently each
time ("mixture/species/reactions" vs "papers/verifier/normal form"). Fix: open §2 with a half-page "The world
in one paragraph" that the box and §4.2 both build on, define `P_*` before the box, and say in the box title
"(RW2 = our first main training run, §4.4)".

**A6. The example does its job in §5.1, §6.1 and §6.4.** The 500/1k/12k table on p.20 and the tilt box
(p.30) are the clearest passages in the paper. It is undermined by the claim that it "behaves like the averages"
(C7) and by not saying how it was chosen (D14).

**A7. §2.5 (p.9) has unexplained mechanics.** "Every ordering of the concept's reactions, times the four
available concept names" (why four names?) and "the first line is a prefix-free choice" (jargon). Add: "the model
may call a concept m0–m3; the name is irrelevant to the verifier, so all 4 count", and replace "prefix-free
choice" with "the first line is either a complete definition or no definition, so different first lines are
mutually exclusive events".

**A8. Naming of the granular terms (§2.6, Def. 4, p.10).** "B: which class" collides with "class" meaning the
held-out class (new vs known). B is about *direction*. Rename B to "right direction" in Def. 4, Table 3,
Fig. 2 and the example table. Also say why the letters skip D: D is the discovery.

**A9. Prop. 4 (§3.3, p.12) is stated for specialists only** (softmax gauge, coercive, strongly convex on the
initial sublevel set). Put a one-sentence informal version first: "If the model scores every concept with the
same features plus one offset per class, training on data that never uses the new class pushes only that offset
down. How the model ranks new concepts against each other is untouched." Move the formal assumptions into the
appendix statement.

**A10. §4.2 heading "Why the normal form and the large primitive pool?" (p.15).** "Primitive pool" is not
defined anywhere; from the text it means the 92 known concepts. Rename it "a large pool of known concepts", and
spell out the failure mode of v1 in one sentence ("with 16 known concepts the model learned a separate 'when to
use' rule for each, so it could not plan with a concept it had never seen used").

**A11. §4.4 (p.16) describes the reaction-world model by reference to the graph world (§8), which comes 23
pages later.** It also uses an unusual component ("a learned causal token shift in each block") with no
explanation. Describe the architecture here; move the graph-world remark to §8.

**A12. Mixed metaphors.** Chemistry (species, mixtures, reactions) and science (papers, concepts, discoveries)
are interleaved within single paragraphs. Keep chemistry for the mechanics and "idea/concept" for the
interpretation, and add one sentence mapping them (concept = idea; gap item = a problem that needs an idea the
field has not had).

**A13. Many headline quantities have more than one name.** "Any-new bits" = "proposal term" = "whether" = "A" =
"the bound". "Recognition" = selection (B+C) in Prop. 4 and §5.3, but within-filter share (C) in §7.1, Table 15
and §5.5. "Coverage" = "discovery yield" (Fig. 3 title, Table 17 title) = "share of novel problems search
solves" (abstract). This is the biggest source of friction for an outsider; see F5.

**A14. Table 2 (p.19) and Table 3 (p.20) give the same rise split three ways** (any-new share, ΔA/ΔB/ΔC/ΔE, and
Δany-new/Δselection). Readers will not know which is primary. Make Table 3 the primary split. Drop the Δselection
and any-new-share columns from Table 2, or keep Table 2 as a compact ΔS-only table.

**A15. §7.2 Pythia (p.37): ΔS is under-defined.** "S(4 alternatives)" is, per `pythia/PREREG.md`,
`−log2 mean_j 2^{−S_j}` (log of the *mean* alternative probability), averaged over 2 prefix paraphrases. Neither
fact is in the paper, and a reader cannot work out why `P(true|set)` ≈ 0.10 coexists with ΔS ≈ +8 bits. Add
both to the Design paragraph.

**A16. The graph world (§8, p.39) uses run names XM3s2, XM3r1, XM3L (Fig. 3 legend, Table 17) without defining
them.** §8 describes the runs only in words. Add "(XM3, XM3r1, XM3s2, XM3L, XM3wd5)" to the run list.

---

## B. Dead or under-used definitions, and terms used before definition

### B.1 Introduced but never used, or used once without needing a name
| # | item | where introduced | use | recommendation |
|---|---|---|---|---|
| B1 | Prop. 3(c) (multi-move rate `(Σ j_k) log N`) | §3.2 p.11 | never invoked; all rate comparisons are single-decision invention bits | move to the appendix proof, or cut |
| B2 | Prop. 3(a) (Dirichlet, 1 bit/doubling) | §3.2 | only as a stepping stone; the experiments use (b) | keep, but say "(a) is the one-context special case of (b)" |
| B3 | Cor. 5(b) (fixed temperature has an imitation price, KL limit) | §3.4 p.13 | never measured; §6.3 measures comb-success loss, not KL | reduce to one sentence after (a), or cite it in §6.3 explicitly |
| B4 | §3.5 "The interpolating limit, in one paragraph" | p.13 | the paper itself says "we do not use it here" | move to a footnote or Related work |
| B5 | Hint value / PMI parenthetical (§2.4) and "the `2^V` exchange rate for prompts" after Prop. 1 | p.7, p.9 | "we do not need that machinery here"; **`V` is undefined there and means vocabulary size in Cor. 5** | delete both; keep the citation in Related work |
| B6 | `N_{1/2}`, `δ(p)` | Prop. 1 | only inside Prop. 1 | fine inside the proposition, but the text says "up to half a bit", which is not what δ gives (C21) |
| B7 | `R(q)`, `ψ`, `b_k`, gauge | Prop. 4 | only inside Prop. 4 / App. A | fine if Prop. 4 gets an informal version (A9) |
| B8 | `P_{M,T}` | Cor. 5(b) | once | goes with B3 |
| B9 | Canonical estimator | §5.1 footnote, Table 18 columns | used for exactly one number (seed-level gap−comb +8.57) and two table columns | replace with the stratified seed-level ΔS (8.55 [6.04, 11.06], recomputed) and drop the canonical columns; one estimator throughout |
| B10 | `S_*` (Def. 3) | §2.3 | used twice (§4.2 "Items") | could be written `P_*=0` / `P_*>0`; minor |
| B11 | `I_2`, `I_3` inferability scores | §5.6 p.25 | one clause each | describe in words ("two secondary scores, neither changes the picture") |
| B12 | S1–S4 (Qwen secondary analyses) | §7.1 table, p.35 | S3 cited once in text; label also clashes with `S(·)` | use descriptive row names; drop the labels |
| B13 | H1–H4 used **twice, for different hypotheses** (weight decay §5.5 and Pythia §7.2) | p.23, p.38 | clash | rename WD1–WD4 and Py1–Py4 |
| B14 | P1–P4 (§3.6) | p.14 | used as tags; P3 ("a model *can* recognise ... and still lose it") is a possibility, not a prediction | rephrase P3 as testable: "selection bits stay below chance while any-new bits rise" |
| B15 | Q3a/Q3b plus compound Q3 | Table 13 | fine | keep |
| B16 | "Effective order", "level" | Table 6 caption only | used in §5.4 bullets | fine; define "level" in text too |
| B17 | Glossary entries "gate", "reachable" | Table 1 | fine; but the glossary **lacks** "recognition", "proposal term", "combinational", "censored", "β\*", "need ratio" | add, or remove the synonyms (A13) |
| B18 | Fig. 4 (`fig:qwen`) and Fig. 5 (`fig:pythia`) | §7 | **never referenced in the text** | add "(Fig. 4)" in the §7.1 Result paragraph and "(Fig. 5)" in the §7.2 Results |
| B19 | Table 13 (`tab:qwen-tests`), Table 14 (`tab:pythia`), Table 16 (`tab:rescue5`) | §7 | never cross-referenced | reference them where their numbers are discussed |
| B20 | "Concept-absent tilt" (Qwen, S1 and Table 16) vs "absent tilt" (§6.4) | p.35 | never defined; is it the same set (all corpus-absent strings) or absent *concepts* only? | define in one clause |

### B.2 Used before definition
| # | term | first used | defined |
|---|---|---|---|
| B21 | `P_*`, "held-out new class", "RW2" | running-example box, p.8 | §2.3 p.8 (after box), §4.3 p.16, §4.4 p.16 |
| B22 | Run names RW2r1, RW2S, RW2Lr1 (censoring bullet); "pair class" ("0.24–0.26 in the pair class") | §2.5–2.6, pp.9–10 | §4.3–4.4 |
| B23 | "placebo" definitions, "known-definition cells" | §2.5 p.9 | §4.5 p.17 |
| B24 | QRW0/QRW1 (Table 3, Fig. 2); "within-filter selection", "direction-aware chance" (abstract, §1.2) | p.1, p.20 | §7.1 p.32; §2.6 p.10 |

---

## C. Precision

### C.0 Numbers spot-checked against source files (all read-only)
Files: `synthetic2/results/{granular_decomp, recog_chance_items*, v3_baselines, v3_transformer_rates,
v3_discovery_yield, trunc_*, novelty_tilt_eps0.01, absent_tilt, tilt_decomp, wd_RW2c_*, temp_summary,
hybrid_summary, v3_inferability.json, v3_summary.json, RW2_s500/s1000/_items, gate_*}`,
`pretrained2/logs/analyze.out`, `pythia/results/analysis*.txt`, `pretrained/RESULTS.md`, `full_writeup.tex`.

**Matched (43):**
- Table 2: ΔS RW2 +10.88 [8.81, 13.15]; RW2r1 +7.63; RW2s2 +7.53; RW2r2 +8.15. Any-new shares 61/51/86/69%.
  Seed-level Δinvention +6.40 [3.79, 9.00], Δsel +0.75 [0.03, 1.48], gap−comb +8.57 [6.52, 10.61]. 39/40 items rising.
- Table 3: all A/ΔB/B-late/ΔC/C-late/ΔE/need cells for RW2, RW2r1, RW2tr1, RW2Lr1, QRW0, QRW1. Chance levels
  2.59/2.15, 3.10/1.65, 3.40/1.35. RW2Lr1 any-new share 42%.
- Table 4: every share at 500/12k for all 11 runs, and both chance columns.
- Table 6 (RW2): rate 2.22 [1.90, 2.55], eff. order 3.42, rate − PPM-C −0.57 [−1.08, −0.02], level −24.4,
  WB2–6 0.80–5.02, WB∞ 7.75, PPM-C 2.79. Seed rate 1.78 [1.06, 2.51].
- Table 7 (wd): all twelve checkpoint means; within-filter recognition 0.66→0.57 and 0.65→0.53.
- Table 8 (trunc): every RW2, RW2r1, RW2s2 and RW2r2 cell recomputed from counts with half-up rounding. Comb
  ≥0.975. 0.9M runs 0.08–0.18. RW2ls min-p 0 at 12k.
- Coverage at 500→12k for all four main runs at both N, and the extra runs (RW2t 0.99→0.47, RW2L 1.00→0.26).
  Seed-level −0.59 / −0.63.
- Table 9 (tilt): every β\*, comb and coverage cell for the main runs. Absent-tilt recoveries 57/60/70/79% and
  42/94/84%.
- Table 10 (tilt decomposition): all cells for RW2, RW2r1 and RW2tr1. "Selection costs 0.11–0.28"; "flattening
  costs up to 0.28".
- Running example: P(any new DEF) 0.0149/0.0034/1.1e-4; S 7.15/9.71/15.19; forced success 0.52/0.37/0.93; 5 of 512
  unforced successes at 500 and 0 at 12k; the reachability statements; the tilt arithmetic (0.0067; 0.999); the
  search-box probabilities (0.999/0.027/0.355); naive bound 7.4 bits; chance levels 2.49/2.32.
- Gate: 0.88 [0.75, 1.01], 0.76 vs 0.86, RW2Sr1 0.52 [0.39, 0.67], v1 0.28 [0.18, 0.41].
- Censoring at 12k: 7/40 (RW2r1), 5/40 (RW2S), 4/40 (RW2Lr1), ≤2 elsewhere.
- Temperature: T=1.5 any-new ratio 0.59 in all four runs; T=2 0.23–0.32; RW2 12k coverage 0.21→0.63 at comb 0.93,
  T=2 0.84 at 0.58.
- Hybrid table (all sampled and closed-form cells).
- Qwen Q1 +5.70 [4.40, 7.02] (per seed 3.83, 7.57); Q2 +0.46 [0.34, 0.57]; Q3a 0.87 [0.78, 0.93]; Q4 +0.32
  [0.27, 0.38]; β\* 3.25/4.25; Table 15 recognition and distance cells.
- Pythia: all F/L/scale CIs in Table 14; P(true|set) values; per-token COMB F +0.00 [−0.29, 0.29].
- Inferability ρ(I1) 0.62 [0.45, 0.72], erosion 0.08 [−0.10, 0.24], I3 0.18 [0.01, 0.33], Δany-new −0.05.
- KL rise +41 to +84 bits (35–40/40 items).
- Graph-world Qwen −3.8 [−4.6, −2.9], +7.4, +4.9.

**Mismatched or misdescribed:** C1, C3, C4, C5, C7, C8, C12, C13 below, plus one rounding slip (RW2 absent-tilt
recovery at N=1,024 is 38.5%, printed as 39%; recompute and print 38%).

### C.1 Claims stronger than, or inconsistent with, the evidence

**C1. Need detection: two incompatible quantifications (Def. 5; Tables 3 and 10; §6.4).** Def. 5 says need in
bits is "equivalently, the ratio of new-definition mass on gap questions to that on other questions". It is not.
In bits it is a difference of *item-mean log masses*: RW2 is 13.96 bits, i.e. a geometric ratio of about
16,000×. The "need ratio (item mean)" in Table 10 and §6.4 is a *ratio of item-mean masses*. `tilt_decomp.py:33`
computes `g.p_def_new.mean()/flat`, which gives 13.9× for RW2. The median per-item ratio stored next to it is
21,439×. A reader sees "need 14.0" (Table 3) and "14×" (Table 10) for the same run and model. Fix: delete
"equivalently ..." in Def. 5. Label Table 10's row "ratio of mean masses (dominated by a few gap items)" and add
the median ratio. In §6.4 say "10–48× by ratio of means; 2^{12–17} by mean log mass".

**C2. "No approach, not recession" in Pythia is stronger than the pre-registered evidence (§7.2, §9, abstract,
box).** On the pre-registered summed metric, COMB findings *do* come closer: F −3.47 [−5.68, −1.29],
L −0.53 [−0.89, −0.18], late slope −0.25 [−0.43, −0.09] (the slope CI is in `analysis.txt` but not in Table 14).
The "no approach" reading rests on (i) an exploratory per-token normalisation and (ii) P(true|set). §9 calls
L = −0.53 [−0.89, −0.18] a "plateau", which contradicts its own CI. The pre-registered between-group contrast
supports a defensible version: COMB minus seen L = +0.69 [0.07, 1.30] and F = +3.68 [0.10, 7.63] (`analysis.txt`).
Suggested wording: "Zero-count findings come closer much more slowly than seen findings (pre-registered
difference in late change +0.69 [0.07, 1.30] bits). Per token (exploratory) and in P(true|set) (−0.004
[−0.027, +0.020]) they do not come closer at all."

**C3. Table 14 caption promises "the CI of the change" for P(true|set), but the column shows none.** Add:
COMB −0.004 [−0.027, +0.020], NEWCONCEPT +0.018 [−0.030, +0.069], seen +0.075 [+0.043, +0.108].

**C4. Weight-decay limit (iv) (§5.5, p.24) is false for 3 of 4 main runs.** It says the cosine runs end "already
at or above the constant-rate plateau (about 12.9)", but RW2r1, RW2s2 and RW2r2 end at 12.73, 12.73 and 11.73
(Table 3). Only RW2 (13.96) is above. The plateau also comes from one seed of RW2's configuration, so it is not a
plateau for the other worlds. Write: "end at 11.7–14.0 any-new bits, close to the level at which the
constant-rate wd 0.1 run of RW2's configuration plateaus (≈12.9)."

**C5. Temperature (§6.3, p.28): "Temperature helps coverage at N=1,024 only at the 1k checkpoint ... and hurts
at step 500".** Table 20 shows T=1.5 also helps at 12k (RW2: 0.02→0.20; RW2r1 0.03→0.17; RW2s2 0.17→0.49;
RW2r2 0.15→0.43), and `temp_summary.csv` shows the same at 4k (0.07→0.42). Probably intended: "Relative to the
best T=1 checkpoint, temperature never helps at N=1,024 except at 1k." Rewrite accordingly.

**C6. The "paper in one paragraph" box and the §7 summary say Pythia zero-count findings are "simply never
approached" / "never learned to be preferred".** "Never" is not supported (C2). Zero count is also defined on a
three-word context with a different tokenizer, so "absent from the training data" overstates what was verified.
Use "zero count (as exact strings in a three-word context)" on first mention.

**C7. The running example "behaves like the averages" (§5.1, p.20).** On the item, execution *improves*
(E 1.43→0.10 bits from 1k to 12k) while RW2's mean E *worsens* by +2.92 bits (Table 3). Its 1k→12k rise is 5.5
bits against a mean of 10.9. Write: "The item shows the main pattern (A rises, C stays) more cleanly than the
average. Unlike the average RW2 item, its execution improves."

**C8. Fig. 1(a) caption (p.18): RW2's selection "approaches the direction-aware level late".** In Table 18,
RW2's selection bits are 2.42 (4k) and 2.55 (8k), *worse* than the direction-aware chance shown (2.15). The
caption also does not say that the dotted line is the chance level of "perfect filter + uniform choice" applied
to overall selection (B+C), not of C. Say: "In RW2 it is briefly worse than the direction-aware level (4k–8k)
because mass leaks to wrong-direction concepts; within-filter selection is kept (Table 4)."

**C9. Abstract: "With weight decay the recession levels off (pre-registered)."** The four main runs *also* use
weight decay 0.1, and they recede by 7.5–10.9 bits. Without context this reads as a contradiction. Write: "Under a
constant learning rate with weight decay 0.1, the proposal term levels off at about 13 bits after 12k steps;
without weight decay it keeps rising (pre-registered, one seed per arm)."

**C10. Tilt recovery depends on using step 500 as the reference (abstract, §6.4, summary box).** In RW2s2 and
RW2r2, coverage peaks at 1k, not 500 (step 500 is undertrained: comb success 0.20–0.30). Measured from each run's
peak, the absent tilt recovers 56/60/66/63% at N=16,384 and **38/42/63/54%** at N=1,024. The printed values are
57–79% and 39–94%. The abstract's "39–94%" is the most fragile number in the paper. Report both references, or
use the peak.

**C11. "Coverage is a plug-in estimate" (§6.1): the direction of the bias is not stated.** Censored items enter
distance as a *lower bound* (§2.5) but enter coverage with p=0 (i.e. as an upper bound on distance). So the same
items are treated optimistically in one metric and pessimistically in the other. At 12k this affects up to 7/40
items (RW2r1), so late coverage is biased downward by up to ≈0.18 at N=16,384. State this, or report coverage
with the censoring bound `W(1−0.05^{1/n})` as an upper envelope.

**C12. Contributions item 1 (p.5): "an exact stratified estimator that makes probabilities of 10^-5 to 10^-8
measurable".** The estimator is not exact. Only the invention factor is exact; the exploitation factor is Monte
Carlo, and censored items are bounds (§2.5 says this correctly). Item probabilities in the files also reach
1.6e-14 (RW2) and 1.1e-14 (RW2r2). Write: "a stratified estimator, exact in its rare part, that reaches item
probabilities of 10^-5 to 10^-14."

**C13. Counting baselines "exact in expectation" (§5.4, p.22).** Scaling first-500-step counts by s/500 is
exact in expectation for *counts*. Witten–Bell and PPM-C are nonlinear in counts, though: `T(h)`, the number of
distinct continuations, keeps growing as rare continuations appear. So the scaled-count counter equals the
asymptotic regime of Prop. 3(b), not a counter trained on s steps. Write: "...which matches a counter trained for
s steps once the set of observed continuations has saturated (the regime of Prop. 3(b))." Alternatively, give one
check against a counter trained on the actual 12k-step stream.

**C14. P2 "at a rate inside the rational range" (§3.6) can hardly fail.** The range is 0.8–7.8 bits per
doubling, and §3.2 concedes it "constrains little". Either drop the rate clause from P2 or state the
discriminating version that is actually reported: "below PPM-C in the main runs".

**C15. Prop. 4(b) "about 1 bit per doubling of steps" vs the observed any-new rates.** The rates are 1.2–2.2
(cosine) and +2.29 (wd 0, constant LR). Limit (ii) then switches units ("0.22 bits per 1k steps") to compare
with the Adam isolated-offset rate. Use one unit, and say plainly that the measured rates are not those of the
isolated-offset model.

**C16. Summary box §5 (p.25): "Which idea it prefers ... stays below chance in bits, i.e. above chance in
probability".** This double negative will confuse. Write: "the model's preference for the solving idea among
plausible ones stays 2.3–3.1× the direction-aware chance level."

### C.2 Ambiguous quantities

**C17. Mixed baselines: 1k→12k (distance, granular, rates, Table 2), 500→12k (recognition Table 4, coverage,
tilt recovery, the running example's "factor of 140").** Nothing explains the switch. Readers will compare
across tables. State once, in §4.4, which window each family uses and why (D2).

**C18. "Mean distance" is a mean of bits, i.e. the log of a geometric-mean probability.** Say so once (§5.1).
Medians are close (RW2: 8.27→18.05 vs mean 8.71→19.59), which is reassuring and worth a footnote. Two items at
45–46 bits (RW2, RW2r2) contribute to the mean.

**C19. Table 2 caption: "selection is measured against uniform choice here".** Δselection is a change in bits
and does not depend on a chance level. Delete the phrase, or say "selection bits (chance 4.73) ...".

**C20. "About 98% of imitation accuracy" vs the β\* rule "at least 99% of pooled comb+base success".** Both are
correct (comb alone drops to 0.985; pooled is ≥0.99), but the reader sees two percentages for one rule. Say
"keeps ≥99% of pooled comb+base success (98.5% of comb success)".

**C21. Prop. 1 gloss "up to half a bit, distance is the logarithm of the search budget".** Here
`log2 N_{1/2} = S − 0.529 − δ`, with δ ∈ [0, 0.471], so the offset is 0.53 to 1.0 bits. Write "distance minus
0.53–1.0 bits".

**C22. Qwen Q3a estimate "0.87 [0.78, 0.93]" sits next to "gap reachability falls".** Say "size of the fall".

**C23. §8 omits the key graph-world caveat present in `full_writeup.tex`.** Exploitation is censored at 12k on
11–20 of 30 items, so "mostly in the exact invention term" is the only identified part. Add one clause. Also,
`synthetic/RESULTS.md`, which App. D cites for the graph world, shows XM3 19.5→31.0 (+11.5 [9.3, 13.8]), while
the paper (from `full_writeup.tex`) shows 19.2→31.7 (+12.5 [10.0, 15.0]). Point App. D to the file the paper's
numbers actually come from.

### C.3 Notation clashes

**C24.** `V` is the vocabulary size (Cor. 5) but also the hint value in the "`2^V`" remark after Prop. 1.
`p` is the success probability (Prop. 1), the next-token distribution (Cor. 5), and the top-p threshold, all
in the same sentence of Cor. 5(c) and App. A(c) ("Top-p with p<1 ... hold mass ≥ p"). Use `π` for the
distribution, or `p_top` for the threshold.

**C25.** `N` is the best-of-N budget, the amount of data (Prop. 3(c)) and the parameter count (Pythia
"log2 parameters"; the analysis code calls it `log2N`). `K` is the step budget, the number of actions (App. A
Dirichlet) and the known-class subscript (`b_K`, `θ_K^*`). `d` is the number of species, a definition string
(Eq. 1) and the model width (`d=256`). `L` is the base derivation length, the loss (Prop. 4) and the Pythia late
change. `E` is an event in `S(E)` and the execution term. At minimum, rename the definition string `δ` or `u`
and the data amount `n`.

**C26.** H1–H4 is used for two different hypothesis sets (B13). S1–S4 clashes with `S(·)` (B12).

**C27.** "Item-mean ratio" (Table 10) vs "item means" elsewhere (means of per-item values). This is the root of
C1. Define "item mean" once as a mean of per-item values, and do not use it for a ratio of means.

---

## D. Unjustified or weakly justified methodology

**D1. Fixed training questions, many epochs.** How many training questions there are is never stated (20,000
base+comb in `world2b.py`, so ≈154 passes in 12k steps), and the reason for a fixed set rather than fresh
questions is not given. Add the number and a reason, e.g. "to separate memorising questions from imitating
the process; fresh derivations are drawn every batch".

**D2. Why distance contrasts start at 1k but coverage, recognition and tilt-recovery references start at 500.**
Unmotivated, and it changes numbers (C10). Give the rule, e.g. "1k is the first checkpoint at which every run
passes the gate and comb success ≥0.5; step 500 is shown as the earliest model".

**D3. World parameters (d=4 species, 8 reactions, budget K=5, L ≤ 10, concept size 2–3, 4 names, 40 items per
type) have no stated rationale.** One sentence would do, e.g. "the smallest world in which gap items exist for
every residual pattern and the first decision (2,304 strings) can be enumerated exactly".

**D4. Architecture choices:** learned causal token shift, learned absolute positions ("needs to locate the latest
mixture"), and loss on derivation tokens only. The token shift in particular needs a reason or a citation.

**D5. 11.6M runs use a different learning rate (6e-4).** The paper notes the confound but not why the LR
differs. If it was instability at 1e-3, say so.

**D6. Gate threshold 0.5×.** Why half? Say what the threshold protects against ("rising distance cannot be
mostly an execution failure if forced use works at ≥ half the known-concept rate").

**D7. Weight-decay test thresholds (0.75 bits/doubling in H2/H3) and different windows (12k–48k vs 8k–24k).**
The paper does not say where 0.75 comes from. The two windows span different numbers of doublings (2 vs 1.58),
so their slopes are not directly comparable except through H1's common window. Add one sentence.

**D8. Constant-LR wd runs vs cosine main runs.** The rationale for a constant LR is good. Add the consequence:
the main paper's recession rates are schedule-specific, and the cosine case (the one used for every other result)
is untested.

**D9. β\* calibration on the test comb/base items.** The paper concedes that a separate calibration split would
be cleaner. Since the world can generate unlimited fresh comb/base items, this costs nothing to fix. Either do it
or say why not. Also, why 99%, and why grid step 0.5 (0.25 for Qwen)?

**D10. Absent-tilt set includes non-canonical orderings of known concepts and no-effect sequences.** Say why this
is the right label-free set (it is literally "everything the corpus never writes"), and that a practitioner's
analogous set in real text would be unenumerable (said later, in §6.4; move it here).

**D11. Budgets N = 1,024 and 16,384.** These are not motivated. Say, e.g., "a cheap budget at which early models
already saturate, and a generous one ≈2^{14}".

**D12. 64 forced samples per solving string, 512 unforced samples per item.** Give the resulting resolution:
"64 samples resolve forced success down to ≈0.05 (one-sided 95%)".

**D13. Counting baselines: why Witten–Bell and PPM-C rather than, e.g., Kneser–Ney.** Partly motivated (WB
approximates a hierarchical Dirichlet posterior). Make the reason explicit: they have closed-form zero-frequency
behaviour that Prop. 3(b) analyses.

**D14. Running-example selection.** Say how item 21 was chosen (e.g., "the first gap item in RW2 whose solving
concept is unique and whose five checkpoints are uncensored"). Otherwise the tilt box (p.30), which lands almost
exactly on the step-500 value, looks cherry-picked.

**D15. Qwen: 30 items per type (vs 40), 64k documents, LR 1e-4, 2,000 steps.** Give a one-line rationale
(compute; matched to when combinational success saturates).

**D16. Pythia design.** Several choices are unexplained: why sizes 160M–2.8B (not 70M, 6.9B, 12B); why 4
alternatives; why a three-word context for the zero-count filter; why 2021–2025 findings when the Pile cutoff is
2020; why the alternatives were LLM-written. Some are in the caveats; the reasons are not.

**D17. Label smoothing ε=0.05.** Why this value? Since the result is "not a clean control", consider moving the
paragraph to the appendix.

**D18. Inferability score I1** (0 for a "pair concept", 1/3 for a "double", 2/3 for a "three-reaction
concept"). These three kinds are not defined. Since I1 is a deterministic function of concept kind (as the
paper itself says), the analysis tests concept kind, not inferability. Either define the kinds and rename the
analysis "recognition by concept kind", or move it to the appendix.

---

## E. Structure

**E1. Length balance.** The main text is 41 pages. §5 (8 pp.), §6 (6 pp.) and §7 (7 pp.) carry the results;
§7.1 alone is 5 pages with six tables. Move these out of §7.1 into a new App. C subsection: the three extension
seeds (table and paragraph), the deviations paragraph, the secondary-analysis table, and the exploratory
500→2,000 table (keep one sentence of each). This saves ≈2.5 pages.

**E2. The same numbers appear four times before p.6** (abstract; one-paragraph box; §1.2 bullets; §1.4). Keep the
box qualitative (it nearly is), cut the abstract's numbers to 5–6, and let the §1.2 bullets carry the ranges.

**E3. §1.4 "What we do not claim" and §11 "Limitations" overlap by about 60%.** Keep §1.4 as five short bullets
with pointers, and keep the detail in §11.

**E4. §9 "What did not hold up" (p.40) is valuable**, but two items are mis-stated (the Pythia "plateau", C2)
or tautological ("Failed by design: the graph world's gate" was a pre-registered outcome, not a design failure).
Consider making it a table: claim | status | evidence.

**E5. Summary boxes repeat the section's numbers and sometimes add claims not in the section** (e.g. §6 box: "the
best checkpoint for discovery is always an early one" vs "0.5k–2k" in the text). Keep the boxes to 3 bullets with
at most one number each.

**E6. §3.5 (interpolating limit) and Prop. 3(c) are not used** (B1, B4). Cut or move them to the appendix.

**E7. §8 (graph world) could shrink to a half-page "Why the reaction world" box inside §4** (it motivates the
gate). The coverage and Qwen-graph results can move to the appendix. This also removes the forward reference in
§4.4 (A11).

**E8. Fig. 1 (p.18).** Panel (c)'s caption says counters are "shown: RW2's stream", but all four transformer runs
are plotted against them. Either plot RW2 only, or label it "transformers: all main runs; counters: RW2's stream".
Panel (a)'s chance lines need C8's explanation.

**E9. Fig. 3 (p.26).** Panel (c) encodes five marker types defined only in the caption, and its x-axis (1 − comb
success, log, reversed) is hard to read. Add an in-panel legend for the markers, or split it into a small table.
Panels (a) and (b) mix the graph world (dashed) into the reaction-world story; consider a separate small panel.

**E10. Fig. 4 (p.34), panel (c)** overlays four quantities × three seeds. Line styles encode seeds, but the
legend shows only quantities, and the "0\*" open markers promised in the caption do not appear in (c). Split it
into (c) coverage and (d) reachability plus comb success, and add a line-style key.

**E11. Fig. 5 (p.38).** The overlapping item-bootstrap bands of *levels* invite a comparison the text says not to
make (inference is on within-item changes). Plot per-item changes from 1k, or thin the bands. The figure is
never referenced (B18).

**E12. Table 8 (trunc) packs four runs per cell** ("0.85 / 0.75 / 0.58 / 0.50"). Hard to scan. Use one row per
run × step at a single decoder (top-p 0.95), and move top-p 0.99 and min-p to the appendix; or show it as a
small-multiple figure.

**E13. Table 2's "gate" column** belongs with the gate (Table 19 bottom), and the canonical footnote should go
(B9).

**E14. Table 18 (RW2 step by step)** reports the canonical and stratified estimators side by side (gap S can.
vs `S_M`), which invites confusion. Keep `S_M` only.

**E15. The glossary (Table 1, p.7)** is good but sits before the world is described. Each row should give the
section where the term is defined, and it should absorb the synonyms (A13).

---

## F. The 10 highest-value edits (ranked)

1. **Fix need detection (C1, C27).** In Def. 5, delete "(equivalently, the ratio of new-definition mass on gap
   questions to that on other questions)" and add: "In bits, need is a difference of item-mean log masses; 14
   bits means the typical gap query receives about 2^14 times more new-definition mass." In Table 10, rename
   "need ratio (item mean)" to "need, ratio of mean masses", and add a row "median per-item ratio" (RW2
   21,439×, ... from `tilt_decomp.csv:need_ratio_median`). In §6.4, change "(item-mean ratio; RW2S 2,100×)" to
   "(ratio of mean masses, 10–48×; RW2S 2,100×; by mean log mass the factor is 2^12–2^17, Table 3)". Re-check
   the RW2tr1 explanation ("need signal weakest, about 10×"): RW2t has the same ratio (10×) and flattening barely
   changes its coverage (0.67→0.66).

2. **Recalibrate every Pythia sentence (C2, C3, C6, E4).**
   - Box p.2: "...in Pythia, findings with zero count in the training data are not learned to be preferred,
     while findings in the data are."
   - §7.2 bullet 2: add "pre-registered summed ΔS does fall (F −3.47 [−5.68, −1.29]; L −0.53 [−0.89, −0.18]),
     but about half as fast as for seen findings (COMB−seen L +0.69 [0.07, 1.30])".
   - §9: replace "plateau rather than recede" with "approach slowly rather than recede".
   - Table 14: add P(true|set) change CIs and the late-slope CIs.
   - Define `S(alts) = −log2 mean_j 2^{−S_j}` and mention the 2 paraphrases.

3. **Rewrite the abstract for outsiders and reconcile weight decay (A1, C9, C10).** Use the A1 rewrite. Replace
   "With weight decay the recession levels off" with "Under a constant learning rate, weight decay 0.1 makes the
   proposal term level off at ≈13 bits after 12k steps, while without weight decay it keeps rising
   (pre-registered, one seed per arm)". Replace "57–79% at N=16,384, 39–94% at N=1,024" with "56–66% (N=16,384)
   and 38–63% (N=1,024) of the coverage lost since each run's best checkpoint". Apply the same change in §6.4 and
   the §6 box.

4. **One name per quantity (A8, A13, B17).** Add to the glossary and enforce: *any-new bits (A)*: drop "proposal
   term" and "the bound" except once. *Selection bits = B + C*. *Recognition* = within-filter share C only. In
   Prop. 4, use "selection" for R(q). *Coverage*: drop "discovery yield" from the Fig. 3 title and the Table 17
   title. Rename B from "which class" to "right direction" in Def. 4, Table 3, Fig. 2 and the example table.

5. **Remove forward references in §2 (A5, A11, B21–B24, D1).** Insert a §2.0 "The world in one paragraph"
   (mixtures, reactions, concepts, budget, the pair class, and "RW2 is our first main run"). Move Def. 3 (`P_*`)
   above the running-example box. In §4.4, state "20,000 training questions (base and comb only), ≈154 passes
   in 12k steps", describe the architecture there instead of pointing to §8, and explain or cite the token shift.

6. **Fix the four wrong sentences (C4, C5, C7, C8).**
   - §5.5(iv): "...end at 11.7–14.0 any-new bits, close to the ≈12.9 at which the constant-rate wd 0.1 run
     plateaus".
   - §6.3: "Relative to the best T=1 checkpoint, temperature never raises coverage at N=1,024; at late checkpoints
     it raises it (RW2 12k: 0.02→0.20) at a cost in imitation".
   - §5.1: "The item shows the main pattern more cleanly than the average: unlike the average RW2 item (ΔE
     +2.9 bits), its execution improves".
   - Fig. 1(a) caption: "...in RW2 it is worse than the direction-aware level at 4k–8k, because ...".
   - Also print 38% (not 39%) for RW2's N=1,024 recovery.

7. **Use one estimator (B9, E13, E14).** Replace the seed-level "gap−comb +8.57 (canonical)" with the stratified
   seed-level rise **+8.55 [6.04, 11.06]** (t over the four ΔS values in Table 2). Delete the canonical-estimator
   footnote and the canonical columns of Table 18. Move the "gate" column out of Table 2.

8. **State windows, budgets and the censoring bias once, in §4.4 (C11, C17, D2, D11, D12).** Add a "Measurement
   conventions" bullet list:
   - distance contrasts use 1k→12k (first checkpoint at which all runs pass the gate);
   - recognition and coverage are also reported from step 500, the earliest model;
   - N=1,024/16,384, and why;
   - 64 forced samples resolve success to ≈0.05;
   - censored items are lower bounds in distance and zeros in coverage, so late coverage is biased down by at
     most the censored share (≤7/40).

9. **Cut dead material and fix clashes (B1, B3–B5, B11–B13, C24–C26).**
   - Delete the hint-value/PMI parenthetical (§2.4) and the "`2^V` exchange rate" sentence after Prop. 1.
   - Move §3.5 to a footnote, and Prop. 3(c) to App. A.
   - Reduce Cor. 5(b) to one sentence.
   - Rename the WD hypotheses WD1–WD4 and the Pythia hypotheses Py1–Py4; drop the S1–S4 labels.
   - Rename the definition string in Eq. 1 from `d` to `u`, and the top-p threshold to `p_top`.
   - Describe I2/I3 in words.

10. **Trim §7.1 and fix the figure references (E1, E10, E11, B18, B19, A3).**
    - Move the extension-seeds table, the deviations paragraph, the secondary table and the exploratory 500→2k
      table to App. C (one sentence each remains).
    - Reference Fig. 4, Fig. 5, Table 13, Table 14 and Table 16 in the text.
    - Split Fig. 4(c).
    - Fix the TOC spill onto p.3.
    - In Fig. 1(c), label "transformers: all main runs; counters: RW2's stream".
