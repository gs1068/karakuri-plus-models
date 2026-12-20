"""検査の閾値。モデルの spec と素材から渡す。"""

from __future__ import annotations

from dataclasses import dataclass

from karakuri.domain.decision import Open, Value


@dataclass(frozen=True, slots=True)
class Limits:
    """閾値の組。未決（`Open`）の項目は測らずに未定として出す。"""

    bed: Value[tuple[float, float, float]]
    """mm。造形範囲 X・Y・Z。"""

    wall: Value[float]
    """mm。これより薄いと NG。"""

    wall_warn: Value[float]
    """mm。これより薄いと要確認。"""

    overhang: Value[float]
    """度。下向きの面が水平からこの角度より緩いとサポートが要る（NG）。"""

    warp_area: Value[float]
    """mm²。造形面に接する面積がこれ以上なら反りを要確認。"""

    @classmethod
    def unknown(cls, why: str) -> Limits:
        """全部未決。"""
        o = Open(why)
        return cls(bed=o, wall=o, wall_warn=o, overhang=o, warp_area=o)
