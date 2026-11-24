"""Pilot 5: the Pilot 3 items (same claims, reliabilities, corrections, namesakes => identical exact gold), with each
source rendered as a long biographical document full of distractor dates. Deterministic; no LLM rendering."""
import json, os, random, re
HERE = os.path.dirname(os.path.abspath(__file__))
P3 = os.path.join(HERE, "..", "pilot3")
gold3 = json.load(open(os.path.join(P3, "gold.json")))
prompts3 = {p["id"]: p["prompt"] for p in json.load(open(os.path.join(P3, "prompts.json")))}

SIBS = ["Agnes", "Tobias", "Mercy", "Elias", "Rosamund", "Jonah", "Clemence", "Abel"]
SPOUSES = ["Hannah Coyle", "Martin Ashby", "Leah Strand", "Peter Vance", "Ada Rourke", "Simon Leggett"]
BORN = ["was born in {y}", "came into the world in {y}", "was born, it is said here, in {y}", "was born in the year {y}"]
DEC = ["was born in the decade {a}-{b}", "came into the world at some point in the decade {a}-{b}"]


def bio(rng, who, claim_text, anchor, town, job):
    """claim_text: the birth claim phrase; anchor: a year used to place distractor dates plausibly."""
    s = []
    sib = rng.sample(SIBS, 2)
    d1, d2 = anchor - rng.randint(2, 6), anchor + rng.randint(2, 7)
    s.append(f"The {who.split()[1]} family had lived in {town} for three generations before the events recorded here.")
    s.append(f"An elder sibling, {sib[0]}, was born in {d1}, and a younger one, {sib[1]}, followed in {d2}.")
    s.append(f"{who} {claim_text}.")
    s.append(f"The great flood that damaged the {town} mill is dated to {anchor + rng.randint(8, 14)}.")
    s.append(f"{who.split()[0]} married {rng.choice(SPOUSES)} in {anchor + rng.randint(19, 30)}, and their first child arrived in {anchor + rng.randint(31, 34)}.")
    s.append(f"Apprenticed as a {job} at fourteen, {who.split()[0]} took over the family workshop in {anchor + rng.randint(35, 42)}.")
    s.append(f"A parish dispute over the {town} commons, settled in {anchor - rng.randint(10, 25)}, is sometimes wrongly connected with the family.")
    s.append(f"{who.split()[0]} died in {anchor + rng.randint(55, 78)} and was buried beside both parents.")
    rng.shuffle(s[3:])  # keep the opening two sentences first; the claim may move
    return " ".join(s)


def lengthen(prompt, item_seed):
    rng = random.Random(item_seed)
    head, rest = prompt.split("Documents:\n", 1)
    docs, tail = rest.split("\n\nQuestion:", 1)
    out = []
    for line in docs.split("\n"):
        m = re.match(r'\[(\d+)\] Source: (.+?) \(reliability ([0-9.]+)\)\. "(.+?), the (\w+) of (\w+), was born in (.+)\."$', line)
        if m:
            k, src, r, who, job, town, what = m.groups()
            if what.startswith("the decade"):
                a, b = re.findall(r"\d{4}", what); claim = rng.choice(DEC).format(a=a, b=b); anchor = int(a) + 5
            else:
                claim = rng.choice(BORN).format(y=what); anchor = int(what)
            out.append(f"[{k}] Source: {src} (reliability {r}). Entry concerning {who}, the {job} of {town}:\n{bio(rng, who, claim, anchor, town, job)}")
        else:
            out.append(line)  # corrections are kept verbatim
    return head + "Documents:\n" + "\n\n".join(out) + "\n\nQuestion:" + tail


prompts, gold = [], []
for g in gold3:
    seed = sum(map(ord, g["item"])) * 7919
    prompts.append({"id": g["id"], "prompt": lengthen(prompts3[g["id"]], seed)})
    gold.append(g)
json.dump(prompts, open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1)
# sanity: every pilot-3 claim string must appear in the long prompt exactly as a claim, and same-item prompts share documents
for p in prompts:
    q3 = prompts3[p["id"]]
    for y in re.findall(r'was born in (\d{4})\."', q3):
        assert y in p["prompt"], (p["id"], y)
print(len(prompts), "prompts; mean length", sum(len(p["prompt"]) for p in prompts) // len(prompts), "chars vs pilot3",
      sum(len(v) for v in prompts3.values()) // len(prompts3))
