# §5 Experiments

*(Draft. Every number comes from the `analysis.json` / `PLAN.md` files in the pilot directories. Exploratory results are labeled.)*

## 5.1 Protocol

**Subjects.**
- Claude Sonnet 5.5 and Claude Haiku 5.5.
- Each response comes from a fresh agent instance with no tools. Its first turn is audited to be byte-identical to the prompt.
- An answer is the final line `ANSWER: <node>`, parsed strictly. Unparseable and off-menu answers count as wrong.

**Scoring.**
- Every prompt states the scoring rule: year 1.00, decade 0.62, century 0.23, −λ if wrong, 0 for ABSTAIN.
- **Synthetic items** have exact gold, computed from the stated generative model and checked against brute-force enumeration.
- **Natural items** use Wikidata's accepted value as a truth proxy.

**Process.**
- Every confirmatory analysis was pre-registered.
- Deviations are logged: a response-channel change, crash top-ups, one coordinator copy error, and one analysis bug fixed to match the plan.

*Limitation, stated upfront.* Two models from one family, 1–2 samples per prompt.

## 5.2 With the evidence process stated, aggregation is saturated (R1)

| Setting | n | Sonnet ideal | Heuristic baselines (non-ideal) |
|---|---|---|---|
| 2–4 sources, λ × level batteries | 60 | regret 0.004 | — |
| 3 / 6 / 10 sources + corrections + namesakes | 72 | 71/72 | 25–80% |
| same items, buried in distractor biographies | 71 | 68/71 (p = .5 vs short) | — |
| margin-stratified, < 0.01 expected points | 30 | 29/30 (no margin slope) | — |

All Sonnet batteries are rationalizable (ε* = 0). Haiku fails mainly through invalid answers (16/60) and incoherent batteries.

**Values, not just the argmax (Pilot 10, pre-registered).** On 24 stated-process items, each answered on the binary menu {N, ABSTAIN} at 7 thresholds t (λ = I·t/(1−t)) plus once verbally:
- Sonnet's stated probabilities equal the exact posterior (mean |error| 0.0005).
- Its decisions recover it (Spearman 0.98; 19/21 threshold bins; 2/163 wrong choices; 0/21 non-monotone menus; no signed bias).
- This validates revealed-belief measurement against gold, and rules out over-caution as an explanation for §5.3.
- Haiku replicates the accuracy whenever it answers (0/141 wrong decisions; verbal error 0.008). But 15% of its responses end without the required answer line, so smaller scale degrades *execution*, not the posterior.

## 5.3 Without stated reliabilities, models reveal their assumptions (R2b)

**Dependence.**
- Declared reprints and citing copies never move Sonnet's answer: 0/48.
- Four apparently independent obituaries move 6/24 answers (p = .0009 vs copies).
- No reliability assignment rationalizes counting them fully. The revealed weight is ≈ 0–0.25. Haiku ignores them entirely (0/12).

**Credibility.** Source-type duels swept over λ reveal a scale:

  parish > civil registry > Bible ≈ obituary > wiki > anonymous forum.

- It is coherent: 0/20 intransitive triads; log-odds additivity ρ = 0.92; 0/15 counterbalance flips.
- It is compressed: a registry gets only s ≈ 0.85–0.93 against an anonymous forum post. This is not choice noise: noise large enough to cause it would make ≥ 27% of λ-patterns non-monotone, against ≤ 1/30 observed. It is not over-caution either (Pilot 10).
- Haiku keeps the ordering but is model-free incoherent on 7/30 duels, against 1/30 for Sonnet.

## 5.4 Real sources and real conflicts

**Trust in real reference works (fictional people).** Across 8 sources, Sonnet's revealed Bradley–Terry strength correlates with the editor adjudication win rate on Wikidata (ρ = +0.75, one-sided p = .017).

**Real conflicts (pre-registered).** Persons whose Wikidata birth year has a reasoned deprecated value. A census gave 603 eligible people, from which 150 obscure people were sampled.
- **Memorization.** Closed-book, Sonnet knows 12/150.
- **Side-taking, λ = 0.** On the other 138, it sides with the accepted value 59 times vs 21 (p = 2.5×10⁻⁵), and covers both claims 53 times.
- **Against the track-record rule.** The rule picks the accepted value 44 times out of 61, and Sonnet 46 times (McNemar p = .72).
- **Under penalty, λ = 4.** It backs off to a cover on 126/150.

**Revealed vs stated beliefs on real conflicts (Pilot 11, pre-registered).** 40 unknown persons; both the accepted and the deprecated year; 5 binary menus and 1 verbal probability each.
- **Discrimination.** Both measures favour the accepted year: revealed 21 vs 4 (p = .0005), verbal 26 vs 11 (p = .01).
- **Coherence.** Both are perfectly coherent: no person's menus commit to both claims, and no verbal pair sums above 1.
- **Said vs done.** Unlike the stated-process control, they agree on only 47/79 threshold bins, with decisions below words 22 vs 10 (p = .0501).
- **Calibration.** Against the editorial proxy, both are *underconfident*: recalibration slope 1.9 (revealed) and 2.3 (verbal), bootstrap CIs excluding 1.
- **Reading.** This is the probabilistic counterpart of the compressed credibility scale in §5.3. The caveat is that editors may use evidence beyond the two documents.
- **Across scale** (verbal arm, 80 claims per model): the recalibration slope is 2.02 [1.04, 6.05] for Haiku, 2.25 [1.48, 3.89] for Sonnet and 2.39 [1.63, 4.18] for Opus. Brier falls from 0.188 to 0.161 to 0.137. **Scale improves ranking, not commitment.**
- **Stating provenance (Pilot 12, pre-registered).** Each source's leave-one-out editorial track record is added to the identical prompts.
  - Unprompted, the models' confidence ignores the track record (ρ ≈ 0). Once it is stated, they use it (ρ = 0.76 Sonnet, 0.74 Opus), and Brier improves from 0.161 to 0.118 (p = .002) and from 0.137 to 0.102 (p = .008).
  - The recalibration slope does not move (2.39 and 2.16; CIs exclude 1). **Underconfidence under conflict is a stable commitment style, not a lack of information.**
- **Exact-gold control (Pilot 13, pre-registered).** In a stated process where reliability is conveyed *only* as track-record counts, Sonnet and Opus compute the exact Beta-posterior answer (mean |error| 0.0002 and 0.0005; slope 1.00). So the real-conflict compression is not a failure to use frequency evidence. It reflects either the models' distrust of real-world provenance or editors' use of information beyond the documents. Separating the two needs real-conflict gold or a human anchor.
- **Which factor? (Pilot 14, pre-registered 2×2 on the identical items.)**
  - Replacing generic source types with real reference-work names leaves both models exact under a stated process.
  - Removing the process description produces the *opposite* of compression: probabilities above the generator's posterior (logit shift +0.70 Sonnet, +0.51 Opus). Models default to a closed world in which one claim is true (P(A) + P(B) = 0.95 and 0.87, vs 0.69).
  - Neither factor reproduces the real-data compression, which therefore depends on real provenance or on the proxy itself.

## 5.5 Long context: what breaks is combining distant facts

**Setup.**
- Archives of synthetic reference entries about hundreds of fictional people, with the target's evidence scattered through them.
- The gold answer is exact. Every item contains traps verified to flip it.
- The subject reads the archive file in 400-line chunks; full coverage is audited.
- A short control contains only the target-relevant lines.
- Subject: Haiku 5.5.

| Tier | Archive | Dependencies | Long ideal | Short ideal | p (long < short) |
|---|---|---|---|---|---|
| 1 | ~51k tokens | corrections by catalog id, reprints, namesakes | 35/39 | 30/39 | .95 |
| 2 | ~83k | + reliability only via catalogue and amendments, aliases via a name register, retractions, reprint chains | 36/40 (0/87 trap captures) | 33/39 | .86 |
| 3 | ~123k | + reference chains, dated amendments out of order, 18–28 entries, near-ties | **23/40** | 33/40 | **.021** |
| 3c | ~123k, *same lines*, dependent facts contiguous | as Tier 3 | **31/39** | — | .035 vs scattered |
| 3 / 3c, **Sonnet** | as above | as Tier 3 | 34/40 scattered; 38/40 clustered | 31/40 | .91 (long < short); .11 (scattered < clustered) |

**Reading.**
- Length alone does not hurt: Tiers 1–2, and Tier 3 once clustered.
- Multi-hop rules alone do not hurt: every short condition stays high.
- The failure appears only when facts that must be combined are **far apart** in a long context. Errors are consistent with several reliability mis-resolutions, most often ignoring amendments. A file-order "last amendment" rule captures 0/13, so the design does not isolate one rule.
- **Dose–response (Tier 4).** Same archives and lines, dependent facts split into K contiguous regions:

| K | 1 | 2 | 4 | 8 | 16 | 32 | ~95 (scattered) |
|---|---|---|---|---|---|---|---|
| Ideal | 74% | 75% | 79% | 75% | 65% | 60% | 50% |

  The pooled logistic slope is −0.19 per doubling of K (95% CI [−0.35, −0.04]). Accuracy is flat while the dependent facts sit in a handful of regions, and degrades as they fragment.
- **Scale (Tier 5).** On the identical prompts, Sonnet shows no long-context cost: long 34/40 vs short 31/40. It is far better than Haiku in the long condition (34 vs 23, McNemar p = .006). Clustering is only directionally better (38/40, p = .11). The distant-facts failure is therefore *scale-dependent* at this difficulty.
- **Harder rules (Tier 6).** Reference chains reach depth 4, amendments can be withdrawn by id-citing entries, and there are no near-ties. Sonnet falls to 65–70% but *uniformly*: scattered 13/20, clustered 12/20, short 14/20 (both pre-registered tests p ≥ .5).
- **Reading.** For Sonnet, errors are as frequent in a 160-line version, so they are reasoning errors, not failures to gather dispersed facts. For Haiku, dispersion is the bottleneck. A scale-dependent shift is suggestive, but Sonnet's pooled clustering benefit is +5 pp (95% CI [−10, +19]) vs Haiku's +23 pp [+3, +44]. Pooled over Tiers 3 and 6, Haiku's benefit is +22 pp [+5, +39] and the model × arrangement interaction is **not established** (+17 pp, CI [−6, +39]; `longctx/pooled_dispersion.py`, exploratory). More samples per item are needed.

### 5.5b Scale summary (same prompts across models)

| Experiment | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
|---|---|---|---|
| Pilot 10, wrong menu decisions | 0/141 parsed (15% missing answer line) | 2/163 | — |
| Pilot 10, verbal \|error\| | 0.008 | 0.0005 | — |
| Tier 3: short / scattered / clustered | 33/40 / 23/40 / 31/39 | 31/40 / 34/40 / 38/40 | — |
| Tier 6: short / scattered / clustered | 16/20 / 14/20 / 18/20 | 14/20 / 13/20 / 12/20 | **20/20** / **20/20** / — |
| Tier 7 short (depth-6 rules) | 18/20 | 16/20 | **20/20** |
| Pilot 11 real conflicts: Brier / recalibration slope (verbal) | 0.188 / 2.02 | 0.161 / 2.25 | 0.137 / 2.39 |
| Clustering benefit, pooled T3 + T6 | +22 pp [+5, +39] | +5 pp [−10, +19] | — |

Three regularities stand out:
- **Haiku's failures are execution failures:** missing answer lines and dispersion.
- **Sonnet's failures are rule-application errors on the deepest dependency structures**, equally frequent at 160 lines and at 123k tokens.
- **Opus makes neither kind of error.** It scores 20/20 on Tier 6 both short and at 123k tokens scattered, so the hardest tier is solved at the top of the family.

The ladder is not monotone in every cell: on Tier 6 short, Haiku's valid answers are all ideal while Sonnet's are not. With n = 20 we do not interpret that.

## 5.6 Failed replications (reported)
- **Margin effect.** Exploratory: frontier misses concentrate at near-ties, 6/20 vs 111/112. The pre-registered test found none: 29/30 ideal at margins < 0.01.
- **Real-source choice.** Exploratory, on a first-rows-biased sample of 54: "at chance once memory is removed" and "a track-record rule beats the model". Neither replicated on the census sample above.

## 5.7 Gold-free tools in simulation
Simulated policies, 150 items × 21-problem batteries:
- No false positives.
- Charitable regret detects λ-coarsening heuristics on 96% of items.
- ε* detects noise-like incoherence (93%) but not structured heuristics (3%).
- Proposition 7 predicts the blind spots, overconfidence and λ-blindness, and they appear as predicted.
