"""熱で溶かした樹脂を積む製法（FDM）の条件。None は道具の標準のまま。"""

from dataclasses import dataclass, field
from enum import StrEnum

from karakuri.domain.make.given import Given


class Printer(StrEnum):
    """刷る機械。値は道具の側の読み替えの鍵。"""

    DUAL_NOZZLE = "dual_nozzle"
    """ノズル 2 本・造形面 256 mm 角。"""


class Material(StrEnum):
    """素材。"""

    ABS = "abs"


class Sheet(StrEnum):
    """造形面のシート。"""

    TEXTURED_PEI = "textured_pei"
    SMOOTH_PEI = "smooth_pei"


class InfillPattern(StrEnum):
    """充填の模様。"""

    GRID = "grid"
    GYROID = "gyroid"
    CUBIC = "cubic"


class SupportShape(StrEnum):
    """サポートの形。"""

    NONE = "none"
    TREE = "tree"
    GRID = "grid"
    """格子を真下に立てる。"""


class Brim(StrEnum):
    """外周に付けて造形面に押さえる縁。"""

    NONE = "none"
    OUTER = "outer"
    AUTO = "auto"
    """形を見て要る所だけ。"""


@dataclass(frozen=True, slots=True)
class Infill:
    """充填。"""

    density: int
    """%。"""
    pattern: InfillPattern | None = None


@dataclass(frozen=True, slots=True)
class Support:
    """サポートの使い方。"""

    shape: SupportShape
    bed_only: bool = False
    """造形面からだけ立てる（部品の上には立てない）。"""


@dataclass(frozen=True, slots=True)
class Rules:
    """刷る条件。全体にも部品ごとにも掛ける。"""

    layer: Given[float] | None = None
    """層の高さ（mm）。"""
    walls: Given[int] | None = None
    """壁の周回の数。"""
    infill: Given[Infill] | None = None
    support: Given[Support] | None = None
    brim: Given[Brim] | None = None


@dataclass(frozen=True, slots=True)
class Placed:
    """プレートに置く部品 1 つ。"""

    part: str
    """`build/<モデル>/<part>.stl`。"""
    at: tuple[float, float]
    """外接箱の中心を置く所（造形面の左手前の角から mm）。"""
    turn: tuple[float, float, float] = (0.0, 0.0, 0.0)
    """刷る向き。x・y・z 軸の順に回す角度（度）。"""
    rules: Rules = field(default_factory=Rules)
    """この部品だけに掛ける条件。"""


@dataclass(frozen=True, slots=True)
class Plate:
    """1 回で刷るもの。"""

    name: str
    parts: tuple[Placed, ...]


@dataclass(frozen=True, slots=True)
class Fdm:
    """FDM で作る。"""

    printer: Printer
    nozzle: Given[float]
    """ノズルの径（mm）。"""
    material: Given[Material]
    sheet: Given[Sheet]
    plates: tuple[Plate, ...]
    rules: Rules = field(default_factory=Rules)
