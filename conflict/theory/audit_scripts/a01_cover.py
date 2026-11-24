"""Claim: cover of A is unique because the nodes containing A form a chain.
Check: random laminar families; nonempty A -> unique smallest node. A = empty -> not unique."""
import random, itertools
from common import Tiny

random.seed(0)

def random_laminar(n):
    leaves = list(range(n))
    nodes = []
    def split(block):
        nodes.append(frozenset(block))
        if len(block) == 1:
            return
        k = random.randint(2, min(4, len(block)))
        cuts = sorted(random.sample(range(1, len(block)), k - 1))
        parts = [block[i:j] for i, j in zip([0] + cuts, cuts + [len(block)])]
        for p in parts:
            split(p)
    random.shuffle(leaves)
    split(leaves)
    return Tiny(range(n), nodes)

bad = 0
for trial in range(300):
    W = random_laminar(random.randint(2, 9))
    for r in range(1, len(W.leaves) + 1):
        for A in itertools.combinations(W.leaves, r):
            cont = [N for N in W.nodes if set(A) <= N]
            # chain?
            for X, Y in itertools.combinations(cont, 2):
                assert X <= Y or Y <= X
            if len(W.cover(A)) != 1:
                bad += 1
print("nonempty A with non-unique cover:", bad)

W = Tiny([1, 2, 3], [{1, 2}])
print("cover(empty set) candidates:", [sorted(N) for N in W.cover([])], "-> not unique")
