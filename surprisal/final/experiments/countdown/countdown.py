"""Countdown game: exact verifier, brute-force solver, step parsing.

All arithmetic is exact (fractions.Fraction). An instance is 4 numbers and a
target; a solution is an expression using each number exactly once with
+ - * / that evaluates exactly to the target. Intermediate values may be any
rational (we do not impose the TV-show positivity/integrality rule), so the
verifier and the solver agree on what counts as a solution.
"""
from __future__ import annotations

import ast
import itertools
import re
from collections import Counter
from fractions import Fraction
from functools import lru_cache

OPS = "+-*/"


def apply(a: Fraction, op: str, b: Fraction):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        return None if b == 0 else a / b
    raise ValueError(op)


# ---------------------------------------------------------------- solver
@lru_cache(maxsize=None)
def solvable(state: tuple, target: Fraction) -> bool:
    """state: sorted tuple of Fractions. True iff some combination reaches target."""
    if len(state) == 1:
        return state[0] == target
    n = len(state)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            rest = [state[k] for k in range(n) if k != i and k != j]
            for op in OPS:
                if op in "+*" and i > j:
                    continue
                v = apply(state[i], op, state[j])
                if v is None:
                    continue
                if solvable(tuple(sorted(rest + [v])), target):
                    return True
    return False


def first_ops(nums, target):
    """All first operations on two original numbers, labelled valid/invalid.

    Returns list of dicts {a, op, b, v, valid} with a,b ints from the instance.
    Commutative ops are listed once with a >= b; '-' and '/' in both orders.
    A first op is *valid* iff the resulting 3-number state is still solvable,
    i.e. it is the first step of at least one solution.
    """
    target = Fraction(target)
    out, seen = [], set()
    nums = list(nums)
    for i, j in itertools.permutations(range(4), 2):
        a, b = nums[i], nums[j]
        for op in OPS:
            if op in "+*" and a < b:
                continue
            key = (a, op, b)
            if key in seen:
                continue
            seen.add(key)
            v = apply(Fraction(a), op, Fraction(b))
            if v is None:
                continue
            rest = [Fraction(nums[k]) for k in range(4) if k not in (i, j)]
            ok = solvable(tuple(sorted(rest + [v])), target)
            out.append(dict(a=a, op=op, b=b, v=v, valid=ok))
    return out


def all_solutions(nums, target):
    """Enumerate solutions as step sequences [(x, op, y, v), ...] (3 steps).

    Different orderings of independent steps count as different sequences,
    which is what we want: they are different reasoning prefixes.
    """
    target = Fraction(target)
    sols = []

    def rec(state, steps):
        if len(state) == 1:
            if state[0] == target:
                sols.append(list(steps))
            return
        n = len(state)
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                for op in OPS:
                    if op in "+*" and state[i] < state[j]:
                        continue
                    if op in "+*" and state[i] == state[j] and i > j:
                        continue
                    v = apply(state[i], op, state[j])
                    if v is None:
                        continue
                    rest = [state[k] for k in range(n) if k not in (i, j)]
                    rec(rest + [v], steps + [(state[i], op, state[j], v)])

    rec([Fraction(x) for x in nums], [])
    # dedupe (duplicate numbers create duplicates)
    uniq, seen = [], set()
    for s in sols:
        k = tuple(s)
        if k not in seen:
            seen.add(k)
            uniq.append(s)
    return uniq


# ---------------------------------------------------------------- verifier
_ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Add, ast.Sub,
            ast.Mult, ast.Div, ast.USub, ast.UAdd)


def _eval(node, used):
    if isinstance(node, ast.Expression):
        return _eval(node.body, used)
    if isinstance(node, ast.Constant):
        if not isinstance(node.value, int):
            raise ValueError("non-int literal")
        used.append(node.value)
        return Fraction(node.value)
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, used)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp):
        a, b = _eval(node.left, used), _eval(node.right, used)
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}[type(node.op)]
        v = apply(a, op, b)
        if v is None:
            raise ZeroDivisionError
        return v
    raise ValueError(type(node))


def normalize_expr(s: str) -> str:
    s = s.replace("×", "*").replace("x", "*").replace("X", "*").replace("÷", "/")
    s = s.replace("−", "-").replace("–", "-").replace("\\times", "*").replace("\\div", "/")
    s = s.replace("[", "(").replace("]", ")").replace("{", "(").replace("}", ")")
    s = s.replace("$", "").replace("`", "").replace("\\", "")
    return s


def verify(expr: str, nums, target) -> bool:
    """True iff expr uses exactly the multiset nums and evaluates to target."""
    if expr is None:
        return False
    s = normalize_expr(expr).strip().rstrip(".")
    if "=" in s:  # "expr = 24" -> keep lhs; also handle "24 = expr"
        parts = [p.strip() for p in s.split("=") if p.strip()]
        cands = parts
    else:
        cands = [s]
    for c in cands:
        try:
            tree = ast.parse(c, mode="eval")
            if not all(isinstance(n, _ALLOWED) for n in ast.walk(tree)):
                continue
            used = []
            v = _eval(tree, used)
        except Exception:
            continue
        if Counter(used) == Counter(nums) and v == Fraction(target):
            return True
    return False


# ---------------------------------------------------------------- parsing model output
STEP_RE = re.compile(
    r"(-?\d+(?:\.\d+)?)\s*([+\-*/×x÷−])\s*(-?\d+(?:\.\d+)?)\s*=\s*(-?\d+(?:\.\d+)?(?:/\d+)?)")
ANS_RE = re.compile(r"answer\s*[:：]\s*(.+)", re.I)


def parse_steps(text: str):
    """Return list of (a, op, b, claimed_result) parsed per line, in order."""
    steps = []
    for line in text.split("\n"):
        m = STEP_RE.search(line)
        if m:
            a, op, b, r = m.groups()
            op = {"×": "*", "x": "*", "÷": "/", "−": "-"}.get(op, op)
            steps.append((a, op, b, r))
    return steps


def parse_answer(text: str):
    m = None
    for m in ANS_RE.finditer(text):
        pass
    if m is None:
        return None
    ans = m.group(1).strip().split("\n")[0]
    return ans


def canon_step(a, op, b):
    """Semantic identity of a step: operands + op, modulo commutativity."""
    try:
        a, b = Fraction(a), Fraction(b)
    except Exception:
        return None
    if op in "+*" and a < b:
        a, b = b, a
    return (str(a), op, str(b))


def first_step_canon(text: str):
    st = parse_steps(text)
    if not st:
        return None
    a, op, b, _ = st[0]
    return canon_step(a, op, b)


def is_success(text: str, nums, target) -> bool:
    return verify(parse_answer(text), nums, target)


if __name__ == "__main__":
    nums, t = (25, 17, 3, 8), 90
    print(first_ops(nums, t))
    print(len(all_solutions(nums, t)))
    assert verify("(25 + 17) * 3 - 36", (25, 17, 3, 36), 90)
    print(parse_steps("25 + 17 = 42\n42 × 3 = 126\nAnswer: (25+17)*3"))
