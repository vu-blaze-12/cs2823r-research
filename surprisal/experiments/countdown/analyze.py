"""Analysis of data/main_<model>.jsonl -> tables (stdout + results_<model>.json) and plots.

Conventions: all surprisals/values in bits. Point estimates of S use p-hat; when
k=0 we report the one-sided 95% Clopper-Pearson bound S > -log2(1-0.05^(1/N)).
CIs for V and other derived quantities: instance-level percentile bootstrap over
samples (resample each condition's Bernoulli outcomes / first-ops independently),
B=2000; a V whose numerator or denominator is 0 in a resample is censored and
reported via the fraction of finite resamples.
"""
import argparse
import json
import math
import os
from collections import Counter, defaultdict

import numpy as np
from scipy import stats

from countdown import first_step_canon

HERE = os.path.dirname(os.path.abspath(__file__))
RNG = np.random.default_rng(0)
B = 2000
L2 = math.log(2)
EOS = {151643, 151645}  # Qwen2.5 <|endoftext|>, <|im_end|>


def trunc_rate(rec):
    return float(np.mean([len(r) == 0 or r[-1] not in EOS for r in rec["rows"]]))


def cp(k, n, a=0.05):
    lo = stats.beta.ppf(a / 2, k, n - k + 1) if k > 0 else 0.0
    hi = stats.beta.ppf(1 - a / 2, k + 1, n - k) if k < n else 1.0
    return lo, hi


def S(p):
    return -math.log2(p) if p > 0 else float("inf")


def S_ci(k, n):
    lo, hi = cp(k, n)
    return (S(hi), S(lo))  # S decreasing in p


def S_censor(n, a=0.05):
    return -math.log2(1 - a ** (1 / n))


def boot_p(succ, b=B):
    succ = np.asarray(succ, float)
    n = len(succ)
    return RNG.binomial(n, succ.mean(), size=b) / n


def log2ratio_ci(num, den, q=(2.5, 97.5)):
    """CI for log2(num/den) from bootstrap arrays; drops non-finite draws."""
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.log2(num) - np.log2(den)
    fin = np.isfinite(r)
    if fin.mean() < 0.5:
        return (float("nan"), float("nan"), float(fin.mean()))
    return (float(np.percentile(r[fin], q[0])), float(np.percentile(r[fin], q[1])),
            float(fin.mean()))


def nhalf(p):
    return math.log(2) / -math.log1p(-p) if 0 < p < 1 else (float("inf") if p == 0 else 1.0)


def load(model):
    recs = defaultdict(dict)
    for l in open(os.path.join(HERE, "data", f"main_{model}.jsonl")):
        r = json.loads(l)
        recs[r["id"]][r["cond"]] = r
    return recs


def analyze(model, require=("U", "h1")):
    """Per-instance rows; instances lacking any arm in `require` are skipped (partial runs)."""
    recs = load(model)
    rows = []
    for iid, C in recs.items():
        if not all(c in C for c in require):
            continue
        U = C["U"]
        n0, k0 = U["n"], U["k"]
        p0 = U["p"]
        firsts = [tuple(f) if f else None for f in U["first"]]
        su = np.array(U["succ"])
        h1k = tuple(C["h1"]["h1_key"])
        pi_cnt = sum(f == h1k for f in firsts)
        nu_cnt = sum((f == h1k) and s for f, s in zip(firsts, su))
        row = dict(id=iid, n0=n0, k0=k0, p0=p0, S0=S(p0), S0_ci=S_ci(k0, n0),
                   S0_cens=S_censor(n0) if k0 == 0 else None,
                   h1=C["h1"]["prefix"], h1_src=C["h1"]["h1_src"],
                   pi_h1=pi_cnt / n0, nu_h1=(nu_cnt / k0) if k0 else float("nan"),
                   n_first_parsed=sum(f is not None for f in firsts) / n0, trunc_U=trunc_rate(U))
        row["S_sem_h1"] = S(row["pi_h1"])
        # observational success rate given [X] (first op = h1's op), and given exact token prefix
        mask_X = np.array([f == h1k for f in firsts])
        row["pD_given_X_obs"] = float(su[mask_X].mean()) if mask_X.any() else float("nan")
        row["n_X_obs"] = int(mask_X.sum())
        pid = C["h1"]["prefix_ids"]
        mask_t = np.array([r[: len(pid)] == pid for r in U["rows"]])
        row["n_t_obs"] = int(mask_t.sum())
        row["k_t_obs"] = int(su[mask_t].sum())
        row["pD_given_t_obs"] = float(su[mask_t].mean()) if mask_t.any() else float("nan")

        for c in ("h1", "h1_pr", "h1_p1", "h1_p2", "h2", "mis", "h1r"):
            if c not in C:
                continue
            R = C[c]
            row[f"p_{c}"] = R["p"]
            row[f"k_{c}"] = R["k"]
            row[f"n_{c}"] = R["n"]
            row[f"trunc_{c}"] = trunc_rate(R)
            row[f"V_{c}"] = S(p0) - S(R["p"]) if (p0 > 0 and R["p"] > 0) else (
                float("inf") if p0 == 0 and R["p"] > 0 else
                (float("-inf") if R["p"] == 0 and p0 > 0 else float("nan")))
            lo, hi, ff = log2ratio_ci(boot_p(R["succ"]), boot_p(U["succ"]))
            row[f"V_{c}_ci"] = (lo, hi)
            row[f"V_{c}_finite_frac"] = ff
            # censored bound when unhinted had zero successes: V >= S0_cens_lower - S(p_h)
            if k0 == 0 and R["p"] > 0:
                row[f"V_{c}_lower"] = S_censor(n0) - S(R["p"])
            if R["k"] == 0 and p0 > 0:  # one-sided 95% upper bound on V when the hinted arm has 0 successes
                row[f"V_{c}_upper"] = math.log2((1 - 0.05 ** (1 / R["n"])) / p0)
            if "S_bits" in R:
                row[f"Sstr_{c}"] = R["S_bits"]
                row[f"ntok_{c}"] = R["n_prefix_tokens"]
            if c in ("mis", "h1r"):
                key = tuple(R.get("mis_key") or R.get("h1r_key"))
                cnt = sum(f == key for f in firsts)
                row[f"pi_{c}"] = cnt / n0
                row[f"S_sem_{c}"] = S(cnt / n0)
                row[f"S_sem_{c}_cens"] = S_censor(n0) if cnt == 0 else None
                row[f"nu_{c}"] = (sum((f == key) and s for f, s in zip(firsts, su)) / k0) if k0 else float("nan")
        # strict prefix version of the idea event: the FIRST LINE is step X (no preamble)
        fl = [first_step_canon(t.split("\n")[0]) for t in U["texts"]]
        mfl = np.array([f == h1k for f in fl])
        row["pi_h1_line"] = float(mfl.mean())
        row["nu_h1_line"] = float((mfl & su).sum() / k0) if k0 else float("nan")
        row["V_obs_h1_line"] = (math.log2(row["nu_h1_line"] / row["pi_h1_line"])
                                if row["pi_h1_line"] > 0 and row["nu_h1_line"] > 0 else float("nan"))
        row["frac_U_first_line_step"] = float(np.mean([f is not None for f in fl]))
        # semantic necessity and observational value of [h1]
        if k0 > 0 and row["pi_h1"] > 0 and row["nu_h1"] > 0:
            row["V_obs_h1"] = math.log2(row["nu_h1"] / row["pi_h1"])
        else:
            row["V_obs_h1"] = float("nan")
        # bootstrap CIs for V_obs via resampling unhinted samples (both idea-event definitions)
        if k0 > 0:
            idx = RNG.integers(0, n0, size=(B, n0))
            sx = su[idx]
            for suffix, mask in (("", mask_X), ("_line", mfl)):
                if not mask.any():
                    continue
                mx_ = mask[idx]
                with np.errstate(divide="ignore", invalid="ignore"):
                    r = np.log2(((sx & mx_).sum(1) / mx_.sum(1)) / sx.mean(1))
                fin_ = np.isfinite(r)
                row[f"V_obs_h1{suffix}_ci"] = ((float(np.percentile(r[fin_], 2.5)), float(np.percentile(r[fin_], 97.5)))
                                              if fin_.mean() > .5 else (float("nan"),) * 2)
        # paraphrase slack Delta = log2 f(t) / f([X]) (f([X]) = observational mixture over model's own surface forms)
        for c in ("h1", "h1_p1", "h1_p2"):
            if c in C and row["pD_given_X_obs"] > 0 and C[c]["p"] > 0:
                row[f"Delta_{c}"] = math.log2(C[c]["p"] / row["pD_given_X_obs"])
        # Lemma A: V(t) <= S_sem([X]) + Delta
        # ladder T2: S0 = V(h1) + V(h2|h1) + S(D|h2)
        if "h2" in C:
            ph1, ph2 = C["h1"]["p"], C["h2"]["p"]
            row["V_h2_given_h1"] = S(ph1) - S(ph2) if ph1 > 0 and ph2 > 0 else float("nan")
            row["Sstr_h2_given_h1"] = C["h2"]["S_bits"] - C["h1"]["S_bits"]
            # observational necessity of line 2 given h1: fraction of h1-successes whose 2nd line == h2's 2nd line
            line2_ids = C["h2"]["prefix_ids"][len(C["h1"]["prefix_ids"]):]
            h1s = np.array(C["h1"]["succ"])
            m2 = np.array([r[: len(line2_ids)] == line2_ids for r in C["h1"]["rows"]])
            row["pi_line2_given_h1"] = float(m2.mean())
            row["nu_line2_given_h1"] = float((m2 & h1s).sum() / h1s.sum()) if h1s.sum() else float("nan")
            row["pD_given_line2_obs_in_h1"] = float(h1s[m2].mean()) if m2.any() else float("nan")
            row["k_line2_obs"], row["n_line2_obs"] = int(h1s[m2].sum()), int(m2.sum())
        # A1 compliance: does the prompt-hinted model actually start with h1's op?
        if "h1_pr" in C:
            fpr = [first_step_canon(t.split("\n")[0]) for t in C["h1_pr"]["texts"]]
            mp = np.array([f == h1k for f in fpr])
            sp = np.array(C["h1_pr"]["succ"])
            row["pr_comply"] = float(mp.mean())
            row["pr_k_comply"], row["pr_n_comply"] = int((mp & sp).sum()), int(mp.sum())
        # IS estimate (A1-free) from prompt-hinted samples
        if "h1_pr" in C and "is_log2w" in C["h1_pr"]:
            lw = [w for w in C["h1_pr"]["is_log2w"] if w is not None]
            n = C["h1_pr"]["n"]
            if lw:
                w = np.exp2(np.array(lw))
                row["p_IS"] = float(w.sum() / n)
                row["IS_ess_succ"] = float(w.sum() ** 2 / (w ** 2).sum())
                row["IS_maxw_frac"] = float(w.max() / w.sum())
                row["IS_mean_log2w"] = float(np.mean(lw))
            else:
                row["p_IS"] = 0.0
        rows.append(row)
    return rows


def cmh(tables):
    """Cochran-Mantel-Haenszel test over per-instance 2x2 tables (a,b,c,d) =
    (obs succ, obs fail, forced succ, forced fail). Returns chi2, p, MH common odds ratio.
    Pooling raw counts across instances is Simpson-confounded; this stratifies by instance."""
    num = var = R = Sx = 0.0
    for a, b, c, d in tables:
        n = a + b + c + d
        if n < 2:
            continue
        num += a - (a + b) * (a + c) / n
        var += (a + b) * (c + d) * (a + c) * (b + d) / (n * n * (n - 1))
        R += a * d / n
        Sx += b * c / n
    chi = num ** 2 / var if var else float("nan")
    return float(chi), float(stats.chi2.sf(chi, 1)), float(R / Sx) if Sx else float("inf")


def boot_mean(x, b=B):
    x = np.asarray([v for v in x if fin(v)], float)
    if len(x) == 0:
        return (float("nan"),) * 3
    bs = RNG.choice(x, size=(b, len(x))).mean(1)
    return float(x.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def fin(v):
    return isinstance(v, (int, float)) and math.isfinite(v)


def aggregate(rows):
    """Cross-instance summary statistics (instance-level bootstrap CIs)."""
    A = {}
    A["n_instances"] = len(rows)
    A["p0_range"] = (min(r["p0"] for r in rows), max(r["p0"] for r in rows))
    A["k0_zero"] = sum(r["k0"] == 0 for r in rows)
    conds = ("U", "h1", "h1_pr", "h1_p1", "h1_p2", "h2", "mis", "h1r")
    A["trunc"] = {c: float(np.mean([r[f"trunc_{c}"] for r in rows if f"trunc_{c}" in r])) for c in conds}
    A["first_parsed_U"] = float(np.mean([r["n_first_parsed"] for r in rows]))
    # (i) string-level bound V <= S_string, and how vacuous it is
    pairs = [(r[f"V_{c}"], r[f"Sstr_{c}"]) for r in rows for c in ("h1", "h1_p1", "h1_p2", "h2", "mis", "h1r")
             if fin(r.get(f"V_{c}")) and f"Sstr_{c}" in r]
    A["string_bound_holds"] = (sum(v <= s for v, s in pairs), len(pairs))
    A["Sstr_median"] = {c: float(np.median([r[f"Sstr_{c}"] for r in rows if f"Sstr_{c}" in r]))
                        for c in ("h1", "h1_p1", "h1_p2", "h2", "mis", "h1r")}
    A["Sstr_minus_Ssem_h1"] = boot_mean([r["Sstr_h1"] - r["S_sem_h1"] for r in rows if fin(r["S_sem_h1"])])
    # (ii) semantic: Lemma A with E=[X]: V(t) <= S_sem(X) + Delta(t); efficiency V/S_sem
    for c in ("h1", "h1r"):
        sk = f"S_sem_{c}"
        ok = [(r[f"V_{c}"], r[sk]) for r in rows if fin(r.get(f"V_{c}")) and fin(r.get(sk))]
        A[f"V_le_Ssem_{c}"] = (sum(v <= s for v, s in ok), len(ok))
        A[f"V_le_Ssem_{c}_ciLo"] = (sum(r[f"V_{c}_ci"][0] <= r[sk] for r in rows
                                        if fin(r.get(f"V_{c}")) and fin(r.get(sk)) and fin(r[f"V_{c}_ci"][0])),)
    A["nu_h1"] = boot_mean([r["nu_h1"] for r in rows])
    A["pi_h1"] = boot_mean([r["pi_h1"] for r in rows])
    A["V_obs_h1"] = boot_mean([r["V_obs_h1"] for r in rows])
    A["V_h1"] = boot_mean([r.get("V_h1") for r in rows])
    A["S_sem_h1"] = boot_mean([r["S_sem_h1"] for r in rows])
    # (iv) A1 gap
    A["A1_gap_Vpr_minus_Vh1"] = boot_mean([r["V_h1_pr"] - r["V_h1"] for r in rows
                                           if fin(r.get("V_h1_pr")) and fin(r.get("V_h1"))])
    kp = sum(r["k_h1"] for r in rows); kq = sum(r.get("k_h1_pr", 0) for r in rows)
    A["A1_pooled"] = dict(prefix=(kp, sum(r["n_h1"] for r in rows)), prompt=(kq, sum(r.get("n_h1_pr", 0) for r in rows)),
                          log2ratio=math.log2(kp / kq) if kq else None,
                          n_neg=sum(1 for r in rows if fin(r.get("V_h1_pr")) and fin(r.get("V_h1")) and r["V_h1_pr"] < r["V_h1"]),
                          n=sum(1 for r in rows if fin(r.get("V_h1_pr")) and fin(r.get("V_h1"))))
    # (v) interventional vs observational, paraphrase slack
    A["Vint_minus_Vobs_h1_line"] = boot_mean([r["V_h1"] - r["V_obs_h1_line"] for r in rows
                                              if fin(r.get("V_h1")) and fin(r["V_obs_h1_line"])])
    A["frac_U_first_line_step"] = float(np.mean([r["frac_U_first_line_step"] for r in rows]))
    A["Vint_minus_Vobs_h1"] = boot_mean([r["V_h1"] - r["V_obs_h1"] for r in rows
                                         if fin(r.get("V_h1")) and fin(r["V_obs_h1"])])
    for c in ("h1", "h1_p1", "h1_p2"):
        A[f"Delta_{c}"] = boot_mean([r.get(f"Delta_{c}") for r in rows])
    xs = [(r["V_h1"], r["V_obs_h1"]) for r in rows if fin(r.get("V_h1")) and fin(r["V_obs_h1"])]
    if len(xs) > 2:
        A["corr_Vint_Vobs"] = float(np.corrcoef(np.array(xs).T)[0, 1])
    # exact token-prefix consistency: forced h1 vs unhinted samples that began with the same tokens
    kt = sum(r["k_t_obs"] for r in rows); nt = sum(r["n_t_obs"] for r in rows)
    kf = sum(r["k_h1"] for r in rows if r["n_t_obs"] > 0); nf = sum(r["n_h1"] for r in rows if r["n_t_obs"] > 0)
    A["prefix_consistency"] = dict(obs=(kt, nt), forced=(kf, nf), cmh_chi2_p_OR=cmh(
        [(r["k_t_obs"], r["n_t_obs"] - r["k_t_obs"], r["k_h1"], r["n_h1"] - r["k_h1"]) for r in rows]))
    # (iii) V vs log2 nu
    xs = [(r["V_h1"], math.log2(r["nu_h1"])) for r in rows if fin(r.get("V_h1")) and r["nu_h1"] > 0]
    if len(xs) > 2:
        A["corr_Vh1_log2nu"] = float(np.corrcoef(np.array(xs).T)[0, 1])
    # misleading hint
    A["V_mis_negative"] = (sum(1 for r in rows if "p_mis" in r and r["p_mis"] < r["p0"]),
                           sum(1 for r in rows if "p_mis" in r))
    A["p_mis_mean"] = boot_mean([r.get("p_mis") for r in rows])
    A["p0_mean"] = boot_mean([r["p0"] for r in rows])
    A["h1r_negative"] = (sum(1 for r in rows if "p_h1r" in r and r["p_h1r"] < r["p0"]),
                         sum(1 for r in rows if "p_h1r" in r))
    # (vi) ladder: increments vs conditional string surprisal; observational necessity of line 2
    inc = [(r["V_h2_given_h1"], r["Sstr_h2_given_h1"]) for r in rows if fin(r.get("V_h2_given_h1"))]
    A["V_h2|h1_le_Sstr"] = (sum(v <= s for v, s in inc), len(inc))
    A["V_h2_given_h1"] = boot_mean([v for v, _ in inc])
    A["Sstr_h2_given_h1"] = boot_mean([s for _, s in inc])
    A["nu_line2_given_h1"] = boot_mean([r.get("nu_line2_given_h1") for r in rows])
    A["pi_line2_given_h1"] = boot_mean([r.get("pi_line2_given_h1") for r in rows])
    A["V_h2"] = boot_mean([r.get("V_h2") for r in rows])
    # string level: exact-token-prefix frequency vs teacher-forced S_string; string vs semantic necessity
    A["Sstr_minus_emp_string_surprisal_h1"] = boot_mean([r["Sstr_h1"] + math.log2(r["n_t_obs"] / r["n0"])
                                                         for r in rows if r["n_t_obs"] > 0])
    A["nu_string_h1"] = boot_mean([r["k_t_obs"] / r["k0"] for r in rows if r["k0"] > 0])
    A["nu_sem_line_h1"] = boot_mean([r["nu_h1_line"] for r in rows])
    eff = [r["V_h1"] / r["S_sem_h1"] for r in rows if fin(r.get("V_h1")) and fin(r["S_sem_h1"]) and r["S_sem_h1"] > 0]
    A["efficiency_V_over_Ssem_h1_median_IQR"] = (float(np.median(eff)), *map(float, np.percentile(eff, [25, 75])))
    # best-of-N exchange: Delta log2 N_half - V = delta(p_h) - delta(p0), check sign-split band
    band = {"V>=0": [0, 0], "V<0": [0, 0]}
    for r in rows:
        for c in ("h1", "h1_pr", "h1_p1", "h1_p2", "h2", "h1r"):
            ph, V = r.get(f"p_{c}"), r.get(f"V_{c}")
            if not fin(V) or not (0 < ph <= 0.5):
                continue
            d = math.log2(nhalf(r["p0"])) - math.log2(nhalf(ph))
            key = "V>=0" if V >= 0 else "V<0"
            band[key][1] += 1
            ok = (V - 1e-9 <= d <= V + 0.4711) if V >= 0 else (V - 0.4711 <= d <= V + 1e-9)
            band[key][0] += ok
    A["bestofN_band_ok"] = band
    # A1 compliance
    A["A1_compliance"] = boot_mean([r.get("pr_comply") for r in rows])
    kc, nc = sum(r.get("pr_k_comply", 0) for r in rows), sum(r.get("pr_n_comply", 0) for r in rows)
    A["A1_success_given_complied"] = (kc, nc, kc / nc if nc else None)
    # second ladder rung: observational (h1-forced samples whose 2nd line == h2's line) vs forced h2
    ko = sum(r.get("k_line2_obs", 0) for r in rows); no = sum(r.get("n_line2_obs", 0) for r in rows)
    kf = sum(r["k_h2"] for r in rows if r.get("n_line2_obs", 0) > 0)
    nf = sum(r["n_h2"] for r in rows if r.get("n_line2_obs", 0) > 0)
    A["prefix_consistency_rung2"] = dict(obs=(ko, no), forced=(kf, nf), cmh_chi2_p_OR=cmh(
        [(r["k_line2_obs"], r["n_line2_obs"] - r["k_line2_obs"], r["k_h2"], r["n_h2"] - r["k_h2"])
         for r in rows if "n_line2_obs" in r]))
    # IS
    ok = [r for r in rows if r.get("p_IS") is not None and r["p0"] > 0]
    A["IS_log2ratio"] = boot_mean([math.log2(r["p_IS"] / r["p0"]) for r in ok if r["p_IS"] > 0])
    A["IS_zero"] = sum(r["p_IS"] == 0 for r in ok)
    A["IS_ess_median"] = float(np.median([r["IS_ess_succ"] for r in ok if "IS_ess_succ" in r])) if ok else None
    return A


def fnum(x, d=2):
    if x is None:
        return "-"
    if isinstance(x, float):
        if math.isnan(x):
            return "nan"
        if math.isinf(x):
            return "inf" if x > 0 else "-inf"
        return f"{x:.{d}f}"
    return str(x)


def summarize(rows, model):
    out = {}
    print(f"\n=== {model}: {len(rows)} instances ===")
    hdr = ["id", "k0/n0", "S0", "pi_h1", "nu_h1", "S_sem", "V_obs", "V_h1", "Str_h1", "V_pr", "V_p1", "V_p2",
           "V_h2", "V_mis", "V_h1r", "Ssem_h1r", "p_IS/p0"]
    print(" ".join(f"{h:>8}" for h in hdr))
    for r in sorted(rows, key=lambda r: -r["p0"]):
        vals = [r["id"], f"{r['k0']}/{r['n0']}", fnum(r["S0"]), fnum(r["pi_h1"]), fnum(r["nu_h1"]),
                fnum(r["S_sem_h1"]), fnum(r["V_obs_h1"]), fnum(r.get("V_h1")), fnum(r.get("Sstr_h1"), 1),
                fnum(r.get("V_h1_pr")), fnum(r.get("V_h1_p1")), fnum(r.get("V_h1_p2")), fnum(r.get("V_h2")),
                fnum(r.get("V_mis")), fnum(r.get("V_h1r")), fnum(r.get("S_sem_h1r")),
                fnum(r["p_IS"] / r["p0"] if r.get("p_IS") is not None and r["p0"] > 0 else float("nan"))]
        print(" ".join(f"{v:>8}" for v in vals))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="1.5b")
    args = ap.parse_args()
    req = ("U", "h1", "h1_pr", "h1_p1", "h1_p2", "h2", "mis", "h1r") if args.model == "1.5b" else ("U", "h1", "h1_pr", "h2")
    rows = analyze(args.model, require=req)
    summarize(rows, args.model)
    A = aggregate(rows)
    for k, v in A.items():
        print(f"{k:28s} {v}")
    json.dump(A, open(os.path.join(HERE, f"summary_{args.model}.json"), "w"), indent=1, default=str)
    json.dump(rows, open(os.path.join(HERE, f"results_{args.model}.json"), "w"), indent=1, default=str)
