"""使い方の図（横から見た断面に名札と視線を添える）。モデルが形のデータから組み、道具が描く。"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

type Point = tuple[float, float]


class Tone(StrEnum):
    """塗りの役割。色は描く道具が決める。"""

    GROUND = "ground"
    """机や床。"""
    STAND = "stand"
    """外の物の明るい金属。"""
    HINGE = "hinge"
    """外の物の少し暗い金属。"""
    SCREEN = "screen"
    """画面。"""
    DEVICE = "device"
    """載せる物。"""
    PART = "part"
    """このモデルの部品。"""


@dataclass(frozen=True, slots=True)
class Shape:
    """塗る形。"""

    points: tuple[Point, ...]
    tone: Tone


@dataclass(frozen=True, slots=True)
class Label:
    """名札。`at` を指し、文字は `text_at` に置く。`anchor` は文字の枠のどこから線を引くか（0〜1）。"""

    text: str
    at: Point
    text_at: Point
    align: str = "left"
    anchor: Point = (0.5, 0.5)


@dataclass(frozen=True, slots=True)
class Sight:
    """視線（点線の矢印）と、その説明。"""

    rays: tuple[tuple[Point, Point], ...]
    text: str
    text_at: Point


@dataclass(frozen=True, slots=True)
class Figure:
    """使い方の図。範囲は (左, 右, 下, 上)。"""

    caption: str
    shapes: tuple[Shape, ...]
    labels: tuple[Label, ...]
    sight: Sight | None
    bounds: tuple[float, float, float, float]
