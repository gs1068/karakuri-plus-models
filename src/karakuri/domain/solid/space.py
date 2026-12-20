"""点・向き・面。座標は部品の座標（mm）。"""

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True, slots=True)
class Vec3:
    """点か向き。"""

    x: float
    y: float
    z: float

    def dot(self, other: Vec3) -> float:
        """内積。"""
        return self.x * other.x + self.y * other.y + self.z * other.z


ZERO: Final = Vec3(0.0, 0.0, 0.0)
X: Final = Vec3(1.0, 0.0, 0.0)
Y: Final = Vec3(0.0, 1.0, 0.0)
Z: Final = Vec3(0.0, 0.0, 1.0)


@dataclass(frozen=True, slots=True)
class Frame:
    """スケッチを描く面。原点 origin・面の中の横の向き u・法線 normal。縦は normal × u。"""

    origin: Vec3
    u: Vec3
    normal: Vec3


XY: Final = Frame(ZERO, X, Z)
"""横 x・縦 y・法線 +z。"""

XZ: Final = Frame(ZERO, X, Vec3(0.0, -1.0, 0.0))
"""横 x・縦 z・法線 −y。"""

YZ: Final = Frame(ZERO, Y, X)
"""横 y・縦 z・法線 +x。"""

_UNIT: Final = 1e-9


def frame_problems(f: Frame) -> list[str]:
    """面として成り立たない所。"""
    found = []
    for name, v in (("u", f.u), ("normal", f.normal)):
        if abs(v.dot(v) - 1.0) > _UNIT:
            found.append(f"{name} の長さが 1 でない: {v}")
    if abs(f.u.dot(f.normal)) > _UNIT:
        found.append("u と normal が直交していない")
    return found
