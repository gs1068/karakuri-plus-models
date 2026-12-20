"""縁の選び方。縁は意味で選ぶ。道具が付けた縁の番号では選ばない（組み直すと変わる）。"""

from dataclasses import dataclass
from enum import StrEnum

from karakuri.domain.solid.space import Vec3


class Axis(StrEnum):
    """座標の軸。"""

    X = "x"
    Y = "y"
    Z = "z"


@dataclass(frozen=True, slots=True)
class Straight:
    """直線の縁。"""


@dataclass(frozen=True, slots=True)
class Circular:
    """円・円弧の縁。"""


@dataclass(frozen=True, slots=True)
class Along:
    """向き direction に平行な直線の縁。"""

    direction: Vec3


@dataclass(frozen=True, slots=True)
class At:
    """両端も中ほども、座標 axis が value にある縁。"""

    axis: Axis
    value: float


@dataclass(frozen=True, slots=True)
class Inside:
    """両端も中ほども、箱 lo〜hi の内にある縁。"""

    lo: Vec3
    hi: Vec3


@dataclass(frozen=True, slots=True)
class Near:
    """中ほどが point から reach の内にある縁。"""

    point: Vec3
    reach: float


@dataclass(frozen=True, slots=True)
class Rim:
    """向き facing を向く平らな面のうち、いちばん外にある面の縁。"""

    facing: Vec3


@dataclass(frozen=True, slots=True)
class MadeBy:
    """手 label が足した・削った面の上にある縁。"""

    label: str


@dataclass(frozen=True, slots=True)
class AllOf:
    """どれも満たす縁。"""

    of: tuple[Selector, ...]


@dataclass(frozen=True, slots=True)
class AnyOf:
    """どれかを満たす縁。"""

    of: tuple[Selector, ...]


@dataclass(frozen=True, slots=True)
class Not:
    """満たさない縁。"""

    of: Selector


type Selector = (
    Straight | Circular | Along | At | Inside | Near | Rim | MadeBy | AllOf | AnyOf | Not
)


def selector_problems(s: Selector) -> list[str]:
    """向きが 0・届く距離が 0 以下。"""
    match s:
        case Along(direction=v) | Rim(facing=v) if v.dot(v) == 0:
            return ["向きが 0"]
        case Near(reach=reach) if reach <= 0:
            return ["届く距離が 0 以下"]
        case AllOf(of=of) | AnyOf(of=of):
            return [p for sub in of for p in selector_problems(sub)]
        case Not(of=sub):
            return selector_problems(sub)
    return []


def made_by(s: Selector) -> list[str]:
    """選び方が名前で指す手。"""
    match s:
        case MadeBy(label=label):
            return [label]
        case AllOf(of=of) | AnyOf(of=of):
            return [x for sub in of for x in made_by(sub)]
        case Not(of=sub):
            return made_by(sub)
    return []
