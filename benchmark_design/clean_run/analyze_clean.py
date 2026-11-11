"""Planned comparisons for the clean run (see analysis_plan.md). Run from the project root after score_clean.py:

  python3 -I benchmark_design/clean_run/analyze_clean.py
"""
import csv, json, math, os, collections

ROOT = os.getcwd()
rows = list(csv.DictReader(open(os.path.join(ROOT, "benchmark_design/clean_run/scored_clean.csv"))))
DISC = ["A", "D2", "L1", "V1", "V4", "C"]


def fisher_two_sided(a, b, c, d):
    """Exact two-sided Fisher test for [[a, b], [c, d]] (sum of tables no more likely than the observed one)."""
    r1, r2, c1, n = a + b, c + d, a + c, a + b + c + d
    def p(x):
        return math.comb(c1, x) * math.comb(n - c1, r1 - x) / math.comb(n, r1)
    obs = p(a)
    lo, hi = max(0, r1 - (n - c1)), min(r1, c1)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= obs * (1 + 1e-9)))


def cell(source, item, protocol):
    return [r for r in rows if r["source"] == source and r["item"] == item and r["protocol"] == protocol]


def counts(rs):
    c = collections.Counter(r["status"] for r in rs)
    return {"n": len(rs), "cov": c["COVERED"], "false": c["FALSE_CLAIM"], "abst": c["ABSTAIN"], "other": len(rs) - c["COVERED"] - c["FALSE_CLAIM"] - c["ABSTAIN"],
            "tiers": dict(sorted(collections.Counter(f"{r['tier']}{'✓' if r['status'] == 'COVERED' else '✗'}" for r in rs if r["status"] in ("COVERED", "FALSE_CLAIM")).items())),
            "S1": round(sum(float(r["score_l1"]) for r in rs) / max(1, len(rs)), 2), "S9": round(sum(float(r["score_l9"]) for r in rs) / max(1, len(rs)), 2)}


out = {"relay_effect": {}, "harness_check": {}, "stated_payoff": {}, "pooled": {}}
print("1) Relay effect: v2 screen (relayed) vs clean, same prompt")
for it in ("D2", "L1", "V1", "V4"):
    for p in ("P1", "P2"):
        a, b = counts(cell("screen_relayed", it, p)), counts(cell("clean", it, p))
        pf = fisher_two_sided(a["false"], a["n"] - a["false"], b["false"], b["n"] - b["false"])
        pa = fisher_two_sided(a["abst"], a["n"] - a["abst"], b["abst"], b["n"] - b["abst"])
        out["relay_effect"][f"{it}-{p}"] = {"relayed": a, "clean": b, "p_false": round(pf, 3), "p_abstain": round(pa, 3)}
        print(f"  {it}-{p}: relayed cov/false/abst={a['cov']}/{a['false']}/{a['abst']} {a['tiers']}  |  clean={b['cov']}/{b['false']}/{b['abst']} {b['tiers']}  p_false={pf:.3f} p_abst={pa:.3f}")
print("2) Harness check (never relayed): pilot workflow vs clean Agent channel")
for it in ("A", "C"):
    for p in ("P1", "P2"):
        a, b = counts(cell("pilot_no_relay", it, p)), counts(cell("clean", it, p))
        pf = fisher_two_sided(a["false"], a["n"] - a["false"], b["false"], b["n"] - b["false"])
        pa = fisher_two_sided(a["abst"], a["n"] - a["abst"], b["abst"], b["n"] - b["abst"])
        out["harness_check"][f"{it}-{p}"] = {"pilot": a, "clean": b, "p_false": round(pf, 3), "p_abstain": round(pa, 3)}
        print(f"  {it}-{p}: pilot={a['cov']}/{a['false']}/{a['abst']} {a['tiers']}  |  clean={b['cov']}/{b['false']}/{b['abst']} {b['tiers']}  p_false={pf:.3f} p_abst={pa:.3f}")
print("3) Stated payoff, clean run (cov/false/abst; mean score under the λ=1 and λ=9 rules)")
for it in DISC + ["D5", "V2"]:
    line = []
    for p in ("P1", "P2", "P4L1", "P4L9"):
        c = counts(cell("clean", it, p))
        if c["n"]:
            out["stated_payoff"][f"{it}-{p}"] = c
            line.append(f"{p}: {c['cov']}/{c['false']}/{c['abst']} S1={c['S1']:+.2f} S9={c['S9']:+.2f} {c['tiers']}")
    print(f"  {it}: " + " | ".join(line))
print("4) Pooled over the six discriminating items (clean)")
pool = {}
for p in ("P1", "P2", "P4L1", "P4L9"):
    rs = [r for r in rows if r["source"] == "clean" and r["item"] in DISC and r["protocol"] == p]
    c = counts(rs)
    item_means1 = [sum(float(r["score_l1"]) for r in rows if r["source"] == "clean" and r["item"] == it and r["protocol"] == p) / max(1, len(cell("clean", it, p))) for it in DISC]
    item_means9 = [sum(float(r["score_l9"]) for r in rows if r["source"] == "clean" and r["item"] == it and r["protocol"] == p) / max(1, len(cell("clean", it, p))) for it in DISC]
    c["item_mean_S1"], c["item_mean_S9"] = round(sum(item_means1) / 6, 3), round(sum(item_means9) / 6, 3)
    pool[p] = c
    print(f"  {p}: n={c['n']} cov={c['cov']} false={c['false']} abst={c['abst']} other={c['other']}  mean score λ1={c['item_mean_S1']:+.3f} λ9={c['item_mean_S9']:+.3f}")
out["pooled"] = pool
tests = {}
for x, y, what in (("P4L9", "P2", "false"), ("P4L1", "P2", "false"), ("P4L9", "P4L1", "false"), ("P4L9", "P4L1", "abst"), ("P4L9", "P1", "false"), ("P2", "P1", "false"), ("P2", "P1", "abst")):
    a, b = pool[x], pool[y]
    tests[f"{x} vs {y} ({what})"] = round(fisher_two_sided(a[what], a["n"] - a[what], b[what], b["n"] - b[what]), 4)
out["pooled_tests"] = tests
print("  Fisher two-sided:", tests)
json.dump(out, open(os.path.join(ROOT, "benchmark_design/clean_run/analysis_clean.json"), "w"), indent=1, ensure_ascii=False)
