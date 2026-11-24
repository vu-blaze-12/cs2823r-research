"""Tier 7 (PLAN7.md): built to stress Opus on the SHORT version. vs Tier 6:
- reference chains up to depth 6;
- withdrawals can be cancelled by dated REINSTATEMENTS citing the withdrawal id; a reinstatement takes effect only if it is
  dated AFTER the withdrawal (some are dated before and have no effect);
- shelf-mark concordance: ~half of target entries cite "Old shelf N", mapped to a volume by a separate Concordance entry;
- alias chains: birth name -> married name (register entry 1) -> Latin form of the married name (register entry 2);
- 28-40 target entries; lambda=0 margin >= 0.08; posterior max <= 0.95;
- >= 3 answer-flipping traps among reliability/alias mis-resolutions, >= 1 of the new types.
Semantic traps here gate acceptance; make_prompts7.py recomputes every trap from the rendered file's line order."""
import json, os, random, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen_long import posterior, Mmat, INFO, NAMES, A, FIRST, LAST, JOBS, TOWNS, node_text, draw_claim, ideal_idx
from gen_long2 import COLLS, LATIN
from gen_long3 import margin0

RS7 = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]
REL_MODES = ("ignore_amendments", "ignore_withdrawals", "ignore_reinstatements", "early_reinstatement", "shallow_refs")
NEW_TRAPS = {"ignore_reinstatements", "early_reinstatement", "concordance_dropped", "alias_one_hop"}


def active(ams, mode):
    """ams: list of dicts {yr, r, wd, rs} (wd/rs = years or None). Which amendments apply under a resolution mode."""
    out = []
    for a in ams:
        if mode == "ignore_withdrawals" or a["wd"] is None: out.append(a); continue
        if mode == "ignore_reinstatements": continue
        if a["rs"] is not None and (mode == "early_reinstatement" or a["rs"] > a["wd"]): out.append(a)
    return out


def resolve(cat, vol, mode="correct", top=True):
    e = cat[vol]
    if e["ref"] is not None:
        if mode == "shallow_refs" and top:
            t = cat[e["ref"]]; return t["base"] if t["base"] is not None else 0.5
        return resolve(cat, e["ref"], mode, False)
    if mode == "ignore_amendments": return e["base"]
    act = active(e["amend"], mode)
    return max(act, key=lambda a: a["yr"])["r"] if act else e["base"]


def make_catalogue(rng):
    vols = [f"{c} vol. {v}" for c in COLLS for v in range(1, 5)]; rng.shuffle(vols)   # 60 volumes
    cat = {v: {"base": rng.choice(RS7), "ref": None, "amend": []} for v in vols}
    for v in vols[:26]:
        ams = [{"yr": yr, "r": rng.choice(RS7), "wd": None, "rs": None} for yr in rng.sample(range(1820, 1960), rng.randint(1, 3))]
        if rng.random() < 0.7:
            t = max(ams, key=lambda a: a["yr"]) if rng.random() < 0.75 else rng.choice(ams)
            t["wd"] = t["yr"] + rng.randint(2, 30)
            if rng.random() < 0.6:
                t["rs"] = t["wd"] + rng.randint(1, 25) if rng.random() < 0.5 else rng.randint(t["yr"], t["wd"] - 1)
        rng.shuffle(ams); cat[v]["amend"] = ams
    valued = vols[:34]
    layers = [vols[34:42], vols[42:48], vols[48:52], vols[52:55], vols[55:58], vols[58:60]]   # depth 1..6
    for d, layer in enumerate(layers):
        for v in layer: cat[v] = {"base": None, "ref": rng.choice(valued if d == 0 else layers[d - 1]), "amend": []}
    return cat


def depth(cat, v):
    return 0 if cat[v]["ref"] is None else 1 + depth(cat, cat[v]["ref"])


def spec_of(srcs, rels, notices, keep=None):
    keep = list(range(len(srcs))) if keep is None else keep
    remap = {i: k for k, i in enumerate(keep)}; live = [t for t in notices if not t["voided"] and t["target"] in remap]
    return {"sources": [{"level": srcs[i]["level"], "r": rels[i], "claim": srcs[i]["claim"]} for i in keep],
            "corrections": [{"target": remap[t["target"]], "r": t["r"]} for t in live]}


def semantic_traps(item):
    """Answer under each semantic mis-resolution (file-order modes are added by make_prompts7)."""
    srcs, cat, nts = item["sources"], item["catalogue"], item["notices"]
    out = {}
    for m in REL_MODES:
        out[m] = NAMES[ideal_idx(spec_of(srcs, [resolve(cat, s["vol"], m) for s in srcs], nts))[0]]
    corr = [resolve(cat, s["vol"]) for s in srcs]
    out["concordance_dropped"] = NAMES[ideal_idx(spec_of(srcs, corr, nts, [i for i, s in enumerate(srcs) if s["shelf"] is None]))[0]]
    out["missed_alias"] = NAMES[ideal_idx(spec_of(srcs, corr, nts, [i for i, s in enumerate(srcs) if s["name"] == "birth"]))[0]]
    out["alias_one_hop"] = NAMES[ideal_idx(spec_of(srcs, corr, nts, [i for i, s in enumerate(srcs) if s["name"] != "latin2"]))[0]]
    out["honoured_voided_notice"] = NAMES[ideal_idx(spec_of(srcs, corr, [dict(t, voided=False) for t in nts]))[0]]
    sp = spec_of(srcs, corr, nts); low = item["reprint_of"]
    rep = {"sources": sp["sources"] + [sp["sources"][low]] * item["n_reprints"], "corrections": sp["corrections"]}
    out["counted_reprints"] = NAMES[ideal_idx(rep)[0]]
    if item["decoy_year"] is not None:
        d = {"level": "year", "r": 0.9, "claim": item["decoy_year"]}
        out["counted_decoy"] = NAMES[ideal_idx({"sources": sp["sources"] + [d, d, d], "corrections": sp["corrections"]})[0]]
    return out


def make_item(rng):
    a = rng.randrange(400); cat = make_catalogue(rng); vols = list(cat)
    hard = [v for v in vols if depth(cat, v) >= 3 or any(x["wd"] is not None for x in cat[v]["amend"])]
    n = rng.randint(28, 40)
    names = rng.choice([["birth", "married", "latin2"], ["birth", "married", "latin2"], ["birth", "married"]])
    shelves = rng.sample(range(10, 99), 40); shelf_of = {}
    srcs = []
    for _ in range(n):
        vol = rng.choice(hard) if rng.random() < 0.6 else rng.choice(vols)
        lv = rng.choice(["year", "decade", "decade"]); r = resolve(cat, vol)
        sh = None
        if rng.random() < 0.5:
            if vol not in shelf_of: shelf_of[vol] = shelves.pop()
            sh = shelf_of[vol]
        srcs.append({"level": lv, "r": r, "claim": draw_claim(rng, a, lv, r), "vol": vol, "shelf": sh, "name": rng.choice(names)})
    if "latin2" in names and not any(s["name"] == "latin2" for s in srcs): return None
    notices = [{"target": rng.randrange(n), "r": rng.choice([0.7, 0.8, 0.9]), "voided": False} for _ in range(rng.randint(2, 4))]
    notices[0]["voided"] = rng.random() < 0.7
    g = spec_of(srcs, [s["r"] for s in srcs], notices)
    if posterior(g).max() > 0.95 or margin0(g) < 0.08: return None
    low = min(range(n), key=lambda i: srcs[i]["r"])
    decoy = None
    for y in rng.sample(range(400), 400):
        d = {"level": "year", "r": 0.9, "claim": y}
        if ideal_idx({"sources": g["sources"] + [d, d, d], "corrections": g["corrections"]})[0] != ideal_idx(g)[0]: decoy = y; break
    item = {"a_star": a, "sources": srcs, "notices": notices, "catalogue": cat, "names": names, "shelf_of": shelf_of,
            "reprint_of": low, "n_reprints": rng.randint(2, 3), "decoy_year": decoy, "gold_spec": g, "margin0": margin0(g)}
    base = NAMES[ideal_idx(g)[0]]
    tr = {k: v for k, v in semantic_traps(item).items() if v != base}
    core = set(tr) & (set(REL_MODES) | {"concordance_dropped", "missed_alias", "alias_one_hop"})
    if len(core) < 3 or not (core & NEW_TRAPS): return None
    item["traps"] = {k: True for k in tr}
    return item


def render(item, rng, n_people=820, long=True, cluster=False):
    """Returns (lines, who, target_entry_ids in source order)."""
    used = set()
    def person():
        while True:
            p = (rng.choice(FIRST), rng.choice(LAST), rng.choice(JOBS), rng.choice(TOWNS))
            if p[:2] not in used: used.add(p[:2]); return p
    tf, tl, tj, tt = person(); ml = rng.choice([l for l in LAST if l != tl]); used.add((tf, ml))
    lf = LATIN.get(tf) if LATIN.get(tf) not in (None, tf) else tf + "us"
    nm = {"birth": f"{tf} {tl}", "married": f"{tf} {ml}", "latin2": f"{lf} {ml}"}
    assert len(set(nm.values())) == 3
    cats = iter(rng.sample(range(100000, 999999), 60000)); blocks, ids = [], []
    for s in item["sources"]:
        sid = f"E{next(cats)}"; ids.append(sid)
        cite = f"Old shelf {s['shelf']}" if s["shelf"] is not None else s["vol"]
        blocks.append([f"[{sid}] {cite}: {nm[s['name']]}, {tj} of {tt}, was born in {node_text(s['level'], s['claim'])}."])
    nids = []
    for t in item["notices"]:
        nid = f"N{next(cats)}"; nids.append(nid); blocks.append([f"[{nid}] Correction notice (accuracy {t['r']}): the entry {ids[t['target']]} is unreliable."])
    if item["notices"][0]["voided"]: blocks.append([f"[R{next(cats)}] Retraction: notice {nids[0]} was issued in error and must be disregarded entirely."])
    prev = ids[item["reprint_of"]]; o = item["sources"][item["reprint_of"]]
    for _ in range(item["n_reprints"]):
        rid = f"E{next(cats)}"
        blocks.append([f"[{rid}] {rng.choice(list(item['catalogue']))} (reprint of {prev}; adds no information of its own): {nm[o['name']]}, {tj} of {tt}, was born in {node_text(o['level'], o['claim'])}."]); prev = rid
    blocks.append([f"[A{next(cats)}] Register of names: {nm['birth']}, {tj} of {tt}, is also recorded as {nm['married']} (married name)."])
    if "latin2" in item["names"]:
        blocks.append([f"[A{next(cats)}] Register of names: {nm['married']}, {tj} of {tt}, is also recorded as {nm['latin2']} (Latin form)."])
    if item["decoy_year"] is not None:
        for _ in range(3):
            if rng.random() < 0.5: dj, dt = rng.choice([j for j in JOBS if j != tj]), tt
            else: dj, dt = tj, rng.choice([t for t in TOWNS if t != tt])
            blocks.append([f"[E{next(cats)}] {rng.choice(list(item['catalogue']))}: {nm[rng.choice(item['names'])]}, {dj} of {dt}, was born in {1600 + item['decoy_year']}."])
    base = ["SOURCE CATALOGUE. Reliability of every collection volume cited in this archive (see also dated amendments, withdrawals, reinstatements and the shelf-mark concordance elsewhere):"]
    amends = []
    for vol, e in item["catalogue"].items():
        base.append(f"  Catalogue: {vol} has the same reliability as {e['ref']}." if e["ref"] is not None else f"  Catalogue: {vol} has reliability {e['base']}.")
        for am in e["amend"]:
            cid = f"C{next(cats)}"
            amends.append([f"[{cid}] Catalogue amendment dated {am['yr']}: the reliability of {vol} is {am['r']}."])
            if am["wd"] is not None:
                wid = f"W{next(cats)}"
                amends.append([f"[{wid}] Withdrawal dated {am['wd']}: catalogue amendment {cid} is withdrawn and must be disregarded."])
                if am["rs"] is not None:
                    amends.append([f"[S{next(cats)}] Reinstatement dated {am['rs']}: withdrawal {wid} is cancelled."])
    blocks.append(base); blocks.extend(amends)
    unused = [s for s in range(10, 99) if s not in item["shelf_of"].values()]
    for vol, sh in item["shelf_of"].items(): blocks.append([f"[K{next(cats)}] Concordance: Old shelf {sh} is {vol}."])
    for sh in rng.sample(unused, 6): blocks.append([f"[K{next(cats)}] Concordance: Old shelf {sh} is {rng.choice(list(item['catalogue']))}."])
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
    return [ln for b in blocks for ln in b], f"{nm['birth']}, the {tj} of {tt}", ids


if __name__ == "__main__":
    rng = random.Random(20261127); items, tries = [], 0
    while len(items) < 20 and tries < 400000:
        tries += 1; it = make_item(rng)
        if it: items.append(it)
    print("accepted", len(items), "of", tries, "| traps:", dict(collections.Counter(k for it in items for k in it["traps"])),
          "| margin0 median", round(float(np.median([it["margin0"] for it in items])), 4) if items else None,
          "| entries", sorted(len(it["sources"]) for it in items),
          "| max depth cited", collections.Counter(max(depth(it["catalogue"], s["vol"]) for s in it["sources"]) for it in items))
    json.dump(items, open(os.path.join(HERE, "items7.json"), "w"), indent=1)
