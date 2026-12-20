"""光線と三角形の交差（Möller–Trumbore）。"""

from __future__ import annotations

from typing import Final

import numpy as np
from numpy.typing import NDArray
from scipy.spatial import cKDTree

from karakuri.domain.checks.finding import MICRON

type Array = NDArray[np.float64]

_PARALLEL: Final = 1e-12
_PAIR_BLOCK: Final = 1_000_000

_SPLIT: Final = 2.0
"""三角形を届く距離のこの倍の辺まで切る。測った中で一番速い。"""


def _dot(a: Array, b: Array) -> Array:
    return np.asarray(np.einsum("ij,ij->i", a, b), dtype=np.float64)


def _intersect(origins: Array, directions: Array, tris: Array) -> Array:
    """組ごとの交点までの距離。当たらなければ inf。"""
    e1 = tris[:, 1] - tris[:, 0]
    e2 = tris[:, 2] - tris[:, 0]
    p = np.cross(directions, e2)
    det = _dot(e1, p)
    hit = np.abs(det) > _PARALLEL
    inv = np.divide(1.0, det, out=np.zeros_like(det), where=hit)
    s = origins - tris[:, 0]
    u = _dot(s, p) * inv
    q = np.cross(s, e1)
    v = _dot(directions, q) * inv
    t = _dot(e2, q) * inv
    hit &= (u >= 0) & (v >= 0) & (u + v <= 1)
    return np.where(hit, t, np.inf)


def _slice(tris: Array, edge: float) -> Array:
    """最短辺の向かいの頂点から、最短辺に平行に k 本の帯へ切る（細長い三角形が k に比例する数で済む）。"""
    lengths = np.linalg.norm(np.roll(tris, -1, axis=1) - tris, axis=2)
    order = (lengths.argmin(axis=1)[:, None] + np.array([2, 0, 1])) % 3
    t = np.take_along_axis(tris, order[:, :, None], axis=1)
    k = np.ceil(lengths.max(axis=1) / edge).astype(np.intp)
    owner = np.repeat(np.arange(len(t)), k)
    i = np.arange(len(owner)) - np.repeat(np.cumsum(k) - k, k)
    apex, b, c = t[owner, 0], t[owner, 1], t[owner, 2]
    f0, f1 = (i / k[owner])[:, None], ((i + 1) / k[owner])[:, None]
    p0, q0 = apex + (b - apex) * f0, apex + (c - apex) * f0
    p1, q1 = apex + (b - apex) * f1, apex + (c - apex) * f1
    lower = np.stack([p0, p1, q1], axis=1)
    upper = np.stack([p0, q1, q0], axis=1)[i > 0]
    return np.concatenate([lower, upper])


def split_long(triangles: Array, edge: float) -> Array:
    """全部の辺が `edge` 以下になるまで切る。形は変わらない。"""
    done = []
    tris = triangles
    while len(tris):
        short = np.linalg.norm(np.roll(tris, -1, axis=1) - tris, axis=2).max(axis=1) <= edge
        done.append(tris[short])
        tris = _slice(tris[~short], edge)
    return np.concatenate(done)


def first_hits(origins: Array, directions: Array, triangles: Array, reach: float) -> Array:
    """各光線が `reach` 以内で最初に当たる距離。無ければ inf。自分の面（MICRON 以内）は数えない。"""
    best = np.full(len(origins), np.inf)
    if not len(origins) or not len(triangles):
        return best
    tris = split_long(triangles, _SPLIT * reach)
    centers = tris.mean(axis=1)
    radius = float(np.linalg.norm(tris - centers[:, None, :], axis=2).max())
    middles = origins + directions * (reach / 2)
    pairs = cKDTree(middles).sparse_distance_matrix(
        cKDTree(centers), reach / 2 + radius, output_type="ndarray"
    )
    for k in range(0, len(pairs), _PAIR_BLOCK):
        r, f = pairs["i"][k : k + _PAIR_BLOCK], pairs["j"][k : k + _PAIR_BLOCK]
        t = _intersect(origins[r], directions[r], tris[f])
        ok = (t > MICRON) & (t <= reach)
        np.minimum.at(best, r[ok], t[ok])
    return best
