"""検査の 1 件と、判定の行。"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

import numpy as np
from numpy.typing import NDArray

MICRON: Final = 0.001
"""mm。これ未満の差は浮動小数の誤差とみなす。"""

type Point = tuple[float, float, float]


def point(a: NDArray[np.float64]) -> Point:
    """座標 1 つ。"""
    return (float(a[0]), float(a[1]), float(a[2]))


class Level(StrEnum):
    """1 件の重さ。"""

    NG = "NG"
    NEAR = "要確認"
    UNDECIDED = "未定"


@dataclass(frozen=True, slots=True)
class Finding:
    """検査 `check` で見つけたこと。`value` は検査ごとの単位（mm・mm²）。"""

    level: Level
    check: str
    detail: str
    value: float | None = None
    at: Point | None = None


def ng(check: str, detail: str, value: float | None = None, at: Point | None = None) -> Finding:
    """刷れない。"""
    return Finding(Level.NG, check, detail, value, at)


def near(
    check: str, detail: str, value: float | None = None, at: Point | None = None
) -> Finding:
    """刷れるが確かめる。"""
    return Finding(Level.NEAR, check, detail, value, at)


def undecided(check: str, why: str) -> Finding:
    """測っていない（閾値が未決・STL が無い）。"""
    return Finding(Level.UNDECIDED, check, f"未検査（{why}）")


def _line(f: Finding) -> str:
    where = "" if f.at is None else " @ ({:.1f}, {:.1f}, {:.1f})".format(*f.at)
    return f"[{f.level}] {f.check}: {f.detail}{where}"


def verdict(found: Sequence[Finding]) -> str:
    """最後の 1 行。未定が残れば OK と言わない。"""
    count = {lv: sum(f.level is lv for f in found) for lv in Level}
    tally = "・".join(f"{lv} {count[lv]} 件" for lv in Level)
    worst = next((lv for lv in Level if count[lv]), None)
    if worst is None:
        return "[OK] 全部の検査を通った"
    return f"[{worst}] {tally}"


def report(found: Sequence[Finding]) -> list[str]:
    """重い順の行と、最後に判定。"""
    order = list(Level)
    ranked = sorted(found, key=lambda f: order.index(f.level))
    return [*(_line(f) for f in ranked), verdict(found)]
