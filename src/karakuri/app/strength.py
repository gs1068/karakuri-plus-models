"""掛けて使う部品の強度（task strength -- [モデル]）。"""

import importlib
import sys
from typing import Final

from karakuri.app.registry import models
from karakuri.domain.checks.finding import Finding, Level, report, undecided
from karakuri.domain.checks.strength import CHECK, Hold, Limits, inspect
from karakuri.domain.decision import Open

CASE: Final = "STRENGTH"
"""`models.<名前>.parts` に置く `Hold` かその並び（形が決まるまでは `Open`）。"""

LIMITS: Final = "STRENGTH_LIMITS"
"""`models.<名前>.spec` に置く `Limits`。"""


def findings(model: str) -> list[Finding] | None:
    """強度の結果。強度を見ないモデルは None。"""
    parts = importlib.import_module(f"models.{model}.parts")
    case = getattr(parts, CASE, None)
    if case is None:
        return None
    cases = case if isinstance(case, tuple) else (case,)
    if not all(isinstance(c, Hold | Open) for c in cases):
        msg = f"models.{model}.parts.{CASE} は Hold か Open（その並びでもよい）"
        raise TypeError(msg)
    limits = getattr(importlib.import_module(f"models.{model}.spec"), LIMITS, None)
    if not isinstance(limits, Limits):
        return [undecided(CHECK, f"models.{model}.spec に {LIMITS} が無い")]
    return [f for c in cases for f in inspect(c, limits)]


def failed(model: str) -> list[Finding]:
    """作る前に止める理由（NG と未定）。"""
    return [f for f in findings(model) or [] if f.level is not Level.NEAR]


def main(argv: list[str] | None = None) -> int:
    """NG か未定があれば 1。"""
    args = sys.argv[1:] if argv is None else argv
    stop = False
    for name in args or list(models()):
        found = findings(name)
        if found is None:
            continue
        print(f"# {name}")
        print(*report(found), sep="\n")
        stop = stop or bool(failed(name))
    return int(stop)


if __name__ == "__main__":
    raise SystemExit(main())
