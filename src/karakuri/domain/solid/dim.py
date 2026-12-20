"""寸法。値と、寸法の表を引く式を一緒に持つ。式は計算で作り、手で書かない（値と食い違わない）。"""

import re
from dataclasses import dataclass
from typing import Final

ALIAS: Final = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
REF: Final = re.compile(r"\{(\w+)\}")
"""式の中の表の名前（`{width}`）。"""


@dataclass(frozen=True, slots=True)
class Dim:
    """寸法 1 つ。式が空なら数のまま。"""

    value: float
    expr: str = ""

    def _binary(self, other: Dim | float, op: str, value: float, *, flip: bool = False) -> Dim:
        a, b = _term(self), _term(other)
        if flip:
            a, b = b, a
        plain = not self.expr and not (isinstance(other, Dim) and other.expr)
        return Dim(value, "" if plain else f"{a} {op} {b}")

    def __add__(self, other: Dim | float) -> Dim:
        return self._binary(other, "+", self.value + _value(other))

    def __radd__(self, other: float) -> Dim:
        return self._binary(other, "+", other + self.value, flip=True)

    def __sub__(self, other: Dim | float) -> Dim:
        return self._binary(other, "-", self.value - _value(other))

    def __rsub__(self, other: float) -> Dim:
        return self._binary(other, "-", other - self.value, flip=True)

    def __mul__(self, other: Dim | float) -> Dim:
        return self._binary(other, "*", self.value * _value(other))

    def __rmul__(self, other: float) -> Dim:
        return self._binary(other, "*", other * self.value, flip=True)

    def __truediv__(self, other: Dim | float) -> Dim:
        return self._binary(other, "/", self.value / _value(other))

    def __neg__(self) -> Dim:
        return Dim(-self.value, f"-{_term(self)}" if self.expr else "")


def _value(v: Dim | float) -> float:
    return v.value if isinstance(v, Dim) else float(v)


def _term(v: Dim | float) -> str:
    if not isinstance(v, Dim):
        return repr(float(v))
    if not v.expr:
        return repr(v.value)
    return f"({v.expr})" if " " in v.expr or v.expr.startswith("-") else v.expr


type Length = float | Dim
"""数か寸法。"""


def value_of(v: Length) -> float:
    """数にする。"""
    return _value(v)


@dataclass(frozen=True, slots=True)
class Param:
    """寸法の表の 1 行。道具の中で値を変えると組み直る。"""

    alias: str
    value: float
    meaning: str

    @property
    def dim(self) -> Dim:
        """この行を引く寸法。"""
        return Dim(self.value, f"{{{self.alias}}}")
