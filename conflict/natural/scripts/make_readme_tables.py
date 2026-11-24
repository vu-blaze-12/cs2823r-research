import json, collections, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
raw=json.load(open("../raw_wikidata.json"))["records"]; fin=json.load(open("../conflicts.json"))
def S(p): return {s["statement_id"]:s for s in p["statements"]}
ver=[p for p in raw if p["conflicting_deprecated_ids"]]
def dist(recs, which, key):
    c=collections.Counter()
    for p in recs:
        ss=S(p); ids=p["conflicting_deprecated_ids"] if which=="dep" else p["accepted_statement_ids"]
        for i in ids:
            s=ss[i]
            if key=="reason": c.update(r["label"] or r["qid"] for r in s["deprecation_reasons"])
            elif key=="src": c.update(s["stated_in_labels"])
            else: c.update(s["url_domains_no_P248"])
    return c
def tbl(c,n,h):
    out=[f"| {h} | n |","|---|---|"]+[f"| {k} | {v} |" for k,v in c.most_common(n)]
    return "\n".join(out)
o=[]
o.append("### Filter counts\n\n| step | persons |\n|---|---|\n"+"\n".join(f"| {n} | {k} |" for n,k in fin["filters"]))
for name,recs in [("All verified conflicts (n=%d)"%len(ver),ver),("Final filtered set, conflicts.json (n=%d)"%len(fin["records"]),fin["records"])]:
    o.append(f"### Deprecation reasons (P2241) -- {name}\n\nCounted per conflicting deprecated statement.\n\n"+tbl(dist(recs,"dep","reason"),15,"reason"))
    o.append(f"### Top stated-in (P248) sources -- {name}\n\nCounted once per statement citing the source.\n\n**Deprecated (conflicting) claims**\n\n"+tbl(dist(recs,"dep","src"),15,"source")+"\n\n**Accepted claims**\n\n"+tbl(dist(recs,"acc","src"),15,"source"))
    o.append(f"### Reference-URL domains on statements with no P248 -- {name}\n\n**Deprecated**\n\n"+tbl(dist(recs,"dep","url"),8,"domain")+"\n\n**Accepted**\n\n"+tbl(dist(recs,"acc","url"),8,"domain"))
r=fin["records"]
gaps=collections.Counter(p["year_gap_min"] for p in r)
o.append("### Final set: other descriptives\n\n"
 f"- Sitelinks: {dict(sorted(collections.Counter(p['sitelinks'] for p in r).items()))}\n"
 f"- Accepted birth year by half-century: {dict(sorted(collections.Counter(p['accepted_years'][0]//50*50 for p in r).items()))}\n"
 f"- Minimum |deprecated year - accepted year|: 1 yr: {gaps[1]}, 2-5 yr: {sum(v for k,v in gaps.items() if 2<=k<=5)}, 6-20 yr: {sum(v for k,v in gaps.items() if 6<=k<=20)}, 21-100 yr: {sum(v for k,v in gaps.items() if 21<=k<=100)}, >100 yr: {sum(v for k,v in gaps.items() if k>100)}\n"
 f"- `flag_calendar_or_style_edge` (1-year gap plus Julian calendar / Old-Style reason / accepted date in Dec-Mar): {sum(p['flag_calendar_or_style_edge'] for p in r)}\n")
open("readme_tables.md","w").write("\n\n".join(o)); print("\n\n".join(o))
