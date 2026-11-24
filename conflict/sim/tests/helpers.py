import numpy as np

from conflictsim import Source, Spec, block_hierarchy, generate, with_floor


def small_world(n=12, blocks=(3, 6), seed=0):
    h = block_hierarchy(n, list(blocks))
    h.partitions["mod3"] = np.arange(n) % 3  # an off-grid partition
    q = with_floor(np.random.default_rng(seed).dirichlet(np.ones(n) * 2), 0.01)
    return h, q


def random_spec(h, q, rng, n_indep=None, copiers=True, corrections=True, namesake=True, nu=None):
    parts = [p for p in h.partitions if p != "root"]
    src = []
    for _ in range(n_indep or int(rng.integers(1, 4))):
        src.append(Source("indep", float(rng.uniform(.05, .95)), str(rng.choice(parts)),
                          float(rng.uniform(0, 1)) if nu is None else nu, int(rng.integers(1, 3)),
                          tier=int(rng.integers(1, 3)), date=int(rng.integers(0, 100))))
    for _ in range(int(rng.integers(0, 3)) if copiers else 0):
        p = int(rng.integers(0, len(src)))
        while src[p].kind not in ("indep", "copier"):
            p = int(rng.integers(0, len(src)))
        src.append(Source("copier", float(rng.uniform(.05, .95)), src[p].part, float(rng.uniform(0, 1)) if nu is None else nu,
                          1, parent=p, c=float(rng.uniform(0, 1)), tier=2, date=int(rng.integers(0, 100))))
    for _ in range(int(rng.integers(0, 3)) if corrections else 0):
        t = [i for i, s in enumerate(src) if s.kind == "indep"]
        src.append(Source("correction", float(rng.uniform(.5, .99)), target=int(rng.choice(t)), tier=1))
    if namesake and rng.random() < .5:
        src.append(Source("namesake", .9, str(rng.choice(parts))))
    return Spec(h, q, src)


def random_item(seed, **kw):
    rng = np.random.default_rng(seed)
    h, q = small_world(seed=seed)
    return generate(random_spec(h, q, rng, **kw), rng)
