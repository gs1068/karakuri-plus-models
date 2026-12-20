"""書いた FCStd の指紋。形（体積・表面積・外接箱）と組み方（物・式・表・スケッチ）の sha256。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Final

import Part

import FreeCAD as App

VOLUME_DIGITS: Final = 2
AREA_DIGITS: Final = 1
LENGTH_DIGITS: Final = 3


def _steps(doc: Any) -> list[list[object]]:
    rows: list[list[object]] = []
    for o in doc.Objects:
        exprs = sorted([str(k), str(v)] for k, v in getattr(o, "ExpressionEngine", []))
        rows.append([o.TypeId, o.Label, exprs])
        if o.TypeId == "Spreadsheet::Sheet":
            rows += [["cell", c, str(o.getContents(c))] for c in sorted(o.getUsedCells())]
        if o.TypeId == "Sketcher::SketchObject":
            rows.append(["sketch", o.Label, len(o.Geometry), len(o.Constraints)])
    return rows


def _shape(doc: Any) -> Any:
    bodies = [o.Shape for o in doc.Objects if o.TypeId == "PartDesign::Body"]
    things = [o.Shape for o in doc.Objects if o.TypeId == "Part::Feature"]
    return Part.makeCompound(bodies or things)


def fingerprint(path: Path) -> dict[str, object]:
    """FCStd 1 つを開き直して測る。"""
    doc = App.openDocument(str(path), hidden=True)
    try:
        shape = _shape(doc)
        box = shape.BoundBox
        steps = json.dumps(_steps(doc), ensure_ascii=False)
        return {
            "volume": round(float(shape.Volume), VOLUME_DIGITS),
            "area": round(float(shape.Area), AREA_DIGITS),
            "box": [
                round(float(v), LENGTH_DIGITS) + 0.0
                for v in (box.XMin, box.YMin, box.ZMin, box.XMax, box.YMax, box.ZMax)
            ],
            "steps": hashlib.sha256(steps.encode("utf-8")).hexdigest(),
        }
    finally:
        App.closeDocument(doc.Name)
