"""条件の値。生の値か、値の型（出典・理由つき）のどちらでも書ける。"""

from dataclasses import fields, is_dataclass
from typing import Any, NoReturn, overload

from karakuri.domain.decision import Choice, Entry, Fact, Open, Value, need

type Given[T] = T | Value[T]


@overload
def settle[T](given: Fact[T] | Choice[T]) -> T: ...
@overload
def settle(given: Open) -> NoReturn: ...
@overload
def settle[T](given: Given[T]) -> T: ...
def settle[T](given: Given[T]) -> T:
    """値を取り出す。未決なら止める。"""
    if isinstance(given, Fact | Choice | Open):
        return need(given)
    return given


def entries_in(obj: object, name: str) -> list[tuple[str, Entry]]:
    """条件の中に置かれた値の型を全部（入れ子の dataclass と tuple も辿る）。"""
    if isinstance(obj, Fact | Choice | Open):
        return [(name, obj)]
    if isinstance(obj, tuple):
        return [e for i, v in enumerate(obj) for e in entries_in(v, f"{name}[{i}]")]
    if is_dataclass(obj) and not isinstance(obj, type):
        found: Any = obj
        return [
            e
            for f in fields(obj)
            for e in entries_in(getattr(found, f.name), f"{name}.{f.name}")
        ]
    return []
