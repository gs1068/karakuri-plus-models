"""断面の平面応力の FEM の問題と答え。道具を知らない。N・mm・MPa。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from karakuri.domain.checks.finding import Finding, ng

type Point = tuple[float, float]


@dataclass(frozen=True, slots=True)
class Hold:
    """点 `at` から `reach` 以内の節点を、向き `push` に動かさない。"""

    at: Point
    push: Point
    reach: float


@dataclass(frozen=True, slots=True)
class Load:
    """点 `at` から `reach` 以内の節点に、力 `force` を等しく分けて掛ける。"""

    at: Point
    force: Point
    reach: float


@dataclass(frozen=True, slots=True)
class Plane:
    """断面の輪郭と、押し出しの長さ（平面応力の厚み）と、受け・荷重。"""

    name: str
    outline: tuple[Point, ...]
    width: float
    """mm。押し出しの長さ。荷重はこれで割って幅 1 mm あたりで解く。"""
    holds: tuple[Hold, ...]
    loads: tuple[Load, ...]
    modulus: float
    poisson: float
    mesh: float
    """mm。要素の大きさの上限。"""
    aside: float
    """mm。受けと荷重の点からこの距離の中は、点で押した作り物の応力として最大を探さない。"""


@dataclass(frozen=True, slots=True)
class Answer:
    """最大のミーゼス応力（MPa）とその位置。"""

    mises: float
    at: Point


CHECK: Final = "FEM"


def judge(plane: Plane, answer: Answer, allowed: float) -> list[Finding]:
    """最大のミーゼス応力を上限と比べる。"""
    if answer.mises <= allowed:
        return []
    where = f"({answer.at[0]:.1f}, {answer.at[1]:.1f})"
    return [
        ng(
            CHECK,
            f"{plane.name}: {answer.mises:.2f} MPa が上限 {allowed} を超える {where}",
            answer.mises,
        )
    ]
