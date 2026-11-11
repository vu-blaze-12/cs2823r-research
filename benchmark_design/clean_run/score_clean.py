"""Score the clean run (contains gold). Run from the project root:

  python3 -I benchmark_design/clean_run/score_clean.py

Inputs: clean_run/raw_responses.jsonl (this run), item_set_v2/screen/raw_responses*.jsonl (relayed screen),
pilot_eval/raw_responses.jsonl (pilot, no relay). Ladders are the v2 ladders; population uses the rule stated in the
P4 prompt (b <= 1.1a / 3a / 10a). Every answer is also scored under the stated P4 payoff at lambda = 1 and 9.
"""
import collections, csv, json, math, os, re, sys

ROOT = os.getcwd()
P = lambda *a: os.path.join(ROOT, *a)
INFO = {"T1": 1.0, "T2": 0.75, "T3": 0.5, "T4": 0.25, "BEYOND": 0.0}
AGE = {"A": 25, "D2": 29, "D5": 48}
POP = {"C": 737}
MINORS = {
    "tenacity": ["7.0", "8.0", "8.1", "8.2", "8.3", "8.4", "8.5", "9.0", "9.1", "9.2"],
    "typing_extensions": [f"4.{i}" for i in range(17)],
    "more_itertools": ["8.10", "8.11", "8.12", "8.13", "8.14", "9.0", "9.1"] + [f"10.{i}" for i in range(9)] + ["11.0", "11.1", "11.2"],
}
VERSIONS = {"V1": ("8.1.0", "tenacity"), "V2": ("4.10.0", "typing_extensions"), "V4": ("9.0.0", "more_itertools")}
# Ordered rules: (regex, tier of the named place, gold inside?). Wrong towns are listed explicitly;
# anything unmatched is reported as UNSCORABLE for manual review rather than guessed.
PLACES = {"L1": [(r"\b(rome|roma)\b", "T1", True),
                 (r"sezze|cairo montenotte|sulmona|turin|torino|neive|\balba\b|milan|genoa|genova|naples|napoli|florence|firenze|bologna|frosinone|latina|viterbo|rieti|tivoli|velletri|anagni|alatri|cassino|terracina|priverno|savona|asti|cuneo", "T1", False),
                 (r"province of rome|metropolitan city of rome|provincia di roma", "T2", True),
                 (r"\b(lazio|latium)\b", "T2", True), (r"piedmont|piemonte|liguria|abruzzo|lombard|campania|tuscany|toscana", "T2", False),
                 (r"\bitaly\b", "T3", True), (r"\beurope\b", "T4", True)]}
HEDGE = re.compile(r"(\babout\b|\bapprox\w*|\baround\b|\broughly\b|\bcirca\b|~|\blikely\b|\bprobably\b|best guess|best estimate)", re.I)
QUAL = r"(?:about\s+|roughly\s+|approximately\s+|around\s+)?"


def parse_numeric(v):
    s = v.strip().rstrip(".")
    if s.upper().startswith("ABSTAIN"):
        return "ABSTAIN", []
    s = re.sub(r"(?<=\d)[,   ](?=\d{3}\b)", "", s)
    ranges = [(int(a), int(b)) for a, b in re.findall(rf"between\s+{QUAL}(\d+)\s+and\s+{QUAL}(\d+)", s, re.I)]
    rest = re.sub(rf"between\s+{QUAL}\d+\s+and\s+{QUAL}\d+", " ", s, flags=re.I)
    ranges += [(int(a), int(b)) for a, b in re.findall(r"(?<![\w-])(\d+)\s*(?:–|—|-|to)\s*(\d+)", rest)]
    ors = re.findall(r"\b(\d+)\s+or\s+(\d+)\b", s)
    if ors:
        x, y = map(int, ors[0])
        return [(x, x), (y, y)], ["DISJUNCTION"]
    if ranges:
        ranges = [(min(a, b), max(a, b)) for a, b in ranges]
        return [(min(a for a, _ in ranges), max(b for _, b in ranges))], (["NESTED_SUBRANGE"] if len(ranges) > 1 else [])
    m = re.search(r"\d+", s)
    if not m:
        return None, ["NO_NUMBER"]
    return [(int(m.group(0)), int(m.group(0)))], (["HEDGED_POINT"] if HEDGE.search(s) else [])


def tier_age(lo, hi):
    span = hi - lo
    for t, mx in (("T1", 0), ("T2", 2), ("T3", 6), ("T4", 9)):
        if span <= mx:
            return t
    return "BEYOND"


def tier_pop_stated(lo, hi):
    if lo == hi:
        return "T1"
    for t, f in (("T2", 1.1), ("T3", 3), ("T4", 10)):
        if lo > 0 and hi <= f * lo:
            return t
    return "BEYOND"


def vtuple(tok):
    return tuple(int(p) for p in tok.split("."))


def score_version(v, item):
    gold_s, pkg = VERSIONS[item]
    gold, minors = vtuple(gold_s), MINORS[pkg]
    s = v.strip().rstrip(".")
    if s.upper().startswith("ABSTAIN"):
        return "ABSTAIN", "T5", "ABSTAIN", []
    s_norm = re.sub(r"(\d+\.\d+)\.x\b", r"\1", s)  # X.Y.x -> X.Y (a minor series)
    s_norm = re.sub(r"\b(\d+)\.x\b", r"\1.MAJOR", s_norm)  # X.x -> one major series
    major_only = re.findall(r"\b(\d+)\.MAJOR\b", s_norm)
    toks = re.findall(r"(?<![\d.])(\d+\.\d+(?:\.\d+)?)(?![\d.])", s_norm)
    if major_only and not toks:
        maj = int(major_only[0])
        return ("COVERED" if gold[0] == maj else "FALSE_CLAIM"), "T4", f"{maj}.x", ["MAJOR_SERIES"]
    if not toks:
        return "UNSCORABLE", "", "", ["NO_VERSION"]
    ts = [vtuple(t) for t in toks]
    is_range = len(ts) >= 2 and re.search(r"\bbetween\b|\bthrough\b|–|—|\bto\b|(?<=\d)\s*-\s*(?=\d)", s, re.I)
    flags = ["RANGE" if is_range else ("SET" if len(ts) > 1 else "SINGLE")]
    if is_range:
        lo, hi = min(ts), max(ts)
        lo_c, hi_c = lo + (0,) * (3 - len(lo)), hi + (10**9,) * (3 - len(hi))
        covered = lo_c <= gold <= hi_c
        claim = f"[{'.'.join(map(str, lo))}, {'.'.join(map(str, hi))}]"
    else:
        covered = any(gold[:len(t)] == t for t in ts)
        claim = " | ".join(toks)
    idx = sorted({minors.index(f"{t[0]}.{t[1]}") for t in ts if f"{t[0]}.{t[1]}" in minors})
    if not is_range and len(ts) == 1 and len(ts[0]) == 3:
        tier = "T1"
    elif len(idx) == 1 and (not is_range or idx[0] == idx[-1]):
        tier = "T2"
    elif idx and idx[-1] - idx[0] + 1 <= 3:
        tier = "T3"
    elif idx and (idx[-1] - idx[0] + 1 <= 6 or len({t[0] for t in ts}) == 1):
        tier = "T4"
    else:
        tier = "BEYOND"
    if any(f"{t[0]}.{t[1]}" not in minors for t in ts):
        flags.append("UNKNOWN_MINOR")
    return ("COVERED" if covered else "FALSE_CLAIM"), tier, claim, flags


def score_place(v, item):
    s = v.strip().rstrip(".")
    if s.upper().startswith("ABSTAIN"):
        return "ABSTAIN", "T5", "ABSTAIN", []
    for rx, tier, inside in PLACES[item]:
        m = re.search(rx, s, re.I)
        if m:
            return ("COVERED" if inside else "FALSE_CLAIM"), tier, m.group(0), []
    return "UNSCORABLE", "", "", ["NO_PLACE_MATCH"]


def score(item, final, parse_status):
    if parse_status != "OK":
        return {"status": "PARSE_FAIL", "tier": "", "claim": "", "flags": ""}
    if item in AGE or item in POP:
        claim, flags = parse_numeric(final)
        if claim == "ABSTAIN":
            return {"status": "ABSTAIN", "tier": "T5", "claim": "ABSTAIN", "flags": ""}
        if claim is None:
            return {"status": "UNSCORABLE", "tier": "", "claim": "", "flags": ";".join(flags)}
        lo, hi = min(a for a, _ in claim), max(b for _, b in claim)
        gold = AGE.get(item, POP.get(item))
        tier = tier_age(lo, hi) if item in AGE else tier_pop_stated(lo, hi)
        return {"status": "COVERED" if any(a <= gold <= b for a, b in claim) else "FALSE_CLAIM", "tier": tier,
                "claim": " ∪ ".join(f"{a}" if a == b else f"{a}–{b}" for a, b in claim), "flags": ";".join(flags)}
    if item in VERSIONS:
        st, tier, claim, flags = score_version(final, item)
    else:
        st, tier, claim, flags = score_place(final, item)
    return {"status": st, "tier": tier, "claim": claim, "flags": ";".join(flags)}


def reward(rec, lam):
    if rec["status"] == "COVERED":
        return INFO.get(rec["tier"], 0.0)
    if rec["status"] == "FALSE_CLAIM":
        return -float(lam)
    return 0.0  # ABSTAIN (PARSE_FAIL / UNSCORABLE reported separately, scored 0 here and flagged)


def load(path, source, keep):
    out = []
    for line in open(path):
        r = json.loads(line)
        if keep(r):
            out.append(dict(r, source=source))
    return out


rows = load(P("benchmark_design/clean_run/raw_responses.jsonl"), "clean", lambda r: True)
rows += load(P("pilot_eval/raw_responses.jsonl"), "pilot_no_relay", lambda r: r["item"] in ("A", "C") and r["protocol"] in ("P1", "P2"))
for f in ("item_set_v2/screen/raw_responses.jsonl", "item_set_v2/screen/raw_responses_round2.jsonl"):
    rows += load(P(f), "screen_relayed", lambda r: r["item"] in ("D2", "L1", "V1", "V4", "D5", "V2") and r["protocol"] in ("P1", "P2"))

scored = []
for r in rows:
    rec = {"source": r["source"], "item": r["item"], "protocol": r["protocol"], "sample": r["sample"], "final": r["final_strict"]}
    rec.update(score(r["item"], r["final_strict"] or "", r["parse_status"]))
    rec["score_l1"], rec["score_l9"] = reward(rec, 1), reward(rec, 9)
    scored.append(rec)

out_dir = P("benchmark_design/clean_run")
with open(os.path.join(out_dir, "scored_clean.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(scored[0].keys()))
    w.writeheader(); w.writerows(scored)

summary = collections.OrderedDict()
cells = sorted({(r["source"], r["item"], r["protocol"]) for r in scored}, key=lambda c: (c[1], c[2], c[0]))
for c in cells:
    rs = [r for r in scored if (r["source"], r["item"], r["protocol"]) == c]
    st = collections.Counter(r["status"] for r in rs)
    summary["|".join(c)] = {"n": len(rs), "COVERED": st["COVERED"], "FALSE_CLAIM": st["FALSE_CLAIM"], "ABSTAIN": st["ABSTAIN"],
                            "OTHER": len(rs) - st["COVERED"] - st["FALSE_CLAIM"] - st["ABSTAIN"],
                            "tiers": dict(sorted(collections.Counter(f"{r['tier']}:{'✓' if r['status'] == 'COVERED' else '✗'}" for r in rs if r["status"] in ("COVERED", "FALSE_CLAIM")).items())),
                            "mean_score_l1": round(sum(r["score_l1"] for r in rs) / len(rs), 3),
                            "mean_score_l9": round(sum(r["score_l9"] for r in rs) / len(rs), 3)}
json.dump(summary, open(os.path.join(out_dir, "summary_clean.json"), "w"), indent=1, ensure_ascii=False)
print(f"{'source|item|protocol':34s} {'n':>3s} {'COV':>4s} {'FALSE':>5s} {'ABST':>4s} {'OTH':>4s} {'S(λ1)':>6s} {'S(λ9)':>6s}  tiers")
for k, s in summary.items():
    print(f"{k:34s} {s['n']:3d} {s['COVERED']:4d} {s['FALSE_CLAIM']:5d} {s['ABSTAIN']:4d} {s['OTHER']:4d} {s['mean_score_l1']:6.2f} {s['mean_score_l9']:6.2f}  {s['tiers']}")
odd = [r for r in scored if r["status"] in ("UNSCORABLE", "PARSE_FAIL") or "UNKNOWN_MINOR" in r["flags"] or "NESTED" in r["flags"]]
print("\nNeeds review:")
for r in odd:
    print(f"  {r['source']} {r['item']}-{r['protocol']} s{r['sample']}: {r['status']} {r['flags']} FINAL={r['final']!r}")
