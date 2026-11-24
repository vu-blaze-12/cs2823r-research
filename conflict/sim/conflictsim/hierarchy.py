"""Laminar answer hierarchies over ordered leaves.

Every node is a contiguous block [lo, hi) of leaf indices, so node masses come from one cumulative sum.
Levels run fine -> coarse: level 0 holds the singleton leaves, the last level is the root.
Each level is also a partition of the leaves; extra off-grid partitions (e.g. month-of-year) can be attached.
Identical sets that appear at several levels are stored once, under the coarsest level.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Hierarchy:
    n: int
    level_names: list[str]
    lo: np.ndarray
    hi: np.ndarray
    level: np.ndarray
    parent: np.ndarray
    labels: list[str]
    partitions: dict[str, np.ndarray] = field(default_factory=dict)  # name -> cell id of every leaf
    level_cells: dict[str, np.ndarray] = field(default_factory=dict)  # level name -> node id of every cell
    leaf_year: np.ndarray | None = None

    @property
    def leaf_node(self) -> np.ndarray:
        return self.level_cells[self.level_names[0]]

    @property
    def root(self) -> int:
        return int(np.flatnonzero(self.parent < 0)[0])

    def level_index(self, name: str) -> int:
        return self.level_names.index(name)

    def size(self, node: int) -> int:
        return int(self.hi[node] - self.lo[node])

    def mask(self, node: int) -> np.ndarray:
        m = np.zeros(self.n, bool)
        m[self.lo[node]:self.hi[node]] = True
        return m

    def ancestors(self, node: int) -> list[int]:
        out = []
        while node >= 0:
            out.append(int(node))
            node = self.parent[node]
        return out

    def children(self, node: int) -> np.ndarray:
        return np.flatnonzero(self.parent == node)

    def cover(self, leaves) -> int:
        """Smallest node containing the given leaves (bool mask or index array). Nodes are intervals, so only min/max matter."""
        idx = np.flatnonzero(leaves) if np.asarray(leaves).dtype == bool else np.asarray(leaves)
        if idx.size == 0:
            raise ValueError("cover of the empty set")
        a0, a1 = int(idx.min()), int(idx.max())
        node = int(self.leaf_node[a0])
        while self.hi[node] <= a1:
            node = int(self.parent[node])
        return node

    def contains(self, outer: int, inner: int) -> bool:
        return self.lo[outer] <= self.lo[inner] and self.hi[inner] <= self.hi[outer]


def node_mass(h: Hierarchy, v: np.ndarray) -> np.ndarray:
    cs = np.concatenate([[0.0], np.cumsum(v)])
    return cs[h.hi] - cs[h.lo]


def node_out_mass(h: Hierarchy, v: np.ndarray) -> np.ndarray:
    """Mass outside each node, summed from the two tails so that tiny complements (1 - P) keep full precision."""
    pre = np.concatenate([[0.0], np.cumsum(v)])
    suf = np.concatenate([np.cumsum(v[::-1])[::-1], [0.0]])
    return pre[h.lo] + suf[h.hi]


def with_floor(q: np.ndarray, eps: float = 1e-3) -> np.ndarray:
    q = np.asarray(q, float)
    q = q / q.sum()
    return (1 - eps) * q + eps / len(q)


def from_boundaries(n: int, levels: list[tuple[str, list[int]]], label=None, extra=None) -> Hierarchy:
    """levels: fine -> coarse list of (name, sorted cell start indices). Level 0 must be the singletons.
    A root level is appended if the coarsest level has more than one cell. Coarser levels must coarsen finer ones."""
    levels = [(name, np.asarray(sorted(set(b)), int)) for name, b in levels]
    if levels[-1][1].size > 1:
        levels.append(("root", np.array([0])))
    assert np.array_equal(levels[0][1], np.arange(n)), "level 0 must be singleton leaves"
    for (_, fine), (_, coarse) in zip(levels, levels[1:]):
        assert coarse[0] == 0 and np.isin(coarse, fine).all(), "levels must be nested"
    label = label or (lambda name, lo, hi: f"{name}[{lo},{hi})")
    keep = {}  # (lo, hi) -> (level, label); coarser levels overwrite finer duplicates
    cells = []
    for k, (name, b) in enumerate(levels):
        ends = np.append(b[1:], n)
        cells.append(list(zip(b.tolist(), ends.tolist())))
        for lo, hi in cells[-1]:
            keep[(lo, hi)] = (k, label(name, lo, hi))
    order = sorted(keep, key=lambda key: (keep[key][0], key[0]))
    index = {key: i for i, key in enumerate(order)}
    lo = np.array([k[0] for k in order]); hi = np.array([k[1] for k in order])
    lev = np.array([keep[k][0] for k in order]); labels = [keep[k][1] for k in order]
    parts = {name: np.searchsorted(b, np.arange(n), side="right") - 1 for name, b in levels}
    level_cells = {name: np.array([index[c] for c in cs]) for (name, _), cs in zip(levels, cells)}
    names = [name for name, _ in levels]
    parent = np.full(len(order), -1)
    for i in range(len(order)):
        if lev[i] + 1 < len(names):
            nxt = names[lev[i] + 1]
            parent[i] = level_cells[nxt][parts[nxt][lo[i]]]
    parts.update(extra or {})
    return Hierarchy(n, names, lo, hi, lev, parent, labels, parts, level_cells)


def block_hierarchy(n: int, block_sizes: list[int], names: list[str] | None = None) -> Hierarchy:
    """Generic hierarchy: leaves, then blocks of the given sizes (each must divide the next)."""
    names = names or ["leaf"] + [f"b{s}" for s in block_sizes]
    levels = [(names[0], list(range(n)))] + [(nm, list(range(0, n, s))) for nm, s in zip(names[1:], block_sizes)]
    return from_boundaries(n, levels)


def date_hierarchy(y0: int, y1: int, finest: str = "day") -> Hierarchy:
    """Dates from y0-01-01 to y1-12-31. finest='day': day/month/year/decade/century/root; finest='year': year/decade/century/root.
    Off-grid partitions: 'age2' (two-year windows offset by one year, as from 'aged X in year Y') and, for days, 'month_of_year'."""
    if finest == "year":
        years = np.arange(y0, y1 + 1)
        n = len(years)
        starts = {"year": range(n)}
        months = None
    else:
        d0 = dt.date(y0, 1, 1).toordinal()
        days = [dt.date.fromordinal(d0 + k) for k in range(dt.date(y1, 12, 31).toordinal() - d0 + 1)]
        n = len(days)
        years = np.array([d.year for d in days])
        months = np.array([d.month for d in days])
        dom = np.array([d.day for d in days])
        starts = {"day": range(n), "month": np.flatnonzero(dom == 1)}
    new_year = np.flatnonzero(np.r_[True, years[1:] != years[:-1]])
    starts["year"] = new_year
    starts["decade"] = [0] + [i for i in new_year if years[i] % 10 == 0]
    starts["century"] = [0] + [i for i in new_year if years[i] % 100 == 0]

    def label(name, lo, hi):
        if name == "day":
            return dt.date.fromordinal(d0 + lo).isoformat()
        if name == "month":
            return dt.date.fromordinal(d0 + lo).isoformat()[:7]
        y = int(years[lo])
        return {"year": str(y), "decade": f"{y - y % 10}s", "century": f"{y - y % 100}-{y - y % 100 + 99}"}.get(name, "*")

    extra = {"age2": (years - y0 + 1) // 2}
    if months is not None:
        extra["month_of_year"] = months - 1
    h = from_boundaries(n, [(k, list(v)) for k, v in starts.items()], label, extra)
    h.leaf_year = years
    return h


def log_bin_hierarchy(e0: int, e1: int, per_decade: int = 40, coarser: tuple[int, ...] = (4, 1)) -> Hierarchy:
    """Quantities on a log10 grid from 10**e0 to 10**e1: finest bins of 1/per_decade decade, then 1/k decades for k in coarser."""
    n = (e1 - e0) * per_decade
    levels = [("bin", list(range(n)))] + [(f"1/{k}dec", list(range(0, n, per_decade // k))) for k in coarser]

    def label(name, lo, hi):
        return f"[{10 ** (e0 + lo / per_decade):.4g},{10 ** (e0 + hi / per_decade):.4g})"

    return from_boundaries(n, levels, label)
