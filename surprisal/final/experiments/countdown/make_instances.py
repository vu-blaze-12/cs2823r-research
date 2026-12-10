"""Generate a candidate pool of solvable Countdown instances with metadata.

Each instance: 4 numbers, a target built from a random expression with positive
integer intermediates, plus brute-force solution statistics.
Output: data/pool.jsonl
"""
import json
import os
import random
from fractions import Fraction

from countdown import all_solutions, first_ops

random.seed(2823)
OUT = os.path.join(os.path.dirname(__file__), "data", "pool.jsonl")


def random_target(nums):
    xs = [Fraction(x) for x in nums]
    random.shuffle(xs)
    while len(xs) > 1:
        i, j = random.sample(range(len(xs)), 2)
        a, b = xs[i], xs[j]
        op = random.choice("+-*/")
        if op == "-" and a < b:
            a, b = b, a
        if op == "/" and b == 0:
            return None
        v = {"+": a + b, "-": a - b, "*": a * b, "/": a / b if b else None}[op]
        if v is None or v <= 0 or v.denominator != 1:
            return None
        xs = [xs[k] for k in range(len(xs)) if k not in (i, j)] + [v]
    return int(xs[0])


def easy_target(nums):
    """Additive/one-product targets: the 'easy' stratum (model needs some p ~ 0.1-0.5)."""
    a, b, c, d = nums
    form = random.choice(["sum", "prod_plus", "sum_minus"])
    if form == "sum":
        return a + b + c + d
    if form == "prod_plus":
        return a * b + c + d
    return a + b + c - d if a + b + c - d > 0 else None


def main(n=400, n_easy=60):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    pool, seen = [], set()
    while len(pool) < n:
        style = random.choice(["small", "mixed", "big"])
        if style == "small":
            nums = [random.randint(1, 15) for _ in range(4)]
        elif style == "mixed":
            nums = [random.randint(1, 15) for _ in range(2)] + [random.randint(10, 100) for _ in range(2)]
        else:
            nums = [random.randint(2, 100) for _ in range(4)]
        t = random_target(nums)
        if t is None or not (10 <= t <= 250):
            continue
        key = (tuple(sorted(nums)), t)
        if key in seen:
            continue
        seen.add(key)
        sols = all_solutions(nums, t)
        fo = first_ops(nums, t)
        nvalid = sum(f["valid"] for f in fo)
        pool.append(dict(id=f"c{len(pool):03d}", nums=nums, target=t, style=style,
                         n_solutions=len(sols), n_first=len(fo), n_valid_first=nvalid))
    while len(pool) < n + n_easy:
        nums = [random.randint(1, 20) for _ in range(4)]
        t = easy_target(nums)
        if t is None or not (10 <= t <= 250):
            continue
        key = (tuple(sorted(nums)), t)
        if key in seen:
            continue
        seen.add(key)
        sols = all_solutions(nums, t)
        fo = first_ops(nums, t)
        pool.append(dict(id=f"c{len(pool):03d}", nums=nums, target=t, style="easy",
                         n_solutions=len(sols), n_first=len(fo),
                         n_valid_first=sum(f["valid"] for f in fo)))
    with open(OUT, "w") as f:
        for r in pool:
            f.write(json.dumps(r) + "\n")
    import collections
    print(collections.Counter(min(r["n_solutions"], 50) // 10 for r in pool))
    print(collections.Counter(r["n_valid_first"] for r in pool))


if __name__ == "__main__":
    main()
