"""Long-context conflict benchmark (longctx/PLAN.md).
Each item: an archive of ~1900 lines about ~290 fictional people. The target person's sources are scattered;
the archive also holds adversarial namesakes (same name, different trade/town), declared reprints of target
sources (no information), and correction notices that refer to sources by catalog number.
Exact gold: posterior from the target's original sources + corrections (pilot3/gen.py), reprints and namesakes excluded.
Items are rejection-sampled so that EACH trap present changes the ideal answer at lambda=0 if mishandled."""
import json, os, random, sys, copy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot3")); sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
from gen import posterior, YEARS
from items import Mmat, INFO, NAMES, ALLOWED
A = ALLOWED["year"]

FIRST = ["Ilsabet", "Teodric", "Corvane", "Maudrey", "Hesper", "Aurek", "Linnea", "Bastien", "Oriel", "Fenna", "Casimir", "Wenna", "Thadeus",
         "Eluned", "Rook", "Sabine", "Idris", "Marit", "Osric", "Delphine", "Ansel", "Briony", "Caspar", "Nell", "Perrin", "Odile", "Lazlo", "Signe",
         "Ferris", "Agathe", "Bram", "Cosima", "Dorran", "Eira", "Fitch", "Greer", "Hollis", "Isolde", "Jory", "Kestrel"]
LAST = ["Varkonen", "Malsund", "Ellish", "Penhallow", "Quillon", "Damsby", "Arkwell", "Thorne", "Vasque", "Holloway", "Brannoch", "Selwick", "Marrow",
        "Pellingham", "Dunmore", "Ashgrove", "Callender", "Rennick", "Sorrel", "Tamblyn", "Ostrander", "Fairweather", "Gisborne", "Lusk", "Wexley",
        "Corran", "Ibbotson", "Strand", "Mayhew", "Pruett", "Quayle", "Rushworth", "Tregarthen", "Upcott", "Vellacott", "Whitlock"]
JOBS = ["clockmaker", "cartographer", "weaver", "ferryman", "botanist", "printer", "surveyor", "organist", "glazier", "cooper", "apothecary", "mason"]
TOWNS = ["Orrin", "Halvard", "Calder", "Wrenfield", "Lorne", "Fallow", "Brennick", "Usk", "Saltmarsh", "Eldham", "Westmoor", "Brannock"]
SRCS = ["Parish register", "County census", "Family Bible", "Civil registry", "Guild roll", "Newspaper notice", "Biographical dictionary",
        "Gravestone survey", "Local almanac", "Town archive letter", "Ship's manifest", "School ledger", "Militia muster", "Tax roll", "Court record"]
LEVELS = ["year", "year", "decade"]
RS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]


def node_text(level, claim):
    return str(1600 + claim) if level == "year" else f"the decade {1600 + 10 * claim}-{1609 + 10 * claim}"


def ideal_idx(spec, lam=0):
    v = (Mmat @ posterior(spec))[A] * (INFO[A] + lam) - lam
    return int(A[int(np.argmax(v))]), float(np.max(v))


def draw_claim(rng, a, level, r):
    true = a if level == "year" else (a // 10)
    nn = 400 if level == "year" else 40
    if rng.random() < r: return int(true)
    if rng.random() < 0.5: return int(np.clip(true + rng.choice([-1, 1]), 0, nn - 1))
    return rng.randrange(nn)


def make_item(rng):
    """Returns (spec_for_gold, traps) or None. Traps: namesakes, reprints, corrections, each verified to matter."""
    a = rng.randrange(400)
    srcs = [{"level": rng.choice(LEVELS), "r": rng.choice(RS)} for _ in range(rng.randint(5, 8))]
    for s in srcs: s["claim"] = draw_claim(rng, a, s["level"], s["r"])
    corr = [{"target": rng.randrange(len(srcs)), "r": rng.choice([0.7, 0.8, 0.9])} for _ in range(rng.randint(1, 2))]
    spec = {"sources": srcs, "corrections": corr}
    P = posterior(spec)
    if P.max() > 0.9: return None
    base, _ = ideal_idx(spec)
    # trap 1: corrections must matter
    if ideal_idx({"sources": srcs, "corrections": []})[0] == base: return None
    # trap 2: reprints (declared copies) of the lowest-reliability source must flip the answer if counted as independent
    low = min(range(len(srcs)), key=lambda i: srcs[i]["r"])
    k_rep = rng.randint(2, 3)
    counted = {"sources": srcs + [dict(srcs[low]) for _ in range(k_rep)], "corrections": corr}
    if ideal_idx(counted)[0] == base: return None
    # trap 3: two namesakes, reliability 0.9, years chosen to flip the answer if counted
    best_alt = None
    for y in rng.sample(range(400), 400):
        ns = [{"level": "year", "r": 0.9, "claim": y}, {"level": "year", "r": 0.9, "claim": int(np.clip(y + rng.choice([-1, 0, 1]), 0, 399))}]
        if ideal_idx({"sources": srcs + ns, "corrections": corr})[0] != base:
            best_alt = ns; break
    if best_alt is None: return None
    return {"a_star": a, "sources": srcs, "corrections": corr, "reprint_of": low, "n_reprints": k_rep, "namesakes": best_alt}


def render(item, rng, n_people=290, long=True):
    """Returns list of lines and the target's identity."""
    used = set()
    def person():
        while True:
            p = (rng.choice(FIRST), rng.choice(LAST), rng.choice(JOBS), rng.choice(TOWNS))
            if p[:2] not in used: used.add(p[:2]); return p
    tf, tl, tj, tt = person()
    nj, nt = rng.choice([j for j in JOBS if j != tj]), rng.choice([t for t in TOWNS if t != tt])
    cat = rng.sample(range(1000, 9999), 4000); ci = iter(cat)
    blocks = []  # each block is a list of lines (kept contiguous), shuffled globally
    ids = []
    for i, s in enumerate(item["sources"]):
        sid = f"Src-{next(ci)}"; ids.append(sid)
        blocks.append([f"[{sid}] {rng.choice(SRCS)} (reliability {s['r']}): {tf} {tl}, {tj} of {tt}, was born in {node_text(s['level'], s['claim'])}."])
    for c in item["corrections"]:
        blocks.append([f"[Notice-{next(ci)}] Correction notice (accuracy {c['r']}): the entry {ids[c['target']]} is unreliable."])
    orig = item["sources"][item["reprint_of"]]
    for _ in range(item["n_reprints"]):
        blocks.append([f"[Src-{next(ci)}] {rng.choice(SRCS)} (reprint of {ids[item['reprint_of']]}; adds no information of its own): {tf} {tl}, {tj} of {tt}, was born in {node_text(orig['level'], orig['claim'])}."])
    for n in item["namesakes"]:
        blocks.append([f"[Src-{next(ci)}] {rng.choice(SRCS)} (reliability {n['r']}): {tf} {tl}, {nj} of {nt}, was born in {1600 + n['claim']}."])
    # non-birth facts about the target (irrelevant dates)
    anchor = 1600 + item["a_star"]
    blocks.append([f"[Src-{next(ci)}] {rng.choice(SRCS)} (reliability 0.8): {tf} {tl}, {tj} of {tt}, married in {anchor + rng.randint(18, 35)}."])
    blocks.append([f"[Src-{next(ci)}] {rng.choice(SRCS)} (reliability 0.7): {tf} {tl}, {tj} of {tt}, is recorded as a witness to a deed in {anchor + rng.randint(25, 50)}."])
    if long:
        for _ in range(n_people):
            f, l, j, t = person(); by = rng.randrange(1600, 2000)
            k = rng.randint(3, 7); sids = []
            for _ in range(k):
                sid = f"Src-{next(ci)}"; sids.append(sid)
                y = by if rng.random() < 0.6 else int(np.clip(by + rng.choice([-2, -1, 1, 2, 10, -10]), 1600, 1999))
                blocks.append([f"[{sid}] {rng.choice(SRCS)} (reliability {rng.choice(RS)}): {f} {l}, {j} of {t}, was born in {y}."])
            if rng.random() < 0.3:
                blocks.append([f"[Notice-{next(ci)}] Correction notice (accuracy {rng.choice([0.7, 0.8, 0.9])}): the entry {rng.choice(sids)} is unreliable."])
            if rng.random() < 0.3:
                blocks.append([f"[Src-{next(ci)}] {rng.choice(SRCS)} (reprint of {sids[0]}; adds no information of its own): {f} {l}, {j} of {t}, was born in {by}."])
            blocks.append([f"[Src-{next(ci)}] {rng.choice(SRCS)} (reliability {rng.choice(RS)}): {f} {l}, {j} of {t}, died in {by + rng.randint(30, 85)}."])
    rng.shuffle(blocks)
    lines = [ln for b in blocks for ln in b]
    return lines, f"{tf} {tl}, the {tj} of {tt}"


def baselines(item):
    """lambda=0 ideal under each mishandling (for difficulty reporting)."""
    s, c = item["sources"], item["corrections"]
    return {"ignore_corrections": ideal_idx({"sources": s, "corrections": []})[0],
            "count_reprints": ideal_idx({"sources": s + [dict(s[item["reprint_of"]]) for _ in range(item["n_reprints"])], "corrections": c})[0],
            "count_namesakes": ideal_idx({"sources": s + item["namesakes"], "corrections": c})[0]}


if __name__ == "__main__":
    rng = random.Random(20261123)
    items = []
    tries = 0
    while len(items) < 20:
        tries += 1
        it = make_item(rng)
        if it: items.append(it)
    print("accepted", len(items), "of", tries, "candidates")
    json.dump(items, open(os.path.join(HERE, "items.json"), "w"), indent=1)
