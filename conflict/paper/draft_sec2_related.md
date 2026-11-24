# §2 Related work (draft)

*Entries marked † come from `lit/lit_notes.md`, where venue and content were checked against the papers. Entries marked ‡ are from memory and **must be verified before submission**.*

**Knowledge conflicts and RAG under conflicting evidence.**
- Surveys and benchmarks catalogue inter-context conflict and score it against reference answers or annotated resolutions: Xu et al. 2024†; Cattan et al. 2025†; Wang et al. COLM 2025†; Yuan et al. ACL 2026†; Zhao et al. SIGIR 2026†.
- Closest in spirit are studies of *how* models weigh sources:
  - source-type preference, reversed by repetition (Schuster, Gautam & Markert, ACL 2026†);
  - paraphrased repetition and primacy (Naphade, Findings ACL 2026†);
  - "majority rule" in retrieval-augmented LMs (Jin et al. 2024†);
  - credibility-aware generation (Pan et al. 2024†);
  - what evidence models find convincing (Wan, Wallace & Klein, ACL 2024†).
- None defines a normative answer under an explicit source model.
- "Copies or Sources?" (Gao et al. 2026†) does: it measures copy weight against an exact Bayesian oracle on binary states, so our copy-invariance results replicate its regime.
- We add a *hierarchical* target, corrections, namesakes, the λ-path, and evidence on *real* conflicts.

**Bayesian reasoning benchmarks.**
- Sun, Wang, Hartline & Hullman (2026†) split decision loss into belief loss and action loss against a known posterior, using elicited beliefs.
- Our Pilot 10 is the decision-only analogue. Binary menus recover the posterior without asking for numbers. With the process stated, belief and action losses are both ≈ 0 for a frontier model.
- Related: Bayesian-updating benchmarks without sources (Gupta et al. ACL 2025†; Ma et al. 2025†).

**Granular answers and abstention.**
- Scoring by informativeness with a wrong-answer penalty goes back to hedging classifiers (Deng et al. CVPR 2012†) and hierarchical selective classification (Goren et al. NeurIPS 2024†).
- For LMs:
  - GRANOLA (Yona et al. ACL 2024†);
  - conformal back-off (Mohri & Hashimoto 2024†; Jiang et al. 2025†);
  - selective abstraction (Goren et al. NeurIPS 2026†);
  - granularity adapted to confidence (Ellinger & Groh 2026†), which uses the same date hierarchy and a 0 / G / −1 utility in a *closed-book* setting.
- Kalai et al. (2025†) propose stated confidence thresholds t with penalty t/(1−t). Moon (2026†) finds open models largely ignore them.
- Our hull and non-nesting results show that the *ideal* answer itself need not coarsen monotonically. So "coarsens with λ" is the wrong compliance test; the valid one is "no strict refinement".

**Gold-free evaluation.**
- Consistency checks (Fluri, Paleka & Tramèr, NeurIPS 2023; verified) and arbitrage-based forecaster consistency, which predicts later Brier scores (Paleka et al. 2024†).
- Revealed-preference tests of model rationality (Chen et al. PNAS 2023†; Andrews 2026†, theory only).
- Incoherent probability judgments (Zhu & Griffiths 2024†).
- Our LP gives *quantitative* gold-free regret bounds (Θ-regret) with explicit identification limits, rather than binary violations.

**Long context.**
- Position effects: "lost in the middle" (Liu et al., TACL 12:157–173, 2024; verified).
- Synthetic stress tests beyond single-needle retrieval: RULER (Hsieh et al., COLM 2024; verified: adds multi-hop tracing and aggregation), BABILong (Kuratov et al. 2024‡), NoLiMa (Modarressi et al., ICML 2025; verified: minimal literal overlap), Michelangelo (Vodrahalli et al. 2024‡).
- More recent aggregation-oriented benchmarks (seen only in search snippets; read before citing):
  - OOLONG (arXiv 2511.02817), multi-step aggregation;
  - LooGLE v2 (2510.22548), interdependent scattered evidence;
  - RIKER (2601.08847), cross-document aggregation harder than single-document extraction;
  - **Closest: Ebrahimzadeh & Salili, "Not All Needles Are Found" (arXiv 2601.02023; FAGEN workshop @ ICML 2026; abstract and partial HTML read).**
    - They scatter 10 fact sentences over 20 bins under 9 positional distributions in a literary haystack, over 4 models. They report "distributional collapse" when evidence is dispersed, with Claude-4.5-Haiku the most fragile.
    - This is consistent with our Haiku dose–response.
    - **Differences.** Their context content changes across conditions (a recursive contraction of the haystack), whereas our scattered, clustered and K-region archives have *identical line multisets*. Their gold is a 30-question quiz key; ours is an exact Bayes-optimal answer that requires *combining* 18–28 entries with reliabilities resolved through chains, amendments and withdrawals. We also test scale within a family (Sonnet vs Haiku) on identical prompts.
- Goldman et al. (EMNLP 2024, pp. 16576–16586; verified) argue that difficulty should be characterised by the **dispersion** of the needed information, not by length. They note that tasks that are high on both dispersion and scope are under-represented, and that the axes lack concrete definitions. Our clustered-vs-scattered and K-region manipulations operationalise exactly that axis:
  - identical line multisets;
  - only the placement of dependent facts varies;
  - exact Bayes gold;
  - so dispersion gets a concrete operational definition: the number K of contiguous regions holding the dependent facts.
- Contradictory needles in long contexts: Kurfalı & Östling (EMNLP 2025†).
- To our knowledge, no prior long-context benchmark has exact *decision-theoretic* gold that requires aggregating dozens of dispersed, interdependent facts. ‡ Verify this claim against RULER's multi-hop tracing and BABILong's multi-fact tasks.

**Truth discovery.**
- Bayesian copy detection (Dong, Berti-Equille & Srivastava, PVLDB 2009†) and hierarchical truth discovery (Jung et al. EDBT 2019†) supply the source model behind our target.
- LLMs have been used *as* truth-discovery engines (Kucuk et al. 2026†; Hwang et al. 2024†), but to our knowledge truth-discovery models have not been used to *define* the target an LLM is scored against.
