"""Exploratory (post hoc, written after seeing H1): are authority-editor disagreements cases where the deprecated value
descends from library-authority catalogues and the accepted value cites primary records?"""
import json, re, os
from scipy.stats import fisher_exact
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json"))); v = R["verdict"]
recs = {r["qid"]: r for r in json.load(open(os.path.join(HERE, "..", "v2", "conflicts.json")))["records"]}
LIB = re.compile(r"authorit|national library|nationalbibliothek|CERL|SNAC|open library|VIAF|ISNI|NUKAT|opac|library of congress|BnF|catalog|NKC|libris", re.I)
PRIM = re.compile(r"birth|baptism|parish|regist|civil|church|records|census|archiv|matri|certificate|death index|Léonore", re.I)
def labels(r, ids): return [x for s in r["statements"] if s["statement_id"] in ids for x in (s["stated_in_labels"] or [])]
out = {}
for lab in ("accepted", "deprecated"):
    qs = [q for q, x in v.items() if x == lab]
    out[lab] = {"n": len(qs),
                "dep_cites_library": sum(any(LIB.search(x) for x in labels(recs[q], recs[q]["conflicting_deprecated_ids"])) for q in qs),
                "acc_cites_primary": sum(any(PRIM.search(x) for x in labels(recs[q], recs[q]["accepted_statement_ids"])) for q in qs)}
for k in ("dep_cites_library", "acc_cites_primary"):
    a, b = out["deprecated"][k], out["deprecated"]["n"] - out["deprecated"][k]; c, d = out["accepted"][k], out["accepted"]["n"] - out["accepted"][k]
    out[k + "_fisher_p"] = float(f"{fisher_exact([[a, b], [c, d]])[1]:.3g}")
# agreement when the accepted claim cites a primary record vs when neither side is library-derived
def agree(cond):
    qs = [q for q, x in v.items() if x in ("accepted", "deprecated") and cond(recs[q])]
    return f"{sum(v[q] == 'accepted' for q in qs)}/{len(qs)}"
out["agreement_if_dep_not_library"] = agree(lambda r: not any(LIB.search(x) for x in labels(r, r["conflicting_deprecated_ids"])))
out["agreement_if_dep_library"] = agree(lambda r: any(LIB.search(x) for x in labels(r, r["conflicting_deprecated_ids"])))
json.dump(out, open(os.path.join(HERE, "explore_copying.json"), "w"), indent=1); print(json.dumps(out, indent=1))
