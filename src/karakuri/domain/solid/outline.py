"""中心線（枝分かれしてよい）に厚みを付けた断面の輪郭。外の角は厚みの半分、へこんだ角は指定の半径で丸める。"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Final

from shapely import LineString, MultiLineString, Polygon
from shapely.geometry.polygon import orient

type Point = tuple[float, float]

ARC_STEPS: Final = 8
"""円弧を 1/4 周あたりこの数の線で近づける。"""


def thicken(lines: Sequence[Sequence[Point]], thickness: float, inner: float) -> Polygon:
    """中心線に厚みを付ける。

    出っ張った角は中心線の頂点を中心に厚みの半分で、へこんだ角は `inner` で丸める。
    """
    if inner <= 0:
        msg = "丸めの半径は正"
        raise ValueError(msg)
    body = MultiLineString([LineString(line) for line in lines]).buffer(
        thickness / 2, quad_segs=ARC_STEPS, cap_style="flat", join_style="round"
    )
    rounded = body.buffer(inner, quad_segs=ARC_STEPS).buffer(-inner, quad_segs=ARC_STEPS)
    if not isinstance(rounded, Polygon) or rounded.interiors:
        msg = "輪郭が 1 つの穴の無い形にならない"
        raise ValueError(msg)
    return orient(rounded)


def ring(p: Polygon) -> tuple[Point, ...]:
    """外周の頂点（閉じの重複を除く）。"""
    xs, ys = p.exterior.coords.xy
    return tuple(zip(xs[:-1], ys[:-1], strict=True))


def bend(points: Sequence[Point], radius: float, steps: int = ARC_STEPS) -> tuple[Point, ...]:
    """折れ線の角を、中心線の半径 `radius` の円弧に置き換える。厚みを付けると内と外が同心になる。"""
    if radius <= 0:
        msg = "曲げの半径は正"
        raise ValueError(msg)
    out: list[Point] = [points[0]]
    for prev, here, nxt in zip(points, points[1:], points[2:], strict=False):
        a = (prev[0] - here[0], prev[1] - here[1])
        b = (nxt[0] - here[0], nxt[1] - here[1])
        la, lb = math.hypot(*a), math.hypot(*b)
        ua, ub = (a[0] / la, a[1] / la), (b[0] / lb, b[1] / lb)
        cos = max(-1.0, min(1.0, ua[0] * ub[0] + ua[1] * ub[1]))
        turn = math.acos(cos)
        if math.pi - turn < math.radians(1):
            out.append(here)
            continue
        back = radius / math.tan(turn / 2)
        if back > min(la, lb) / 2:
            msg = f"{here} の角は辺が短く、半径 {radius} で曲げられない"
            raise ValueError(msg)
        p, q = (
            (here[0] + ua[0] * back, here[1] + ua[1] * back),
            (here[0] + ub[0] * back, here[1] + ub[1] * back),
        )
        mid = (ua[0] + ub[0], ua[1] + ub[1])
        k = radius / math.sin(turn / 2) / math.hypot(*mid)
        c = (here[0] + mid[0] * k, here[1] + mid[1] * k)
        start = math.atan2(p[1] - c[1], p[0] - c[0])
        end = math.atan2(q[1] - c[1], q[0] - c[0])
        sweep = (end - start + math.pi) % (2 * math.pi) - math.pi
        n = max(2, round(abs(sweep) / (math.pi / 2) * steps))
        out += [
            (
                c[0] + radius * math.cos(start + sweep * i / n),
                c[1] + radius * math.sin(start + sweep * i / n),
            )
            for i in range(n + 1)
        ]
    out.append(points[-1])
    return tuple(out)
