# Literature and novelty check: "How Specific Can an Answer Be?" (2823r-conflicts.pdf)

Checked 2026-11-22 with web search and arXiv/ACL Anthology/NeurIPS pages. Summaries come from abstract pages (and, where marked, the full HTML). Anything I could not confirm is marked **unverified**.

---

## Part 1. The 16 references

| # | As cited | Status | Issues |
|---|---|---|---|
| 1 | Xu et al., Knowledge conflicts for LLMs: A survey, EMNLP 2024 | OK | EMNLP 2024 main, pp. 8541–8565, 2024.emnlp-main.486 (arXiv 2403.08319). All 7 authors match. "Inter-context conflict" is one of its three categories. Note that arXiv v1 leaves out Guo, so cite the EMNLP version. |
| 2 | Cattan et al., DRAGged into conflicts, arXiv:2506.08500 | OK | ID, title and authors (9 total) match. No venue is listed on arXiv. The taxonomy has **five** categories (no conflict, complementary, conflicting opinions/research, outdated/freshness, misinformation), each with an expected behavior. The binary "expected behavior adherence" metric is an LLM judge. **Minor omission:** the paper also scores answer recall against gold (for 3 of the 5 categories) and factual grounding, so "checks outputs against that style" is not the whole evaluation. The misinformation category also asks models to ignore unreliable sources, which matters for the claim that reliability is "not addressed". |
| 3 | Wang, Prasad, Stengel-Eskin, Bansal, RAG with conflicting evidence, arXiv:2504.13079 | OK, update the venue | **Accepted to COLM 2025** (arXiv comment), so cite it as COLM 2025. RAMDocs mixes ambiguity, misinformation and noise, and the abstract reports exact match (Llama-3.3-70B gets 32.60). The abstract does not mention "varies how many documents support each answer". "Copies or Sources?" (2610.06192) cites it for sensitivity to the number of supporting documents, so the claim is plausible, but I did not check it in the full paper. |
| 4 | Yuan, Kong, Li, Li, Liu, Benchmarking LLM's capability in reasoning over conflicting web references, ACL 2026 | OK | ACL 2026 long, 2026.acl-long.11, pp. 303–322. It has 1,814 questions (57.2% with explicit contradictions) and 3 tasks: answer clustering, answer coverage and reason coverage. The description is accurate. **Name collision:** "ConfRAG" is also a Meta paper, arXiv:2506.07309 (Confidence-guided RAG), so disambiguate by giving the full title. |
| 5 | "Exploring knowledge conflicts for faithful LLM reasoning: Benchmark and method", arXiv:2604.11209 | ID and title OK. **Authors and venue missing** | Authors: Tianzhe Zhao, Jiaoyan Chen, Shuxiu Zhang, Haiping Zhu, Qika Lin, Jun Liu. The arXiv comment says **"Accepted at SIGIR 2026"**. "Text vs KG evidence" is accurate; the paper also proposes the XoT method. **Name collision:** "ConflictQA" is also the dataset from Xie et al., *Adaptive Chameleon or Stubborn Sloth* (ICLR 2024, osunlp/ConflictQA), so say which one you mean. |
| 6 | Ashkinaze et al., Information discernment in LLMs, NeurIPS 2026 | OK | arXiv:2607.19355. The NeurIPS 2026 poster page exists (neurips.cc/virtual/2026/poster/154203); its track is not stated. All 7 authors match. The three axioms are (1) source discernment, (2) truth discernment and (3) correct defense. Models perform near chance and rely on popularity about 2x as much as reliability. The description is accurate. From the full HTML: there is **no per-item normative posterior**, sources are 132 real news domains with observed (not manipulated) reliability, claims are numeric perturbations (x1/3 to x3), and there are **no copy or repetition manipulations and no granular answers**. This supports your differentiation. Consider adding the arXiv ID. The arXiv page shows "submitted 22 May 2026" under a 2607 ID, which is odd but not your error. |
| 7 | Pan et al., Blind men and the elephant, arXiv:2608.28478 | ID, title and authors OK. **Mischaracterized** | Submitted 28 Aug 2026 and marked "under review". ElephantBench is closed-book, with 1,094 questions across 32 models. The **strongest model recalls both accounts on 52.4%** of questions. "Models recall only one of two conflicting accounts" overstates this. Say instead that models often omit the less prevalent account, and that even the best recovers both only about half the time. |
| 8 | SURE-RAG, arXiv:2605.03534 | ID and title OK. **Authors missing** | Authors: Jingxi Qiu, Zeyu Han, Cheng Huang (May 2026 preprint, no venue). The verifier labels claim–passage pairs as supported/refuted/neutral and aggregates them into an answer-level SUPPORTED/REFUTED/INSUFFICIENT decision plus a selective score. "Answer-or-abstain" is a fair gloss. |
| 9 | Yona, Aharoni, Geva, GRANOLA, ACL 2024 | OK | 2024.acl-long.365 (arXiv 2401.04695). It scores accuracy and informativeness against multi-granularity gold, and its DRAG decoding matches granularity to uncertainty. Accurate. |
| 10 | Ellinger & Groh, Teaching LMs to adapt answer granularity to their confidence, arXiv:2611.21211 | OK (submitted 16 Nov 2026) | The description is accurate, but **it understates the overlap** (see Part 2, HIGH). From the full HTML: it uses a date hierarchy of day / month / (season) / year / decade / century and a location hierarchy of city / region / country / continent. Informativeness is the normalized log-gain G = log(Ω_prior/Ω(ℓ)) / log(Ω_prior/Ω*), with a 1,000-year prior. The utility is 0 for abstention, G for a correct answer and **−1 for a wrong one**. That is your I(S) / −λ / 0 scoring rule with λ fixed at 1. It uses no retrieval and no documents. |
| 11 | Deng, Krause, Berg, Fei-Fei, Hedging your bets, CVPR 2012 | OK | pp. 3450–3457. It maximizes information gain subject to an accuracy guarantee (DARTS). Accurate. |
| 12 | Kalai, Nachum, Vempala, Zhang, Why LMs hallucinate, arXiv:2509.04664 | OK | Sec. 4.2 "Explicit confidence targets": "Answer only if you are >t confident, since mistakes are penalized t/(1−t) points", with correct = 1 and IDK = 0. **Subtle point:** your correct-answer reward is I(S) ≤ 1, not 1. The implied answer threshold for node S is therefore P > λ/(I(S)+λ), not t, and λ = t/(1−t) no longer means "answer iff confidence > t". Say this explicitly. |
| 13 | Dong, Berti-Equille, Srivastava, PVLDB 2(1), 2009 | OK | pp. 550–561. A Bayesian model of copying combined with truth discovery. Accurate. |
| 14 | Jung, Kim, Shim, Crowdsourced truth discovery in the presence of hierarchies, EDBT 2019 | OK | pp. 205–216, arXiv 1904.10217. Hierarchical values need not conflict. Accurate. |
| 15 | Konieczny & Pino Pérez, JLC 12(5):773–808, 2002 | OK | Confirmed from the PDF header. Postulates for IC merging. Accurate. |
| 16 | Brewka, Preferred subtheories, IJCAI 1989 | OK | pp. 1043–1047 (IJCAI site) or 1043–1048 (DBLP). Accurate. |

**Sentence-level claims to soften:**
- "No LLM benchmark has used them [truth-discovery models] to define the target answer." I found no counterexample with hierarchy plus copying plus an LLM target. However, **"Copies or Sources?" (2610.06192) uses a known generative model with stated sensor reliabilities and an exact Bayesian oracle to score LLM aggregation**, and it adds copies to web documents. Narrow the claim to *granular / hierarchical* targets under a copy-and-correction model, or cite that paper.
- "None defines an answer that the documents provably justify" is true of refs 2–5, but it is no longer true of the wider literature (see Part 2a).

---

## Part 2. Closest uncited work

Risk = how likely a reviewer says "this has been done" about some *component* of the proposal. As far as I could find, no single paper combines (hierarchical answer) + (multi-source Bayes target under reliability, copying and corrections) + (λ-sweep) + (gold-free checks).

### (a) Normative / Bayes targets for conflicting or unreliable evidence; counting vs weighing

1. **HIGH: Gao, Li, Yu, Ren, Chen, Wang. "Copies or Sources? Measuring How LLM Aggregators Count Restated Evidence in Multi-Agent Systems." arXiv:2610.06192 (Oct 2026, preprint).** https://arxiv.org/abs/2610.06192
   The paper defines a "copy weight" in [0,1] (0 = count sources, 1 = count statements). Evidence is held fixed while restatements vary across controlled message logs, web documents with appended copies, and agent-written logs. The controlled logs use a known generative model (uniform prior, stated sensor reliabilities q ∈ {0.60,…,0.80}, independent errors) and an **exact Bayesian oracle**. A forwarded copy counts for 0.06–0.42 of a new reading, and a short declaration of what a copy contributes cuts this to ≤0.08.
   *Overlap:* this is essentially your H2 / E3 ("count vs weigh", copy invariance), with an exact Bayes oracle. *Difference:* the answers are probabilities or binary decisions, not hierarchical nodes. It has no corrections, no namesakes and no granularity back-off, and it does not cite Dong et al. **You must cite it and reposition E3 as a replication or extension.**

2. **HIGH: Schuster, Gautam, Markert. "Whose Facts Win? LLM Source Preferences under Knowledge Conflicts." ACL 2026 (long), pp. 29430–29459. arXiv:2601.03746.** https://arxiv.org/abs/2601.03746
   It uses **synthetic sources** grounded in credibility research and tests 13 open models. Models prefer institutional sources over individuals or social media, but **simply repeating the claim from a less credible source reverses the preference**. A mitigation cuts repetition bias by up to 79.2%.
   *Overlap:* the qualitative "count not weigh" finding and the credibility-tier design (your R2a/R2b source types). *Difference:* there is no normative posterior, no granularity and no λ.

3. **MEDIUM: Naphade. "Rational Synthesizers or Heuristic Followers? Analyzing LLMs in RAG-based Question-Answering." Findings of ACL 2026, pp. 40293–40311. arXiv:2601.06189.** https://arxiv.org/abs/2601.06189
   GroupQA has 1,635 controversial questions and 15,058 documents annotated for stance and strength. Paraphrased repetition persuades more than independent support, models show primacy bias, and their explanations are unfaithful. *Overlap:* the repetition-vs-independence finding and order effects (your order-invariance check). *Difference:* there is no normative target, the questions are binary, and the conflicts are opinions rather than facts.

4. **MEDIUM: Bara. "Epistemic Sybil Resistance: Multiplying AI Agents Without Multiplying Evidence." arXiv:2609.01873 (Sep 2026).** https://arxiv.org/abs/2609.01873
   It formalizes report redundancy with a Gaussian shared-root model. In more than 20k controlled LLM-agent calls on **synthetic documents**, naive posterior coverage collapses as report count rises while the evidence root is held fixed, and a correlation-aware aggregator restores calibration. *Overlap:* copy-aware normative aggregation on synthetic documents. *Difference:* the setting is a continuous estimate with multi-agent framing, not hierarchical answers.

5. **MEDIUM: Sun, Wang, Hartline, Hullman. "Diagnosing and Improving Probabilistic Reasoning in Large Language Models." arXiv:2609.38005 (v3 Nov 2026).** https://arxiv.org/abs/2609.38005
   A decision-theoretic split of an LLM's decision loss into **belief loss** (forming beliefs from given evidence) and **action loss** (mapping beliefs to utility-maximizing actions), on a synthetic benchmark with a known ground truth and Bayes-optimal posterior, plus RL interventions. *Overlap:* your regret-against-Bayes-optimal framing and the E5 oracle ladder (aggregation vs reporting). *Difference:* the evidence is not documents, and there are no sources, copying or hierarchy. Cite it as the methodological precedent for the belief/decision decomposition.

6. **MEDIUM-LOW: Yang & Yeung. "Resist and Update: Counterfactual Report Coordinates for Incentive-Compatible LLMs." arXiv:2607.12985.** https://arxiv.org/abs/2607.12985
   It introduces a "Bayesian-witness benchmark with known posteriors", where the same disagreement counts as evidence or as pressure depending only on the *stated reliability* of the source. The paper is mainly about mechanistic interventions. *Overlap:* stated reliability with a known-posterior target, like your R1 regime.

7. **MEDIUM-LOW: Wu. "Split the Labor: Separating Evidence Interpretation from Decision Aggregation." arXiv:2608.14509.** https://arxiv.org/abs/2608.14509
   It argues that reading a source and aggregating readings should be separated, with an evidence tuple carrying a reliability bucket and provenance. It identifies "count-scale drift" in vote-like aggregation and proposes pooling calibrated log-likelihood ratios. *Overlap:* conceptually close to your H3 ("bottleneck is aggregation, not reading"). *Difference:* it is not an LLM benchmark.

8. **MEDIUM-LOW: Jin et al. "Tug-of-War Between Knowledge." LREC-COLING 2024. arXiv:2402.14409.** Reports "majority rule", meaning RALMs favor evidence that appears more often. This is the earliest well-known statement of the counting bias and should be cited for H2.

9. **LOW-MEDIUM: Kurfalı & Östling. "Conflicting Needles in a Haystack: How LLMs behave when faced with contradictory information." EMNLP 2025 (main), 2025.emnlp-main.1742.** It places three mutually exclusive needles in long contexts and varies position, repetition, layout and domain. Models rely more on repeated needles (per the follow-up paper's summary; I did not read the full text).

10. **LOW-MEDIUM: Credibility in RAG.** None of these defines a normative target, but they are standard related work for the reliability axis (T3, R2a/R2b):
    - Pan et al., "Not All Contexts Are Equal: Teaching LLMs Credibility-aware Generation," EMNLP 2024, arXiv:2404.06809.
    - Ge et al., "Resolving Conflicting Evidence in Automated Fact-Checking" (CONFACT), IJCAI 2025, arXiv:2505.17762.
    - Yao, Zhang, Bi, "AuthorityBench," arXiv:2603.25092 (submitted to ACL 2026; acceptance unverified).
    - Wan, Wallace, Klein, "What Evidence Do Language Models Find Convincing?" ACL 2024, arXiv:2402.11782.
    - Pradhan & Goley, "Trust, but Don't Verify: Epistemic Blind Spots in LLM Source Evaluation," arXiv:2606.05403.

11. **LOW: Bayesian-updating benchmarks that are not about sources.**
    - Gupta et al., "Enough Coin Flips Can Make LLMs Act Bayesian," ACL 2025, arXiv:2503.04722.
    - Samanta et al., "BayesBench: Evaluating LLM Belief Trajectories Under Multi-Turn Evidence Accumulation," arXiv:2606.30850.
    - Ma, Wang, Fountas, "Emergent Bayesian Behaviour and Optimal Cue Combination in LLMs" (also called BayesBench, with a Bayesian Consistency Score and a reliability-weighted combiner as the normative baseline), arXiv:2512.02719.
    - Filbry, Melo, Gal, "From Prompts to Posteriors," arXiv:2610.29331.
    - Kawada & Kellis, "Evidence Integration in LLMs," arXiv:2609.04290 (descriptive, with no normative target per the abstract).

12. **LOW (but cite for T6):** Lee, Ye, Choi, "AmbigDocs: Reasoning across Documents on Different Entities under the Same Name," arXiv:2404.12447 (COLM 2024 per my memory, **unverified**; the arXiv page lists no venue). This is the namesake-document setting.

13. **Unverified:** "GullibleBench: A Causal Benchmark for Manufactured Consensus" (GitHub only, cited in 2610.06192). I could not find or read it.

### (b) Gold-free consistency / coherence / revealed-preference tests

1. **MEDIUM: Fluri, Paleka, Tramèr. "Evaluating Superhuman Models with Consistency Checks." arXiv:2306.09983.** Venue: NeurIPS 2023 (verified 2026-11-24 via the NeurIPS virtual page; not SaTML as first guessed). https://arxiv.org/abs/2306.09983
   It proposes logical consistency checks as evaluation without ground truth, applied to chess, forecasting (e.g., non-monotonic forecasts) and legal judgments. *Overlap:* the general framing of your six checks, including monotonicity checks. Cite it; your checks are domain instances of this framework.

2. **MEDIUM: Paleka et al. "Consistency Checks for Language Model Forecasters." arXiv:2412.18544** (the arXiv comment says "Submitted to ICLR 2025"; acceptance **unverified**). https://arxiv.org/abs/2412.18544
   It defines an arbitrage-based consistency metric and shows that **instant consistency scores correlate with forecasters' eventual Brier scores**. *Overlap:* this is the direct precedent for your H4 / E7 ("consistency violation rates predict rankings on natural data"). Cite it and frame E7 as testing whether that transfers to RAG conflict resolution.

3. **MEDIUM: Moon. "Abstention Is Not Threshold Compliance: Stated Scoring Rules in Open Language Models." arXiv:2611.14661 (10 Nov 2026).** https://arxiv.org/abs/2611.14661
   It tests whether models follow a Kalai-style stated threshold t. Within an abstention format, moving t from 0.5 to 0.9 changes abstention by only −0.8 points. Without the format, a higher t sometimes *reduces* abstention, and up to 40% of decisions are inconsistent with any compliant threshold policy. *Overlap:* your E2 / λ-monotonicity prediction is already largely shown, in single-question closed-book QA. *Difference:* no granular nodes and no documents. Cite it and present E2 as the multi-source, granular version.

4. **LOW-MEDIUM: Andrews. "Revealed Rationality: Label-Free Evaluation and Regularization from Representation Theorems." arXiv:2608.05015 (econ.TH).** https://arxiv.org/abs/2608.05015
   It proposes using representation-theorem axioms (de Finetti coherence, Afriat, Echenique–Saito SEU) as label-free evaluation and regularization penalties for LLMs. Per the abstract there are no LLM experiments. *Overlap:* the conceptual basis for "rationalizable by some posterior" checks. If you add an Afriat-style test (does there exist *any* posterior and prior consistent with the observed answers across λ and levels?), cite this.

5. **LOW: other revealed-preference and coherence work.**
   - Chen, Liu, Shan, Zhong, "The Emergence of Economic Rationality of GPT," PNAS 120(51) e2316205120, 2023, arXiv:2305.12763. GARP/CCEI on budget choices.
   - Zhu & Griffiths, "Incoherent Probability Judgments in Large Language Models," CogSci 2024, arXiv:2401.16646.

6. **LOW-MEDIUM: Kim, Pasini, Tonella. "When Knowledge Changes: Metamorphic Testing of RAG Systems with Mutations." ASE 2026, arXiv:2607.26843.** It has 11 corpus and context mutation operators (including counterfactual-noise injection) and reports 4.9–10.2% metamorphic violation rates without gold. *Overlap:* gold-free invariance testing of RAG. *Difference:* no normative target, and the relations are not derived from a posterior.

### (c) Hierarchical / granular answers under uncertainty

1. **HIGH (already cited as [10], but under-described): Ellinger & Groh, arXiv:2611.21211.** The same day/month/year/decade/century and city/region/country/continent hierarchies, a normalized log-ratio informativeness with a prior interval, and a utility of 0 (abstain) / G (correct) / −1 (wrong). A reviewer could read your scoring rule as theirs with a variable λ. The distinguishing points must be (i) a target derived from **evidence across sources** rather than the model's own sampling consistency, (ii) a variable λ, and (iii) a Bayes-optimal node under a known generator. Their related work also cites the next two papers (also check Ellinger et al., "GranuScore," arXiv:2605.26620).

2. **MEDIUM: Huang, Xu, Dang, Yan, Yin. "Answer Only as Precisely as Justified: Calibrated Claim-Level Specificity Control for Agentic Systems." arXiv:2604.17487.** ICML 2026 workshop (Statistical Frameworks for Uncertainty in Agentic Systems). https://arxiv.org/abs/2604.17487
   It casts the problem as "overcommitment control", where claims go beyond "what the evidence supports", and states each claim at the most specific admissible level (local semantic backoff instead of refusal). Evaluated on LongFact with HotpotQA pilots. *Overlap:* the title is almost your thesis. *Difference:* the abstract does not say whether "evidence" means multiple documents (**unverified**), it has no known generator or Bayes target, and it works on long-form claims.

3. **MEDIUM-LOW: Goren, Galil, El-Yaniv. "When Should LLMs Be Less Specific? Selective Abstraction for Reliable Long-Form Text Generation." NeurIPS 2026 (poster), arXiv:2602.11908.** https://arxiv.org/abs/2602.11908 It replaces low-confidence atomic claims with more general ones and evaluates with selective risk-coverage (AURC up to 35.61% better than claim removal). It uses the model's own confidence and is single-model.

4. **MEDIUM-LOW: Jiang, Liu, Van Durme. "Conformal Linguistic Calibration: Trading-off between Factuality and Specificity." arXiv:2502.19110** (NeurIPS 2025 poster per the neurips.cc listing in search results; not checked on the arXiv page). Framed as answer-set prediction, with abstention as the universal set. That is the same move as your "Ω = abstention as an ordinary node".

5. **LOW-MEDIUM: Mohri & Hashimoto. "Language Models with Conformal Factuality Guarantees." arXiv:2402.10978** (ICML 2024 per memory, **unverified**). Conformal back-off to less specific outputs.

6. **LOW: Goren, Galil, El-Yaniv. "Hierarchical Selective Classification." NeurIPS 2024, arXiv:2405.11533.** A hierarchical risk-coverage formulation with accuracy guarantees, in vision. It is the modern successor to Deng et al. 2012.

7. **LOW: Cohen, Biswas, de Melo. "InFact: Informativeness Alignment for Improved LLM Factuality." Findings of EMNLP 2025, arXiv:2505.20487.** Training for the most informative correct answer, evaluated with GRANOLA.

8. **LOW (for level coherence): Ammar Khodja et al. "Factual Knowledge in Language Models: Robustness and Anomalies under Simple Temporal Context Variations" (TimeStress). arXiv:2502.01220, ACL 2025 L2M2 workshop.** Performance varies with date-context specificity. I found no paper that tests "which decade?" vs "when?" coherence directly.

### (d) Truth discovery with copying and hierarchies, used with LLMs

1. **LOW-MEDIUM: Kucuk, Paton, Chen, Wu. "Single and Multi Truth Data Fusion using Large Language Models." arXiv:2606.28062 (cs.DB).** Uses LLMs *as* the truth-discovery engine on tabular fusion benchmarks and beats DART and LTM. The abstract mentions no copying and no hierarchy. Here LLMs are the method, not the system under a truth-discovery-defined target.

2. **LOW-MEDIUM: Hwang et al. "Retrieval-Augmented Generation with Estimation of Source Reliability" (RA-RAG). arXiv:2410.22954** (EMNLP 2025 per a citation trail in search results; the arXiv page lists no venue, **unverified**). It estimates source reliability by cross-checking across sources and uses weighted majority voting, with an oracle-reliability baseline. This is truth-discovery-style RAG, without copying or hierarchy.

3. "Copies or Sources?" (above) does **not** cite Dong et al. It handles dependence through opinion pooling and data-incest correction. I found **no LLM evaluation that uses Dong-style copy models or Jung-style hierarchical truth discovery to define the target answer.** Your claim survives here, narrowly.

---

## Bottom line for positioning

- What I found nowhere else: (1) a Bayes-optimal **hierarchical node** as the target, under (2) a source model with reliability, declared copying, **corrections** and **namesakes**, with (3) a **λ-sweep** of the target and (4) a lexicographic/logical standard tied to the posterior (Prop. 1).
- Components a reviewer will call known:
  - count-vs-weigh and copy invariance (2610.06192, 2601.03746, 2601.06189, Tug-of-War)
  - granular scoring of the form info-gain / −penalty / 0 (Ellinger & Groh; Deng)
  - failure of λ-monotonicity under stated scoring rules (2611.14661)
  - consistency checks predicting real performance (Paleka et al. 2024)
  - belief-vs-action regret decomposition (2609.38005)
