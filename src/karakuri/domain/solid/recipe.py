"""手（足す・削る・回す・丸める）と、1 部品の組み方。"""

import re
from collections.abc import Iterator
from dataclasses import dataclass, fields, is_dataclass
from enum import StrEnum
from typing import Final

from karakuri.domain.solid.dim import ALIAS, REF, Dim, Length, Param, value_of
from karakuri.domain.solid.edges import Selector, made_by, selector_problems
from karakuri.domain.solid.sketch import Drawing, Sketch, drawing_problems, overlap_problems
from karakuri.domain.solid.space import Frame, frame_problems

NAME: Final = re.compile(r"[a-z][a-z0-9_]*")
"""部品の名前（ファイルの名前になる）。"""


class Side(StrEnum):
    """スケッチの面から進む向き。"""

    FRONT = "front"
    """法線の向き。"""
    BACK = "back"
    """法線の逆。"""
    BOTH = "both"
    """両側へ半分ずつ。"""


class Turn(StrEnum):
    """回す軸（スケッチの軸）。"""

    U = "u"
    V = "v"


@dataclass(frozen=True, slots=True)
class Datum:
    """データム面。スケッチの `on` が名前で指す。"""

    label: str
    frame: Frame


@dataclass(frozen=True, slots=True)
class Pad:
    """スケッチを押し出して足す。"""

    label: str
    sketch: Sketch
    length: Length
    side: Side = Side.FRONT


@dataclass(frozen=True, slots=True)
class Pocket:
    """スケッチから削る。depth が None なら突き抜ける。"""

    label: str
    sketch: Sketch
    depth: Length | None
    side: Side = Side.BACK


@dataclass(frozen=True, slots=True)
class Revolution:
    """スケッチを軸のまわりに回して足す。angle は °。"""

    label: str
    sketch: Sketch
    axis: Turn
    angle: Length = 360.0


@dataclass(frozen=True, slots=True)
class Groove:
    """スケッチを軸のまわりに回して削る。angle は °。"""

    label: str
    sketch: Sketch
    axis: Turn
    angle: Length = 360.0


@dataclass(frozen=True, slots=True)
class Fillet:
    """選んだ縁を丸める。縁が count 本でなければ止める。"""

    label: str
    edges: Selector
    radius: Length
    count: int


@dataclass(frozen=True, slots=True)
class Chamfer:
    """選んだ縁を 45° で落とす。縁が count 本でなければ止める。"""

    label: str
    edges: Selector
    size: Length
    count: int


type Feature = Datum | Pad | Pocket | Revolution | Groove | Fillet | Chamfer


@dataclass(frozen=True, slots=True)
class Recipe:
    """1 部品の組み方。name はファイルの名前。"""

    name: str
    params: tuple[Param, ...]
    features: tuple[Feature, ...]


def _walk(v: object) -> Iterator[object]:
    yield v
    if is_dataclass(v) and not isinstance(v, type):
        for f in fields(v):
            yield from _walk(getattr(v, f.name))
    elif isinstance(v, tuple):
        for x in v:
            yield from _walk(x)


def _sketch_problems(f: Feature, seen: set[str]) -> list[str]:
    if not isinstance(f, Pad | Pocket | Revolution | Groove):
        return []
    found = [f"{f.label}: {p}" for p in overlap_problems(f.sketch.items)]
    on = f.sketch.on
    if isinstance(on, str):
        return found + ([] if on in seen else [f"{f.label}: データム面 {on} が先に無い"])
    return found + [f"{f.label}: {p}" for p in frame_problems(on)]


FULL_TURN: Final = 360.0


def _size_problems(f: Feature) -> list[str]:
    match f:
        case Pad(length=size) | Pocket(depth=size) | Fillet(radius=size) | Chamfer(size=size):
            if size is not None and value_of(size) <= 0:
                return ["大きさが 0 以下"]
        case Revolution(angle=angle) | Groove(angle=angle):
            if not 0 < value_of(angle) <= FULL_TURN:
                return ["角度が 0〜360° の外"]
    return []


def _feature_problems(f: Feature, seen: set[str]) -> list[str]:
    found = _sketch_problems(f, seen) + [f"{f.label}: {p}" for p in _size_problems(f)]
    if isinstance(f, Datum):
        found += [f"{f.label}: {p}" for p in frame_problems(f.frame)]
    if isinstance(f, Fillet | Chamfer):
        if f.count <= 0:
            found.append(f"{f.label}: 本数が 0 以下")
        found += [f"{f.label}: {p}" for p in selector_problems(f.edges)]
        found += [f"{f.label}: 手 {x} が先に無い" for x in made_by(f.edges) if x not in seen]
    found += [
        f"{f.label}: {p}"
        for d in _walk(f)
        if isinstance(d, Drawing)
        for p in drawing_problems(d)
    ]
    return found


def recipe_problems(r: Recipe) -> list[str]:
    """組み方として成り立たない所。"""
    found = [] if NAME.fullmatch(r.name) else [f"名前は小文字・数字・_: {r.name}"]
    aliases = [p.alias for p in r.params]
    found += [f"表の名前の形: {a}" for a in aliases if not ALIAS.fullmatch(a)]
    found += [f"表の名前が重なる: {a}" for a in set(aliases) if aliases.count(a) > 1]
    found += [f"表の意味が空: {p.alias}" for p in r.params if not p.meaning.strip()]
    refs = {m for d in _walk(r) if isinstance(d, Dim) for m in REF.findall(d.expr)}
    found += [f"表に無い名前: {a}" for a in sorted(refs - set(aliases))]
    seen: set[str] = set()
    for f in r.features:
        found += _feature_problems(f, seen)
        if f.label in seen:
            found.append(f"手の名前が重なる: {f.label}")
        seen.add(f.label)
    return found
