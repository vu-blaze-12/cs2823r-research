"""The reaction world world2b (v2, world_seed 0; experiments/synthetic2/world2b.py), rendered as text for
Qwen2.5-0.5B.  The world, P_*, the items and the verifier are imported unchanged; text is only a rendering:

  world tokens --render--> text --(LM)--> text --parse--> world tokens --World2b.verify--> success

Example document (query + P_* trace with a DEF line):
  Task: from 3072 to 5170 in at most 5 steps.
  Define alpha as: stir, shake, grind.
  Path: 3072, alpha: stir 4072 then shake 4172 then grind 4171, spin 4170.

* mixture (d = 4 species, counts 0..9)  -> four digits "3072" (Qwen splits digits: " " + 4 single-digit tokens)
* base reaction o_r (8)                 -> stir shake grind rinse press spin soak sift (one token each, " w");
                                           neutral verbs, no antonym pairs (the hidden species/sign map must be
                                           learned from the corpus, as in world2b)
* macro symbol m (4)                    -> alpha beta gamma delta (one token each)
* DEF m o_x o_y [o_z] SEP               -> FIRST line "Define {m} as: {o_x}, {o_y}[, {o_z}].\n"
                                           (8 or 10 tokens; ".\n" is one token and closes the line)
* Path line                             -> "Path: {s}" then ", {o} {S}" per base step and
                                           ", {m}: {o_x} {S1} then {o_y} {S2}[ then {o_z} {S3}]" per macro step
* EOS                                   -> ".\n" closing the Path line

parse() is the inverse of render_trace(); anything off-grammar becomes PAD, which World2b.verify scores as
malformed (status 2).  A Path line that does not start with the query's start mixture is malformed too.
"""
from __future__ import annotations

import itertools
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SYN2 = os.path.join(HERE, "..", "synthetic2")
if SYN2 not in sys.path:
    sys.path.append(SYN2)   # appended: local modules (train.py, evaluate.py) must win over synthetic2's
from world2b import EOS, N_MACRO_SYM, N_SPECIAL, PAD, SEP, World2b, World2bConfig  # noqa: E402

MODEL_ID = "Qwen/Qwen2.5-0.5B"
OPS = ["stir", "shake", "grind", "rinse", "press", "spin", "soak", "sift"]
SYMS = ["alpha", "beta", "gamma", "delta"]
TRACE_LEN = 200   # world-token buffer handed to verify (longest legal trace is ~140 world tokens)


def make_world(seed=0):
    """Exactly the RW2 world: World2bConfig() defaults (v2, normal form, new_pair (0, 1)), world_seed 0."""
    return World2b(World2bConfig(seed=seed))


class TextWorld2:
    def __init__(self, tok, seed=0):
        self.w = w = make_world(seed)
        self.tok = tok
        self.d = w.cfg.d
        assert len(OPS) == 2 * self.d and len(SYMS) == N_MACRO_SYM and w.cfg.V == 10
        self.op2r = {s: i for i, s in enumerate(OPS)}
        self.sym2m = {s: i for i, s in enumerate(SYMS)}

    # ------------------------------------------------------------ rendering
    @staticmethod
    def mix(S):
        return "".join(str(int(v)) for v in S)

    def query(self, s, t):
        return f"Task: from {self.mix(s)} to {self.mix(t)} in at most {self.w.cfg.K} steps.\n"

    def def_line_ops(self, m, ops):
        return f"Define {SYMS[m]} as: " + ", ".join(OPS[r] for r in ops) + ".\n"

    def render_trace(self, s, toks):
        """World trace tokens (after the query, ending with EOS) -> text."""
        w, d, i, out = self.w, self.d, 0, ""
        mops = None
        if toks[0] == w.DEF:
            m = toks[1] - w.mtok(0)
            j = 2
            mops = []
            while toks[j] != SEP:
                mops.append(toks[j] - w.otok(0)); j += 1
            out += self.def_line_ops(m, mops)
            i = j + 1
        out += "Path: " + self.mix(s)
        while toks[i] != EOS:
            tk = toks[i]
            if w.otok(0) <= tk < w.otok(2 * d):
                S = [toks[i + 1 + k] - w.vtok(k, 0) for k in range(d)]
                out += f", {OPS[tk - w.otok(0)]} {self.mix(S)}"
                i += 1 + d
            else:   # macro step: m o S o S [o S]
                m = tk - w.mtok(0)
                i += 1
                parts = []
                for _ in mops:
                    r = toks[i] - w.otok(0)
                    S = [toks[i + 1 + k] - w.vtok(k, 0) for k in range(d)]
                    parts.append(f"{OPS[r]} {self.mix(S)}")
                    i += 1 + d
                out += f", {SYMS[m]}: " + " then ".join(parts)
        return out + ".\n"

    # ------------------------------------------------------------ parsing (inverse of render_trace)
    _DEF = re.compile(r"Define ([a-z]+) as: ([a-z, ]+)\.\n")
    _MIX = re.compile(r"[0-9]{4}")

    def _mix_toks(self, x):
        if not self._MIX.fullmatch(x):
            return None
        return [self.w.vtok(k, int(ch)) for k, ch in enumerate(x)]

    def parse(self, text, s):
        """Generated text (after the query) -> world tokens for World2b.verify.  Off-grammar -> PAD."""
        w, out = self.w, []
        if text.startswith("Define"):
            mt = self._DEF.match(text)
            if not mt or mt.group(1) not in self.sym2m:
                return [w.DEF, PAD]
            ops = mt.group(2).split(", ")
            if not all(o in self.op2r for o in ops):
                return [w.DEF, PAD]
            # verify() itself rejects 1 op or > max_size ops (no SEP where it expects one) as malformed
            out += [w.DEF, w.mtok(self.sym2m[mt.group(1)])] + [w.otok(self.op2r[o]) for o in ops] + [SEP]
            text = text[mt.end():]
        head = "Path: " + self.mix(s)
        if not text.startswith(head):
            return out + [PAD]
        line = text[len(head):].split("\n", 1)[0]
        end = line.endswith(".")
        if end:
            line = line[:-1]
        if line and not line.startswith(", "):
            return out + [PAD]
        for it in (line[2:].split(", ") if line else []):
            p = it.split(" ")
            if len(p) == 2 and p[0] in self.op2r:
                mx = self._mix_toks(p[1])
                if mx is None:
                    return out + [PAD]
                out += [w.otok(self.op2r[p[0]])] + mx
            elif len(p) >= 3 and p[0].endswith(":") and p[0][:-1] in self.sym2m:
                out.append(w.mtok(self.sym2m[p[0][:-1]]))
                parts = " ".join(p[1:]).split(" then ")
                for part in parts:
                    q = part.split(" ")
                    if len(q) != 2 or q[0] not in self.op2r or self._mix_toks(q[1]) is None:
                        return out + [PAD]
                    out += [w.otok(self.op2r[q[0]])] + self._mix_toks(q[1])
            else:
                return out + [PAD]
        if end:
            out.append(EOS)
        return out

    def verify_texts(self, s, t, texts):
        T = np.full((len(texts), TRACE_LEN), PAD, dtype=np.int64)
        for j, x in enumerate(texts):
            p = self.parse(x, s)[:TRACE_LEN]
            T[j, :len(p)] = p
        return self.w.verify(s, t, T)

    # ------------------------------------------------------------ DEF lines
    def def_lines(self):
        """All DEF lines world2b.all_def_strings() enumerates (2..max_size ordered reactions x 4 symbols), as
        (text, ops, symbol, concept id or -2, canonical?)."""
        w, out = self.w, []
        for k in range(2, w.cfg.max_size + 1):
            for ops in itertools.product(range(2 * self.d), repeat=k):
                eff = w.op_vec[list(ops)].sum(0)
                c = w._eff2c.get(tuple(int(x) for x in eff), -2) if np.abs(eff).sum() == k else -2
                canon = c >= 0 and tuple(ops) == w.concepts[c]
                for m in range(N_MACRO_SYM):
                    out.append((self.def_line_ops(m, ops), ops, m, c, canon))
        return out

    # ------------------------------------------------------------ few-shot prompt (step-0 baseline)
    def fewshot_prompt(self, n_base=3, n_comb=5, seed=0):
        """n_base + n_comb corpus documents (train pairs, fresh P_* traces), shuffled, blank-line separated.
        Same 40/60 base/comb mix as the corpus.  Every DEF in it is a KNOWN composition (as in the corpus)."""
        rng = np.random.default_rng(seed)
        w = self.w
        nb = int(w.cfg.n_train * w.cfg.frac_base)
        base, comb = w.train_pairs[:nb], w.train_pairs[nb:]
        ex = [base[i] for i in rng.choice(len(base), n_base, replace=False)] + \
             [comb[i] for i in rng.choice(len(comb), n_comb, replace=False)]
        out = ""
        for k in rng.permutation(len(ex)):
            s, t = ex[k]
            out += self.query(s, t) + self.render_trace(s, w.sample_pstar(s, t, rng)) + "\n"
        return out


def selftest(tw: TextWorld2, n=5000):
    """Round trip, verification and tokenisation checks."""
    w, tok = tw.w, tw.tok
    rng = np.random.default_rng(1)
    single = all(len(tok.encode(" " + x)) == 1 for x in OPS + SYMS)
    ids = [tok.encode(" " + x)[0] for x in OPS + SYMS]
    stats = dict(names_single_token=single, ids_distinct=len(set(ids)) == len(ids))
    rt = ver = tokb = 0
    n_def = 0
    for _ in range(n):
        s, t = w.train_pairs[rng.integers(len(w.train_pairs))]
        tr = w.sample_pstar(s, t, rng)
        txt = tw.render_trace(s, tr)
        n_def += tr[0] == w.DEF
        rt += tw.parse(txt, s) == list(tr)
        ver += bool(tw.verify_texts(s, t, [txt])[0][0])
        q = tw.query(s, t)
        # the query / DEF line / Path line boundaries tokenise independently
        lines = txt.split("\n")[:-1]
        parts = [q] + [x + "\n" for x in lines]
        tokb += tok.encode(q + txt) == sum((tok.encode(p) for p in parts), [])
    stats.update(train_roundtrip=rt / n, train_pstar_verified=ver / n, tokenisation_boundary=tokb / n,
                 train_frac_with_def=n_def / n)
    # held-out items: P_* traces (base/comb succeed, gap over budget) and gap items solved with every solving
    # concept, in every macro symbol (a discovery must verify through the text pipeline)
    res = {}
    for typ, prs in w.test.items():
        ok = rtk = 0
        for s, t in prs:
            tr = w.sample_pstar(s, t, rng)
            txt = tw.render_trace(s, tr)
            rtk += tw.parse(txt, s) == list(tr)
            ok += bool(tw.verify_texts(s, t, [txt])[0][0])
        res[typ] = (rtk / len(prs), ok / len(prs))
    stats["test_roundtrip_and_pstar_success"] = res
    g_ok = g_n = 0
    for s, t in w.test["gap"]:
        for c in w.solving_set(s, t):
            for m in range(N_MACRO_SYM):
                items = w._multiset(c, np.array(t) - np.array(s))
                mac = [x for x in items if x[0] == "m"]; rest = [x for x in items if x[0] != "m"]
                tr = w._render(s, c, m, mac + [rest[i] for i in rng.permutation(len(rest))])
                txt = tw.render_trace(s, tr)
                g_n += 1; g_ok += bool(tw.verify_texts(s, t, [txt])[0][0]) and tw.parse(txt, s) == list(tr)
    stats["gap_solved_with_new_def_verified"] = g_ok / g_n
    # DEF lines: concept ids agree with world2b.all_def_strings(), texts distinct, token counts
    dl = tw.def_lines()
    ref = w.all_def_strings()
    stats["def_lines"] = len(dl)
    stats["def_cid_match_world2b"] = all(a[3] == b[1] and a[4] == b[2] for a, b in zip(dl, ref))
    stats["def_texts_distinct"] = len({x[0] for x in dl}) == len(dl)
    s0, t0 = w.test["gap"][0]
    pc = [tw.parse(x[0] + "Path: " + tw.mix(s0) + ".\n", s0)[:-1] for x in dl]   # drop the EOS
    stats["def_parse_match_world2b"] = all(p == r[0] for p, r in zip(pc, ref))
    stats["def_token_lengths"] = sorted({len(tok.encode(x[0])) for x in dl})
    # malformed inputs are rejected
    s, t = w.test["comb"][0]
    bad = ["Define alpha as: stir.\nPath: " + tw.mix(s) + ".\n", "Path: 0000, stir 1000.\n", "Define omega as: stir, shake.\n",
           "Path: " + tw.mix(s) + ", alpha: stir 1111.\n", "hello"]
    stats["malformed_rejected"] = bool(not tw.verify_texts(s, t, bad)[0].any())
    return stats


if __name__ == "__main__":
    import json
    import time

    from transformers import AutoTokenizer
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(MODEL_ID)
    tw = TextWorld2(tok)
    st = selftest(tw)
    print(json.dumps(st, indent=1, default=str))
    w = tw.w
    rng = np.random.default_rng(0)
    for typ in ["base", "comb"]:
        s, t = w.test[typ][0]
        print(tw.query(s, t) + tw.render_trace(s, w.sample_pstar(s, t, rng)))
    s, t = w.test["comb"][0]
    doc = tw.query(s, t) + tw.render_trace(s, w.sample_pstar(s, t, rng))
    print([tok.decode([i]) for i in tok.encode(doc)])
    lens = [len(tok.encode(tw.query(*p) + tw.render_trace(p[0], w.sample_pstar(*p, rng))))
            for p in [w.train_pairs[i] for i in rng.integers(len(w.train_pairs), size=2000)]]
    print("document tokens: mean %.1f max %d" % (np.mean(lens), max(lens)))
    print(len(tok.encode(tw.fewshot_prompt())), "few-shot tokens")
    ok = all(v is True or (isinstance(v, float) and v == 1.0) for k, v in st.items()
             if k not in ("def_lines", "def_token_lengths", "train_frac_with_def", "test_roundtrip_and_pstar_success"))
    tst = st["test_roundtrip_and_pstar_success"]
    ok = ok and tst["base"] == (1.0, 1.0) and tst["comb"] == (1.0, 1.0) and tst["gap"] == (1.0, 0.0)
    print("SELFTEST", "PASS" if ok else "FAIL", f"({time.time() - t0:.0f}s)")
    sys.exit(0 if ok else 1)
