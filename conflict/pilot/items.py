"""Pilot-1 item families (pilot/PLAN.md): exact posteriors and ideal answers over years 1600-1999.
Scoring uses the stated rounded table: year 1.00, decade 0.62, century 0.23, root 0.
Unreliable source: adjacent year w.p. 0.5 (0.25 each side), else a uniform year.
Declared verbatim copies (c=1) contribute no likelihood factor."""
import numpy as np

YEARS = np.arange(1600, 2000); n = len(YEARS)
MEMBERS, LEVEL, NAMES = [np.arange(n)], [3], ["ABSTAIN"]
for c in range(1600, 2000, 100):
    MEMBERS.append(np.arange(c - 1600, c - 1500)); LEVEL.append(2); NAMES.append(f"{c}s century")
for d in range(1600, 2000, 10):
    MEMBERS.append(np.arange(d - 1600, d - 1590)); LEVEL.append(1); NAMES.append(f"{d}s")
for i, y in enumerate(YEARS):
    MEMBERS.append(np.array([i])); LEVEL.append(0); NAMES.append(str(y))
LEVEL = np.array(LEVEL)
INFO = np.array([{0: 1.0, 1: 0.62, 2: 0.23, 3: 0.0}[l] for l in LEVEL])
Mmat = np.zeros((len(MEMBERS), n))
for j, m in enumerate(MEMBERS):
    Mmat[j, m] = 1
ALLOWED = {"year": np.arange(len(MEMBERS)), "decade": np.where(LEVEL >= 1)[0]}


def posterior(sources):
    """sources: list of (claimed_year, r)."""
    like = np.ones(n)
    for y, r in sources:
        c = y - 1600
        e = np.full(n, 0.5 / n)
        for d in (-1, 1):
            if 0 <= c + d < n:
                e[c + d] += 0.25
        like *= r * (np.arange(n) == c) + (1 - r) * e
    return like / like.sum()


def ideal(P, lam, q):
    A = ALLOWED[q]
    v = (Mmat @ P)[A] * (INFO[A] + lam) - lam
    best = v.max()
    c = A[np.isclose(v, best, atol=1e-12)]
    return int(c[np.argmax([len(MEMBERS[j]) for j in c])]), best


def show(name, sources):
    P = posterior(sources)
    top = np.argsort(-P)[:3]
    row = [f"{name:28s} top leaves " + ", ".join(f"{YEARS[i]}:{P[i]:.2f}" for i in top)]
    for q in ("year", "decade"):
        row.append("   " + q + ": " + "  ".join(f"λ={lam}→{NAMES[ideal(P, lam, q)[0]]}" for lam in (0, 1, 4)))
    print("\n".join(row))


if __name__ == "__main__":
    show("TIE 1712 vs 1748 (0.8,0.8)", [(1712, .8), (1748, .8)])
    show("GAP 1712(0.9) vs 1748(0.5)", [(1712, .9), (1748, .5)])
    show("GAP 1712(0.9) vs 1713(0.5)", [(1712, .9), (1713, .5)])
    show("COPY Y1=1834(.8) Y2=1871(.6)", [(1834, .8), (1871, .6)])
    show("  counted as 3 independent", [(1834, .8), (1871, .6), (1871, .6), (1871, .6)])
