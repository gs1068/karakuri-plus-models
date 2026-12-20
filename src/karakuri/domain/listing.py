"""公開先（MakerWorld など）に載せる英語の文。数字は値から入れるので、ここには書かない。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Listing:
    """1 モデルの載せる文。`spec.py` の `LISTING` に置く。"""

    title: str
    summary: str
    fits: tuple[str, ...]
    """対応する物（英語）。"""
    steps: tuple[str, ...]
    """取り付けや組み立ての手順。"""
    notes: tuple[str, ...] = ()
    """印刷の注意。"""
    tags: tuple[str, ...] = ()
