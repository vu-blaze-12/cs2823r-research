import json, re, collections, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from urllib.parse import urlparse
OUT = "/Users/aaron/Desktop/CS 2823r/conflict/natural/"
rows = json.load(open("detail_rows.json"))
cand = [b["item"]["value"].rsplit("/",1)[1] for b in json.load(open("cand.json"))["results"]["bindings"]]
def v(b,k): return b[k]["value"] if k in b else None
def qid(u): return u.rsplit("/",1)[1] if u else None
def year(t):
    if not t: return None
    m = re.match(r"^(-?)(\d+)-", t); y = int(m.group(2)); return -y if m.group(1) else y
def nolab(l): return None if (l is None or re.fullmatch(r"Q\d+", l)) else l  # label service falls back to the QID when no en/mul label
CAL = {"Q1985727":"gregorian","Q1985786":"julian"}
people = {}
for b in rows:
    q = qid(v(b,"item"))
    p = people.setdefault(q, {"qid":q,"label":v(b,"itemLabel"),"description":v(b,"itemDescription"),
        "sitelinks":int(v(b,"sitelinks")),"statements":{}})
    sid = v(b,"st").rsplit("/",1)[1]
    s = p["statements"].setdefault(sid, {"statement_id":sid,"rank":v(b,"rank").rsplit("#",1)[1].replace("Rank","").lower(),
        "value":v(b,"time"),"year":year(v(b,"time")),"precision":int(v(b,"prec")) if v(b,"prec") else None,
        "calendar":CAL.get(qid(v(b,"cal")),qid(v(b,"cal"))),"deprecation_reasons":{},"references":{}})
    if v(b,"reason"): s["deprecation_reasons"][qid(v(b,"reason"))]=nolab(v(b,"reasonLabel"))
    if v(b,"ref"):
        r = s["references"].setdefault(v(b,"ref").rsplit("/",1)[1], {"stated_in":{}, "reference_urls":set()})
        if v(b,"statedIn"): r["stated_in"][qid(v(b,"statedIn"))]=nolab(v(b,"statedInLabel"))
        if v(b,"refURL"): r["reference_urls"].add(v(b,"refURL"))
def finalize(s):
    s["deprecation_reasons"]=[{"qid":k,"label":l} for k,l in s["deprecation_reasons"].items()]
    refs=[]
    for rid,r in s["references"].items():
        urls=sorted(r["reference_urls"])
        refs.append({"ref_hash":rid,"stated_in":[{"qid":k,"label":l} for k,l in r["stated_in"].items()],
            "reference_urls":urls,
            "url_domains":sorted({urlparse(u).netloc.lower().removeprefix("www.") for u in urls}) if not r["stated_in"] else []})
    s["references"]=refs
    s["stated_in_labels"]=sorted({x["label"] for r in refs for x in r["stated_in"] if x["label"]})
    s["stated_in_unlabeled_qids"]=sorted({x["qid"] for r in refs for x in r["stated_in"] if not x["label"]})
    s["url_domains_no_P248"]=sorted({d for r in refs for d in r["url_domains"]})
    return s
records=[]
for q in cand:
    p=people[q]; p["statements"]=[finalize(s) for s in p["statements"].values()]
    st=p["statements"]
    pref=[s for s in st if s["rank"]=="preferred"]; norm=[s for s in st if s["rank"]=="normal"]
    truthy = pref if pref else norm
    dep=[s for s in st if s["rank"]=="deprecated" and s["deprecation_reasons"]]
    ty={s["year"] for s in truthy if s["year"] is not None}
    p["accepted_statement_ids"]=[s["statement_id"] for s in truthy]
    p["accepted_years"]=sorted(ty)
    p["conflicting_deprecated_ids"]=[s["statement_id"] for s in dep if s["year"] is not None and ty and s["year"] not in ty]
    p["any_julian"]=any(s["calendar"]=="julian" for s in st)
    records.append(p)
json.dump({"query_time_utc":"2026-11-23T03:10:50Z (candidates) / 2026-11-23T03:13:08Z (details)","n":len(records),"records":records},
          open(OUT+"raw_wikidata.json","w"),indent=1,ensure_ascii=False)
# filters
steps=[("candidates returned by query (LIMIT 350)",records)]
f=[p for p in records if p["conflicting_deprecated_ids"]]; steps.append(("verified: reasoned deprecated year not among accepted (truthy) years",f))
f=[p for p in f if p["sitelinks"]<=5]; steps.append(("sitelinks <= 5",f))
f=[p for p in f if len(p["accepted_years"])==1]; steps.append(("single unambiguous accepted year",f))
f=[p for p in f if 1600<=p["accepted_years"][0]<=1999]; steps.append(("accepted year in 1600-1999",f))
def yp(p):
    S={s["statement_id"]:s for s in p["statements"]}
    if any((S[i]["precision"] or 0)<9 for i in p["accepted_statement_ids"]): return False
    p["conflicting_deprecated_ids"]=[i for i in p["conflicting_deprecated_ids"] if (S[i]["precision"] or 0)>=9]
    return bool(p["conflicting_deprecated_ids"])
f=[dict(p) for p in f]; f=[p for p in f if yp(p)]; steps.append(("accepted and conflicting deprecated values both at year precision or finer (>=9)",f))
def sid(p,i): return next(s for s in p["statements"] if s["statement_id"]==i)
def ok(p):
    acc=any(sid(p,i)["stated_in_labels"] for i in p["accepted_statement_ids"])
    dep=[i for i in p["conflicting_deprecated_ids"] if sid(p,i)["stated_in_labels"]]
    return acc and dep
f=[p for p in f if ok(p)]; steps.append(("stated-in (P248) source on both a conflicting deprecated claim and an accepted claim",f))
for n,l in steps: print(len(l), n)
fin=[]
for p in f:
    q=dict(p)
    q["conflicting_deprecated_ids"]=[i for i in p["conflicting_deprecated_ids"] if sid(p,i)["stated_in_labels"]]
    q["accepted_statement_ids"]=[i for i in p["accepted_statement_ids"]]
    S={s["statement_id"]:s for s in p["statements"]}
    acc=[S[i] for i in p["accepted_statement_ids"]]
    q["year_gap_min"]=min(abs(S[i]["year"]-p["accepted_years"][0]) for i in q["conflicting_deprecated_ids"])
    edge = any(s["calendar"]=="julian" for s in p["statements"]) or any("Style" in (r["label"] or "") for i in q["conflicting_deprecated_ids"] for r in S[i]["deprecation_reasons"]) or any(s["precision"]>=10 and s["value"][5:7] in ("01","02","03","12") for s in acc)
    q["flag_calendar_or_style_edge"] = bool(q["year_gap_min"]==1 and edge)
    fin.append(q)
json.dump({"filters":[[n,len(l)] for n,l in steps],"n":len(fin),"records":fin},open(OUT+"conflicts.json","w"),indent=1,ensure_ascii=False)
def dist(recs, which):
    rc=collections.Counter(); sc=collections.Counter(); dc=collections.Counter()
    for p in recs:
        ids = p["conflicting_deprecated_ids"] if which=="dep" else p["accepted_statement_ids"]
        for i in ids:
            s=sid(p,i)
            for r in s["deprecation_reasons"]: rc[r["label"] or r["qid"]]+=1
            for l in s["stated_in_labels"]: sc[l]+=1
            for d in s["url_domains_no_P248"]: dc[d]+=1
    return rc,sc,dc
import pprint
for name,recs in [("VERIFIED",steps[1][1]),("FINAL",fin)]:
    for w in ["dep","acc"]:
        rc,sc,dc=dist(recs,w); print("==",name,w); print(" reasons",rc.most_common(12)); print(" stated",sc.most_common(15)); print(" urls",dc.most_common(8))
print("julian in verified:",sum(p["any_julian"] for p in steps[1][1]), "final:",sum(p["any_julian"] for p in fin))
import statistics
print("sitelinks verified median", statistics.median(p["sitelinks"] for p in steps[1][1]))
gaps=[min(abs(sid(p,i)["year"]-y) for y in p["accepted_years"]) for p in fin for i in p["conflicting_deprecated_ids"]]
print("final year gaps", collections.Counter(gaps).most_common())
print("flag edge", sum(p["flag_calendar_or_style_edge"] for p in fin)); print("birth decades", sorted(collections.Counter(p["accepted_years"][0]//50*50 for p in fin).items()))
for p in fin[:0]: print(p["qid"],p["label"],p["sitelinks"],p["accepted_years"],[sid(p,i)["year"] for i in p["conflicting_deprecated_ids"]])
