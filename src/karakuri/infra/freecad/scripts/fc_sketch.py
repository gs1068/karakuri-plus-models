"""スケッチ（`karakuri.domain.solid.sketch`）を、拘束と寸法で決め切って描く。"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any, Final

import Part
import Sketcher
from fc_body import Builder, attach, placement
from fc_data import Data, expr, num

import FreeCAD as App

V = App.Vector
NORMAL: Final = V(0, 0, 1)
ORIGIN_GEO: Final = -1
START, END, CENTER = 1, 2, 3
QUARTER: Final = math.pi / 2
SIDE_RULES: Final = ("Horizontal", "Vertical", "Horizontal", "Vertical")
"""四角の辺（下・右・上・左）。"""

RULES: Final = {
    "coincident": "Coincident",
    "point_on": "PointOnObject",
    "horizontal": "Horizontal",
    "vertical": "Vertical",
    "parallel": "Parallel",
    "perpendicular": "Perpendicular",
    "tangent": "Tangent",
    "equal": "Equal",
    "distance": "Distance",
    "distance_u": "DistanceX",
    "distance_v": "DistanceY",
    "radius": "Radius",
    "diameter": "Diameter",
    "angle": "Angle",
}


class Pen:
    """スケッチ 1 枚に描く。"""

    def __init__(self, sk: Any) -> None:
        """Sk に描く。"""
        self.sk = sk

    def constrain(self, c: Any, name: str = "", e: str = "") -> int:
        """拘束を 1 つ。名前と式があれば付ける。"""
        i = int(self.sk.addConstraint(c))
        if name:
            self.sk.renameConstraint(i, name)
        if e:
            self.sk.setExpression(f".Constraints.{name}" if name else f"Constraints[{i}]", e)
        return i

    def line(self, a: Any, b: Any) -> int:
        """線分。"""
        return int(self.sk.addGeometry(Part.LineSegment(a, b)))

    def at(self, geo: int, pos: int, uv: tuple[Any, Any], names: tuple[str, str]) -> None:
        """点を原点からの横と縦の寸法で決める。"""
        for rule, v, name in zip(("DistanceX", "DistanceY"), uv, names, strict=True):
            c = Sketcher.Constraint(rule, ORIGIN_GEO, START, geo, pos, num(v))
            self.constrain(c, name, expr(v))

    def close(self, ids: list[int]) -> None:
        """線を順につないで閉じる。"""
        for i, g in enumerate(ids):
            self.constrain(
                Sketcher.Constraint("Coincident", g, END, ids[(i + 1) % len(ids)], START)
            )


def _named(tag: str, key: str) -> str:
    return f"{tag}{key}" if tag else ""


def _rect(p: Pen, d: Data) -> None:
    (u0, v0), (u1, v1) = d["lo"], d["hi"]
    a, b, c, e = num(u0), num(v0), num(u1), num(v1)
    r, tag = num(d["radius"]), d["tag"]
    if r <= 0:
        pts = [V(a, b, 0), V(c, b, 0), V(c, e, 0), V(a, e, 0)]
        ids = [p.line(pts[i], pts[(i + 1) % 4]) for i in range(4)]
        p.close(ids)
        for g, rule in zip(ids, SIDE_RULES, strict=True):
            p.constrain(Sketcher.Constraint(rule, g))
        p.at(ids[0], START, (u0, v0), (_named(tag, "u0"), _named(tag, "v0")))
        p.at(ids[1], END, (u1, v1), (_named(tag, "u1"), _named(tag, "v1")))
        return
    sides = [
        p.line(V(a + r, b, 0), V(c - r, b, 0)),
        p.line(V(c, b + r, 0), V(c, e - r, 0)),
        p.line(V(c - r, e, 0), V(a + r, e, 0)),
        p.line(V(a, e - r, 0), V(a, b + r, 0)),
    ]
    centers = [V(c - r, b + r, 0), V(c - r, e - r, 0), V(a + r, e - r, 0), V(a + r, b + r, 0)]
    arcs = [
        int(
            p.sk.addGeometry(
                Part.ArcOfCircle(Part.Circle(o, NORMAL, r), (i - 1) * QUARTER, i * QUARTER)
            )
        )
        for i, o in enumerate(centers)
    ]
    for i, g in enumerate(sides):
        p.constrain(Sketcher.Constraint("Tangent", g, END, arcs[i], START))
        p.constrain(Sketcher.Constraint("Tangent", arcs[i], END, sides[(i + 1) % 4], START))
    for g, rule in zip(sides, SIDE_RULES, strict=True):
        p.constrain(Sketcher.Constraint(rule, g))
    for arc in arcs[1:]:
        p.constrain(Sketcher.Constraint("Equal", arcs[0], arc))
    p.constrain(Sketcher.Constraint("Radius", arcs[0], r), _named(tag, "r"), expr(d["radius"]))
    for rule, g, v, key in (
        ("DistanceY", sides[0], v0, "v0"),
        ("DistanceX", sides[1], u1, "u1"),
        ("DistanceY", sides[2], v1, "v1"),
        ("DistanceX", sides[3], u0, "u0"),
    ):
        c_ = Sketcher.Constraint(rule, ORIGIN_GEO, START, g, START, num(v))
        p.constrain(c_, _named(tag, key), expr(v))


def _circle(p: Pen, d: Data) -> None:
    u, v = d["center"]
    g = int(p.sk.addGeometry(Part.Circle(V(num(u), num(v), 0), NORMAL, num(d["d"]) / 2)))
    p.at(g, CENTER, (u, v), ("", ""))
    p.constrain(Sketcher.Constraint("Diameter", g, num(d["d"])), "", expr(d["d"]))


def _polygon(p: Pen, d: Data) -> None:
    pts = d["points"]
    vs = [V(num(u), num(v), 0) for u, v in pts]
    ids = [p.line(vs[i], vs[(i + 1) % len(vs)]) for i in range(len(vs))]
    p.close(ids)
    for g, uv in zip(ids, pts, strict=True):
        p.at(g, START, (uv[0], uv[1]), ("", ""))


def _curve(p: Pen, g: Data) -> int:
    if g["kind"] == "Line":
        return p.line(V(*g["a"], 0), V(*g["b"], 0))
    if g["kind"] == "Ring":
        return int(p.sk.addGeometry(Part.Circle(V(*g["center"], 0), NORMAL, g["r"])))
    s, m, e = (V(*g[k], 0) for k in ("start", "mid", "end"))
    arc = Part.ArcOfCircle(s, m, e)
    if arc.Axis.z < 0:  # スケッチの弧は反時計回りでないと組めない
        arc = Part.ArcOfCircle(e, m, s)
    return int(p.sk.addGeometry(arc))


def _drawing(p: Pen, d: Data) -> None:
    ids = [_curve(p, g) for g in d["curves"]]
    for c in d["constraints"]:
        args: list[float] = []
        for r in c["refs"]:
            geo = r["geo"] if r["geo"] < 0 else ids[r["geo"]]
            args += [geo] if r["pos"] == 0 else [geo, r["pos"]]
        value = c["value"]
        if value is not None:
            v = num(value)
            args.append(math.radians(v) if c["rule"] == "angle" else v)
        p.constrain(Sketcher.Constraint(RULES[c["rule"]], *args), c["name"], expr(value))


DRAW: Final[dict[str, Callable[[Pen, Data], None]]] = {
    "Rect": _rect,
    "Circle": _circle,
    "Polygon": _polygon,
    "Drawing": _drawing,
}


def _offset_exprs(frame: Data, e: str) -> dict[str, str]:
    """法線の向きへずらす量の式を、置き場所の x・y・z へ。"""
    found = {}
    for k in "xyz":
        n, o = float(frame["normal"][k]), float(frame["origin"][k])
        if n:
            found[k] = f"{o!r} + {n!r} * ({e})"
    return found


def sketch(b: Builder, label: str, d: Data) -> Any:
    """スケッチを描いて返す。"""
    sk = b.body.newObject("Sketcher::SketchObject", "Sketch")
    sk.Label = f"{label}（スケッチ）"
    on, off, e = d["on"], num(d["offset"]), expr(d["offset"])
    if isinstance(on, str):
        attach(sk, b.features[on], App.Placement(V(0, 0, off), App.Rotation()))
        if e:
            sk.setExpression(".AttachmentOffset.Base.z", e)
    else:
        attach(sk, b.plane("XY_Plane"), placement(on, off))
        for k, ek in (_offset_exprs(on, e) if e else {}).items():
            sk.setExpression(f".AttachmentOffset.Base.{k}", ek)
    b.doc.recompute()
    pen = Pen(sk)
    for item in d["items"]:
        DRAW[item["kind"]](pen, item)
    b.doc.recompute()
    if sk.solve() != 0:
        msg = f"{label}: スケッチが解けない"
        raise RuntimeError(msg)
    return sk


def datum(b: Builder, f: Data) -> None:
    """データム面。"""
    plane = b.add("PartDesign::Plane", f["label"])
    attach(plane, b.plane("XY_Plane"), placement(f["frame"]))
    b.doc.recompute()
