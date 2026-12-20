"""スケッチ。座標はスケッチの面の中（横 u・縦 v）。形は拘束と寸法で決め切る。"""

import math
from dataclasses import dataclass
from enum import IntEnum, StrEnum
from typing import Final

from karakuri.domain.solid.dim import Length, value_of
from karakuri.domain.solid.space import Frame

SAME_POINT: Final = 1e-6
"""mm。これより近い 2 点は同じ点。"""

type UV = tuple[Length, Length]
type Point = tuple[float, float]


@dataclass(frozen=True, slots=True)
class Rect:
    """面に沿った四角。左下 lo・右上 hi、角を radius で丸める。

    tag があれば寸法に名前を付ける（`<tag>u0` など）。
    """

    lo: UV
    hi: UV
    radius: Length = 0.0
    tag: str = ""


@dataclass(frozen=True, slots=True)
class Circle:
    """円。中心と直径。"""

    center: UV
    d: Length


@dataclass(frozen=True, slots=True)
class Polygon:
    """閉じた折れ線。頂点は原点からの寸法で決める。"""

    points: tuple[UV, ...]


# ── 線と弧を自分で並べて拘束する形 ────────────────────────────────────


@dataclass(frozen=True, slots=True)
class Line:
    """線分。"""

    a: Point
    b: Point


@dataclass(frozen=True, slots=True)
class Arc:
    """円弧。始め・中ほど・終わりの 3 点。"""

    start: Point
    mid: Point
    end: Point


@dataclass(frozen=True, slots=True)
class Ring:
    """円（拘束は自分で付ける）。"""

    center: Point
    r: float


type Curve = Line | Arc | Ring


class Pos(IntEnum):
    """線の中の点。"""

    EDGE = 0
    START = 1
    END = 2
    CENTER = 3


H_AXIS: Final = -1
"""横軸を指す線の番号。原点はこの線の START。"""

V_AXIS: Final = -2
"""縦軸を指す線の番号。"""


@dataclass(frozen=True, slots=True)
class Ref:
    """拘束が指すもの。geo は同じ `Drawing` の線の番号（0 始まり）か `H_AXIS`・`V_AXIS`。"""

    geo: int
    pos: Pos = Pos.EDGE


ORIGIN: Final = Ref(H_AXIS, Pos.START)


class Rule(StrEnum):
    """拘束の種類。"""

    COINCIDENT = "coincident"
    POINT_ON = "point_on"
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    PARALLEL = "parallel"
    PERPENDICULAR = "perpendicular"
    TANGENT = "tangent"
    EQUAL = "equal"
    DISTANCE = "distance"
    DISTANCE_U = "distance_u"
    DISTANCE_V = "distance_v"
    RADIUS = "radius"
    DIAMETER = "diameter"
    ANGLE = "angle"
    """値は °。"""


DIMENSIONAL: Final = frozenset(
    {
        Rule.DISTANCE,
        Rule.DISTANCE_U,
        Rule.DISTANCE_V,
        Rule.RADIUS,
        Rule.DIAMETER,
        Rule.ANGLE,
    }
)
"""値を持つ拘束。"""


@dataclass(frozen=True, slots=True)
class Constraint:
    """拘束 1 つ。"""

    rule: Rule
    refs: tuple[Ref, ...]
    value: Length | None = None
    name: str = ""


@dataclass(frozen=True, slots=True)
class Drawing:
    """線・弧と拘束を自分で並べた形（四角や円で描けないもの）。"""

    curves: tuple[Curve, ...]
    constraints: tuple[Constraint, ...]


type Shape2 = Rect | Circle | Polygon | Drawing


@dataclass(frozen=True, slots=True)
class Sketch:
    """面に描く。on は面か、先に置いたデータム面の名前。offset だけ法線の向きへずらす。"""

    on: Frame | str
    items: tuple[Shape2, ...]
    offset: Length = 0.0


def _straight(a: Arc) -> bool:
    (x0, y0), (x1, y1), (x2, y2) = a.start, a.mid, a.end
    return (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0) == 0


def drawing_problems(d: Drawing) -> list[str]:
    """拘束が指す線が無い・値の要る拘束に値が無い・弧の 3 点が一直線。"""
    found = [f"弧の 3 点が一直線: {a}" for a in d.curves if isinstance(a, Arc) and _straight(a)]
    for c in d.constraints:
        bad = [
            r.geo
            for r in c.refs
            if not (r.geo in {H_AXIS, V_AXIS} or 0 <= r.geo < len(d.curves))
        ]
        if bad:
            found.append(f"拘束 {c.rule} が無い線を指す: {bad}")
        if (c.value is None) == (c.rule in DIMENSIONAL):
            found.append(f"拘束 {c.rule} の値の有無が合わない")
    return found


def _edges(p: Polygon) -> list[tuple[Point, Point]]:
    pts = [(value_of(u), value_of(v)) for u, v in p.points]
    return list(zip(pts, pts[1:] + pts[:1], strict=True))


def _side(a: Point, b: Point, c: Point) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _cross(e: tuple[Point, Point], f: tuple[Point, Point]) -> bool:
    (a, b), (c, d) = e, f
    d1, d2 = _side(c, d, a), _side(c, d, b)
    d3, d4 = _side(a, b, c), _side(a, b, d)
    return d1 * d2 < 0 and d3 * d4 < 0


def overlap_problems(items: tuple[Shape2, ...]) -> list[str]:
    """同じスケッチの多角形が交わる・多角形が自分と交わる・同じ点が続く。

    交わる輪郭は、組む道具が重なりをくり抜きとして扱い、形が黙って欠ける。
    """
    polys = [i for i in items if isinstance(i, Polygon)]
    found = []
    for n, p in enumerate(polys):
        es = _edges(p)
        if any(math.dist(a, b) < SAME_POINT for a, b in es):
            found.append(f"多角形 {n} に同じ点が続く")
        if any(_cross(es[i], es[j]) for i in range(len(es)) for j in range(i + 2, len(es))):
            found.append(f"多角形 {n} が自分と交わる")
        for m in range(n + 1, len(polys)):
            if any(_cross(e, f) for e in es for f in _edges(polys[m])):
                found.append(f"多角形 {n} と {m} が交わる（別の手に分ける）")
    return found
