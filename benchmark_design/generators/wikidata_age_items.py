"""Size the pool of 'age of founder X when org Y was founded' items from a Wikidata truthy-value dump.

Input: CSV from the SPARQL query in README (org, founder, dob, inc, fsl, osl).
Day precision is approximated by dropping dates whose day is 01 (Wikidata stores
year/month-precision dates as YYYY-01-01 / YYYY-MM-01); this also drops ~3% of real day-01 dates.
"""
import csv, sys, json, collections, datetime

def parse(d):
    # '1858-03-18T00:00:00Z'; negative years / odd values are skipped
    try:
        y, m, dd = int(d[0:4]), int(d[5:7]), int(d[8:10])
        return datetime.date(y, m, dd)
    except Exception:
        return None

def age(b, e):
    return e.year - b.year - ((e.month, e.day) < (b.month, b.day))

rows = list(csv.DictReader(open(sys.argv[1])))
dobs = collections.defaultdict(set); incs = collections.defaultdict(set)
for r in rows:
    dobs[r['founder']].add(r['dob']); incs[r['org']].add(r['inc'])
pairs = {}
stats = collections.Counter()
for r in rows:
    key = (r['org'], r['founder'])
    if key in pairs: continue
    stats['pairs_total'] += 1
    if len(dobs[r['founder']]) > 1 or len(incs[r['org']]) > 1:
        stats['drop_conflicting_values'] += 1; pairs[key] = None; continue
    b, e = parse(r['dob']), parse(r['inc'])
    if not b or not e:
        stats['drop_unparseable'] += 1; pairs[key] = None; continue
    if b.day == 1 or e.day == 1:
        stats['drop_not_day_precision(approx)'] += 1; pairs[key] = None; continue
    a = age(b, e)
    if not (10 <= a <= 100):
        stats['drop_implausible_age'] += 1; pairs[key] = None; continue
    stats['usable'] += 1
    pairs[key] = {"org": r['org'].rsplit('/', 1)[1], "founder": r['founder'].rsplit('/', 1)[1], "dob": r['dob'][:10],
                  "inception": r['inc'][:10], "age": a, "founder_sitelinks": int(r['fsl']), "org_sitelinks": int(r['osl']),
                  "birthday_within_30d_of_founding_day": abs((e.replace(year=2000) if not (e.month == 2 and e.day == 29) else e.replace(year=2000, day=28)) -
                                                          (b.replace(year=2000) if not (b.month == 2 and b.day == 29) else b.replace(year=2000, day=28))).days <= 30}
usable = [p for p in pairs.values() if p]
bins = [(0, 0), (1, 5), (6, 15), (16, 30), (31, 60), (61, 10**6)]
by_bin = collections.OrderedDict()
for lo, hi in bins:
    sel = [p for p in usable if lo <= p['founder_sitelinks'] <= hi]
    by_bin[f"{lo}-{hi if hi < 10**6 else '+'}"] = {"pairs": len(sel), "distinct_founders": len({p['founder'] for p in sel}),
                                                 "with_org_sitelinks>=5": sum(p['org_sitelinks'] >= 5 for p in sel),
                                                 "birthday_near_founding_day(hard_by_construction)": sum(p['birthday_within_30d_of_founding_day'] for p in sel)}
summary = {"filter_counts": dict(stats), "usable_pairs_by_founder_sitelinks": by_bin}
json.dump(summary, open(sys.argv[2], 'w'), indent=1)
json.dump(usable, open(sys.argv[3], 'w'))
print(json.dumps(summary, indent=1))
