"""1 部品の組み方（`karakuri.domain.solid.recipe`）を PartDesign の手に写す。部品を知らない。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Final

from fc_body import Builder, assign
from fc_data import Data, num
from fc_edges import pick
from fc_sketch import datum, sketch

CHANGED: Final = 1e-6
"""mm³。手の前後の体積の差がこれ以下なら、手が効いていない。"""

SETTLE: Final = 2
"""回。全部を組み直して、縁の選び方が同じ縁を指し続けるか確かめる回数。"""


def _changed(f: Any, before: float, *, grow: bool | None) -> None:
    after = float(f.Shape.Volume)
    if abs(after - before) <= CHANGED:
        msg = f"{f.Label}: 形が変わらない（体積 {before:.3f} mm³ のまま）"
        raise RuntimeError(msg)
    if after <= CHANGED or (grow is not None and (after > before) != grow):
        way = "増える" if grow else "減る"
        msg = f"{f.Label}: 体積が {way}はずが {before:.3f} → {after:.3f} mm³"
        raise RuntimeError(msg)


def _side(f: Any, side: str, *, pad: bool) -> None:
    if side == "both":
        assign(f, SideType="Symmetric")
    else:
        assign(f, Reversed=(side == "back") if pad else (side == "front"))


def _pad(b: Builder, d: Data) -> None:
    before = b.volume()
    sk = sketch(b, d["label"], d["sketch"])
    f = b.add("PartDesign::Pad", d["label"])
    f.Profile = sk
    b.set_length(f, "Length", d["length"])
    _side(f, d["side"], pad=True)
    _changed(b.check(f), before, grow=True)


def _pocket(b: Builder, d: Data) -> None:
    before = b.volume()
    sk = sketch(b, d["label"], d["sketch"])
    f = b.add("PartDesign::Pocket", d["label"])
    f.Profile = sk
    if d["depth"] is None:
        assign(f, Type="ThroughAll")
    else:
        b.set_length(f, "Length", d["depth"])
    _side(f, d["side"], pad=False)
    _changed(b.check(f), before, grow=False)


def _turn(kind: str) -> Callable[[Builder, Data], None]:
    def run(b: Builder, d: Data) -> None:
        before = b.volume()
        sk = sketch(b, d["label"], d["sketch"])
        f = b.add(kind, d["label"])
        f.Profile = sk
        assign(f, ReferenceAxis=(sk, ["H_Axis" if d["axis"] == "u" else "V_Axis"]))
        b.set_length(f, "Angle", d["angle"])
        _changed(b.check(f), before, grow=kind.endswith("Revolution"))

    return run


def _round(kind: str, prop: str, size: str) -> Callable[[Builder, Data], None]:
    def run(b: Builder, d: Data) -> None:
        base = b.body.Tip
        before = b.volume()
        names = pick(b, base.Shape, d["edges"])
        if len(names) != d["count"]:
            msg = f"{d['label']}: 縁が {d['count']} 本のはずが {len(names)} 本"
            raise RuntimeError(msg)
        f = b.add(kind, d["label"])
        f.Base = (base, names)
        b.set_length(f, prop, d[size])
        try:
            b.check(f)
        except RuntimeError as e:
            msg = f"{d['label']}: 丸め・面取りが落ちない（{len(names)} 本・{num(d[size])} mm）"
            raise RuntimeError(msg) from e
        _changed(f, before, grow=None)
        b.rounds.append((f, d))

    return run


FEATURES: Final[dict[str, Callable[[Builder, Data], None]]] = {
    "Datum": datum,
    "Pad": _pad,
    "Pocket": _pocket,
    "Revolution": _turn("PartDesign::Revolution"),
    "Groove": _turn("PartDesign::Groove"),
    "Fillet": _round("PartDesign::Fillet", "Radius", "radius"),
    "Chamfer": _round("PartDesign::Chamfer", "Size", "size"),
}


def _settle(b: Builder) -> None:
    """全部を組み直し、丸めの縁が選び方どおりのままか確かめる。"""
    for _ in range(SETTLE):
        b.sheet.touch()
        for o in b.body.Group:
            o.touch()
        b.doc.recompute()
    for f, d in b.rounds:
        base, names = f.Base
        now = pick(b, base.Shape, d["edges"])
        if sorted(now) != sorted(names):
            msg = f"{f.Label}: 組み直すと縁が変わる（{sorted(names)} → {sorted(now)}）"
            raise RuntimeError(msg)
    b.check(b.body.Tip)


def build(doc: Any, recipe: Data) -> Builder:
    """手順どおりに 1 部品を組む。"""
    b = Builder(doc, recipe["name"])
    for p in recipe["params"]:
        b.param(p)
    doc.recompute()
    for f in recipe["features"]:
        FEATURES[f["kind"]](b, f)
    _settle(b)
    return b
