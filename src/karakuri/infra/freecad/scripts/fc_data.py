"""手順の JSON（`karakuri.domain.solid` を `kind` つきで書いたもの）を読む手伝い。"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Final

Data = dict[str, Any]

REF: Final = re.compile(r"\{(\w+)\}")
SHEET: Final = "Params"
"""寸法の表の名前（式で引く）。"""

ON: Final = 1e-3
"""mm。点が面や線の上にあるとみなす差。"""


def read(path: Path) -> Data:
    """JSON 1 つ。"""
    data: Data = json.loads(path.read_text(encoding="utf-8"))
    return data


def num(v: float | Data) -> float:
    """数か寸法（`Dim`）の値。"""
    return float(v["value"]) if isinstance(v, dict) else float(v)


def expr(v: float | Data | None) -> str:
    """寸法の式を道具の式へ（`{w}` → `Params.w`）。数なら空。"""
    if not isinstance(v, dict):
        return ""
    return REF.sub(lambda m: f"{SHEET}.{m.group(1)}", str(v["expr"]))


def xyz(v: Data) -> tuple[float, float, float]:
    """点か向き（`Vec3`）。"""
    return (float(v["x"]), float(v["y"]), float(v["z"]))
