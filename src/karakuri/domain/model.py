"""モデルの名札。"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Model:
    """1 モデル。`spec.py` の `MODEL` に置く。"""

    title: str
    summary: str
    fits: tuple[str, ...] = ()
    """対応する物。"""
    category: str = ""
    """台帳の分類の見出し。"""
