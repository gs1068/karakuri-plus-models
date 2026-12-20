"""金属の加工。型の枠だけで、作る条件を出す道具はまだ無い。"""

from dataclasses import dataclass
from enum import StrEnum

from karakuri.domain.make.given import Given


class MetalProcess(StrEnum):
    """加工の方法。"""

    SHEET = "sheet"
    """板金。"""
    CUT = "cut"
    """切削。"""


@dataclass(frozen=True, slots=True)
class Metal:
    """金属で作る。"""

    process: Given[MetalProcess]
    material: Given[str]
