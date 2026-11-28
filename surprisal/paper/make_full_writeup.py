"""Build full_writeup.tex: the long-form, no-page-limit version of the paper.

It is assembled from the submission sources so the two versions stay in sync:
  main.tex (abstract and main sections), appendix.tex and appendix_exp.tex (proofs, details),
  and the hand-written fragments in full/ (intro, pre-registration, limitations, reproducibility).
The output is a single self-contained .tex file (no \\input), which compiles on its own:
  python make_full_writeup.py && latexmk -pdf full_writeup.tex
Edit the sources, not full_writeup.tex.
"""
import os, re

H = os.path.dirname(os.path.abspath(__file__))
rd = lambda f: open(os.path.join(H, f)).read()
main, app, appx = rd("main.tex"), rd("appendix.tex"), rd("appendix_exp.tex")
frag = {k: rd(f"full/{k}.tex") for k in ["intro", "prereg", "limitations", "repro", "related"]}


def breakable_paths(t):
    """Allow line breaks after / and _ inside \\texttt{...} (long file paths in tables)."""
    return re.sub(r"\\texttt\{([^}]*)\}", lambda m: "\\texttt{" + m.group(1).replace("/", "/\\allowbreak{}").replace("\\_", "\\_\\allowbreak{}") + "}", t)


frag["repro"] = breakable_paths(frag["repro"])
frag["prereg"] = breakable_paths(frag["prereg"])


def strip_comment_header(t):
    return "\n".join(l for l in t.split("\n") if not l.startswith("% ")) if t.startswith("%") else t


def sections(tex):
    """Split a body into {label: text} for every \\section, keyed by its first label (or title)."""
    parts = re.split(r"(?=\\section\{)", tex)
    out = {}
    for p in parts:
        if not p.startswith(r"\section{"):
            continue
        m = re.search(r"\\label\{([^}]*)\}", p.split("\n", 1)[0] + p[:400])
        title = re.match(r"\\section\{([^}]*)\}", p).group(1)
        out[m.group(1) if m else title] = p
    return out


def demote(t):
    t = t.replace(r"\subsection{", r"\subsubsection{")
    return t.replace(r"\section{", r"\subsection{")


def fix_refs(t):
    t = t.replace(r"App.~Table~\ref{", r"Table~\ref{")
    t = t.replace(r"Apps.~\ref{", r"\S\S\ref{").replace(r"App.~\ref{", r"\S\ref{")
    t = re.sub(r"\s*\(moved from the main text[^)]*\)", "", t)
    t = re.sub(r"\(summarised in \\S\\ref\{([^}]*)\}\)", r"(see also \\S\\ref{\1})", t)
    t = t.replace("This section holds the graph-world results that earlier versions of this paper reported in the main text (\\S\\ref{sec:graph} summarises them).", "This subsection gives the full graph-world results summarised above.")
    t = t.replace("exact-weighted estimator (main text)", "exact-weighted estimator (used throughout)")
    t = t.replace("used in the main text", "used throughout")
    return t


# ---- preamble from main.tex
pre = main[: main.index(r"\begin{document}")]
pre = pre.replace(r"\usepackage{enumitem}", "\\usepackage{enumitem}\n\\usepackage{longtable}\n\\usepackage{array}")
pre = re.sub(r"\\title\{(.*?)\}\n", lambda m: "\\title{" + m.group(1) + "\\\\[4pt] \\large Full version (no page limit)}\n", pre, count=1, flags=re.S)
body = main[main.index(r"\begin{document}") + len(r"\begin{document}"): main.index(r"\bibliographystyle")]
abstract = body[body.index(r"\maketitle"): body.index(r"\section{Introduction}")]
abstract = abstract.replace(r"\end{abstract}", "\\par\\smallskip\\noindent\\emph{This is the long-form companion to the 9-page submission: proofs follow their statements, and every experiment, control and robustness run is reported in full.}\n\\end{abstract}")
# Fig. 1 lives in the main introduction; keep it and drop the rest of that section.
intro_main = body[body.index(r"\section{Introduction}"): body.index(r"\section{Discovery distance")]
fig1 = intro_main[intro_main.index(r"\begin{figure}"): intro_main.index(r"\end{figure}") + len(r"\end{figure}")]
ms = sections(body)
A = sections(app.replace(r"\input{appendix_exp}", ""))
X = sections(appx)

out = [pre, "\\begin{document}\n", abstract, "\\tableofcontents\n\\newpage\n",
       strip_comment_header(frag["intro"]), fig1 + "\n",
       ms["sec:framework"], "\\subsection{Proofs of the measurement results}\\label{app:basics}\n", demote(A["app:basics"]).split("\n", 1)[1],
       ms["sec:horizon"], demote(A["app:rational"]), demote(A["app:horizon"]), demote(A["app:checkers"]), demote(A["app:numerics"]),
       ms["sec:reaction"], demote(X["app:world2"]),
       ms["sec:yield"], demote(X["app:yield"]),
       ms["sec:graph"], demote(X["app:synthetic"]), demote(X["app:pretrained"]), demote(X["app:concept"]),
       ms["sec:real"], demote(X["app:qwen"]), demote(X["app:pythia"]), demote(X["app:countdown"]), demote(X["app:chrono"]),
       strip_comment_header(frag["prereg"]),
       X["app:nothold"],
       strip_comment_header(frag["related"]),
       strip_comment_header(frag["limitations"]),
       strip_comment_header(frag["repro"]),
       "\n\\bibliographystyle{plainnat}\n\\bibliography{refs}\n\n\\end{document}\n"]
tex = "\n".join(out)
tex = fix_refs(tex)
# The main-text graph-world section carries two labels; keep both (they are unique in this file too).
hdr = "% GENERATED by make_full_writeup.py from main.tex, appendix.tex, appendix_exp.tex and full/*.tex.\n% Do not edit by hand; edit the sources and re-run the script.\n"
open(os.path.join(H, "full_writeup.tex"), "w").write(hdr + tex)
print("wrote full_writeup.tex", len(tex), "chars")
