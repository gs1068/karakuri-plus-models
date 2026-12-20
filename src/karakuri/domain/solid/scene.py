"""組み上がり。部品と外の物を置き、重なり（干渉）を測る組を決める。"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Final

from karakuri.domain.solid.recipe import NAME
from karakuri.domain.solid.sketch import Point
from karakuri.domain.solid.space import ZERO, Frame, Vec3, frame_problems

TOUCH: Final = 1e-3
"""mm³。面で触れるだけの重なりを干渉に数えない。"""


@dataclass(frozen=True, slots=True)
class Rotation:
    """軸 axis のまわりに degrees 回す（原点のまわり・置く前に）。"""

    axis: Vec3
    degrees: float


@dataclass(frozen=True, slots=True)
class Placed:
    """組んだ部品 part を回してから at へ動かして置く。"""

    label: str
    part: str
    at: Vec3 = ZERO
    rotation: Rotation | None = None


@dataclass(frozen=True, slots=True)
class Block:
    """外の物の箱（lo〜hi・軸に沿う）。"""

    label: str
    lo: Vec3
    hi: Vec3


@dataclass(frozen=True, slots=True)
class Extrusion:
    """外の物。面 frame の上の折れ線 outline を法線の向きへ length 押し出す。"""

    label: str
    frame: Frame
    outline: tuple[Point, ...]
    length: float


type Thing = Placed | Block | Extrusion


@dataclass(frozen=True, slots=True)
class Allowed:
    """出て当然の重なり（up_to mm³ まで）。"""

    a: str
    b: str
    up_to: float
    why: str


@dataclass(frozen=True, slots=True)
class Look:
    """CAD で見せる色（0〜1）と透け（%）。"""

    label: str
    color: tuple[float, float, float]
    clear: int = 0


@dataclass(frozen=True, slots=True)
class Scene:
    """組み上がり 1 つ。checked の組（空なら全部の組）の重なりが tolerance を超えたら干渉。"""

    name: str
    things: tuple[Thing, ...]
    checked: tuple[str, ...] = ()
    allowed: tuple[Allowed, ...] = ()
    tolerance: float = TOUCH
    looks: tuple[Look, ...] = ()


MIN_OUTLINE: Final = 3


def _thing_problems(t: Thing) -> list[str]:
    match t:
        case Placed(rotation=Rotation(axis=axis)) if axis.dot(axis) == 0:
            return ["回す軸が 0"]
        case Extrusion(outline=outline, length=length) if (
            len(outline) < MIN_OUTLINE or length <= 0
        ):
            return ["押し出す形が 3 点未満か、長さが 0 以下"]
    return []


def scene_problems(s: Scene, parts: Iterable[str]) -> list[str]:
    """組み上がりとして成り立たない所。parts は組める部品の名前。"""
    known = set(parts)
    labels = [t.label for t in s.things]
    found = [] if NAME.fullmatch(s.name) else [f"名前は小文字・数字・_: {s.name}"]
    if s.name in known:
        found.append(f"部品と同じ名前: {s.name}")
    found += [f"名前が重なる: {x}" for x in sorted(set(labels)) if labels.count(x) > 1]
    found += [
        f"色を付ける {k.label} が組み上がりに無い" for k in s.looks if k.label not in labels
    ]
    found += [
        f"{t.label}: 部品 {t.part} が無い"
        for t in s.things
        if isinstance(t, Placed) and t.part not in known
    ]
    found += [
        f"{t.label}: {p}"
        for t in s.things
        if isinstance(t, Extrusion)
        for p in frame_problems(t.frame)
    ]
    found += [f"{t.label}: {p}" for t in s.things for p in _thing_problems(t)]
    found += [f"{a.a} × {a.b}: 許す量が 0 以下" for a in s.allowed if a.up_to <= 0]
    if s.tolerance < 0:
        found.append("干渉とみなす量が負")
    named = [*s.checked, *(x for a in s.allowed for x in (a.a, a.b))]
    found += [f"置いていない: {x}" for x in sorted(set(named) - set(labels))]
    found += [f"{a.a} × {a.b}: 理由が空" for a in s.allowed if not a.why.strip()]
    return found
