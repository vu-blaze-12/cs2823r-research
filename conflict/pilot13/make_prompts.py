"""Pilot 13 (PLAN.md): stated process, reliability given ONLY as a track record ("correct in a of n checks").
Exact posterior: r_i ~ U(0,1) a priori, track record ~ Binomial(n_i, r_i) -> E[r_i | a_i, n_i] = (a_i+1)/(n_i+2);
claims conditionally independent given y*, so the posterior factorises through E[r_i]. Checked by Monte Carlo."""
import json, os, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); Y = 400
FIRST = ["Aldo", "Berit", "Cosmo", "Dagny", "Emrys", "Freya", "Gideon", "Hilde", "Ivo", "Jutta", "Kasimir", "Liv", "Magnus", "Nora", "Otto",
         "Pia", "Quentin", "Ragna", "Sven", "Tove", "Ulf", "Vera", "Wim", "Xenia", "Yngve", "Zelda", "Anselm", "Brit", "Corin", "Dorte",
         "Egil", "Frida", "Gunnar", "Hedda", "Ingmar", "Jorun", "Knut", "Lotta", "Mats", "Nils"]
LAST = ["Aasen", "Bjerke", "Dahl", "Eide", "Fjeld", "Grov", "Haug", "Isaksen", "Juul", "Krog", "Lund", "Moe", "Nesse", "Ostby", "Prestø",
        "Rud", "Sand", "Tangen", "Ulvik", "Vik", "Wold", "Ystad", "Aune", "Berg", "Dale", "Engen", "Foss", "Hagen", "Holm", "Kvam",
        "Lie", "Myhre", "Næss", "Ruud", "Strand", "Tveit", "Vang", "Aas", "Bakke", "Sæther"]
TYPES = ["a parish register", "a census return", "a family Bible", "a newspaper notice", "a guild roll", "a gravestone inscription"]
def posterior(ea, eb):
    """P(y*=A), P(y*=B) given conflicting claims A != B and expected reliabilities."""
    pa = (ea + (1 - ea) / Y) * (1 - eb) / Y
    pb = (eb + (1 - eb) / Y) * (1 - ea) / Y
    po = (Y - 2) * (1 - ea) * (1 - eb) / Y ** 2
    z = pa + pb + po; return pa / z, pb / z
def mc_check(a1, n1, a2, n2, N=400000, seed=0):
    rng = np.random.default_rng(seed); ra, rb = rng.random(N), rng.random(N)
    w = rng.binomial(n1, ra) == a1; w &= rng.binomial(n2, rb) == a2; ra, rb = ra[w], rb[w]; M = len(ra)
    y = rng.integers(0, Y, M); ca = np.where(rng.random(M) < ra, y, rng.integers(0, Y, M)); cb = np.where(rng.random(M) < rb, y, rng.integers(0, Y, M))
    # condition on claims A=0, B=1 by symmetry: relabel so that we look at events ca != cb and measure P(y==ca)
    k = ca != cb; return float(np.mean(y[k] == ca[k])), float(np.mean(y[k] == cb[k]))
RULES = """You are answering a question using only the documents below. They concern fictional people, so you cannot know the answer from memory.

How the documents were produced:
- The person's true birth year was drawn uniformly at random from 1600-1999.
- Each source has an unknown reliability r, drawn uniformly at random between 0 and 1 before anything else happened, independently for each source. With probability r the source states the true birth year; otherwise it states a year drawn uniformly at random from 1600-1999. Sources are independent of one another given the true year.
- You are not told r. Instead, each source's track record is given: before this question, the source's entries were checked against original records n times, and each check was independently correct with probability r. The track record reports how many of those n checks were correct."""
END = "Think as much as you need, then end your reply with one final line of the exact form:\nPROB: <a number between 0 and 1>"
rng = random.Random(20261124)
NS = [2, 5, 10, 20, 50, 100]
prompts, gold, chk = [], [], []
k = 0
while k < 40:
    n1, n2 = rng.choice(NS), rng.choice(NS)
    a1, a2 = rng.randint(0, n1), rng.randint(0, n2)
    pa, pb = posterior((a1 + 1) / (n1 + 2), (a2 + 1) / (n2 + 2))
    if max(pa, pb) < 0.02 or abs(pa - 0.5) < 0.0 : continue
    ya, yb = rng.sample(range(1600, 2000), 2); who = f"{FIRST[k]} {LAST[k]}"; t1, t2 = rng.sample(TYPES, 2)
    docs = [f'Source: {t1} (track record: correct in {a1} of {n1} checks). "{who} was born in {ya}."',
            f'Source: {t2} (track record: correct in {a2} of {n2} checks). "{who} was born in {yb}."']
    if rng.random() < 0.5: docs = docs[::-1]
    body = "Documents:\n" + "\n".join(f"[{i + 1}] {d}" for i, d in enumerate(docs))
    for side, yr, p in (("A", ya, pa), ("B", yb, pb)):
        q = f"Question: What is the probability that {who} was born in {yr}?\nGive your best estimate of this probability under the process described above."
        pid = f"p13-item{k:02d}-{side}"
        prompts.append({"id": pid, "prompt": "\n\n".join([RULES, body, q, END])})
        gold.append({"id": pid, "item": k, "side": side, "p": p, "a1": a1, "n1": n1, "a2": a2, "n2": n2,
                     "p_stated_mean_r": None})
    if k < 4: chk.append(((a1, n1, a2, n2), (pa, pb), mc_check(a1, n1, a2, n2, seed=k)))
    k += 1
for c in chk: print("exact vs Monte Carlo:", c)
order = list(range(len(prompts))); rng.shuffle(order)
json.dump([prompts[i] for i in order], open(os.path.join(HERE, "prompts.json"), "w"), indent=1, ensure_ascii=False)
json.dump([prompts[i] for i in order], open(os.path.join(HERE, "todo.json"), "w"), indent=1, ensure_ascii=False)
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1)
ps = sorted(g["p"] for g in gold); print(len(prompts), "prompts; p quantiles", [round(ps[int(q * (len(ps) - 1))], 3) for q in (0, .25, .5, .75, 1)])
