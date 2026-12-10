"""Main measurement: unhinted P(D|q), hint ladder, placements, paraphrases, misleading hint.

For each selected instance (data/selected_<model>.json):
  U      : N0 unhinted samples                                  -> P(D|q), first-op dist pi, nu
  h1     : prefix-force the model's modal surface form of the most frequent VALID first op
  h1_pr  : same step given in the user prompt ("Hint: start with ...")   (A1 test)
  h1_p1  : paraphrase 1 of the same op, prefix-forced (operands swapped / compact spacing)
  h1_p2  : paraphrase 2, prefix-forced ("First, a op b = c.")
  h2     : h1 + model's modal valid second line (from h1 samples), prefix-forced
  mis    : model's modal surface form of its most frequent INVALID first op, prefix-forced
  h1r    : a random valid first op != h1's op (canonical form), prefix-forced
Budget: BUDGET assistant tokens total; forced hint tokens count against it.
Teacher forcing: S(t|q) for every forced token prefix (joint tokenisation); for
successes under h1_pr, log P(z|q) and log P(z|q+hint) for an A1-free IS estimate.
Output: data/main_<model>.jsonl, one record per (instance, condition), checkpointed.
"""
import argparse
import json
import math
import os
import random
import time
import zlib
from collections import Counter

import numpy as np

from countdown import canon_step, first_ops, first_step_canon, is_success, parse_steps
from lm import LM, build_user

HERE = os.path.dirname(os.path.abspath(__file__))
BUDGET = 96  # total assistant tokens incl. forced hint tokens (successes start <40 tokens)
NL = None  # set from tokenizer


def fmt_op(op):
    return {"*": "*", "/": "/", "+": "+", "-": "-"}[op]


def fmt_val(v):
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def first_line_tokens(lm, row):
    """Token ids of the first line, through the first token containing a newline."""
    for i, t in enumerate(row):
        if "\n" in lm.tok.decode([t]):
            return tuple(row[: i + 1])
    return None


def nth_line_tokens(lm, row, n):
    """Token ids of lines [0, n) (through the n-th newline-containing token)."""
    cnt = 0
    for i, t in enumerate(row):
        if "\n" in lm.tok.decode([t]):
            cnt += 1
            if cnt == n:
                return tuple(row[: i + 1])
    return None


def run_cond(lm, inst, name, user, prefix, n, seed, extra=None):
    ids = lm.prompt_ids(user, prefix)
    base = lm.prompt_ids(user)
    m = len(ids) - len(base)
    texts, rows = lm.sample(ids, n, max_tokens=BUDGET - m, batch=min(n, 128), seed=seed)
    full = [prefix + x for x in texts]
    succ = [bool(is_success(x, inst["nums"], inst["target"])) for x in full]
    first = [first_step_canon(x) for x in full]
    rec = dict(id=inst["id"], cond=name, prefix=prefix, prefix_ids=ids[len(base):],
               n_prefix_tokens=m, n=n,
               k=int(sum(succ)), p=float(np.mean(succ)), succ=succ,
               first=[list(f) if f else None for f in first], texts=texts, rows=rows)
    if prefix:
        rec["S_bits"] = lm.surprisal_bits(user, prefix)
    if extra:
        rec.update(extra)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="1.5b")
    ap.add_argument("--nh", type=int, default=128, help="N for h1, h1_pr")
    ap.add_argument("--nh2", type=int, default=96, help="N for h2")
    ap.add_argument("--ns", type=int, default=64, help="N for paraphrases, mis, h1r")
    ap.add_argument("--sel", default=None, help="selection file (default selected_<model>.json)")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--n0", type=int, default=None, help="override unhinted N")
    ap.add_argument("--conds", default="U,h1,h1_pr,h1_p1,h1_p2,h2,mis,h1r")
    ap.add_argument("--cross_from", default=None,
                    help="model whose h1 to force on this model (cond 'hx', N = --nh)")
    args = ap.parse_args()
    conds = set(args.conds.split(","))
    sel = json.load(open(os.path.join(HERE, "data", args.sel or f"selected_{args.model}.json")))
    sel = sel[: args.limit] if args.limit else sel
    if args.n0:
        for s_ in sel:
            s_["n0"] = args.n0
    out = os.path.join(HERE, "data", f"main_{args.model}.jsonl")
    have = {}
    if os.path.exists(out):
        for l in open(out):
            r = json.loads(l)
            have[(r["id"], r["cond"])] = r
    other_h1 = {}
    if args.cross_from:
        for l in open(os.path.join(HERE, "data", f"main_{args.cross_from}.jsonl")):
            r = json.loads(l)
            if r["cond"] == "h1":
                other_h1[r["id"]] = (r["prefix"], r["h1_key"])
    lm = LM(args.model)

    def save(rec):
        with open(out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        have[(rec["id"], rec["cond"])] = rec

    for ii, inst in enumerate(sel):
        t0 = time.time()
        nums, T = inst["nums"], inst["target"]
        user = build_user(nums, T)
        sd = zlib.crc32(inst["id"].encode())
        rng = random.Random(sd)

        # ---- U: unhinted
        if (inst["id"], "U") not in have:
            save(run_cond(lm, inst, "U", user, "", inst["n0"], sd))
        U = have[(inst["id"], "U")]

        fo = first_ops(nums, T)
        valid = {canon_step(f["a"], f["op"], f["b"]): f for f in fo if f["valid"]}
        invalid = {canon_step(f["a"], f["op"], f["b"]): f for f in fo if not f["valid"]}
        pi = Counter(tuple(f) for f in U["first"] if f)

        def modal_surface(op_key, rows, firsts):
            """Most common first-line token sequence among samples whose FIRST LINE is step op_key
            (samples with a preamble line are excluded, so the hint is a true reasoning prefix)."""
            c = Counter()
            for r, f in zip(rows, firsts):
                if not f or tuple(f) != op_key:
                    continue
                lt = first_line_tokens(lm, r)
                if lt and first_step_canon(lm.tok.decode(list(lt))) == op_key \
                        and len(parse_steps(lm.tok.decode(list(lt)))) == 1:
                    c[lt] += 1
            return c.most_common(1)[0][0] if c else None

        def canonical(f):
            return f"{f['a']} {fmt_op(f['op'])} {f['b']} = {fmt_val(f['v'])}\n"

        # ---- choose h1: most frequent valid first op under the model
        vcounts = [(pi[k], k) for k in valid if pi[k] > 0]
        if vcounts:
            h1_key = max(vcounts)[1]
            tk = modal_surface(h1_key, U["rows"], U["first"])
            h1 = lm.tok.decode(list(tk)) if tk else canonical(valid[h1_key])
            h1_src = "model"
        else:
            h1_key = rng.choice(sorted(valid))
            h1 = canonical(valid[h1_key])
            h1_src = "canonical"
        f1 = valid[h1_key]
        meta = dict(h1_key=list(h1_key), h1_src=h1_src)

        if (inst["id"], "h1") not in have:
            save(run_cond(lm, inst, "h1", user, h1, args.nh, sd + 1, meta))
        H1 = have[(inst["id"], "h1")]

        # ---- A1: hint in the prompt
        if "h1_pr" in conds and (inst["id"], "h1_pr") not in have:
            step = h1.strip()
            user_h = build_user(nums, T, hint=step)
            rec = run_cond(lm, inst, "h1_pr", user_h, "", args.nh, sd + 2, meta)
            # IS weights for successes: log2 P(z|q) - log2 P(z|q+hint)
            base_q, base_h = lm.prompt_ids(user), lm.prompt_ids(user_h)
            lw = []
            for r, s in zip(rec["rows"], rec["succ"]):
                if not s:
                    lw.append(None)
                    continue
                a = lm.logprob_tokens(base_q, r).sum() / math.log(2)
                b = lm.logprob_tokens(base_h, r).sum() / math.log(2)
                lw.append(float(a - b))
            rec["is_log2w"] = lw
            save(rec)

        # ---- paraphrases of h1's op
        a, op, b, v = f1["a"], f1["op"], f1["b"], fmt_val(f1["v"])
        forms = [f"{a} {op} {b} = {v}\n"] + ([f"{b} {op} {a} = {v}\n"] if op in "+*" else [])
        forms = [x for x in forms if x != h1] + [f"{a}{op}{b}={v}\n"]
        p1 = forms[0]
        p2 = f"First, {a} {op} {b} = {v}.\n"
        for name, pre, s in (("h1_p1", p1, 3), ("h1_p2", p2, 4)):
            if name in conds and (inst["id"], name) not in have:
                save(run_cond(lm, inst, name, user, pre, args.ns, sd + s, meta))

        # ---- h2: modal valid second line in h1-forced samples
        if "h2" in conds and (inst["id"], "h2") not in have:
            from fractions import Fraction
            rest = list(nums)
            rest.remove(f1["a"]); rest.remove(f1["b"])
            state = [Fraction(x) for x in rest] + [f1["v"]]
            from countdown import solvable, apply as ap_
            cands = Counter()
            for txt, row in zip(H1["texts"], H1["rows"]):
                lt = first_line_tokens(lm, row)
                st = parse_steps(lm.tok.decode(list(lt))) if lt else []
                if len(st) != 1:
                    continue
                x, o, y, _ = st[0]
                try:
                    X, Y = Fraction(x), Fraction(y)
                except Exception:
                    continue
                if X not in state or Y not in state or (X == Y and state.count(X) < 2):
                    continue
                vv = ap_(X, o, Y)
                if vv is None:
                    continue
                st2 = list(state); st2.remove(X); st2.remove(Y); st2.append(vv)
                if not solvable(tuple(sorted(st2)), Fraction(T)):
                    continue
                cands[lt] += 1
            if cands:
                line2 = lm.tok.decode(list(cands.most_common(1)[0][0]))
                src2 = "model"
            else:  # canonical: any valid second op
                opts = []
                for i in range(3):
                    for j in range(3):
                        if i == j:
                            continue
                        for o in "+-*/":
                            vv = ap_(state[i], o, state[j])
                            if vv is None:
                                continue
                            st2 = [state[k] for k in range(3) if k not in (i, j)] + [vv]
                            if solvable(tuple(sorted(st2)), Fraction(T)):
                                nice = vv > 0 and vv.denominator == 1
                                opts.append((not nice, o not in "+*" and state[i] < state[j],
                                             f"{fmt_val(state[i])} {o} {fmt_val(state[j])} = {fmt_val(vv)}\n"))
                line2 = sorted(opts)[0][2]
                src2 = "canonical"
            h2 = h1 + line2
            save(run_cond(lm, inst, "h2", user, h2, args.nh2, sd + 5,
                          dict(meta, h2_src=src2, line2=line2)))

        # ---- misleading: most frequent invalid first op of the model
        if "mis" in conds and (inst["id"], "mis") not in have and invalid:
            icounts = [(pi[k], k) for k in invalid if pi[k] > 0]
            if icounts:
                mk = max(icounts)[1]
                tk = modal_surface(mk, U["rows"], U["first"])
                mis = lm.tok.decode(list(tk)) if tk else canonical(invalid[mk])
            else:
                mk = rng.choice(sorted(invalid))
                mis = canonical(invalid[mk])
            save(run_cond(lm, inst, "mis", user, mis, args.ns, sd + 6, dict(mis_key=list(mk))))

        # ---- random other valid first op (prefer positive-integer results)
        if "h1r" in conds and (inst["id"], "h1r") not in have:
            others = [k for k in sorted(valid) if k != h1_key]
            nice = [k for k in others if valid[k]["v"] > 0 and valid[k]["v"].denominator == 1]
            pool = nice or others
            if pool:
                rk = rng.choice(pool)
                save(run_cond(lm, inst, "h1r", user, canonical(valid[rk]), args.ns, sd + 7,
                              dict(h1r_key=list(rk))))

        # ---- cross-model hint: the other model's own h1, forced on this model
        if args.cross_from and (inst["id"], "hx") not in have and inst["id"] in other_h1:
            xh1, xkey = other_h1[inst["id"]]
            save(run_cond(lm, inst, "hx", user, xh1, args.nh, sd + 8,
                          dict(hx_from=args.cross_from, hx_key=xkey, hx_same_op=(xkey == list(h1_key)),
                               hx_same_string=(xh1 == h1))))

        ps = {c: have[(inst["id"], c)]["p"] for c in
              ("U", "h1", "h1_pr", "h1_p1", "h1_p2", "h2", "mis", "h1r", "hx") if (inst["id"], c) in have}
        print(f"[{ii+1}/{len(sel)}] {inst['id']} {nums}->{T} " +
              " ".join(f"{c}={p:.3f}" for c, p in ps.items()) + f"  {time.time()-t0:.0f}s",
              flush=True)


if __name__ == "__main__":
    main()
