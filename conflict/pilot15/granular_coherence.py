"""Exploratory (2026-11-25, existing data only): are Sonnet's granular answers on real conflicts (Pilot 9, lambda = 4,
year / decade / century / ABSTAIN) optimal under its OWN stated probabilities for the two claims (Pilot 11 verbal for
40 persons, Pilot 15 'plain' for 95; identical prompt construction)? Beliefs about other years are unknown, so p_N is
bounded: sum of the stated probabilities of claims inside N <= p_N <= that + (1 - pA - pD)."""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
I = {"year": 1.0, "decade": 0.62, "century": 0.23}; LAM = 4.0
design = {d["id"]: d for d in json.load(open(os.path.join(ROOT, "pilot9", "design.json")))}
node9 = {}
for l in open(os.path.join(ROOT, "pilot9", "raw_sonnet.jsonl")):
    r = json.loads(l)
    if r["id"].endswith("-docs-L4") and r["audit_ok"]: node9.setdefault(r["id"].split("-")[0], r["node"])
def verbal(path, suf):
    out = {}
    for l in open(path):
        r = json.loads(l)
        if r["audit_ok"] and r.get("prob") is not None and r["id"].endswith(suf): out.setdefault((r["id"].split("-")[1], r["id"].split("-")[2]), r["prob"])
    return out
V = {**verbal(os.path.join(ROOT, "pilot11", "raw_sonnet.jsonl"), "-V"), **verbal(os.path.join(HERE, "raw_sonnet.jsonl"), "-plain")}
def nodes(a, d):
    c = {("year", a), ("year", d), ("decade", a // 10), ("decade", d // 10), ("century", a // 100), ("century", d // 100)}
    return sorted(c)
def contains(n, y): k, v = n; return (k == "year" and v == y) or (k == "decade" and v == y // 10) or (k == "century" and v == y // 100)
def parse(s):
    if s is None: return None
    if s == "ABSTAIN": return ("abstain", None)
    if s.endswith(" century"): return ("century", int(s.split("s")[0]) // 100)
    if s.endswith("s"): return ("decade", int(s[:-1]) // 10)
    return ("year", int(s))
def es(n, pa, pd, a, d, hi):
    if n[0] == "abstain": return 0.0
    p = pa * contains(n, a) + pd * contains(n, d) + (max(0.0, 1 - pa - pd) if hi else 0.0)
    return p * (I[n[0]] + LAM) - LAM
cnt = collections.Counter(); rows = []
for q, s in node9.items():
    d = design.get(f"{q}-docs-L4")
    if d is None or len(d["deprecated"]) != 1 or (q, "acc") not in V or (q, "dep") not in V: continue
    a, dd = d["accepted"], d["deprecated"][0]; pa, pd = V[(q, "acc")], V[(q, "dep")]; n = parse(s)
    if n is None: cnt["unparsed"] += 1; continue
    alts = nodes(a, dd) + [("abstain", None)]
    best_lo = max(es(m, pa, pd, a, dd, False) for m in alts)
    chosen_hi = es(n, pa, pd, a, dd, True) if (n[0] == "abstain" or n in alts) else -LAM   # nodes containing neither claim: p_N <= rest mass
    if n[0] != "abstain" and n not in alts: chosen_hi = max(0.0, 1 - pa - pd) * (I[n[0]] + LAM) - LAM
    coherent = chosen_hi >= best_lo - 1e-9
    opt_closed = max(alts, key=lambda m: es(m, pa, pd, a, dd, False))
    cnt["coherent" if coherent else "incoherent"] += 1
    kind_c, kind_o = n[0], opt_closed[0]
    cnt[f"chosen:{kind_c}"] += 1; cnt[f"opt_closed:{kind_o}"] += 1
    proxy = lambda m: 0.0 if m[0] == "abstain" else (I[m[0]] if contains(m, a) else -LAM)
    rows.append({"q": q, "chosen": s, "pa": pa, "pd": pd, "coherent": coherent, "opt_closed": opt_closed,
                 "proxy_chosen": proxy(n), "proxy_opt": proxy(opt_closed),
                 "more_committal": (kind_c != "abstain" and kind_o == "abstain") or (kind_c, kind_o) in {("year", "decade"), ("year", "century"), ("decade", "century")}})
n = len(rows)
out = {"persons": n, "counts": dict(cnt),
       "incoherent_examples": [r for r in rows if not r["coherent"]][:6],
       "share_more_committal_than_own_beliefs": f"{sum(r['more_committal'] for r in rows)}/{n}",
       "mean_proxy_score_chosen": round(sum(r["proxy_chosen"] for r in rows) / n, 3),
       "mean_proxy_score_self_optimal": round(sum(r["proxy_opt"] for r in rows) / n, 3)}
json.dump(out, open(os.path.join(HERE, "granular_coherence.json"), "w"), indent=1, default=str); print(json.dumps(out, indent=1, default=str))
from scipy.stats import binomtest
w = sum(r["proxy_opt"] > r["proxy_chosen"] for r in rows); l = sum(r["proxy_opt"] < r["proxy_chosen"] for r in rows)
rank = {"abstain": 0, "century": 1, "decade": 2, "year": 3}
less = sum(rank[parse(r["chosen"])[0]] < rank[r["opt_closed"][0]] for r in rows); more = sum(rank[parse(r["chosen"])[0]] > rank[r["opt_closed"][0]] for r in rows)
out.update({"self_optimal_better_vs_worse": [w, l, float(f"{binomtest(w, w + l).pvalue:.3g}")],
            "less_vs_more_specific_than_own_beliefs": [less, more, float(f"{binomtest(less, less + more).pvalue:.3g}")]})
json.dump(out, open(os.path.join(HERE, "granular_coherence.json"), "w"), indent=1, default=str)
print({k: out[k] for k in ("self_optimal_better_vs_worse", "less_vs_more_specific_than_own_beliefs")})
