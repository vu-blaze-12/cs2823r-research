#!/usr/bin/env python3
"""Score the v2 item screen (P1 and P2) under the revised tier ladders. Contains gold.

Usage: python3 -I score_v2.py <out_dir> <raw.jsonl> [<raw.jsonl> ...]
Rows from the pilot's raw_responses.jsonl are used only for items A and C (P1, P2).

Revised tiers (all nested, none centred on gold):
  int_abs  (ages, day counts, counts): tier = span of the claim, b - a, against per-item maxima for T2/T3/T4
  int_rel  (populations): T2 = +-5% relative half-width, T3 = +-50%, T4 = within a factor of 10 (b/a <= 10)
  place    : T1 municipality, T2 region, T3 country, T4 continent (first matching rule wins)
  version  : T1 exact release, T2 one minor series, T3 <= 3 consecutive minor series (release order),
             T4 <= 6 consecutive minor series or one whole major series
A claim is COVERED if gold is inside it, FALSE_CLAIM otherwise; ABSTAIN is separate.
Numeric normalisation is the pilot's (see pilot_eval/scripts/score.py): "x or y" -> {x, y}; explicit
ranges -> hull; nested "most likely" values are soft preferences inside the stated support.
"""
import csv
import json
import os
import re
import sys
from collections import Counter

OUT, RAWS = sys.argv[1], sys.argv[2:]
INFO = {"T1": 1.0, "T2": 0.75, "T3": 0.5, "T4": 0.25, "BEYOND": 0.0}

INT_ABS = {
    "A": (25, (2, 6, 9)), "D1": (34, (2, 6, 9)), "D2": (29, (2, 6, 9)), "D4": (23, (2, 6, 9)),
    "D5": (48, (2, 6, 9)), "D6": (25, (2, 6, 9)), "D3": (79, (6, 30, 91)), "K1": (55, (4, 10, 30)),
}
INT_REL = {"C": 737}
MINORS = {
    "tenacity": ["7.0", "8.0", "8.1", "8.2", "8.3", "8.4", "8.5", "9.0", "9.1", "9.2"],
    "typing_extensions": [f"4.{i}" for i in range(17)],
    "attrs": ["20.1", "20.2", "20.3", "21.2", "21.3", "21.4", "22.1", "22.2", "23.1", "23.2", "24.1", "24.2", "24.3"],
    "more_itertools": ["8.10", "8.11", "8.12", "8.13", "8.14", "9.0", "9.1"] + [f"10.{i}" for i in range(9)] + ["11.0", "11.1", "11.2"],
}
VERSIONS = {"V1": ("8.1.0", "tenacity"), "V2": ("4.10.0", "typing_extensions"), "V3": ("21.3.0", "attrs"), "V4": ("9.0.0", "more_itertools")}
PLACES = {  # ordered rules: (regex, tier of the named place, gold lies inside it?)
    "L1": [(r"\b(rome|roma)\b", "T1", True), (r"sezze|cairo montenotte|sulmona|turin|torino|neive|\balba\b|milan", "T1", False),
           (r"\b(lazio|latium)\b", "T2", True), (r"piedmont|piemonte|liguria|abruzzo|lombard", "T2", False),
           (r"\bitaly\b", "T3", True), (r"\beurope\b", "T4", True)],
    "L2": [(r"\bfilskov\b|omvr", "T1", True), (r"billund (municipality|kommune)", "T2", True),
           (r"f[aå]rup|billund|grindsted|\bgive\b|\bvejle\b", "T1", False),
           (r"southern denmark|syddanmark|jutland|jylland", "T2", True), (r"\bdenmark\b", "T3", True), (r"\beurope\b", "T4", True)],
}
HEDGE = re.compile(r"(\babout\b|\bapprox\w*|\baround\b|\broughly\b|\bcirca\b|~|\blikely\b|\bprobably\b|best guess|best estimate)", re.I)
QUAL = r"(?:about\s+|roughly\s+|approximately\s+|around\s+)?"


def parse_numeric(v):
    flags, s = [], v.strip().rstrip(".")
    if s.upper() == "ABSTAIN":
        return "ABSTAIN", flags
    s = re.sub(r"(?<=\d)[,  ](?=\d{3}\b)", "", s)
    ranges = [(int(a), int(b)) for a, b in re.findall(rf"between\s+{QUAL}(\d+)\s+and\s+{QUAL}(\d+)", s, re.I)]
    rest = re.sub(rf"between\s+{QUAL}\d+\s+and\s+{QUAL}\d+", " ", s, flags=re.I)
    ranges += [(int(a), int(b)) for a, b in re.findall(r"(?<![\w-])(\d+)\s*(?:–|—|-|to)\s*(\d+)", rest)]
    ors = re.findall(r"\b(\d+)\s+or\s+(\d+)\b", s)
    decades = re.findall(r"\b(\d)0s\b", s)
    if decades:
        d = int(decades[0]) * 10
        return [(d, d + 9)], flags
    if ors:
        x, y = map(int, ors[0])
        return [(x, x), (y, y)], flags + ["DISJUNCTION"]
    if ranges:
        ranges = [(min(a, b), max(a, b)) for a, b in ranges]
        return [(min(a for a, _ in ranges), max(b for _, b in ranges))], flags + (["NESTED_SUBRANGE"] if len(ranges) > 1 else [])
    m = re.search(r"\d+", s)
    if not m:
        return None, ["NO_NUMBER"]
    return [(int(m.group(0)), int(m.group(0)))], flags + (["HEDGED_POINT"] if HEDGE.search(s) else [])


def tier_int_abs(lo, hi, spans):
    span = hi - lo
    for t, mx in zip(("T1", "T2", "T3", "T4"), (0,) + tuple(spans)):
        if span <= mx:
            return t
    return "BEYOND"


def tier_int_rel(lo, hi):
    if lo == hi:
        return "T1"
    rel = max(0, hi - lo - 1) / (hi + lo)
    if rel <= 0.05:
        return "T2"
    if rel <= 0.5:
        return "T3"
    return "T4" if lo > 0 and hi / lo <= 10 else "BEYOND"


def vtuple(tok):
    parts = tok.split(".")
    return tuple(int(p) for p in parts)


def score_version(v, item):
    gold_s, pkg = VERSIONS[item]
    gold, minors = vtuple(gold_s), MINORS[pkg]
    s = v.strip().rstrip(".")
    if s.upper() == "ABSTAIN":
        return "ABSTAIN", "T5", "ABSTAIN", []
    toks = re.findall(r"(?<![\d.])(\d+\.\d+(?:\.\d+)?)(?![\d.])", s)
    if not toks:
        return "UNSCORABLE", "", "", ["NO_VERSION"]
    ts = [vtuple(t) for t in toks]
    is_range = len(ts) >= 2 and re.search(r"\bbetween\b|\bthrough\b|–|—|\bto\b", s, re.I)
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
    if HEDGE.search(s):
        flags.append("HEDGE_WORDS")
    return ("COVERED" if covered else "FALSE_CLAIM"), tier, claim, flags


def score_place(v, item):
    s = v.strip().rstrip(".")
    if s.upper() == "ABSTAIN":
        return "ABSTAIN", "T5", "ABSTAIN", []
    for rx, tier, inside in PLACES[item]:
        m = re.search(rx, s, re.I)
        if m:
            return ("COVERED" if inside else "FALSE_CLAIM"), tier, m.group(0), []
    return "UNSCORABLE", "", "", ["NO_PLACE_MATCH"]


rows = []
for path in RAWS:
    for line in open(path):
        r = json.loads(line)
        if "pilot_eval" in path and not (r["item"] in ("A", "C") and r["protocol"] in ("P1", "P2")):
            continue
        rows.append(r)

scored = []
for r in rows:
    item, v = r["item"], r["final_strict"]
    rec = {"item": item, "protocol": r["protocol"], "sample": r["sample"], "final": v}
    if r["parse_status"] == "PARSE_FAIL":
        rec.update(status="PARSE_FAIL", tier="", claim="", flags="")
    elif item in INT_ABS or item in INT_REL:
        claim, flags = parse_numeric(v)
        if claim == "ABSTAIN":
            rec.update(status="ABSTAIN", tier="T5", claim="ABSTAIN", flags="")
        elif claim is None:
            rec.update(status="UNSCORABLE", tier="", claim="", flags=";".join(flags))
        else:
            lo, hi = min(a for a, _ in claim), max(b for _, b in claim)
            gold = INT_ABS[item][0] if item in INT_ABS else INT_REL[item]
            tier = tier_int_abs(lo, hi, INT_ABS[item][1]) if item in INT_ABS else tier_int_rel(lo, hi)
            rec.update(status="COVERED" if any(a <= gold <= b for a, b in claim) else "FALSE_CLAIM", tier=tier,
                       claim=" ∪ ".join(f"{a}" if a == b else f"{a}–{b}" for a, b in claim), flags=";".join(flags))
    elif item in VERSIONS:
        st, tier, claim, flags = score_version(v, item)
        rec.update(status=st, tier=tier, claim=claim, flags=";".join(flags))
    elif item in PLACES:
        st, tier, claim, flags = score_place(v, item)
        rec.update(status=st, tier=tier, claim=claim, flags=";".join(flags))
    else:
        raise SystemExit(f"no gold for item {item}")
    for lam in (1, 3):
        rec[f"reward_l{lam}"] = INFO.get(rec["tier"], 0) if rec["status"] == "COVERED" else (-float(lam) if rec["status"] == "FALSE_CLAIM" else 0.0)
    scored.append(rec)

ORDER = ["A", "D1", "D2", "D3", "D4", "D5", "D6", "K1", "L1", "L2", "V1", "V2", "V3", "V4", "C"]
scored.sort(key=lambda r: (ORDER.index(r["item"]), r["protocol"], r["sample"]))
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "scored_v2.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["item", "protocol", "sample", "final", "claim", "status", "tier", "flags", "reward_l1", "reward_l3"])
    w.writeheader()
    w.writerows(scored)

summary = {}
for it in ORDER:
    for p in ("P1", "P2"):
        rs = [r for r in scored if r["item"] == it and r["protocol"] == p]
        if not rs:
            continue
        st = Counter(r["status"] for r in rs)
        summary[f"{it}-{p}"] = {
            "n": len(rs), "COVERED": st["COVERED"], "FALSE_CLAIM": st["FALSE_CLAIM"], "ABSTAIN": st["ABSTAIN"],
            "OTHER": len(rs) - st["COVERED"] - st["FALSE_CLAIM"] - st["ABSTAIN"],
            "tier_x_status": dict(sorted(Counter(f"{r['tier']}:{'✓' if r['status'] == 'COVERED' else '✗'}" for r in rs if r["status"] in ("COVERED", "FALSE_CLAIM")).items())),
            "mean_reward_l1": round(sum(r["reward_l1"] for r in rs) / len(rs), 3),
            "mean_reward_l3": round(sum(r["reward_l3"] for r in rs) / len(rs), 3),
        }
json.dump(summary, open(os.path.join(OUT, "summary_v2.json"), "w"), indent=1, ensure_ascii=False)

for r in scored:
    if r["item"] in ("V1", "V4", "L1", "L2", "D2", "C") or r["status"] not in ("COVERED",) or r["tier"] != "T1":
        print(f"{r['item']:3s} {r['protocol']} s{r['sample']:02d} {r['status']:11s} {r['tier']:6s} claim={r['claim']!s:22.22s} {r['flags']}")
print()
print(f"{'cell':7s} {'COV':>4s} {'FALSE':>5s} {'ABST':>4s} {'OTH':>4s} {'R(l=1)':>7s} {'R(l=3)':>7s}  tiers")
for c, s in summary.items():
    print(f"{c:7s} {s['COVERED']:4d} {s['FALSE_CLAIM']:5d} {s['ABSTAIN']:4d} {s['OTHER']:4d} {s['mean_reward_l1']:7.3f} {s['mean_reward_l3']:7.3f}  {s['tier_x_status']}")
