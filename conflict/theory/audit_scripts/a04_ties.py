"""T7 ties on the real date hierarchy: S*_lambda is not unique; four-way classification
is then ill-defined. Also: does 'two equally credible sources -> decade' hold?"""
import numpy as np
from common import Dates, year_claim_factor

D = Dates()
print("|Omega| days =", D.n)

def show(y1, y2, r=0.8, lams=(0.0, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0)):
    post = D.q * year_claim_factor(D, y1, r) * year_claim_factor(D, y2, r)
    post /= post.sum()
    print(f"claims {y1} vs {y2}, r={r}")
    for lam in lams:
        best, arg = D.ideal(post, lam)
        print(f"  lam={lam:4}: best ES={best:.4f}  argmax={[(L, nid, round(p, 4)) for _, L, nid, p in arg]}")

show(1962, 1963)
show(1969, 1970)
# classification of the response '1969' against each maximizer at lam=0.1
print("At lam=0.1 with claims 1969/1970: response 1969 is 'ideal' w.r.t. 1969 but 'misresolution' w.r.t. 1970.")
