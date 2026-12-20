"""組み上がり（`karakuri.domain.solid.scene`）を並べ、重なりの体積を測る。"""

from __future__ import annotations

from collections.abc import Callable
from itertools import combinations
from typing import Any, Final

import Part
from fc_body import placement
from fc_data import Data, xyz

import FreeCAD as App

Shape = Any


def _placed(t: Data, parts: dict[str, Shape]) -> Shape:
    s = parts[t["part"]].copy()
    r = t["rotation"]
    if r is not None:
        s.rotate(App.Vector(0, 0, 0), App.Vector(*xyz(r["axis"])), float(r["degrees"]))
    s.translate(App.Vector(*xyz(t["at"])))
    return s


def _block(t: Data, _parts: dict[str, Shape]) -> Shape:
    lo, hi = App.Vector(*xyz(t["lo"])), App.Vector(*xyz(t["hi"]))
    d = hi - lo
    return Part.makeBox(d.x, d.y, d.z, lo)


def _extrusion(t: Data, _parts: dict[str, Shape]) -> Shape:
    pts = [App.Vector(u, v, 0) for u, v in t["outline"]]
    face = Part.Face(Part.makePolygon([*pts, pts[0]]))
    solid = face.extrude(App.Vector(0, 0, float(t["length"])))
    solid.Placement = placement(t["frame"])
    return solid


THINGS: Final[dict[str, Callable[[Data, dict[str, Shape]], Shape]]] = {
    "Placed": _placed,
    "Block": _block,
    "Extrusion": _extrusion,
}


def _allowed(scene: Data, a: str, b: str) -> Data | None:
    return next((x for x in scene["allowed"] if {x["a"], x["b"]} == {a, b}), None)


def build(doc: Any, scene: Data, parts: dict[str, Shape]) -> tuple[Shape, list[str]]:
    """並べて、全体の形と知らせ（干渉・想定内）を返す。"""
    shapes: dict[str, Shape] = {}
    for t in scene["things"]:
        o = doc.addObject("Part::Feature", "Thing")
        o.Label = t["label"]
        o.Shape = THINGS[t["kind"]](t, parts)
        shapes[t["label"]] = o.Shape
    doc.recompute()
    labels = scene["checked"] or list(shapes)
    notes = []
    for a, b in combinations(labels, 2):
        sa, sb = shapes[a], shapes[b]
        v = float(sa.common(sb).Volume) if sa.BoundBox.intersect(sb.BoundBox) else 0.0
        if v <= scene["tolerance"]:
            continue
        ok = _allowed(scene, a, b)
        if ok is not None and v <= ok["up_to"]:
            notes.append(f"想定内: {a} × {b} {v:.3f} mm³（{ok['why']}）")
        else:
            notes.append(f"干渉: {a} × {b} {v:.3f} mm³")
    return Part.makeCompound(list(shapes.values())), notes
