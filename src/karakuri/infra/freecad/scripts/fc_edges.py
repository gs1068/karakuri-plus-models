"""縁の選び方（`karakuri.domain.solid.edges`）を、縁の名前の並びにする。番号は組むたびにここで引き直す。"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any, Final

import Part
from fc_body import Builder
from fc_data import ON, Data, xyz

import FreeCAD as App

PARALLEL: Final = 1 - 1e-9
"""向きの内積がこれより大きければ平行。"""

Edge = Any
Shape = Any
Pick = Callable[[Edge], bool]


def _points(e: Edge) -> list[Any]:
    vs = e.Vertexes
    return [vs[0].Point, vs[-1].Point, e.valueAt((e.FirstParameter + e.LastParameter) / 2)]


def _is_line(e: Edge) -> bool:
    return isinstance(e.Curve, Part.Line | Part.LineSegment)


def _along(d: Data) -> Pick:
    want = App.Vector(*xyz(d["direction"])).normalize()

    def ok(e: Edge) -> bool:
        if not _is_line(e):
            return False
        a, b = _points(e)[:2]
        return bool(abs((b - a).normalize().dot(want)) > PARALLEL)

    return ok


def _at(d: Data) -> Pick:
    axis, value = d["axis"], float(d["value"])
    return lambda e: all(abs(getattr(q, axis) - value) < ON for q in _points(e))


def _inside(d: Data) -> Pick:
    lo, hi = xyz(d["lo"]), xyz(d["hi"])
    return lambda e: all(
        lo[i] - ON <= (q.x, q.y, q.z)[i] <= hi[i] + ON for q in _points(e) for i in range(3)
    )


def _near(d: Data) -> Pick:
    p, reach = xyz(d["point"]), float(d["reach"])
    return lambda e: math.dist(tuple(_points(e)[2]), p) <= reach


def _rim(shape: Shape, d: Data) -> Pick:
    """向きを向く平らな面のうち、いちばん外の面の縁。"""
    n = App.Vector(*xyz(d["facing"])).normalize()
    faces = []
    for f in shape.Faces:
        if not isinstance(f.Surface, Part.Plane):
            continue
        u0, u1, v0, v1 = f.ParameterRange
        if f.normalAt((u0 + u1) / 2, (v0 + v1) / 2).dot(n) > PARALLEL:
            faces.append((f.CenterOfMass.dot(n), f))
    if not faces:
        return lambda _e: False
    top = max(h for h, _ in faces)
    rim = [f for h, f in faces if abs(h - top) < ON]
    return lambda e: any(all(f.isInside(q, ON, True) for q in _points(e)) for f in rim)


def _made_by(b: Builder, d: Data) -> Pick:
    """手が足した・削った形の面の上にある縁。"""
    tool = Part.Compound(b.features[d["label"]].AddSubShape.Faces)
    return lambda e: all(tool.distToShape(Part.Vertex(q))[0] < ON for q in _points(e))


def _make(b: Builder, shape: Shape, d: Data) -> Pick:  # noqa: PLR0911 — 選び方の種類ごとに 1 つ
    kind = d["kind"]
    if kind == "Straight":
        return _is_line
    if kind == "Circular":
        return lambda e: isinstance(e.Curve, Part.Circle)
    if kind in SIMPLE:
        return SIMPLE[kind](d)
    if kind == "Rim":
        return _rim(shape, d)
    if kind == "MadeBy":
        return _made_by(b, d)
    if kind == "Not":
        inner = _make(b, shape, d["of"])
        return lambda e: not inner(e)
    parts = [_make(b, shape, s) for s in d["of"]]
    if kind == "AllOf":
        return lambda e: all(p(e) for p in parts)
    return lambda e: any(p(e) for p in parts)


SIMPLE: Final[dict[str, Callable[[Data], Pick]]] = {
    "Along": _along,
    "At": _at,
    "Inside": _inside,
    "Near": _near,
}


def _seam(shape: Shape, e: Edge) -> bool:
    """円柱の継ぎ目（面が 1 つしか触れない縁）。丸められない。"""
    return len(shape.ancestorsOfType(e, Part.Face)) < 2  # noqa: PLR2004


def pick(b: Builder, shape: Shape, d: Data) -> list[str]:
    """選び方に合う縁の名前（`Edge<n>`）。"""
    ok = _make(b, shape, d)
    return [f"Edge{i + 1}" for i, e in enumerate(shape.Edges) if not _seam(shape, e) and ok(e)]
