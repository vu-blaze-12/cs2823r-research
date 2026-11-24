# Related work and novelty check

Checked 2026-11-22 against the proposal (`2823r-surprisal.pdf`) and `notes/theory.md`. Every entry below has a page I opened or a search hit with its URL. **Closeness** runs from 0 (unrelated) to 3 (anticipates one of our claims). Where I read only the abstract, the entry says so.

---

## 0. Verification of the proposal's 14 references

| # | Status | Fix needed |
|---|---|---|
| 1 Proof of Time | OK. The 7 authors, arXiv 2601.07606, and title all match. https://arxiv.org/abs/2601.07606 | none |
| 2 ForeSci | **Authors differ.** v1/v2 list 5 authors (Tian, Yin, Xia, Kong, Liu), which is what we cite. The current v3 (26 Sep 2026) lists 8: Tian, Yin, **Su, Chao, Gu**, Kong, Xia, Liu. https://arxiv.org/abs/2606.00644 | Cite the v3 author list, or "Tian et al." |
| 3 PreScience | **Title changed.** We cite the v1 title. The v2 title (2 Jul 2026) is "PreScience: A Dataset and Benchmark for Scientific Forecasting". The 10 authors match. https://arxiv.org/abs/2602.20459 | Update the title |
| 4 FIRE-Bench | **Title wrong.** The real title is "FIRE-Bench: Evaluating AI Agents on the Rediscovery of Scientific Insights". Zhen Wang + 11 others, ICML 2026 (PMLR 306), arXiv 2602.02905, 30 tasks. https://proceedings.mlr.press/v306/wang26d.html | Fix the title; add the arXiv id |
| 5 ProjectionBench | **Title wrong.** The real title is "ProjectionBench: Evaluating Scientific Hypothesis Generation in LLMs Under Progressive Information Disclosure". Our title appears only as an alphaXiv overview heading. Authors and id 2605.30284 are correct. The abstract describes disclosure as "topic + question → progressively more technical detail → full experimental setup" over 45 materials-science papers, scored by atomic-claim F1. Our wording ("then its hypothesis, then its procedure") is not confirmed by the abstract. https://arxiv.org/abs/2605.30284 | Fix the title; reword the description |
| 6 MOOSE-Chem | OK. The 9 authors, ICLR 2025, and arXiv 2410.07076 all match. https://arxiv.org/abs/2410.07076 | Add the arXiv id |
| 7 Wen et al. | **Author name garbled.** "C. Yueh-Han" should be "Y. Chen" (Chen Yueh-Han; arXiv lists "Chen, Yueh-han"). NeurIPS 2025, arXiv 2506.00794. The "o3 near chance off-the-shelf" claim checks out. https://arxiv.org/abs/2506.00794 | Fix the author |
| 8 Gao et al. | OK. The 6 authors and EMNLP 2025 (main.1049), arXiv 2510.02340, match. https://aclanthology.org/2025.emnlp-main.1049 | none |
| 9 Simulated Ignorance Fails | OK. Also published at **IJCAI 2026**. https://arxiv.org/abs/2601.13717, https://www.ijcai.org/proceedings/2026/650 | Cite the IJCAI version |
| 10 ChronoGPT | OK. He, Lv, Manela, Wu; 2502.21206; cutoffs 1999–2024. Instruction-tuned follow-up: arXiv 2510.11677. https://arxiv.org/abs/2502.21206 | Optionally add the follow-up |
| 11 talkie | **Partly unsupported.** The authors and the April 2026 blog post exist (talkie-lm.com; mirror https://gwern.net/doc/www/talkie-lm.com/56091cbdd11336740f015dac32ddc530f455e9d9.html). The post describes **no 1911 variant**; it only poses Hassabis's question of whether a model trained to 1911 could find general relativity. The term "Einstein test" comes from third-party blogs, not the post. It is a blog post, not a "technical report". | Drop "1911 variant"; cite it as a blog post; rephrase "Einstein tests" |
| 12 Zhang & Evans | OK. Two authors, arXiv 2509.05591 (cs.SI, v1), no venue yet. https://arxiv.org/abs/2509.05591 | none |
| 13 Zahavy | OK. Sole author, ICML 2026, PMLR 306:172863–172872. https://proceedings.mlr.press/v306/zahavy26a.html | none |
| 14 Boden | OK. Routledge 2nd ed., 2004 (ISBN 0415314534). https://www.routledge.com/9780415314534 | none |

---

## A. Information-theoretic value of hints and prompts (T1, necessity, ladder)

- **Pass (2026), "The Value of a Prompt: An LLM-Relative Kolmogorov-Complexity Approach", arXiv 2608.16438.** https://arxiv.org/abs/2608.16438
  - What it does: defines prompt value as `Val(p;z) = −log P(z) + log P(z|p)`, i.e. PMI. The input can be a "prompt, hint, critique, example, or partial solution". A thinking version uses probabilistic Levin complexity, charging log-cost for reasoning tokens. Theorem 5.4: `2^Val` equals the ratio of median token costs without and with the prompt, so **b bits of value means 2^b less compute**. Experiment: R1-Distill-1.5B on 12 GSM8K items, forcing the first reference step inside the thinking block.
  - **Closeness 3.** This anticipates T1's "hint value = PMI" and the core of our hint–compute exchange ("one bit ≈ one doubling").
  - What it lacks, as far as I read: a bound `V ≤ S(h|q)` with necessity `ν = P(h|q,D)` as the tightness condition; a chain rule or ladder decomposition (none found in the text); semantic events D with a verifier; and any discovery, taxonomy or cutoff framing. Note that it reports value can be very large for short prompts. That is consistent with our view, because their z is a fixed string, not an event.
  - **Must cite. We should present T1 and the exchange as an application and extension of this work, not as new.**
- **Achille & Soatto (2025/26), "AI Agents as Universal Task Solvers", arXiv 2510.12066 (Entropy 28(3):332).** https://arxiv.org/abs/2510.12066
  - Argues the optimal speed-up on a new task is tied to the algorithmic information it shares with past data, and links this to power-law scaling of reasoning.
  - **Closeness 2.** This is the information ↔ time trade-off at the level of training data rather than hints. Cite it next to Pass.
- **Xie et al. (ACL 2026), "Measuring Human Contribution in AI-Assisted Content Generation".** https://aclanthology.org/2026.acl-long.279/
  - Uses the PMI between a human's input and the AI's output as the "human contribution". Pass notes this is the non-thinking case of his definition.
  - **Closeness 2.** Prior use of PMI for "how much did the input supply". Cite it.
- **Ton, Taufiq, Liu (ICML 2025), "Understanding Chain-of-Thought in LLMs through Information Theory".** https://proceedings.mlr.press/v267/ton25a.html
  - Measures per-step "information gain" toward the correct answer to find failing steps.
  - **Closeness 2.** This is close in spirit to the per-rung increments in our ladder decomposition T2. Theirs is an entropy-based diagnostic, not the exact PMI chain rule with surprisal bounds.
- **"Measuring Reasoning Utility in LLMs via Conditional Entropy Reduction", arXiv 2508.20395** (abstract-level only). https://arxiv.org/abs/2508.20395
  - Defines a chain's utility as `I(Y;Z|X)` and estimates per-step entropy reduction over prefixes. **Closeness 1–2.**
- **MITS (Li et al.), arXiv 2510.03632.** https://arxiv.org/abs/2510.03632
  - Uses PMI to score reasoning paths in tree search. **Closeness 1.**
- **Bogdan, Macar, Nanda, Conmy, "Thought Anchors", arXiv 2506.19143.** https://arxiv.org/abs/2506.19143
  - Measures each sentence's counterfactual importance by resampling 100 rollouts with that sentence versus a semantically different one. It argues that forced-answer importance understates the role of steps the model would produce anyway.
  - **Closeness 2.** This is essentially our interventional `P(D|q,h)` versus `P(D|q)` at the sentence level, and it motivates our observational-versus-interventional point (T1d). Cite it as the empirical precedent for "value of a reasoning prefix". It does not give PMI bounds, necessity, or a compute exchange.
- **Setlur et al. (ICLR 2025), "Rewarding Progress" (process advantage verifiers), arXiv 2410.08146.** https://arxiv.org/abs/2410.08146
  - Defines step "progress" as the change in the probability of eventually succeeding under a prover policy.
  - **Closeness 2.** This is a linear-probability analogue of `V(h_l | h_{l−1})`. Cite it for the ladder increments.
- **Math-Shepherd, arXiv 2312.08935.** https://arxiv.org/abs/2312.08935
  - Estimates step value by Monte Carlo rollouts (M/N successes). **Closeness 1.** Our estimator of `P(D|q,h)` is the same procedure.
- **STaR (Zelikman et al., NeurIPS 2022)** https://arxiv.org/abs/2203.14465 and **TRICE (Phan, Hoffman et al., NeurIPS 2023)** https://arxiv.org/abs/2312.02179
  - STaR "rationalizes" by conditioning on the answer. TRICE samples the posterior over rationales given a correct answer.
  - **Closeness 1.** Our necessity `ν = P(h|q,D)` is a posterior over rationales. Cite TRICE for that object.
- **Chen et al. (Anthropic), "Reasoning Models Don't Always Say What They Think", arXiv 2505.05410.** https://arxiv.org/abs/2505.05410
  - Plants hints in prompts and finds the CoT rarely mentions them. **Closeness 1.** It is relevant to A1, prompt versus reasoning-channel placement.

## B. Hints vs. sampling compute; reachability boundary

- **van Adrichem, …, Liang, Hashimoto, "Hinted Scaling Laws", arXiv 2611.02270 (1 Nov 2026).** https://arxiv.org/abs/2611.02270
  - Turns a benchmark into easier versions with a "hint level" H, which can be a fraction of the reference solution, masking, or teacher-logit mixing. Accuracy is smooth in (scale, H). Appendix E.2 treats **pass@k as a hinting method with H = log2 k**. They find one hinted rollout ranks models about as well as five unhinted ones.
  - **Closeness 2–3 for our experimental design.** This is the closest empirical "hints × compute" grid. Their H is not measured in bits, and they give no surprisal bound or exchange slope. Must cite. Our E4 iso-success slope bound is a new theoretical prediction for their kind of grid.
- **Yue et al., "Does RL Really Incentivize Reasoning Capacity in LLMs Beyond the Base Model?", arXiv 2504.13837.** https://arxiv.org/abs/2504.13837
  - Base models match or beat RLVR models at large-k pass@k, so RL mostly reweights paths that are already reachable.
  - **Closeness 1–2.** "Reachable = nonzero mass at budget N" is the same notion as our ε = log2 N_max threshold. Cite it for that operationalisation.
- **NuRL, "Nudging the Boundaries of LLM Reasoning", arXiv 2509.25666 (ICLR 2026).** https://arxiv.org/abs/2509.25666
  - Self-generated abstract hints raise pass@1024 on problems with zero pass rate. Hints that leak the answer hurt.
  - **Closeness 1–2.** Empirical precedent that hints expand the reachable set. Also see Guide (Adaptive Guidance, arXiv 2506.13923, https://arxiv.org/abs/2506.13923) and QuestA (arXiv 2507.13266, https://arxiv.org/abs/2507.13266). These use hints for training, not measurement.
- **Brown et al., "Large Language Monkeys", arXiv 2407.21787.** https://arxiv.org/abs/2407.21787
  - Coverage grows log-linearly with samples over four orders of magnitude, and verification is the bottleneck. **Closeness 1.**
- **Schaeffer et al. (ICML 2025), "How Do Large Language Monkeys Get Their Power (Laws)?", arXiv 2502.17578.** https://arxiv.org/abs/2502.17578
  - Per-problem success decays exponentially in k, and the aggregate power law comes from the distribution of per-problem p.
  - **Closeness 2.** Our `S(D|q)` per item is exactly −log2 of their per-problem p, and our profiles are distributions of it. Cite it.
- **Hu et al. (ICLR 2024), "Predicting Emergent Abilities with Infinite Resolution Evaluation" (PassUntil), arXiv 2310.03262.** https://arxiv.org/abs/2310.03262
  - Estimates very small success rates by sampling until a pass. **Closeness 2 for estimation.** This is prior art for the censored −log p measurements.
- **Chen, Foster et al. (ICLR 2026), "The Coverage Principle", arXiv 2510.15020.** https://arxiv.org/abs/2510.15020
  - Coverage, meaning the probability mass on good responses, predicts best-of-N success better than cross-entropy. **Closeness 1–2.** Theoretical framing of `P(D|q)` as the key quantity.
- **Stroebl, Kapoor, Narayanan (ICLR 2026), "The Limits of Inference Scaling Through Resampling", arXiv 2411.17501.** https://arxiv.org/abs/2411.17501
  - With imperfect verifiers, resampling has a ceiling. **Closeness 1.** This bounds our "perfect verifier" assumption in Corollary 1, so cite it in the limitations.

## C. Estimating small P(D|q): IS / SMC / splitting

- **Wu & Hilton (ICLR 2025), "Estimating the Probabilities of Rare Outputs in Language Models", arXiv 2410.13211.** https://arxiv.org/abs/2410.13211
  - Compares importance sampling with activation extrapolation for target probabilities of 1e-9 to 1e-5. Their IS searches over *inputs*.
  - **Closeness 2.** Cite it as the standard low-probability-estimation reference. We importance-sample over reasoning prefixes instead.
- **Zhao, Brekelmans, Makhzani, Grosse (ICML 2024), "Probabilistic Inference in LMs via Twisted SMC", arXiv 2404.17546.** https://arxiv.org/abs/2404.17546
  - `P(D|q)` is the partition function of `p(z|q)·1[a∈D]`. Twisted SMC gives bidirectional bounds on log Z.
  - **Closeness 2.** This is the principled version of our eq. (3) and ladder splitting. Cite it, and consider adopting its bounds instead of the bespoke estimator.
- **Dorman et al., "Rare Event Analysis of LLMs", arXiv 2602.06791** (https://arxiv.org/abs/2602.06791), and **Parulekar & Liu, "Estimating Rare Events in LMs with Proper Evaluation" (GA-AMLS), arXiv 2607.18454** (https://arxiv.org/abs/2607.18454).
  - Adaptive multilevel splitting for LMs. **Closeness 1–2.** Our "T2 is exactly the splitting product" observation is standard splitting, so we should not claim it as new.

## D. Subgoals, verification, and the additive-vs-multiplicative search cost

- **Korf (1987), "Planning as search: A quantitative approach", Artif. Intell. 33(1):65–88** (abstract-level: https://aitopics.org/doc/classics:FEC2AEA1; dblp https://dblp1.uni-trier.de/rec/journals/ai/Korf87.html).
  - The classical source for subgoals and abstraction reducing search, with subgoal distance as a measure of difficulty. The idea that independent subgoals turn a product of costs into a sum is folklore from this line of work.
  - **Closeness 2. Attribute our "2^{ks} vs k·2^s" to this tradition, not to ourselves.**
- **Wies, Levine, Shashua (ICLR 2023), "Sub-Task Decomposition Enables Learning in Seq2Seq Tasks", arXiv 2204.02892.** https://arxiv.org/abs/2204.02892
  - Intermediate supervision makes otherwise unlearnable tasks (bit-subset parity) learnable in polynomial time. **Closeness 2.** This is the learning-theoretic analogue of our subgoal factorisation; ours concerns inference-time search.
- **Malach (ICML 2024), "Auto-Regressive Next-Token Predictors are Universal Learners", arXiv 2309.06979** (https://arxiv.org/abs/2309.06979), and **Joshi et al. (COLT 2025), "A Theory of Learning with Autoregressive CoT", arXiv 2503.07932** (https://arxiv.org/abs/2503.07932).
  - Theory of CoT length complexity and sample complexity. **Closeness 1.** Cite them as background.
- **Jia, Rakhlin, Xie (ICML 2025), "Do We Need to Verify Step by Step?", arXiv 2502.10581.** https://arxiv.org/abs/2502.10581
  - Under coverage assumptions, outcome supervision is not statistically harder than process supervision, so any gap is algorithmic.
  - **Closeness 1–2.** This is a counterpoint we must address. Our claim is about *search cost*, which is computational, and is compatible with theirs, but say so explicitly.
- **Czechowski et al. (NeurIPS 2021), "Subgoal Search for Complex Reasoning Tasks", arXiv 2108.11204.** https://arxiv.org/abs/2108.11204 **Closeness 1.**
- **Dziri et al. (NeurIPS 2023), "Faith and Fate", arXiv 2305.18654.** https://arxiv.org/abs/2305.18654
  - Errors compound with compositional depth, and success decays roughly exponentially.
  - **Closeness 2 for E1.** Geometric decay in depth is already known. E1's new content has to be the *contrast* between stepwise-verified and outcome-only search, plus measuring depth in bits.
- **Prystawski, Li, Goodman (NeurIPS 2023), "Why think step by step?", arXiv 2304.03843.** https://arxiv.org/abs/2304.03843
  - CoT helps when the training data is locally structured. **Closeness 1.** Relevant to the synthetic-world corpus design.

## E. Scientific novelty, surprise, creativity

- **Zhang & Evans, arXiv 2509.05591** (ref 12). **Closeness 2.** Hint-free surprise only.
- **Shi & Evans (Nat. Commun. 2023), "Surprising combinations of research contents and contexts…"** https://doi.org/10.1038/s41467-023-36741-4
  - Hypergraph surprise of combinations predicts impact. **Closeness 1.** Background for "combinational".
- **Agarwal et al., "AutoDiscovery: Open-ended Scientific Discovery via Bayesian Surprise", arXiv 2507.00310.** https://arxiv.org/abs/2507.00310
  - Uses LLM prior→posterior belief shift as the surprise reward for MCTS. **Closeness 1–2.** It uses LM surprise as an objective, not as a distance measure.
- **Schapiro, …, Griffiths, Evans, "Measuring Combinatorial Creativity in LLMs and Humans" (Kombine), arXiv 2509.21043** (v6 Oct 2026). https://arxiv.org/abs/2509.21043
  - Finds an "abstraction bottleneck": models handle association and analogy but fail to find a shared abstraction for blends. **Closeness 1–2.** Supports our conceptual-gap hypothesis. Cite it.
- **Franceschelli & Musolesi, "On the Creativity of Large Language Models", arXiv 2304.00008.** https://arxiv.org/abs/2304.00008
  - Argues through Boden that LLMs are limited to combinational and exploratory creativity. **Closeness 1.** Cite it alongside Zahavy as a *position* we make measurable.
- **"Beyond Fixed Representations: The Vocabulary and Verifier Gaps in Open-Ended AI", Cao, Yang et al., arXiv 2607.09560** (https://arxiv.org/abs/2607.09560).
  - Position paper arguing that progress needs new primitives that change the search space. **Closeness 1.** Conceptual support for H_new.

## F. Synthetic worlds, controlled depth, new primitives, library learning

- **Ellis et al., "DreamCoder", arXiv 2006.08381 (PLDI 2021).** https://arxiv.org/abs/2006.08381
  - Wake-sleep library learning invents reusable abstractions. **Closeness 1.** The precedent for "a concept = a reusable primitive that compresses many solutions", which grounds our low-rank cross-item signature.
- **Allen-Zhu et al., "Physics of Language Models, Part 2.1" (iGSM), arXiv 2407.20311.** https://arxiv.org/abs/2407.20311
  - Pretrains from scratch on program-generated problems with a controlled number of operations. **Closeness 2 methodologically.** This is the template for our synthetic arm. Cite it, and differentiate by the timestamped corpus, held-out primitives, and hint ladders.
- **Wang et al., "Grokked Transformers are Implicit Reasoners", arXiv 2405.15071.** https://arxiv.org/abs/2405.15071
  - Out-of-distribution composition fails even after grokking. **Closeness 1–2.** Relevant to what from-scratch models can compose.
- **Uzunoglu, …, Khashabi, Nalisnick, "Tracing the Scientific Discovery Capacity of LLMs to Their Training Data", arXiv 2611.03617 (2 Nov 2026).** https://arxiv.org/abs/2611.03617
  - Manipulates training-set "monofact" rates and finds that more monofacts yield more discoveries. Uses materials science and genomics.
  - **Closeness 2.** A recent concurrent link between training data and discovery. Cite it. They do not use hints or a distance measure, as far as the abstract shows.
- **NewtonBench (ICLR 2026), arXiv 2510.07172** (https://arxiv.org/abs/2510.07172) and **LLM-SRBench (ICML 2025), arXiv 2504.10415** (https://arxiv.org/abs/2504.10415).
  - Memorization-resistant law discovery through altered or synthetic laws. **Closeness 1.**
- **DiscoveryWorld (NeurIPS 2024), arXiv 2406.06769** (https://arxiv.org/abs/2406.06769) and **"Can AI Scientists Change Their Minds? Prior–Evidence Conflict in Synthetic Universes", arXiv 2609.36726** (NeurIPS 2026; https://arxiv.org/abs/2609.36726).
  - Simulated discovery environments for agents. **Closeness 1.** Neither trains models from scratch on a dated corpus.

## G. Temporal cutoffs, vintage models, rediscovery

- **ProjectionBench** (ref 5). **Closeness 2–3 for the protocol.** It is already a graded-disclosure "hint ladder" scored by success rate. Our difference: an information-theoretic distance, splitting hints into available versus new, and a compute exchange.
- **MOOSE-Chem** (ref 6) and **ResearchBench (ACL Findings 2026), arXiv 2503.21248** (https://arxiv.org/abs/2503.21248).
  - Decompose discovery into a background plus *inspirations*, report that LLMs retrieve inspirations well, and use post-2024 papers. **Closeness 2.** Our "references → inspirations" ladder rungs come from here, so cite it as the source of the decomposition.
- **Owain Evans, "Vintage Large Language Models" (talk, 2024).** https://owainevans.github.io/talk-transcript.html
  - Proposes training to a cutoff and testing whether the model can reinvent later ideas, including whether it can "fill in the blanks given hints toward these insights".
  - **Closeness 2.** **The idea of hinted rediscovery with vintage models is stated here. Cite it as the origin of the idea; we contribute the measurement theory.**
- **Levine, Duvenaud, Radford, talkie (2026)** (ref 11).
  - Already plots the *surprisal* of post-cutoff NYT events under the 1930 model and poses the 1911 → general relativity question. **Closeness 2.** E7's cutoff discontinuity in surprisal is partly shown there for events.
- **Luo et al. (EMNLP 2026), "A Language Model from 1913: Pretraining on Historical Text" (TypewriterLM), arXiv 2606.02991.** https://arxiv.org/abs/2606.02991
  - A 7B model with a 1913 cutoff. History-trained models grow more surprised by post-cutoff events while a modern baseline stays flat. **Closeness 2.** A second vintage model we could evaluate. It also shows the surprisal discontinuity.
- **He, Lv, Manela, Wu, "Instruction Tuning Chronologically Consistent LMs", arXiv 2510.11677.** https://arxiv.org/abs/2510.11677 **Closeness 1.** Chat versions of the ref-10 models.
- **Jain et al., LiveCodeBench, arXiv 2403.07974.** https://arxiv.org/abs/2403.07974
  - Sharp drops on problems released after a model's cutoff, used as a contamination signal. **Closeness 2 for E7.** A performance discontinuity at the cutoff as a memorization estimate is established. Cite it, and frame E7 as applying this to research claims under true cutoffs.

---

## Novelty threats and positioning

1. **Already known (Pass 2026; Xie et al. 2026): hint value = PMI, and "b bits ⇒ 2^b compute".** Pass (arXiv 2608.16438) defines prompt/hint value as a log-likelihood ratio, includes partial solutions inside the thinking block, and proves 2^Val = the ratio of median token costs. Present T1 and Corollary 1 as building on Pass, not as contributions.
2. **Probably new: the bound `V ≤ S(h|q)` with necessity `ν = P(h|q,D)` as its exact slack.** This is a one-line Bayes identity, but I found no paper that names it or uses its consequence that a hint's value lower-bounds how far the idea was. Pass does not state it and notes value can exceed short-prompt length for fixed strings. Frame it as a simple but useful identity, not a theorem.
3. **Partly known: the ladder chain rule T2.** It is the PMI chain rule and the multilevel-splitting product (AMLS, twisted SMC). Per-step gains already exist (Ton et al.; Setlur's "progress"; Thought Anchors). What is new is using it to split a *discovery's* distance into available, new-concept and residual bits.
4. **Known (Korf; Wies et al.; process-verification literature): subgoal verification makes search additive.** Our contribution is only the measured contrast in E1. Dziri et al. already show geometric decay with depth for outcome-only search, and Jia–Rakhlin–Xie must be addressed.
5. **Closest experimental competitor: Hinted Scaling Laws (Nov 2026).** It already builds (scale × hint-level) grids and treats pass@k as H = log2 k. Our differentiators: hints measured in model bits, the slope ≥ −1 prediction, and the discovery setting.
6. **Idea precedent, not a measurement precedent: hinted rediscovery with vintage models.** The idea appears in Owain Evans's talk and the talkie post. Surprisal discontinuities at the cutoff are shown by talkie and TypewriterLM (events) and LiveCodeBench (code). E7 is new only for research claims under true cutoffs.
7. **Appears new: the measured combinational vs. conceptual-gap taxonomy via `V(H_new | H_avail)`.** Prior work states it as positions (Boden, Zahavy, Franceschelli & Musolesi) or as an abstraction bottleneck (Kombine). Combined with a synthetic world that holds out *primitives*, which iGSM, NewtonBench and DiscoveryWorld do not, this is our strongest claim.
8. **Appears new: the low-rank item × hint value matrix as a label-free detector of conceptual gaps.** No match found. The links to DreamCoder-style library learning and observational-scaling low-rank structure are analogies only.
9. **Estimation should be anchored, not invented.** Cite Wu & Hilton, PassUntil and Twisted SMC. Use SMC bounds on log P(D|q) rather than the bespoke eq. (3).
10. **Suggested positioning: "a measurement framework for discovery distance."** It applies prompt-value information theory (Pass) to verifier-defined discovery events, adds necessity, ladder budgets and the available/new split, and tests them with from-scratch synthetic worlds and true-cutoff models. Lead with E2/E3 (conceptual gaps vs. scale) and the cross-item low-rank signature. Do not lead with the PMI identity or the exchange rate.
