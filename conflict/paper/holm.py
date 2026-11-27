"""Holm correction over all pre-registered confirmatory tests (p-values copied from PLAN.md / analysis*.json files).
Upper bounds ('p < x') are entered at the bound. CI-only tests (Pilot 6, Tier 4, Pilot 11b, 13 and 14 slopes) are omitted."""
import numpy as np
T = [  # (experiment, test, p, source)
 ("Pilot 2", "declared copies move answer (vs none)", 1.0, "pilot2/analysis.json"),
 ("Pilot 2", "citing copies move answer (vs none)", 1.0, "pilot2/analysis.json"),
 ("Pilot 2", "copies vs independent papers", 0.0009, "pilot2/analysis.json"),
 ("Pilot 3", "complexity vs regret (Spearman)", 0.2231, "pilot3/analysis.json"),
 ("Pilot 5", "distractor text: long < short", 0.5, "pilot5/PLAN.md"),
 ("Pilot 5", "distractor text: long < short (Haiku)", 1.0, "pilot5/compare.json"),
 ("Pilot 4", "log-odds additivity (Spearman)", 1e-6, "pilot4/analysis.json"),
 ("Pilot 7", "side-taking: accepted vs deprecated", 0.0226, "pilot7/analysis.json"),
 ("Pilot 7", "back-off at lambda = 4 (McNemar)", 1e-6, "pilot7/analysis.json"),
 ("Pilot 8", "revealed trust ~ editor record", 0.017, "pilot8/PLAN.md"),
 ("Pilot 8", "pairwise agreement", 0.077, "pilot8/PLAN.md"),
 ("Pilot 9", "rule > model accuracy", 0.72, "pilot9/PLAN.md"),
 ("Pilot 9", "model agrees with rule", 0.15, "pilot9/PLAN.md"),
 ("Pilot 10", "revealed ~ exact posterior (Spearman)", 1e-6, "pilot10/PLAN.md"),
 ("Pilot 10", "revealed vs verbal bin hits", 0.5, "pilot10/PLAN.md"),
 ("Pilot 10", "revealed signed bias", 0.66, "pilot10/PLAN.md"),
 ("Pilot 10", "verbal signed bias", 1.0, "pilot10/PLAN.md"),
 ("Pilot 10", "verbal more precise than revealed (Wilcoxon)", 9.54e-7, "pilot10/PLAN.md"),
 ("Pilot 11", "discrimination, revealed", 0.0005, "pilot11/PLAN.md"),
 ("Pilot 11", "discrimination, verbal", 0.010, "pilot11/PLAN.md"),
 ("Pilot 11", "said vs done (bin sign test)", 0.0501, "pilot11/PLAN.md"),
 ("Pilot 11", "Brier revealed vs verbal", 0.27, "pilot11/PLAN.md"),
 ("Pilot 11b", "discrimination, verbal (Haiku)", 0.002, "pilot11/PLAN.md"),
 ("Pilot 11b", "discrimination, verbal (Opus)", 1e-5, "pilot11/PLAN.md"),
 ("Authority", "authority files side with editors > 50 percent", 9.7e-5, "natural/authority/PLAN.md"),
 ("Pilot 12", "Brier improves (Sonnet)", 0.002, "pilot12/PLAN.md"),
 ("Pilot 12", "Brier improves (Opus)", 0.008, "pilot12/PLAN.md"),
 ("Pilot 12", "uses track record (Sonnet)", 1e-4, "pilot12/PLAN.md"),
 ("Pilot 12", "uses track record (Opus)", 1e-4, "pilot12/PLAN.md"),
 ("Pilot 14", "unstated vs stated error (Sonnet)", 7.85e-15, "pilot14/PLAN.md"),
 ("Pilot 14", "unstated vs stated error (Opus)", 2.12e-14, "pilot14/PLAN.md"),
 ("Pilot 14", "real names vs generic error (Sonnet)", 0.050, "pilot14/PLAN.md"),
 ("Pilot 14", "real names vs generic error (Opus)", 0.091, "pilot14/PLAN.md"),
 ("Tier 1", "long < short (Haiku)", 0.9453, "longctx/analysis_haiku.json"),
 ("Tier 2", "long < short (Haiku)", 0.8555, "longctx/analysis2_haiku.json"),
 ("Tier 2", "Tier 2 < Tier 1 (Haiku)", 0.66, "longctx/PLAN2.md"),
 ("Tier 3", "long < short (Haiku)", 0.021, "longctx/PLAN3.md"),
 ("Tier 3", "Tier 3 < Tier 2 (Haiku)", 0.0009, "longctx/PLAN3.md"),
 ("Tier 3c", "scattered < clustered (Haiku)", 0.035, "longctx/PLAN3c.md"),
 ("Tier 4b", "K <= 8 vs K >= 16 (Haiku)", 0.10, "longctx/PLAN4.md"),
 ("Tier 5", "long < short (Sonnet)", 0.9102, "longctx/PLAN5.md"),
 ("Tier 5", "scattered < clustered (Sonnet)", 0.1094, "longctx/PLAN5.md"),
 ("Tier 5", "Haiku < Sonnet, long", 0.0064, "longctx/PLAN5.md"),
 ("Tier 6", "scattered < short (Sonnet)", 0.5, "longctx/PLAN6.md"),
 ("Tier 6", "scattered < clustered (Sonnet)", 0.7256, "longctx/PLAN6.md"),
 ("Tier 6", "scattered < short (Haiku)", 0.3633, "longctx/PLAN6.md"),
 ("Tier 6", "scattered < clustered (Haiku)", 0.1445, "longctx/PLAN6.md"),
 ("Tier 6b", "Opus > Sonnet, short", 0.0156, "longctx/PLAN6.md"),
 ("Tier 8", "replication: scattered < clustered (Haiku)", 0.05388, "longctx/PLAN8.md"),
 ("Pilot 15", "slope > 1, plain (Sonnet)", 0.093, "pilot15/PLAN.md"),
 ("Pilot 15", "fixed-k recal., plain (Sonnet)", 0.4933, "pilot15/PLAN.md"),
 ("Pilot 15", "slope > 1, track (Sonnet)", 0.3885, "pilot15/PLAN.md"),
 ("Pilot 15", "fixed-k recal., track (Sonnet)", 0.9223, "pilot15/PLAN.md"),
 ("Pilot 15", "slope > 1, plain (Opus)", 0.0015, "pilot15/PLAN.md"),
 ("Pilot 15", "fixed-k recal., plain (Opus)", 0.0563, "pilot15/PLAN.md"),
 ("Pilot 15", "slope > 1, track (Opus)", 0.07375, "pilot15/PLAN.md"),
 ("Pilot 15", "fixed-k recal., track (Opus)", 0.7028, "pilot15/PLAN.md"),
 ("Pilot 16", "editor question: slope > 1 (Sonnet)", 0.249, "pilot16/PLAN.md"),
 ("Pilot 16", "editor - truth question slope (Sonnet)", 0.0235, "pilot16/PLAN.md"),
 ("Pilot 16", "editor question: slope > 1 (Opus)", 0.00025, "pilot16/PLAN.md"),
 ("Pilot 16", "editor - truth question slope (Opus)", 0.2365, "pilot16/PLAN.md"),
 ("Pilot 16h", "editor question: slope > 1 (Haiku addendum)", 0.22175, "pilot16/PLAN.md#haiku-addendum"),
 ("Pilot 17", "revealed slope > grid-calibrated null (Opus)", 0.01675, "pilot17/PLAN.md"),
 ("Pilot 17", "said vs done bin sign test (Opus)", 0.5515, "pilot17/PLAN.md"),
 ("Pilot 18", "feedback reduces slope (Opus)", 0.00025, "pilot18/PLAN.md"),
 ("Pilot 18", "feedback improves log loss (Opus)", 0.2166, "pilot18/PLAN.md"),
 ("Pilot 18", "scoring rule reduces slope (Opus)", 0.3252, "pilot18/PLAN.md"),
 ("Pilot 18", "scoring rule improves log loss (Opus)", 0.2021, "pilot18/PLAN.md"),
 ("Pilot 19", "Opus slope > 1 (fresh persons)", 0.01, "pilot19/PLAN.md"),
 ("Pilot 19", "Opus - Sonnet slope", 0.163, "pilot19/PLAN.md"),
 ("Pilot 19", "Opus - Haiku slope", 0.0265, "pilot19/PLAN.md"),
 ("Pilot 19", "Opus - Sonnet accuracy-confidence gap", 0.5975, "pilot19/PLAN.md"),
 ("Pilot 19r", "P16-fitted stretch lowers Opus log loss on P19", 0.7439, "pilot19/RECAL_PLAN.md"),
 ("Pilot 23", "mean-of-4-samples slope > 1 (Opus)", 0.00625, "pilot23/analysis.json"),
 ("Pilot 23", "test-retest mean pairwise r > 0.5 (Opus)", 0.00025, "pilot23/analysis.json"),
 ("Pilot 24", "anonymised > named slope (Opus)", 0.023, "pilot24/analysis.json"),
 ("Pilot 24", "anonymised mean slope > 1 (Opus)", 0.00025, "pilot24/analysis.json"),
 ("Pilot 25", "anonymised > named slope (Sonnet)", 0.0155, "pilot25/analysis.json"),
 ("Pilot 25", "anonymised slope > 1 (Sonnet)", 0.00125, "pilot25/analysis.json"),
 ("Pilot 26", "invented name > named slope (Opus)", 0.0352, "pilot26/analysis.json"),
 ("Pilot 26", "invented-name slope > 1 (Opus)", 0.00025, "pilot26/analysis.json"),
 ("Pilot 27", "swapped real name > named slope (Opus)", 0.2042, "pilot27/analysis.json"),
 ("Pilot 27", "invented > swapped real name slope (Opus)", 0.0617, "pilot27/analysis.json"),
 ("Pilot 28", "clean channel: Opus named slope > 1", 0.0055, "pilot28/analysis.json"),
 ("Pilot 28", "clean: invented > named slope (Opus)", 0.0158, "pilot28/analysis.json"),
 ("Pilot 28", "clean: invented > named slope (Sonnet)", 0.0318, "pilot28/analysis.json"),
 ("Pilot 29", "pseudonym note restores slope (Opus)", 0.5865, "pilot29/analysis.json"),
 ("Pilot 29", "note arm > named slope (Opus)", 0.008, "pilot29/analysis.json"),
 ("Pilot 30", "clean: Sonnet ideal > best heuristic (P22 items)", 0.005665, "pilot30/analysis.json"),
 ("Pilot 30", "clean: Opus editor slope > 1 (P16 persons)", 0.00025, "pilot30/analysis.json"),
 ("Pilot 31", "clean: revealed slope > grid null (Opus bets)", 0.0035, "pilot31/analysis_opus.json"),
 ("Pilot 31", "clean: said vs done (Opus)", 0.1263, "pilot31/analysis_opus.json"),
 ("Pilot 32", "clean: feedback reduces slope (Opus)", 0.0032, "pilot32/analysis_opus.json"),
 ("Pilot 32", "clean: feedback improves log loss (Opus)", 0.032, "pilot32/analysis_opus.json"),
 ("Pilot 32", "clean: score reduces slope (Opus)", 0.8525, "pilot32/analysis_opus.json"),
 ("Pilot 32", "clean: score improves log loss (Opus)", 0.0597, "pilot32/analysis_opus.json"),
 ("Pilot 33", "clean: menus show closed-world bias (Sonnet)", 8.121e-07, "pilot33/analysis_sonnet.json"),
 ("Pilot 33", "clean: menus show closed-world bias (Opus)", 1.164e-10, "pilot33/analysis_opus.json"),
 ("Pilot 33", "clean: said vs done offset (Sonnet)", 5.648e-06, "pilot33/analysis_sonnet.json"),
 ("Pilot 33", "clean: said vs done offset (Opus)", 0.1153, "pilot33/analysis_opus.json"),
 ("Pilot 34", "clean: invented > named slope (Haiku)", 0.0382, "pilot34/analysis.json"),
 ("Pilot 35", "clean: invented > named slope, unscreened persons (Opus)", 0.5713, "pilot35/analysis.json"),
 ("Pilot 36", "clean: invented > named slope, fresh screened persons (Opus)", 0.0073, "pilot36/analysis.json"),
 ("Pilot 36", "clean: invented > named slope, P35 persons unknown closed-book (Opus)", 0.4745, "pilot36/analysis.json"),
 ("Pilot 37", "clean: Opus ideal > best heuristic, tool use = failure (P22 items)", 1.118e-05, "pilot37/analysis.json"),
 ("Pilot 37", "clean: Opus ideal > best heuristic, tool-free answers (P22 items)", 1.49e-08, "pilot37/analysis.json"),
 ("Pilot 38", "clean: Opus editor slope > 1, non-typo conflicts (171)", 0.00025, "pilot38/analysis.json"),
 ("Pilot 38", "clean: Opus editor slope > 1, non-typo, not known closed-book (139)", 0.00025, "pilot38/analysis.json"),
 ("Pilot 39", "clean: recalibrated-belief answers beat Opus's own granular answers", 0.00025, "pilot39/analysis.json"),
 ("Pilot 17c", "decision cost of compression in bets (pre-specified on collected data)", 0.43, "pilot17/COST_PLAN.md"),
 ("Pilot 40", "clean: stated-belief answers beat own granular answers (Opus, P19 persons)", 0.0003, "pilot40/analysis_opus.json"),
 ("Pilot 40", "clean: stated-belief answers beat own granular answers (Sonnet, P19 persons)", 0.0035, "pilot40/analysis_sonnet.json"),
 ("Pilot 41", "clean: stated-belief answers beat own answers, matched (editor) target (Opus)", 0.3443, "pilot41/analysis.json"),
 ("Pilot 41", "clean: editor-targeted answers beat true-year-targeted answers (Opus)", 0.007, "pilot41/analysis.json"),
 ("Pilot 42", "clean: stated-belief answers beat own answers, matched (editor) target (Sonnet)", 0.0022, "pilot42/analysis.json"),
 ("Pilot 42", "clean: editor-targeted answers beat true-year-targeted answers (Sonnet)", 0.7758, "pilot42/analysis.json"),
 ("Pilot 20", "anonymized: Opus slope > 1", 0.00025, "pilot20/PLAN.md"),
 ("Pilot 20", "Opus hit rate: original vs anonymized", 0.8238, "pilot20/PLAN.md"),
 ("Pilot 20", "year swap memory index (Opus)", 0.04035, "pilot20/PLAN.md"),
 ("Pilot 20", "year swap memory index (Sonnet)", 0.07481, "pilot20/PLAN.md"),
 ("Pilot 21", "menus show closed-world bias (Sonnet)", 5.588e-8, "pilot21/PLAN.md"),
 ("Pilot 21", "said vs done offset (Sonnet)", 0.0004883, "pilot21/PLAN.md"),
 ("Pilot 21", "menus show closed-world bias (Opus)", 2.328e-10, "pilot21/PLAN.md"),
 ("Pilot 21", "said vs done offset (Opus)", 0.03088, "pilot21/PLAN.md"),
 ("Pilot 22", "pivotal items: Haiku > best heuristic", 0.1856, "pilot22/PLAN.md"),
 ("Pilot 22", "pivotal items: Sonnet > best heuristic", 0.0001941, "pilot22/PLAN.md"),
 ("Pilot 22", "pivotal items: Opus > best heuristic", 0.3854, "pilot22/PLAN.md"),
 ("Pilot 22", "Sonnet think > fast", 0.03918, "pilot22/PLAN.md"),
]
p = np.array([t[2] for t in T]); m = len(p); order = np.argsort(p)
adj = np.empty(m); run = 0
for rank, i in enumerate(order):
    run = max(run, min(1, (m - rank) * p[i])); adj[i] = run
def holm(ps):
    ps = np.asarray(ps); o = np.argsort(ps); out = np.empty(len(ps)); r = 0
    for k, i in enumerate(o):
        r = max(r, min(1, (len(ps) - k) * ps[i])); out[i] = r
    return out
fam = {}
for i, t in enumerate(T):
    key = t[3]; fam.setdefault(key, []).append(i)          # family = one pre-registration file
adj_s = np.empty(m)
for key, idx in fam.items():
    for i, a in zip(idx, holm(p[idx])): adj_s[i] = a
from decimal import Decimal, ROUND_HALF_UP
_r3 = lambda x: str(Decimal(repr(float(x))).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))  # half-up, as in the text
fmt = lambda x: "$<10^{-4}$" if x < 1e-4 else ("$<.001$" if x < 1e-3 else _r3(x).lstrip("0") if x < 1 else "1")
CHECK, END = "$\\checkmark$", " \\\\"
rows = [t[0] + " & " + t[1] + " & " + (fmt(t[2]) if t[2] > 1e-6 else "$<10^{-6}$") + " & " + fmt(b) + " & " + fmt(a) + " & " + (CHECK if a < .05 else ("($\\checkmark$)" if b < .05 else "")) + END for t, a, b in zip(T, adj, adj_s)]
CAP = ("All " + str(m) + " pre-registered (or, for Pilot 19r, pre-specified on collected data) confirmatory tests that report a $p$-value, with Holm-adjusted $p$-values (family-wise $\\alpha = .05$), corrected within each pre-registration file and across all tests. $\\checkmark$: survives both; ($\\checkmark$): survives per study only. "
       "Upper bounds are entered at the bound; CI-only tests (Pilot 6, Tier 4, Pilot 11b, 13 and 14 slopes) are omitted. Pilots 15--27 ran in the exposed channel (\\S\\ref{sec:protocol}).")
HEAD = "\\toprule\nExperiment & Test & $p$ & Holm (per study) & Holm (all " + str(m) + ") & sig.\\\\\n\\midrule\n"
tex = ("{\\scriptsize\n\\begin{longtable}{@{}llrrrc@{}}\n\\caption{" + CAP + "}\\label{tab:holm}\\\\\n" + HEAD + "\\endfirsthead\n" + HEAD + "\\endhead\n\\bottomrule\n\\endfoot\n"
       + "\n".join(rows) + "\n\\end{longtable}\n}\n")
open("latex/holm_table.tex", "w").write(tex)
print(m, "tests; Holm-significant:", [(t[0], t[1]) for t, a in zip(T, adj) if a < .05])
print("not surviving (raw p < .05):", [(t[0], t[1], t[2], round(a, 3)) for t, a in zip(T, adj) if t[2] < .05 and a >= .05])
print("per-study Holm significant:", sum(adj_s < .05), "| all-tests Holm significant:", sum(adj < .05))
print("raw p<.05 failing per-study Holm:", [(t[0], t[1]) for t, b in zip(T, adj_s) if t[2] < .05 and b >= .05])
