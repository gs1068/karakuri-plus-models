"""1 部品 = 1 ボディ。寸法の表・ボディ・手の置き場と、書き出し。"""

from __future__ import annotations

import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

from fc_data import SHEET, Data, expr, num, xyz

import FreeCAD as App

STL_DEFLECTION: Final = 0.01
"""mm。粗いと曲面が波打って刷られる。"""

STL_ANGLE: Final = 0.1
"""rad。"""

CAMERA_MARGIN: Final = 1.2

Obj = Any


def placement(frame: Data, offset: float = 0.0) -> Any:
    """面（`Frame`）の座標。縦は normal × u。offset だけ法線の向きへ。"""
    o, u, n = (App.Vector(*xyz(frame[k])) for k in ("origin", "u", "normal"))
    v = n.cross(u)
    o = o + n * offset
    return App.Placement(App.Matrix(u.x, v.x, n.x, o.x, u.y, v.y, n.y, o.y, u.z, v.z, n.z, o.z))


def assign(obj: Any, **props: object) -> None:
    """FreeCAD の物の性質を入れる。"""
    for name, value in props.items():
        setattr(obj, name, value)


def attach(obj: Any, support: Any, offset: Any) -> None:
    """面 support に貼り、offset だけずらす。画面では隠す。"""
    assign(
        obj,
        AttachmentSupport=[(support, "")],
        MapMode="FlatFace",
        AttachmentOffset=offset,
        Visibility=False,
    )


class Builder:
    """1 つの文書に 1 部品を組む。"""

    def __init__(self, doc: Any, name: str) -> None:
        """寸法の表とボディを作る。"""
        self.doc = doc
        self.sheet = doc.addObject("Spreadsheet::Sheet", SHEET)
        self.sheet.Label = "寸法"
        for cell, text in (("A1", "名前"), ("B1", "値"), ("C1", "意味")):
            self.sheet.set(cell, text)
        self._row = 2
        self.body = doc.addObject("PartDesign::Body", "Body")
        self.body.Label = name
        self.features: dict[str, Obj] = {}
        self.rounds: list[tuple[Obj, Data]] = []

    def param(self, p: Data) -> None:
        """表に 1 行。"""
        r = self._row
        self.sheet.set(f"A{r}", p["alias"])
        self.sheet.set(f"B{r}", repr(float(p["value"])))
        self.sheet.set(f"C{r}", p["meaning"])
        try:
            self.sheet.setAlias(f"B{r}", p["alias"])
        except ValueError as e:
            msg = f"表の名前が FreeCAD で使えない（単位や番地と重なる）: {p['alias']}"
            raise ValueError(msg) from e
        self._row += 1

    def plane(self, role: str) -> Obj:
        """ボディの原点の面。"""
        return next(o for o in self.body.Origin.OriginFeatures if o.Role == role)

    def add(self, kind: str, label: str) -> Obj:
        """ボディに手を 1 つ足す。"""
        f = self.body.newObject(kind, kind.split("::")[1])
        f.Label = label
        self.features[label] = f
        return f

    def check(self, f: Obj) -> Obj:
        """組み直して、壊れていれば止める。"""
        self.doc.recompute()
        if "Invalid" in f.State or f.Shape.isNull() or not f.Shape.isValid():
            msg = f"{f.Label}: 組めない（{', '.join(f.State)}）"
            raise RuntimeError(msg)
        return f

    def set_length(self, f: Obj, prop: str, v: float | Data) -> None:
        """寸法を値と式で入れる。"""
        setattr(f, prop, num(v))
        if e := expr(v):
            f.setExpression(prop, e)

    def volume(self) -> float:
        """いまの体積。"""
        tip = self.body.Tip
        return float(tip.Shape.Volume) if tip is not None else 0.0


# ── 書き出し ───────────────────────────────────────────────────────


def _row(name: str, *, shown: bool, expanded: bool) -> str:
    on, open_ = ("true" if shown else "false"), ("1" if expanded else "0")
    return (
        f'<ViewProvider name="{name}" expanded="{open_}"><Properties Count="1">'
        f'<Property name="Visibility" type="App::PropertyBool"><Bool value="{on}"/></Property>'
        "</Properties></ViewProvider>"
    )


def _camera(box: Any) -> str:
    size = max(box.XLength, box.YLength, box.ZLength) * CAMERA_MARGIN
    lines = [
        "OrthographicCamera {",
        "  viewportMapping ADJUST_CAMERA",
        f"  position {box.Center.x:g} {box.Center.y:g} {box.Center.z + size:g}",
        "  orientation 0 0 1 0",
        "  aspectRatio 1",
        f"  focalDistance {size:g}",
        f"  height {size:g}",
        "}",
        "",
    ]
    return "&#10;".join(lines)


def _gui_doc(rows: list[str], box: Any) -> str:
    return (
        "<?xml version='1.0' encoding='utf-8'?>\n"
        '<Document SchemaVersion="1" HasExpansion="1">\n<Expand />\n'
        f'<ViewProviderData Count="{len(rows)}">\n'
        + "\n".join(rows)
        + f'\n</ViewProviderData>\n<Camera settings="{_camera(box)}"/>\n</Document>\n'
    )


def body_view(doc: Any, b: Builder) -> str:
    """ボディ・最後の手・表・原点だけを映す見た目。"""
    origin = b.body.Origin
    shown = {b.body.Name, b.body.Tip.Name, b.sheet.Name, origin.Name}
    shown |= {o.Name for o in origin.OriginFeatures}
    rows = [
        _row(o.Name, shown=o.Name in shown, expanded=o.Name == b.body.Name) for o in doc.Objects
    ]
    return _gui_doc(rows, b.body.Shape.BoundBox)


def all_view(doc: Any, box: Any) -> str:
    """全部を映す見た目。"""
    return _gui_doc([_row(o.Name, shown=True, expanded=False) for o in doc.Objects], box)


def save(doc: Any, path: Path, view: Callable[[], str]) -> None:
    """FCStd を書く。画面なしで保存すると見た目が無く、開くと全部隠れるので足す。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)  # 上書きすると FreeCAD が *.FCBak を残す
    doc.saveAs(str(path))
    if App.GuiUp:
        return
    with zipfile.ZipFile(path, "a") as z:
        if "GuiDocument.xml" not in z.namelist():
            z.writestr("GuiDocument.xml", view())


def export(shape: Any, stem: Path, *, stl: bool) -> None:
    """STEP と、stl なら STL を書く。"""
    shape.exportStep(str(stem.with_suffix(".step")))
    if stl:
        import MeshPart  # noqa: PLC0415

        mesh = MeshPart.meshFromShape(
            Shape=shape, LinearDeflection=STL_DEFLECTION, AngularDeflection=STL_ANGLE
        )
        mesh.write(str(stem.with_suffix(".stl")))
