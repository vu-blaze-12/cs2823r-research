"""Aggregate raw WDQS responses into rates.json. Run from source_rates/: python3 scripts/aggregate.py"""
import json, glob, math, os, re, datetime

SOURCES = [  # (name, primary QID, wikidata label/desc as found, alternates)
    ("The Peerage", "Q21401824", []),
    ("CERL Thesaurus", "Q60909659", []),
    ("Integrated Authority File (GND)", "Q36578", []),
    ("Bibliothèque nationale de France (BnF authorities)", "Q19938912", ["Q15222191"]),
    ("Virtual International Authority File (VIAF)", "Q54919", []),
    ("Social Networks and Archival Context (SNAC)", "Q29861311", []),
    ("Dizionario Biografico degli Italiani", "Q1128537", []),
    ("Find a Grave", "Q63056", []),
    ("Library of Congress Authorities", "Q13219454", []),
    ("RKDartists", "Q17299517", []),
    ("Union List of Artist Names (ULAN)", "Q2494649", []),
    ("Benezit Dictionary of Artists", "Q24255573", ["Q2929945"]),
    ("Oxford Dictionary of National Biography", "Q17565097", ["Q1210343"]),
    ("The History of Parliament", "Q7739799", []),
    ("Biographical Dictionary of the Czech Lands", "Q29538944", ["Q121944199"]),
    ("Czech National Authority Database (NKC)", "Q13550863", []),
    ("Geni.com", "Q2621214", []),
    ("WikiTree", "Q1074931", []),
    ("FamilySearch", "Q3066228", ["Q94509406", "Q94420095"]),
    ("Prabook", "Q25328680", []),
]
ALT_LABELS = {"Q15222191": "general catalog of BnF", "Q2929945": "Benezit Dictionary of Artists (the lexicon, all editions)",
              "Q1210343": "Dictionary of National Biography (original DNB, not ODNB)",
              "Q121944199": "Biografický slovník českých zemí (book edition 2004–)",
              "Q94509406": "FamilySearch Family Tree", "Q94420095": "FamilySearch Historical Records"}

def wilson(k, n, z=1.959964):
    if n == 0: return [None, None]
    p = k / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return [round(max(0, c-h), 6), round(min(1, c+h), 6)]

def parse(path):
    r = json.load(open(path))
    if not r["ok"]: return None, r
    out = {"deprecated": 0, "deprecated_with_reason": 0, "normal": 0, "preferred": 0}
    for b in r["result"]["results"]["bindings"]:
        rank = b["rank"]["value"].rsplit("#", 1)[1]; n = int(b["n"]["value"]); nr = int(b["nWithReason"]["value"])
        if rank == "DeprecatedRank": out["deprecated"] += n; out["deprecated_with_reason"] += nr
        elif rank == "NormalRank": out["normal"] += n
        elif rank == "PreferredRank": out["preferred"] += n
    return out, r

def measure(qid):
    full = f"raw/full_{qid}.json"
    if os.path.exists(full):
        c, r = parse(full)
        if c is not None:
            return dict(mode="full", sample_fraction=1.0, shards=None, counts=c, queries_utc=[r["utc_started"]])
    shards = sorted(glob.glob(f"raw/samp_{qid}_*.json"))
    okc, sufs, ts = None, [], []
    for s in shards:
        c, r = parse(s)
        if c is None: continue
        suf = re.match(rf"raw/samp_{qid}_(\w+)\.json", s).group(1)
        # skip shards nested inside an already-counted shorter suffix
        if any(suf.endswith(x) for x in sufs): continue
        sufs.append(suf); ts.append(r["utc_started"])
        okc = c if okc is None else {k: okc[k] + c[k] for k in c}
    if okc is not None:
        frac = sum(16.0 ** -len(s) for s in sufs)
        return dict(mode="sampled_statements", sampling="statement IRI (lower-cased) ends with one of the listed hex suffixes",
                    sample_fraction=frac, shards=sufs, counts=okc, queries_utc=ts)
    # person-driven sample (identifier property + QID decimal suffix)
    shards = sorted(glob.glob(f"raw/pers_{qid}_*.json"))
    okc, sufs, ts, prop, nitems = None, [], [], None, 0
    for s in shards:
        r = json.load(open(s))
        if not r["ok"]: continue
        c, _ = parse(s)
        mm = re.match(rf"raw/pers_{qid}_(P\d+)_(\d+)\.json", s); prop, suf = mm.group(1), mm.group(2)
        if any(suf.endswith(x) or x.endswith(suf) for x in sufs): continue  # avoid nested (overlapping) shards
        sufs.append(suf); ts.append(r["utc_started"])
        okc = c if okc is None else {k: okc[k] + c[k] for k in c}
    if okc is None:
        return dict(mode="failed", counts=None)
    frac = sum(10.0 ** -len(s) for s in sufs)
    return dict(mode="sampled_persons", sampling=f"persons carrying identifier {prop} (any rank) whose QID ends with one of the listed decimal suffixes; all their qualifying P569 statements counted",
                id_property=prop, sample_fraction=frac, shards=sufs, counts=okc, queries_utc=ts)

def summarize(qid):
    m = measure(qid)
    c = m.get("counts")
    if c:
        n = c["deprecated"] + c["normal"] + c["preferred"]
        m["total"] = n
        if m["mode"].startswith("sampled"):
            m["estimated_population_total"] = round(n / m["sample_fraction"])
            m["estimated_population_deprecated"] = round(c["deprecated"] / m["sample_fraction"])
        m["deprecation_rate"] = round(c["deprecated"] / n, 6) if n else None
        m["deprecation_rate_wilson95"] = wilson(c["deprecated"], n)
        m["deprecation_with_reason_rate"] = round(c["deprecated_with_reason"] / n, 6) if n else None
        m["deprecation_with_reason_rate_wilson95"] = wilson(c["deprecated_with_reason"], n)
    return m

out = {"generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
       "endpoint": "https://query.wikidata.org/sparql",
       "unit": "P569 (date of birth) statements on items with wdt:P31 wd:Q5, having >=1 reference with pr:P248 (stated in) = source QID; counted with COUNT(DISTINCT statement)",
       "sources": []}
for name, qid, alts in SOURCES:
    e = {"source": name, "qid": qid, **summarize(qid)}
    e["alternate_qids"] = [{"qid": a, "label": ALT_LABELS.get(a), **summarize(a)} for a in alts]
    out["sources"].append(e)
json.dump(out, open("rates.json", "w"), indent=1, ensure_ascii=False)
for e in out["sources"]:
    c = e.get("counts") or {}
    print(f'{e["source"][:40]:40s} {e["qid"]:10s} {e["mode"]:8s} {e.get("sample_fraction")} n={e.get("total")} dep={c.get("deprecated")} depR={c.get("deprecated_with_reason")} rate={e.get("deprecation_rate")} ci={e.get("deprecation_rate_wilson95")}')
    for a in e["alternate_qids"]:
        print(f'    alt {a["qid"]} {a["mode"]} n={a.get("total")} dep={(a.get("counts") or {}).get("deprecated")} rate={a.get("deprecation_rate")}')
