"""モデルの名札。"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Model:
    """1 モデル。`spec.py` の `MODEL` に置く。"""

    title: str
    summary: str
