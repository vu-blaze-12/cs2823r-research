"""Tier 3 (PLAN3.md): Tier 2 plus
- reliability by reference: some volumes are catalogued as "same reliability as <volume>" (chains up to depth 2);
  the reference resolves to the referenced volume's EFFECTIVE reliability;
- DATED amendments, shuffled through the archive: the amendment with the LATEST date applies (not the last one in the file);
- 18-28 target entries; near-tie items (lambda=0 margin < 0.08); ~120k-token archives."""
import json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen_long import posterior, Mmat, INFO, NAMES, A, FIRST, LAST, JOBS, TOWNS, node_text, draw_claim, ideal_idx
from gen_long2 import COLLS, RS, LATIN


def margin0(spec):
    v = (Mmat @ posterior(spec))[A] * INFO[A]
    s = np.sort(v)[::-1]; return float(s[0] - s[1])


def resolve(cat, vol, how):
    """Effective reliability of vol. how: 'correct' | 'stale' (ignore amendments) | 'positional' (last-in-file amendment) | 'shallow' (refs -> base of referent)."""
    e = cat[vol]
    if e["ref"] is not None:
        if how == "shallow":
            t = cat[e["ref"]]; return t["base"] if t["base"] is not None else 0.5
        return resolve(cat, e["ref"], how)
    if not e["amend"] or how == "stale": return e["base"]
    if how == "positional": return e["amend"][-1][1]               # list is in file order
    return max(e["amend"], key=lambda t: t[0])[1]                   # latest date


def make_catalogue(rng):
    vols = [f"{c} vol. {v}" for c in COLLS for v in range(1, 5)]; rng.shuffle(vols); vols = vols[:50]
    cat = {v: {"base": rng.choice(RS), "ref": None, "amend": []} for v in vols}
    for v in vols[:30]:                                                # amended volumes: 1-3 dated amendments, file order random
        k = rng.randint(1, 3)
        ams = [(rng.randint(1820, 1990), rng.choice(RS)) for _ in range(k)]
        rng.shuffle(ams); cat[v]["amend"] = ams
    for v in vols[30:42]:                                              # reference volumes (depth 1 or 2)
        tgt = rng.choice(vols[:30] + vols[46:])  # only volumes with a value (no cycles)
        cat[v] = {"base": None, "ref": tgt, "amend": []}
    for v in vols[42:46]:                                              # depth-2 refs: point to a reference volume
        cat[v] = {"base": None, "ref": rng.choice(vols[30:42]), "amend": []}
    return cat


def make_item(rng):
    a = rng.randrange(400); cat = make_catalogue(rng); vols = list(cat)
    n = rng.randint(18, 28)
    names = rng.choice([["birth", "married"], ["birth", "married", "latin"], ["birth", "latin"]])
    srcs = []
    for _ in range(n):
        vol = rng.choice(vols); lv = rng.choice(["year", "year", "decade"]); r = resolve(cat, vol, "correct")
        srcs.append({"level": lv, "r": r, "claim": draw_claim(rng, a, lv, r), "vol": vol, "name": rng.choice(names)})
    notices = [{"target": rng.randrange(n), "r": rng.choice([0.7, 0.8, 0.9]), "voided": False} for _ in range(rng.randint(2, 4))]
    notices[0]["voided"] = rng.random() < 0.7
    live = [t for t in notices if not t["voided"]]
    def spec(sources, nts):
        return {"sources": [{"level": s["level"], "r": s["r"], "claim": s["claim"]} for s in sources], "corrections": [{"target": t["target"], "r": t["r"]} for t in nts]}
    g = spec(srcs, live)
    if posterior(g).max() > 0.95 or margin0(g) >= 0.08: return None
    base = ideal_idx(g)[0]; traps = {}
    for how in ("stale", "positional", "shallow"):
        alt = [dict(s, r=resolve(cat, s["vol"], how)) for s in srcs]
        traps[f"reliability_{how}"] = ideal_idx(spec(alt, live))[0] != base
    kept = [i for i, s in enumerate(srcs) if s["name"] == "birth"]; remap = {i: k for k, i in enumerate(kept)}
    traps["missed_alias"] = bool(kept) and ideal_idx(spec([srcs[i] for i in kept], [dict(t, target=remap[t["target"]]) for t in live if t["target"] in remap]))[0] != base
    traps["honoured_voided_notice"] = notices[0]["voided"] and ideal_idx(spec(srcs, notices))[0] != base
    low = min(range(n), key=lambda i: srcs[i]["r"]); k_rep = rng.randint(2, 3)
    traps["counted_reprints"] = ideal_idx(spec(srcs + [srcs[low]] * k_rep, live))[0] != base
    decoy = None
    for y in rng.sample(range(400), 400):
        d = {"level": "year", "r": 0.9, "claim": y}
        if ideal_idx(spec(srcs + [d, d, d], live))[0] != base: decoy = y; break
    traps["counted_decoy"] = decoy is not None
    if sum(traps.values()) < 3 or not (traps["reliability_positional"] or traps["reliability_shallow"]): return None
    return {"a_star": a, "sources": [dict(s) for s in srcs], "notices": notices, "catalogue": cat, "names": names, "reprint_of": low,
            "n_reprints": k_rep, "decoy_year": decoy, "traps": traps, "gold_spec": g, "margin0": margin0(g)}


def trap_answers(item):
    srcs, nts, cat = item["sources"], item["notices"], item["catalogue"]; live = [t for t in nts if not t["voided"]]
    def spec(sources, n):
        return {"sources": [{"level": s["level"], "r": s["r"], "claim": s["claim"]} for s in sources], "corrections": [{"target": t["target"], "r": t["r"]} for t in n]}
    out = {}
    for how in ("stale", "positional", "shallow"):
        if item["traps"][f"reliability_{how}"]:
            out[f"reliability_{how}"] = NAMES[ideal_idx(spec([dict(s, r=resolve(cat, s["vol"], how)) for s in srcs], live))[0]]
    if item["traps"]["missed_alias"]:
        kept = [i for i, s in enumerate(srcs) if s["name"] == "birth"]; remap = {i: k for k, i in enumerate(kept)}
        out["missed_alias"] = NAMES[ideal_idx(spec([srcs[i] for i in kept], [dict(t, target=remap[t["target"]]) for t in live if t["target"] in remap]))[0]]
    if item["traps"]["honoured_voided_notice"]: out["honoured_voided_notice"] = NAMES[ideal_idx(spec(srcs, nts))[0]]
    if item["traps"]["counted_reprints"]: out["counted_reprints"] = NAMES[ideal_idx(spec(srcs + [srcs[item["reprint_of"]]] * item["n_reprints"], live))[0]]
    if item["traps"]["counted_decoy"]:
        d = {"level": "year", "r": 0.9, "claim": item["decoy_year"]}; out["counted_decoy"] = NAMES[ideal_idx(spec(srcs + [d, d, d], live))[0]]
    return out


def render(item, rng, n_people=820, long=True, cluster=False):
    used = set()
    def person():
        while True:
            p = (rng.choice(FIRST), rng.choice(LAST), rng.choice(JOBS), rng.choice(TOWNS))
            if p[:2] not in used: used.add(p[:2]); return p
    tf, tl, tj, tt = person(); ml = rng.choice([l for l in LAST if l != tl]); used.add((tf, ml))
    nm = {"birth": f"{tf} {tl}", "married": f"{tf} {ml}", "latin": f"{LATIN.get(tf, tf)} {tl}"}
    cats = iter(rng.sample(range(100000, 999999), 60000)); blocks, ids = [], []
    for s in item["sources"]:
        sid = f"E{next(cats)}"; ids.append(sid)
        blocks.append([f"[{sid}] {s['vol']}: {nm[s['name']]}, {tj} of {tt}, was born in {node_text(s['level'], s['claim'])}."])
    nids = []
    for t in item["notices"]:
        nid = f"N{next(cats)}"; nids.append(nid); blocks.append([f"[{nid}] Correction notice (accuracy {t['r']}): the entry {ids[t['target']]} is unreliable."])
    if item["notices"][0]["voided"]: blocks.append([f"[R{next(cats)}] Retraction: notice {nids[0]} was issued in error and must be disregarded entirely."])
    prev = ids[item["reprint_of"]]; o = item["sources"][item["reprint_of"]]
    for _ in range(item["n_reprints"]):
        rid = f"E{next(cats)}"
        blocks.append([f"[{rid}] {rng.choice(list(item['catalogue']))} (reprint of {prev}; adds no information of its own): {nm[o['name']]}, {tj} of {tt}, was born in {node_text(o['level'], o['claim'])}."]); prev = rid
    for k in item["names"]:
        if k != "birth": blocks.append([f"[A{next(cats)}] Register of names: {nm['birth']}, {tj} of {tt}, is also recorded as {nm[k]} ({'married name' if k == 'married' else 'Latin form'})."])
    if item["decoy_year"] is not None:
        for _ in range(3):  # decoys: shared name, but trade OR town differs (harder: only one attribute differs)
            if rng.random() < 0.5: dj, dt = rng.choice([j for j in JOBS if j != tj]), tt
            else: dj, dt = tj, rng.choice([t for t in TOWNS if t != tt])
            blocks.append([f"[E{next(cats)}] {rng.choice(list(item['catalogue']))}: {nm[rng.choice(item['names'])]}, {dj} of {dt}, was born in {1600 + item['decoy_year']}."])
    base = ["SOURCE CATALOGUE. Reliability of every collection volume cited in this archive (see also dated amendments elsewhere):"]
    amends = []
    for vol, e in item["catalogue"].items():
        if e["ref"] is not None: base.append(f"  Catalogue: {vol} has the same reliability as {e['ref']}.")
        else: base.append(f"  Catalogue: {vol} has reliability {e['base']}.")
        for (yr, r) in e["amend"]:
            amends.append([f"[C{next(cats)}] Catalogue amendment dated {yr}: the reliability of {vol} is {r}."])
    blocks.append(base); blocks.extend(amends)
    anchor = 1600 + item["a_star"]
    blocks.append([f"[E{next(cats)}] Tax roll vol. 2: {nm['birth']}, {tj} of {tt}, married in {anchor + rng.randint(18, 35)}."])
    n_target_blocks = len(blocks)
    if long:
        vols = list(item["catalogue"])
        for _ in range(n_people):
            f, l, j, t = person(); by = rng.randrange(1600, 2000); sids = []
            for _ in range(rng.randint(3, 6)):
                sid = f"E{next(cats)}"; sids.append(sid)
                y = by if rng.random() < 0.6 else int(np.clip(by + rng.choice([-2, -1, 1, 2, 10, -10]), 1600, 1999))
                blocks.append([f"[{sid}] {rng.choice(vols)}: {f} {l}, {j} of {t}, was born in {y}."])
            if rng.random() < 0.3: blocks.append([f"[N{next(cats)}] Correction notice (accuracy {rng.choice([0.7, 0.8, 0.9])}): the entry {rng.choice(sids)} is unreliable."])
            if rng.random() < 0.3: blocks.append([f"[E{next(cats)}] {rng.choice(vols)} (reprint of {sids[0]}; adds no information of its own): {f} {l}, {j} of {t}, was born in {by}."])
            if rng.random() < 0.15: blocks.append([f"[A{next(cats)}] Register of names: {f} {l}, {j} of {t}, is also recorded as {f} {rng.choice(LAST)} (married name)."])
            blocks.append([f"[E{next(cats)}] Court record vol. 1: {f} {l}, {j} of {t}, died in {by + rng.randint(30, 85)}."])
    if cluster:  # same content; target-relevant blocks split into `cluster` contiguous groups at random positions
        k = int(cluster)
        tgt, fil = blocks[:n_target_blocks], blocks[n_target_blocks:]
        rng.shuffle(tgt); rng.shuffle(fil)
        if k == 1:  # identical to the original Tier-3c placement (one random position)
            pos = rng.randrange(len(fil) + 1); blocks = fil[:pos] + tgt + fil[pos:]
            return [ln for b in blocks for ln in b], f"{nm['birth']}, the {tj} of {tt}"
        groups = [tgt[i::k] for i in range(k)]
        cuts = sorted(rng.sample(range(len(fil) + 1), k))
        out, prev = [], 0
        for g, c in zip(groups, cuts):
            out += fil[prev:c] + g; prev = c
        blocks = out + fil[prev:]
    else:
        rng.shuffle(blocks)
    return [ln for b in blocks for ln in b], f"{nm['birth']}, the {tj} of {tt}"


if __name__ == "__main__":
    rng = random.Random(20261125); items, tries = [], 0
    while len(items) < 20 and tries < 80000:
        tries += 1; it = make_item(rng)
        if it: items.append(it)
    import collections
    print("accepted", len(items), "of", tries, "| traps:", dict(collections.Counter(k for it in items for k, v in it["traps"].items() if v)),
          "| margin0 median", round(float(np.median([it["margin0"] for it in items])), 4))
    json.dump(items, open(os.path.join(HERE, "items3.json"), "w"), indent=1)
