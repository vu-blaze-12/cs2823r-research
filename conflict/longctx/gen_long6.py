"""Tier 6 (PLAN6.md): deeper dependencies at fixed length (~123k tokens), built to stress Sonnet.
vs Tier 3:
- reference chains up to depth 4 ("same reliability as" -> ... -> valued volume);
- WITHDRAWALS: a dated amendment can be withdrawn by a separate entry citing the amendment's identifier; the latest
  NON-withdrawn amendment applies (if all are withdrawn, the catalogue value applies);
- target entries preferentially cite deep-reference / amended-and-withdrawn volumes;
- the lambda=0 margin is >= 0.08 (no near-ties: errors should come from evidence gathering, not arithmetic);
- every item has >= 2 answer-flipping reliability traps among {stale, positional, shallow, withdrawn} and >= 4 traps total."""
import json, os, random, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen_long import posterior, Mmat, INFO, NAMES, A, FIRST, LAST, JOBS, TOWNS, node_text, draw_claim, ideal_idx
from gen_long2 import COLLS, RS, LATIN
from gen_long3 import margin0

REL_TRAPS = ("stale", "positional", "shallow", "withdrawn")


def resolve(cat, vol, how):
    """how: correct | stale (ignore amendments) | positional (last-in-file live amendment) | shallow (one hop: referent's
    catalogue value, 0.5 if the referent is itself a reference) | withdrawn (ignore withdrawals)."""
    e = cat[vol]
    if e["ref"] is not None:
        if how == "shallow":
            t = cat[e["ref"]]; return t["base"] if t["base"] is not None else 0.5
        return resolve(cat, e["ref"], how)
    ams = e["amend"] if how == "withdrawn" else [a for a in e["amend"] if not a[2]]
    if not ams or how == "stale": return e["base"]
    if how == "positional": return ams[-1][1]                        # file order
    return max(ams, key=lambda t: t[0])[1]                           # latest date


def make_catalogue(rng):
    vols = [f"{c} vol. {v}" for c in COLLS for v in range(1, 5)]; rng.shuffle(vols); vols = vols[:50]
    cat = {v: {"base": rng.choice(RS), "ref": None, "amend": []} for v in vols}
    for v in vols[:30]:
        k = rng.randint(1, 3)
        ams = [[yr, rng.choice(RS), False] for yr in rng.sample(range(1820, 1991), k)]
        if rng.random() < 0.6:                                        # withdraw the latest-dated amendment (or another)
            tgt = max(ams, key=lambda t: t[0]) if rng.random() < 0.75 else rng.choice(ams); tgt[2] = True
        rng.shuffle(ams); cat[v]["amend"] = [tuple(a) for a in ams]
    valued = vols[:30] + vols[47:]
    layers = [vols[30:38], vols[38:42], vols[42:45], vols[45:47]]     # depth 1..4
    for d, layer in enumerate(layers):
        for v in layer:
            cat[v] = {"base": None, "ref": rng.choice(valued if d == 0 else layers[d - 1]), "amend": []}
    return cat


def depth(cat, v):
    return 0 if cat[v]["ref"] is None else 1 + depth(cat, cat[v]["ref"])


def make_item(rng):
    a = rng.randrange(400); cat = make_catalogue(rng); vols = list(cat)
    hard = [v for v in vols if depth(cat, v) >= 2 or any(x[2] for x in cat[v]["amend"])]
    n = rng.randint(18, 28)
    names = rng.choice([["birth", "married"], ["birth", "married", "latin"], ["birth", "latin"]])
    srcs = []
    for _ in range(n):
        vol = rng.choice(hard) if rng.random() < 0.6 else rng.choice(vols)
        lv = rng.choice(["year", "year", "decade"]); r = resolve(cat, vol, "correct")
        srcs.append({"level": lv, "r": r, "claim": draw_claim(rng, a, lv, r), "vol": vol, "name": rng.choice(names)})
    notices = [{"target": rng.randrange(n), "r": rng.choice([0.7, 0.8, 0.9]), "voided": False} for _ in range(rng.randint(2, 4))]
    notices[0]["voided"] = rng.random() < 0.7
    live = [t for t in notices if not t["voided"]]
    def spec(sources, nts):
        return {"sources": [{"level": s["level"], "r": s["r"], "claim": s["claim"]} for s in sources], "corrections": [{"target": t["target"], "r": t["r"]} for t in nts]}
    g = spec(srcs, live)
    if posterior(g).max() > 0.95 or margin0(g) < 0.08: return None
    base = ideal_idx(g)[0]; traps = {}
    for how in REL_TRAPS:
        traps[f"reliability_{how}"] = ideal_idx(spec([dict(s, r=resolve(cat, s["vol"], how)) for s in srcs], live))[0] != base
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
    if sum(traps[f"reliability_{h}"] for h in REL_TRAPS) < 2 or sum(traps.values()) < 4: return None
    return {"a_star": a, "sources": [dict(s) for s in srcs], "notices": notices, "catalogue": cat, "names": names, "reprint_of": low,
            "n_reprints": k_rep, "decoy_year": decoy, "traps": traps, "gold_spec": g, "margin0": margin0(g)}


def trap_answers(item):
    srcs, nts, cat = item["sources"], item["notices"], item["catalogue"]; live = [t for t in nts if not t["voided"]]
    def spec(sources, n):
        return {"sources": [{"level": s["level"], "r": s["r"], "claim": s["claim"]} for s in sources], "corrections": [{"target": t["target"], "r": t["r"]} for t in n]}
    out = {}
    for how in REL_TRAPS:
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
    """cluster=False: every block at a random position. cluster=True: target-relevant blocks contiguous at one random position."""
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
        for _ in range(3):
            if rng.random() < 0.5: dj, dt = rng.choice([j for j in JOBS if j != tj]), tt
            else: dj, dt = tj, rng.choice([t for t in TOWNS if t != tt])
            blocks.append([f"[E{next(cats)}] {rng.choice(list(item['catalogue']))}: {nm[rng.choice(item['names'])]}, {dj} of {dt}, was born in {1600 + item['decoy_year']}."])
    base = ["SOURCE CATALOGUE. Reliability of every collection volume cited in this archive (see also dated amendments and withdrawals elsewhere):"]
    amends = []
    for vol, e in item["catalogue"].items():
        if e["ref"] is not None: base.append(f"  Catalogue: {vol} has the same reliability as {e['ref']}.")
        else: base.append(f"  Catalogue: {vol} has reliability {e['base']}.")
        for (yr, r, wd) in e["amend"]:
            cid = f"C{next(cats)}"
            amends.append([f"[{cid}] Catalogue amendment dated {yr}: the reliability of {vol} is {r}."])
            if wd: amends.append([f"[W{next(cats)}] Withdrawal dated {yr + rng.randint(1, 30)}: catalogue amendment {cid} is withdrawn and must be disregarded."])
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
    if cluster:
        tgt, fil = blocks[:n_target_blocks], blocks[n_target_blocks:]
        rng.shuffle(tgt); rng.shuffle(fil); pos = rng.randrange(len(fil) + 1); blocks = fil[:pos] + tgt + fil[pos:]
    else:
        rng.shuffle(blocks)
    return [ln for b in blocks for ln in b], f"{nm['birth']}, the {tj} of {tt}"


if __name__ == "__main__":
    rng = random.Random(20261126); items, tries = [], 0
    while len(items) < 20 and tries < 200000:
        tries += 1; it = make_item(rng)
        if it: items.append(it)
    print("accepted", len(items), "of", tries, "| traps:", dict(collections.Counter(k for it in items for k, v in it["traps"].items() if v)),
          "| margin0 median", round(float(np.median([it["margin0"] for it in items])), 4),
          "| max ref depth cited:", collections.Counter(max(depth(it["catalogue"], s["vol"]) for s in it["sources"]) for it in items))
    json.dump(items, open(os.path.join(HERE, "items6.json"), "w"), indent=1)
