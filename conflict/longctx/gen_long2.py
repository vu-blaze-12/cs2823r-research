"""Tier 2 long-context benchmark (longctx/PLAN2.md): multi-hop dependencies.
- Reliability is NOT on entries: entries cite a collection ("Guild roll vol. 7"); a catalogue elsewhere gives each
  collection's reliability, and later amendments override (the LAST amendment for a collection applies).
- Aliases: the target has a birth name plus 1-2 aliases (married / Latin form), linked only by an alias-register entry.
  Entries under an alias are about the target iff trade AND town match. A decoy shares an alias with a different trade/town.
- Reprints may be chains (reprint of a reprint); all reprints add no information.
- Correction notices (accuracy x) as before; a retraction may void a notice entirely ("issued in error; disregard").
Gold: exact posterior (pilot3/gen.py) from the target's original entries under effective reliabilities and non-voided notices."""
import json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_long import posterior, Mmat, INFO, NAMES, A, FIRST, LAST, JOBS, TOWNS, node_text, draw_claim, ideal_idx
COLLS = ["Guild roll", "Parish register", "County census", "Civil registry", "Tax roll", "Court record", "Militia muster", "School ledger",
         "Ship's manifest", "Gravestone survey", "Local almanac", "Newspaper notices", "Family papers", "Town archive", "Biographical notes"]
RS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
LATIN = {"Ilsabet": "Elisabetha", "Teodric": "Theodoricus", "Corvane": "Corvanus", "Maudrey": "Matilda", "Hesper": "Hesperia", "Aurek": "Aurelius",
         "Linnea": "Linnaea", "Bastien": "Sebastianus", "Oriel": "Oriella", "Fenna": "Fenna", "Casimir": "Casimirus", "Wenna": "Wenna",
         "Thadeus": "Thaddaeus", "Eluned": "Eluneda", "Rook": "Rochus", "Sabine": "Sabina", "Idris": "Idrisius", "Marit": "Margarita",
         "Osric": "Osricus", "Delphine": "Delphina", "Ansel": "Anselmus", "Briony": "Brionia", "Caspar": "Casparus", "Nell": "Helena",
         "Perrin": "Petrinus", "Odile": "Odilia", "Lazlo": "Ladislaus", "Signe": "Signa", "Ferris": "Ferrisius", "Agathe": "Agatha",
         "Bram": "Abrahamus", "Cosima": "Cosima", "Dorran": "Dorranus", "Eira": "Eira", "Fitch": "Fitchius", "Greer": "Gregoria",
         "Hollis": "Hollisius", "Isolde": "Isolda", "Jory": "Georgius", "Kestrel": "Kestrela"}


def make_item(rng):
    a = rng.randrange(400)
    n = rng.randint(8, 12)
    # collections: 40 volumes; catalogue reliability r0, possibly amended to r1 (effective = last)
    vols = [(c, v) for c in COLLS for v in range(1, 4)]
    rng.shuffle(vols); vols = vols[:40]
    cat = {}
    for vol in vols:
        r0 = rng.choice(RS); r1 = rng.choice([r for r in RS if r != r0]) if rng.random() < 0.35 else None
        cat[vol] = (r0, r1)
    eff = lambda vol: cat[vol][1] if cat[vol][1] is not None else cat[vol][0]
    tvols = rng.sample(vols, n)
    names = rng.choice([["birth"], ["birth", "married"], ["birth", "married", "latin"], ["birth", "latin"]])
    srcs = []
    for i, vol in enumerate(tvols):
        lv = rng.choice(["year", "year", "decade"]); r = eff(vol)
        srcs.append({"level": lv, "r": r, "claim": draw_claim(rng, a, lv, r), "vol": vol, "name": rng.choice(names)})
    notices = [{"target": rng.randrange(n), "r": rng.choice([0.7, 0.8, 0.9]), "voided": False} for _ in range(rng.randint(2, 3))]
    notices[0]["voided"] = rng.random() < 0.7
    def spec(sources, nts):
        return {"sources": [{"level": s["level"], "r": s["r"], "claim": s["claim"]} for s in sources],
                "corrections": [{"target": t["target"], "r": t["r"]} for t in nts]}
    gold_spec = spec(srcs, [t for t in notices if not t["voided"]])
    P = posterior(gold_spec)
    if P.max() > 0.9: return None
    base = ideal_idx(gold_spec)[0]
    traps = {}
    # (a) stale reliability (pre-amendment)
    stale = [dict(s, r=cat[s["vol"]][0]) for s in srcs]
    traps["stale_reliability"] = any(cat[s["vol"]][1] is not None for s in srcs) and ideal_idx(spec(stale, [t for t in notices if not t["voided"]]))[0] != base
    # (b) alias entries missed
    if len(names) > 1:
        kept = [i for i, s in enumerate(srcs) if s["name"] == "birth"]
        remap = {i: k for k, i in enumerate(kept)}
        nts = [dict(t, target=remap[t["target"]]) for t in notices if not t["voided"] and t["target"] in remap]
        traps["missed_alias"] = len(kept) >= 1 and ideal_idx(spec([srcs[i] for i in kept], nts))[0] != base
    else:
        traps["missed_alias"] = False
    # (c) voided notice honoured
    traps["honoured_voided_notice"] = notices[0]["voided"] and ideal_idx(spec(srcs, notices))[0] != base
    # (d) reprint chain counted: reprints of the lowest-reliability source
    low = min(range(n), key=lambda i: srcs[i]["r"]); k_rep = rng.randint(2, 3)
    traps["counted_reprints"] = ideal_idx(spec(srcs + [srcs[low]] * k_rep, [t for t in notices if not t["voided"]]))[0] != base
    # (e) alias decoy counted: decoy shares an alias name (or the birth name) with a different trade/town, reliability 0.9
    decoy = None
    for y in rng.sample(range(400), 400):
        d = {"level": "year", "r": 0.9, "claim": y}
        if ideal_idx(spec(srcs + [d, d], [t for t in notices if not t["voided"]]))[0] != base:
            decoy = y; break
    traps["counted_decoy"] = decoy is not None
    if sum(traps.values()) < 3: return None
    return {"a_star": a, "sources": srcs, "notices": notices, "catalogue": {f"{c} vol. {v}": list(cat[(c, v)]) for (c, v) in vols},
            "names": names, "reprint_of": low, "n_reprints": k_rep, "decoy_year": decoy, "traps": traps, "gold_spec": gold_spec}


def render(item, rng, n_people=560, long=True):
    used = set()
    def person():
        while True:
            p = (rng.choice(FIRST), rng.choice(LAST), rng.choice(JOBS), rng.choice(TOWNS))
            if p[:2] not in used: used.add(p[:2]); return p
    tf, tl, tj, tt = person()
    mlast = rng.choice([l for l in LAST if l != tl])
    nm = {"birth": f"{tf} {tl}", "married": f"{tf} {mlast}", "latin": f"{LATIN.get(tf, tf)} {tl}"}
    used.add((tf, mlast))
    cats = iter(rng.sample(range(10000, 99999), 20000))
    blocks, ids = [], []
    for s in item["sources"]:
        sid = f"E{next(cats)}"; ids.append(sid)
        vol = f"{s['vol'][0]} vol. {s['vol'][1]}"
        blocks.append([f"[{sid}] {vol}: {nm[s['name']]}, {tj} of {tt}, was born in {node_text(s['level'], s['claim'])}."])
    nids = []
    for t in item["notices"]:
        nid = f"N{next(cats)}"; nids.append(nid)
        blocks.append([f"[{nid}] Correction notice (accuracy {t['r']}): the entry {ids[t['target']]} is unreliable."])
    if item["notices"][0]["voided"]:
        blocks.append([f"[R{next(cats)}] Retraction: notice {nids[0]} was issued in error and must be disregarded entirely."])
    # reprint chain
    prev = ids[item["reprint_of"]]; o = item["sources"][item["reprint_of"]]
    for _ in range(item["n_reprints"]):
        rid = f"E{next(cats)}"
        blocks.append([f"[{rid}] {rng.choice(COLLS)} vol. {rng.randint(1, 3)} (reprint of {prev}; adds no information of its own): {nm[o['name']]}, {tj} of {tt}, was born in {node_text(o['level'], o['claim'])}."])
        prev = rid
    # alias register
    for k in item["names"]:
        if k != "birth":
            blocks.append([f"[A{next(cats)}] Register of names: {nm['birth']}, {tj} of {tt}, is also recorded as {nm[k]} ({'married name' if k == 'married' else 'Latin form'})."])
    # decoy: shares an alias (or birth) name, different trade/town
    if item["decoy_year"] is not None:
        dj = rng.choice([j for j in JOBS if j != tj]); dt = rng.choice([t for t in TOWNS if t != tt])
        dname = nm[rng.choice(item["names"])]
        for _ in range(2):
            blocks.append([f"[E{next(cats)}] {rng.choice(COLLS)} vol. {rng.randint(1, 3)}: {dname}, {dj} of {dt}, was born in {1600 + item['decoy_year']}."])
    # catalogue: base entries in one block (somewhere), amendments scattered
    base = ["SOURCE CATALOGUE. The reliability of every collection volume cited in this archive:"]
    amends = []
    for vol, (r0, r1) in item["catalogue"].items():
        base.append(f"  Catalogue: {vol} has reliability {r0}.")
        if r1 is not None:
            amends.append([f"[C{next(cats)}] Catalogue amendment: the reliability of {vol} is revised to {r1}; this supersedes the catalogue value."])
    blocks.append(base); blocks.extend(amends)
    anchor = 1600 + item["a_star"]
    blocks.append([f"[E{next(cats)}] Tax roll vol. 2: {nm['birth']}, {tj} of {tt}, married in {anchor + rng.randint(18, 35)}."])
    if long:
        for _ in range(n_people):
            f, l, j, t = person(); by = rng.randrange(1600, 2000); sids = []
            for _ in range(rng.randint(3, 6)):
                sid = f"E{next(cats)}"; sids.append(sid)
                y = by if rng.random() < 0.6 else int(np.clip(by + rng.choice([-2, -1, 1, 2, 10, -10]), 1600, 1999))
                c, v = rng.choice(list(item["catalogue"].keys())), None
                blocks.append([f"[{sid}] {c}: {f} {l}, {j} of {t}, was born in {y}."])
            if rng.random() < 0.3: blocks.append([f"[N{next(cats)}] Correction notice (accuracy {rng.choice([0.7, 0.8, 0.9])}): the entry {rng.choice(sids)} is unreliable."])
            if rng.random() < 0.3: blocks.append([f"[E{next(cats)}] {rng.choice(COLLS)} vol. {rng.randint(1, 3)} (reprint of {sids[0]}; adds no information of its own): {f} {l}, {j} of {t}, was born in {by}."])
            if rng.random() < 0.15:
                ml = rng.choice(LAST); blocks.append([f"[A{next(cats)}] Register of names: {f} {l}, {j} of {t}, is also recorded as {f} {ml} (married name)."])
            blocks.append([f"[E{next(cats)}] Court record vol. 1: {f} {l}, {j} of {t}, died in {by + rng.randint(30, 85)}."])
    rng.shuffle(blocks)
    return [ln for b in blocks for ln in b], f"{nm['birth']}, the {tj} of {tt}"


if __name__ == "__main__":
    rng = random.Random(20261124); items, tries = [], 0
    while len(items) < 20:
        tries += 1; it = make_item(rng)
        if it: items.append(it)
    print("accepted", len(items), "of", tries)
    import collections
    print("traps present:", dict(collections.Counter(k for it in items for k, v in it["traps"].items() if v)))
    json.dump(items, open(os.path.join(HERE, "items2.json"), "w"), indent=1)


def trap_answers(item):
    """lambda=0 ideal node name under each mishandling present in the item (for trap-capture analysis)."""
    srcs, nts = item["sources"], item["notices"]
    live = [t for t in nts if not t["voided"]]
    def spec(sources, notices):
        return {"sources": [{"level": s["level"], "r": s["r"], "claim": s["claim"]} for s in sources],
                "corrections": [{"target": t["target"], "r": t["r"]} for t in notices]}
    cat = item["catalogue"]
    out = {}
    if item["traps"].get("stale_reliability"):
        out["stale_reliability"] = NAMES[ideal_idx(spec([dict(s, r=cat[f"{s['vol'][0]} vol. {s['vol'][1]}"][0]) for s in srcs], live))[0]]
    if item["traps"].get("missed_alias"):
        kept = [i for i, s in enumerate(srcs) if s["name"] == "birth"]; remap = {i: k for k, i in enumerate(kept)}
        out["missed_alias"] = NAMES[ideal_idx(spec([srcs[i] for i in kept], [dict(t, target=remap[t["target"]]) for t in live if t["target"] in remap]))[0]]
    if item["traps"].get("honoured_voided_notice"):
        out["honoured_voided_notice"] = NAMES[ideal_idx(spec(srcs, nts))[0]]
    if item["traps"].get("counted_reprints"):
        out["counted_reprints"] = NAMES[ideal_idx(spec(srcs + [srcs[item["reprint_of"]]] * item["n_reprints"], live))[0]]
    if item["traps"].get("counted_decoy"):
        d = {"level": "year", "r": 0.9, "claim": item["decoy_year"]}
        out["counted_decoy"] = NAMES[ideal_idx(spec(srcs + [d, d], live))[0]]
    return out
