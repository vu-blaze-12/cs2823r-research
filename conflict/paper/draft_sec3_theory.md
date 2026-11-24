# §3 Granular answers under conflicting evidence: target, geometry, and revealed beliefs

*(Draft. Proofs are short and verified numerically in `theory/checks/`.)*

## 3.1 Setup

**Answers and score.**
- Let Ω be a finite set of leaf answers, e.g. birth years. Let H be a laminar family of subsets of Ω containing Ω: any two nodes are nested or disjoint. Example: years ⊂ decades ⊂ centuries ⊂ Ω.
- A response is a node S ∈ H, and S = Ω means abstention.
- A reference prior q with full support defines informativeness I(S) = −log₂ Q(S) / H(q).
- At penalty λ ≥ 0, a response scores I(S) if the truth lies in S, −λ if not, and 0 for Ω.

**The ideal answer.** Given documents D with posterior P = P(· | D), write p_N = P(N). The expected score of N is

  ES_λ(N) = p_N·I(N) + λ(p_N − 1).    (1)

The *ideal answer* S*_λ is the argmax set of (1) over the allowed nodes A ⊆ H.

Every result below uses only the fact that (1) is **affine in λ and linear in P**.

## 3.2 Geometry of the target

**Proposition 1 (hull path).**
- Map each node to the point (p_N, u_N) with u_N = p_N·I(N).
- As λ increases from 0, S*_λ visits the vertices of the upper concave envelope of these points in order of increasing p.
- It switches at the negative slopes of the hull edges.
- Consequently p(S*_λ) is non-decreasing and I(S*_λ) is non-increasing.

*Proof.* S*_λ maximizes ⟨(λ, 1), (p, u)⟩ over a finite set. ∎

**Proposition 2 (no nesting).** The path need not be a chain: S*_λ′ can be disjoint from S*_λ for λ′ > λ.
- *Example.* Years 1600–2009, uniform q, posterior 0.4 on 1957 and 0.06 on each year of the 1960s.
- S*_λ is 1957 for λ < 0.15, the 1960s for λ ∈ (0.15, 0.34), and the century after that (Figure 1).

**Proposition 3 (no strict refinement).** If one full-support belief makes N optimal at λ and M optimal at λ′ > λ, then M ⊊ N is impossible.
- *Proof.* Optimality at both λ gives (λ′ − λ)(p_M − p_N) ≥ 0. With M ⊊ N this forces p_M = p_N, and then I(M) > I(N) makes M strictly better at λ. ∎
- This is the correct, gold-free form of "answers coarsen as the penalty grows".

**Proposition 4 (restricted questions).** Let S*_λ(A) be the ideal answer when only the nodes in A are allowed.
- If S*_λ ∈ A, then S*_λ(A) = S*_λ.
- The converse fails. With the posterior of Proposition 2 at λ = 0, "when?" is answered 1957 but "which decade?" the 1960s.
- So "level coherence", the requirement that the decade answer contain the year answer, is violated by the Bayes-optimal reasoner. Only the restriction property in the first bullet is a valid check.

**Proposition 5 (the annotator standard is an order-of-limits corner).**
- Setup:
  - sources are ordered in reliability tiers;
  - tier-t sources are reliable with probability 1 − δ^{w_t};
  - the weights are lexicographic: w_t > Σ_{s>t} n_s w_s;
  - every error likelihood is bounded below.
- As δ → 0, the posterior concentrates on the leaves that lexicographically minimize the vector of tier-wise violation counts.
- This set is the union over globally lexicographically maximal consistent subsets Σ of ∩_{i∈Σ} C_i (lexicographic entailment; Benferhat et al. 1993).
- Its cover N_L satisfies lim_{λ→∞} lim_{δ→0} S*_λ = N_L, while lim_{δ→0} lim_{λ→∞} S*_λ = Ω. The limits do not commute.

## 3.3 Revealed beliefs and Θ-regret

**Batteries.**
- A *battery* poses the same documents as K decision problems (λ_k, A_k), for example a λ grid × {"when?", "which decade?"}, and records the model's answers S_k.
- Because (1) is linear in P, the statement "some belief makes every answer optimal" is an LP feasibility problem.

**Definition (Θ-regret).** For a set Θ of admissible beliefs,

  R_Θ = min_{P∈Θ} (1/K) Σ_k [ max_{N∈A_k} ES_{λ_k}(N; P) − ES_{λ_k}(S_k; P) ].

**Proposition 6 (nested gold-free bounds).**
- If Θ₁ ⊆ Θ₂, then R_{Θ₁} ≥ R_{Θ₂}.
- Three choices of Θ, from narrowest to widest:
  - Θ = {P_true} gives the true regret;
  - Θ = {P_r : r ∈ [0,1]ⁿ}, the generative family with free reliabilities, gives the *charitable regret*;
  - Θ = Δ(Ω) gives the *incoherence* ε*, which needs neither gold nor a model and is an LP.
- Regret therefore splits into three non-negative terms: credibility misjudgment, aggregation error and incoherence.

**Proposition 7 (identification limits).**
- **(a) Overconfidence ≡ credulity.** With uniform q and prior-drawn errors, the tempered posterior P_r^T equals P_{r′} exactly, where each source's likelihood ratio is raised to the power T. No battery separates over-sharpened beliefs from inflated reliabilities.
- **(b) λ-blindness ≡ certainty.** A constant answer N across λ is rationalized by p_N = 1. It is detectable only if Θ caps plausible certainty.

**Proposition 8 (binary-menu elicitation).**
- On the menu {N, Ω}, a coherent reasoner answers N exactly when λ ≤ λ*_N = p_N·I(N)/(1 − p_N).
- The switch point therefore reveals p_N.
- Any reversal (abstain at λ, answer at λ′ > λ) is incoherent under every belief.

**Remark (choice noise mimics compression).**
- Suppose each threshold is answered by an independent sample with logit noise τ. Then the threshold-count estimator of p_N is biased toward the centre of the grid: its slope on the true p is 0.97, 0.90 and 0.74 at τ = 0.1, 0.2 and 0.4.
- A pooled-τ logit MLE removes most of the bias.
- **τ is identified from non-monotone patterns.** Noise large enough to make a near-certain belief look like p ≈ 0.85–0.9 would make ≥ 27% of λ-sweeps non-monotone. Empirically, Sonnet produces ≤ 1/30 non-monotone sweeps on unstated-process items (Pilot 4) and 0/21 with the process stated (Pilot 10).
- So revealed compression in §5.3 cannot be noise. Proposition 7(a) still applies, so it may be either a credence or a reliability judgement, but it is not a decision artefact.

## 3.4 What this changes for benchmark design
These follow from Propositions 2–4 and 6; the audit details are in Appendix A.
- **Check the right properties.** Replace "coarsening" checks by Proposition 3, and level coherence by the restriction property.
- **Replace robust-gold filtering with Θ-regret.** In simulation the filter keeps 0–2% of items whose ideal answer depends on λ, against 74–95% of the others.
- **Copy invariance.** Use it only for deterministic copies (c = 1). For c < 1 a copy is partial evidence, and a dose–response design is informative.
