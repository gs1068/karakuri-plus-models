"""断面の中心線（折れ線）で見る曲げ。N・mm・MPa。微小変形・静定。"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

type Vec = tuple[float, float]

TINY: Final = 1e-9
"""mm。これより近い点は同じ点、これより短い腕は 0 とみなす。"""


def _sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1])


def _cross(a: Vec, b: Vec) -> float:
    return a[0] * b[1] - a[1] * b[0]


@dataclass(frozen=True, slots=True)
class Section:
    """長方形の断面。`width` は押し出しの長さ、`thickness` は断面の厚み。"""

    width: float
    thickness: float

    @property
    def area(self) -> float:
        """mm²。"""
        return self.width * self.thickness

    @property
    def modulus(self) -> float:
        """mm³。断面係数。"""
        return self.width * self.thickness**2 / 6

    @property
    def inertia(self) -> float:
        """mm⁴。断面二次モーメント。"""
        return self.width * self.thickness**3 / 12


@dataclass(frozen=True, slots=True)
class Path:
    """中心線。点は順に、荷重の掛かる点を頂点に含める。"""

    points: tuple[Vec, ...]

    def lengths(self) -> list[float]:
        """各頂点までの道のり。"""
        s = [0.0]
        for a, b in zip(self.points, self.points[1:], strict=False):
            s.append(s[-1] + math.dist(a, b))
        return s

    def index(self, p: Vec) -> int:
        """頂点の番号。頂点でなければ止める。"""
        for i, q in enumerate(self.points):
            if math.dist(p, q) < TINY:
                return i
        msg = f"{p} は中心線の頂点でない"
        raise ValueError(msg)


@dataclass(frozen=True, slots=True)
class Force:
    """点 `at` に掛かる力 `f`（N）。"""

    at: Vec
    f: Vec


@dataclass(frozen=True, slots=True)
class Support:
    """相手が点 `at` で、向き `push` にだけ押して受ける所（離れる向きには受けない）。"""

    at: Vec
    push: Vec


def sizes(path: Path, supports: Sequence[Support], load: Force) -> tuple[float, float, float]:
    """3 つの押し当ての力の大きさ（押す向きが正、負なら離れる向き）。"""
    if len(supports) != 3:  # noqa: PLR2004  平面の釣り合いの式は 3 本
        msg = "受ける所は 3 つ"
        raise ValueError(msg)
    for s in supports:
        path.index(s.at)
    units = [
        (s.push[0] / math.hypot(*s.push), s.push[1] / math.hypot(*s.push)) for s in supports
    ]
    rows = [
        [u[0] for u in units],
        [u[1] for u in units],
        [_cross(s.at, u) for s, u in zip(supports, units, strict=True)],
    ]
    rhs = [-load.f[0], -load.f[1], -_cross(load.at, load.f)]
    try:
        return solve3(rows, rhs)
    except ValueError:
        msg = "受ける所の向きがそろって、釣り合わない"
        raise ValueError(msg) from None


def react(path: Path, supports: Sequence[Support], load: Force) -> list[Force]:
    """3 つの押し当てで釣り合わせる反力。離れる向きになれば止める。"""
    found = []
    for s, n in zip(supports, sizes(path, supports, load), strict=True):
        if n < -TINY:
            msg = f"{s.at} の押し当てが離れる向きになり、掛かっていられない"
            raise ValueError(msg)
        k = math.hypot(*s.push)
        found.append(Force(s.at, (n * s.push[0] / k, n * s.push[1] / k)))
    return found


def solve3(rows: list[list[float]], rhs: list[float]) -> tuple[float, float, float]:
    """3 元の連立一次方程式（クラメルの式）。解けなければ止める。"""
    size = _det(rows)
    if abs(size) < TINY:
        msg = "解けない"
        raise ValueError(msg)
    out = [
        _det([[rhs[r] if c == k else rows[r][c] for c in range(3)] for r in range(3)]) / size
        for k in range(3)
    ]
    return (out[0], out[1], out[2])


def _det(m: list[list[float]]) -> float:
    return (
        m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
        - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
        + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
    )


def moments(path: Path, forces: Sequence[Force]) -> list[float]:
    """各頂点の曲げモーメント（N·mm）。その頂点より先（道の後ろ側）に掛かる力から。"""
    at = [path.index(f.at) for f in forces]
    return [
        sum(_cross(_sub(f.at, p), f.f) for f, j in zip(forces, at, strict=True) if j > i)
        for i, p in enumerate(path.points)
    ]


def axials(path: Path, forces: Sequence[Force]) -> list[float]:
    """各辺の軸力（N）。引っ張りが正。辺の番号は始点の頂点の番号。"""
    at = [path.index(f.at) for f in forces]
    out = []
    for i, (a, b) in enumerate(zip(path.points, path.points[1:], strict=False)):
        d = math.dist(a, b)
        t = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        fx = sum(f.f[0] for f, j in zip(forces, at, strict=True) if j > i)
        fy = sum(f.f[1] for f, j in zip(forces, at, strict=True) if j > i)
        out.append(fx * t[0] + fy * t[1])
    return out


def stresses(path: Path, forces: Sequence[Force], section: Section) -> list[float]:
    """各頂点の最大の応力（MPa）。曲げと軸力の和。"""
    m = moments(path, forces)
    n = axials(path, forces)
    n_at = [max(abs(x) for x in n[max(i - 1, 0) : i + 1]) for i in range(len(path.points))]
    return [
        abs(mi) / section.modulus + ni / section.area for mi, ni in zip(m, n_at, strict=True)
    ]


def deflection(
    path: Path, forces: Sequence[Force], section: Section, modulus: float, index: int
) -> Vec:
    """頂点 `index` の動き（mm）。道の始まりを固定とみなし、曲げのたわみを積む。

    辺の中でモーメントは直線、被積分は 2 次なのでシンプソンの式で厳密に積む。
    """
    m = moments(path, forces)
    target = path.points[index]
    stiff = modulus * section.inertia
    dx = dy = 0.0
    edges = zip(path.points[:index], path.points[1 : index + 1], m, m[1:], strict=False)
    for a, b, ma, mb in edges:
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        w = math.dist(a, b) / 6
        for p, mom, k in ((a, ma, 1), (mid, (ma + mb) / 2, 4), (b, mb, 1)):
            r = _sub(target, p)
            turn = k * w * mom / stiff
            dx, dy = dx - turn * r[1], dy + turn * r[0]
    return (dx, dy)
