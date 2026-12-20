"""組み方・組み上がりを、型の名前（`kind`）つきの JSON にする。道具はこれを読む。"""

import json
from dataclasses import fields, is_dataclass
from enum import Enum

from karakuri.domain.solid.recipe import Recipe
from karakuri.domain.solid.scene import Scene

type Json = float | int | str | bool | list[Json] | dict[str, Json] | None


def plain(v: object) -> Json:
    """JSON の形へ。dataclass には型の名前を付ける。桁は丸めない（形が変わる）。"""
    if is_dataclass(v) and not isinstance(v, type):
        return {"kind": type(v).__name__} | {
            f.name: plain(getattr(v, f.name)) for f in fields(v)
        }
    if isinstance(v, Enum):
        return plain(v.value)
    if isinstance(v, list | tuple):
        return [plain(x) for x in v]
    if isinstance(v, bool | int | float | str) or v is None:
        return v
    msg = f"JSON にできない: {v!r}"
    raise TypeError(msg)


def to_json(data: Recipe | Scene) -> str:
    """書き出す文字列。キーの順は型のとおりで、同じ手順なら同じ文字列。"""
    return json.dumps(plain(data), ensure_ascii=False, indent=1) + "\n"
