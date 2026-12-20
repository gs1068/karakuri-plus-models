"""値の型。外の物の公式値（Fact）・決めた値（Choice）・未決（Open）。"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Final

LENGTH_STEP: Final = 0.1
"""mm。位置と長さの刻み。"""

OUTLINE_STEP: Final = 0.5
"""mm。外形の刻み。"""

_EPS: Final = 1e-9


class Status(StrEnum):
    """決め方の強さ。"""

    CONFIRMED = "確定"
    PROVISIONAL = "暫定"


@dataclass(frozen=True, slots=True)
class Fact[T]:
    """外の物の公式値。丸めない。"""

    value: T
    source: str
    note: str = ""


@dataclass(frozen=True, slots=True)
class Choice[T]:
    """決めた値。`step` があれば、その刻みに乗っていること。"""

    value: T
    status: Status
    why: str
    step: float | None = None
    rejected: Mapping[T, str] = field(default_factory=dict)
    sources: tuple[str, ...] = ()
    caveat: str = ""


@dataclass(frozen=True, slots=True)
class Open:
    """未決。値を持たない。"""

    why: str


type Value[T] = Fact[T] | Choice[T] | Open
type Entry = Fact[Any] | Choice[Any] | Open


class UndecidedError(LookupError):
    """未決の値を使おうとした。"""


def need[T](v: Value[T]) -> T:
    """値を取り出す。未決なら止める。"""
    if isinstance(v, Open):
        raise UndecidedError(v.why)
    return v.value


def _off_step(value: object, step: float) -> bool:
    if not isinstance(value, int | float):
        return True
    n = value / step
    return not math.isclose(n, round(n), abs_tol=_EPS)


def problems(name: str, v: Entry) -> list[str]:
    """値として成り立たない所。"""
    match v:
        case Fact(source=source) if not source.startswith("https://"):
            return [f"{name}: 出典が URL でない"]
        case Choice(why=why) if not why.strip():
            return [f"{name}: 理由が空"]
        case Choice(value=value, rejected=rejected) if value in rejected:
            return [f"{name}: 採らないと決めた値に戻っている"]
        case Choice(value=value, step=step) if step is not None and _off_step(value, step):
            return [f"{name}: {value} が刻み {step} に乗っていない"]
        case Open(why=why) if not why.strip():
            return [f"{name}: 未決の理由が空"]
    return []
