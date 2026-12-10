"""The XM3 macro world (experiments/synthetic/macro.py, full_explicit, n_known=18, world seed 0), rendered as text.

The world, P_*, the items and the verifier are imported unchanged. Text is only a rendering:
  world tokens --render--> text --(LM)--> text --parse--> world tokens --MacroWorld.mverify--> success

Example document (query + trace):
  Task: from Alice to Bob in at most 4 steps.
  Define alpha as: take the parent, then the employer.
  Path: Alice, friend Carol, alpha: parent Dave then employer Bob.

* nodes      -> 200 first names, each ONE Qwen2.5 token with a leading space (checked)
* relations  -> parent, employer, friend, teacher, neighbor, doctor (one token each)
* macro syms -> alpha, beta, gamma, delta (one token each)
* DEF m rx ry          -> "Define {m} as: take the {rx}, then the {ry}.\n"
* base step  r Y       -> ", {r} {Y}"
* macro step m rx Z ry Y -> ", {m}: {rx} {Z} then {ry} {Y}"
* EOS                  -> ".\n"  (end of the Path line)
"""
from __future__ import annotations

import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SYN = os.path.join(HERE, "..", "synthetic")
sys.path.insert(0, SYN)
from macro import N_MACRO_SYM, MacroConfig, MacroWorld  # noqa: E402
from world import EOS, N_SPECIAL, PAD  # noqa: E402

MODEL_ID = "Qwen/Qwen2.5-0.5B"
RELS = ["parent", "employer", "friend", "teacher", "neighbor", "doctor"]
SYMS = ["alpha", "beta", "gamma", "delta"]
_NAME_POOL = """Alice Bob Carol Dave Emma Frank Grace Henry Ivy Jack Kate Leo Mia Nick Olivia Paul Quinn Ruth Sam Tom
Uma Victor Wendy Xavier Yara Zoe Adam Ben Chris Dan Eric Fred George Hugo Ian Jake Kevin Luke Max Ned Oscar Pete Ray
Steve Tim Vince Walt Amy Beth Cara Diana Ella Fiona Gina Hannah Iris Jane Kim Laura Lily Maria Nina Nora Paula Rita
Sara Tina Vera Anna Lisa Mary Julia Emily Sophie Chloe Lucy Alex Andrew Anthony Arthur Brian Bruce Carl Charles Colin
Craig David Dennis Derek Doug Edward Evan Gary Glen Greg Harry Howard Isaac Jason Jeff Jerry Jim Joe John Jon Jonathan
Jose Josh Juan Justin Keith Ken Kyle Larry Lewis Louis Marc Mario Martin Matt Michael Mike Neil Noah Oliver Patrick
Peter Phil Ralph Randy Rick Robert Roger Ryan Scott Sean Simon Stan Stuart Ted Terry Todd Tony Troy Tyler Wayne Alan
Albert Angela Ann Barbara Betty Brenda Carmen Carrie Cathy Cindy Claire Dana Debbie Donna Doris Elaine Ellen Erin Eva
Helen Holly Irene Jean Jenny Jessica Jill Joan Joyce Judy Julie Karen Kathy Kelly Laurie Linda Lori Lynn Marie Megan
Molly Monica Nancy Nicole Pam Peggy Rachel Rebecca Rosa Sally Sandra Sarah Sharon Sheila Shirley Sonia Stella Susan
Teresa Tracy Valerie Wanda Yvonne Abel Aaron Boris Caleb Dylan Felix Gavin Ivan Jared Kurt Lance Milo Omar Owen Pablo
Rex Silas Theo Wade Zack Ada Bella Cleo Daisy Edna Flora Greta Hazel Ines Jade Kara Lola Mona Nell Opal Pia Rhea Tess
Una Vivian""".split()


def make_world(seed=0):
    """Exactly the XM3 world (train.py --world macro --full_explicit --n_known 18, world_seed 0)."""
    return MacroWorld(MacroConfig(seed=seed, p_train=0.5, n_known=18, full_explicit=True))


class TextWorld:
    def __init__(self, tok, seed=0):
        self.w = w = make_world(seed)
        self.tok = tok
        self.n, self.R = w.cfg.n, w.cfg.R
        names = [s for s in dict.fromkeys(_NAME_POOL) if len(tok.encode(" " + s)) == 1]
        bad = set(RELS) | set(SYMS)
        names = [s for s in names if s.lower() not in bad]
        assert len(names) >= self.n, len(names)
        self.names = names[: self.n]
        self.name2v = {s: i for i, s in enumerate(self.names)}
        self.rel2r = {s: i for i, s in enumerate(RELS)}
        self.sym2m = {s: i for i, s in enumerate(SYMS)}
        self.off_r, self.off_n = N_SPECIAL, N_SPECIAL + self.R

    # ------------------------------------------------------------ rendering
    def query(self, A, B):
        return f"Task: from {self.names[A]} to {self.names[B]} in at most {self.w.mcfg.K} steps.\n"

    def def_line(self, c, m):
        rx, ry = self.w.concepts[c]
        return f"Define {SYMS[m]} as: take the {RELS[rx]}, then the {RELS[ry]}.\n"

    def fact(self, u, i, upto_target=False):
        r, v = self.w.rel[u, i], self.w.succ[u, i]
        pre = f"Fact: the {RELS[r]} of {self.names[u]} is"
        return pre if upto_target else pre + f" {self.names[v]}.\n"

    def render_trace(self, toks):
        """World trace tokens (after the 5-token query, incl. EOS) -> text."""
        w, i, out = self.w, 0, ""
        if toks[0] == w.DEF:
            m, rx, ry = toks[1] - w.DEF - 1, toks[2] - self.off_r, toks[3] - self.off_r
            out += f"Define {SYMS[m]} as: take the {RELS[rx]}, then the {RELS[ry]}.\n"
            i = 4
        out += "Path: " + self.names[toks[i] - self.off_n]
        i += 1
        while toks[i] != EOS:
            t = toks[i]
            if t > w.DEF:  # macro step  m rx Z ry Y
                m = t - w.DEF - 1
                rx, z, ry, y = toks[i + 1] - self.off_r, toks[i + 2] - self.off_n, toks[i + 3] - self.off_r, toks[i + 4] - self.off_n
                out += f", {SYMS[m]}: {RELS[rx]} {self.names[z]} then {RELS[ry]} {self.names[y]}"
                i += 5
            else:
                out += f", {RELS[t - self.off_r]} {self.names[toks[i + 1] - self.off_n]}"
                i += 2
        return out + ".\n"

    # ------------------------------------------------------------ parsing (inverse of render_trace)
    _DEF = re.compile(r"Define (\S+) as: take the (\S+), then the (\S+)\.\n")

    def parse(self, text):
        """Generated text (after the query) -> world tokens for MacroWorld.mverify. Anything off-grammar
        becomes PAD (=> malformed); a missing final '.' means no EOS (=> fails)."""
        w, out = self.w, []
        if text.startswith("Define"):
            mt = self._DEF.match(text)
            if not mt or mt.group(1) not in self.sym2m or mt.group(2) not in self.rel2r or mt.group(3) not in self.rel2r:
                return [w.DEF, PAD, PAD, PAD]
            out += [w.DEF, w.mtok(self.sym2m[mt.group(1)]), self.off_r + self.rel2r[mt.group(2)],
                    self.off_r + self.rel2r[mt.group(3)]]
            text = text[mt.end():]
        if not text.startswith("Path: "):
            return out + [PAD]
        line = text[6:].split("\n", 1)[0]
        end = line.endswith(".")
        items = (line[:-1] if end else line).split(", ")
        nt = lambda s: self.off_n + self.name2v[s] if s in self.name2v else PAD
        rt = lambda s: self.off_r + self.rel2r[s] if s in self.rel2r else PAD
        out.append(nt(items[0]))
        for it in items[1:]:
            p = it.split(" ")
            if len(p) == 2:
                out += [rt(p[0]), nt(p[1])]
            elif len(p) == 6 and p[0].endswith(":") and p[0][:-1] in self.sym2m and p[3] == "then":
                out += [w.mtok(self.sym2m[p[0][:-1]]), rt(p[1]), nt(p[2]), rt(p[4]), nt(p[5])]
            else:
                out.append(PAD)
                return out
        if end:
            out.append(EOS)
        return out

    def verify_texts(self, A, B, texts):
        L = 64
        T = np.full((len(texts), L), PAD, dtype=np.int64)
        for j, t in enumerate(texts):
            p = self.parse(t)[:L]
            T[j, :len(p)] = p
        return self.w.mverify(A, B, T)

    # ------------------------------------------------------------ few-shot prompt (step-0 baseline)
    def fewshot_prompt(self, n_base=4, n_macro=4, seed=0):
        rng = np.random.default_rng(seed)
        w, out = self.w, ""
        prs = w.train_pairs
        base = [p for p in prs if w.ptype[p] == "base"]
        mac = [p for p in prs if w.ptype[p] == "macro"]
        ex = [base[i] for i in rng.choice(len(base), n_base, replace=False)] + \
             [mac[i] for i in rng.choice(len(mac), n_macro, replace=False)]
        order = rng.permutation(len(ex))
        for k in order:
            A, B = ex[k]
            out += self.query(A, B) + self.render_trace(w.sample_pstar(A, B, rng)) + "\n"
        return out


def selftest(tw: TextWorld, n=3000):
    """Round trip and tokenisation checks; returns a dict of stats."""
    w, tok = tw.w, tw.tok
    rng = np.random.default_rng(1)
    single = all(len(tok.encode(" " + s)) == 1 for s in tw.names + RELS + SYMS)
    ids = [tok.encode(" " + s)[0] for s in tw.names + RELS + SYMS]
    distinct = len(set(ids)) == len(ids)
    rt_ok = tok_ok = 0
    for _ in range(n):
        A, B = w.train_pairs[rng.integers(len(w.train_pairs))]
        tr = w.sample_pstar(A, B, rng)
        txt = tw.render_trace(tr)
        rt_ok += tw.parse(txt) == list(tr)
        q = tw.query(A, B)
        joint = tok.encode(q + txt)
        # query/trace boundary is stable, and every name/relation/symbol is exactly one token in context
        idset = set(ids)
        expected = 2 + sum(1 for t in tr if t not in (EOS, w.DEF))
        tok_ok += (joint[:len(tok.encode(q))] == tok.encode(q)) and sum(t in idset for t in joint) == expected
    # every gap/macro/base item, every P_* support trace, every DEF line
    sup_ok = 0; sup_n = 0
    for typ, prs in w.mtest.items():
        for A, B in prs[:30]:
            for _, tr in w.pstar_support(A, B)[:50]:
                sup_n += 1; sup_ok += tw.parse(tw.render_trace(tr)) == list(tr)
    defs_prefix_free = len({tw.def_line(c, m) for c in range(len(w.concepts)) for m in range(N_MACRO_SYM)}) == 144
    return dict(names_single_token=single, ids_distinct=distinct, roundtrip=rt_ok / n, tokenisation=tok_ok / n,
                support_roundtrip=sup_ok / max(sup_n, 1), defs_distinct=defs_prefix_free)


if __name__ == "__main__":
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL_ID)
    tw = TextWorld(tok)
    print(selftest(tw))
    A, B = tw.w.mtest["macro"][0]
    tr = tw.w.sample_pstar(A, B, np.random.default_rng(0))
    print(tw.query(A, B) + tw.render_trace(tr))
    print([tok.decode([t]) for t in tok.encode(tw.query(A, B) + tw.render_trace(tr))])
    print(tw.fact(0, 0))
    print(len(tok.encode(tw.fewshot_prompt())), "few-shot tokens")
