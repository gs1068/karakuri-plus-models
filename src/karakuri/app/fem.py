"""断面の FEM（task fem -- [モデル]）。応力の集中を見る。"""

import importlib
import sys
from pathlib import Path
from typing import Final

from karakuri.app.registry import models
from karakuri.app.strength import LIMITS
from karakuri.domain.checks.fem import CHECK, Plane, judge
from karakuri.domain.checks.finding import Finding, Level, report, undecided
from karakuri.domain.checks.strength import Limits
from karakuri.domain.decision import Open
from karakuri.infra.fem.calculix import available, solve

CASES: Final = "FEM"
"""`models.<名前>.parts` に置く `Plane` の並び。"""

BUILD: Final = Path(__file__).resolve().parents[3] / "build"


def findings(model: str, build: Path = BUILD) -> list[Finding] | None:
    """FEM の結果。FEM を見ないモデルは None。"""
    cases = getattr(importlib.import_module(f"models.{model}.parts"), CASES, None)
    if cases is None:
        return None
    if not all(isinstance(c, Plane) for c in cases):
        msg = f"models.{model}.parts.{CASES} は Plane の並び"
        raise TypeError(msg)
    limits = getattr(importlib.import_module(f"models.{model}.spec"), LIMITS, None)
    if not isinstance(limits, Limits) or isinstance(limits.stress, Open):
        return [undecided(CHECK, "応力の上限が無い")]
    if not available():
        return [undecided(CHECK, "gmsh と CalculiX が無い")]
    found = []
    for c in cases:
        answer = solve(c, build / model / "fem" / c.name)
        print(
            f"  {c.name}: 最大 {answer.mises:.2f} MPa @ ({answer.at[0]:.1f}, {answer.at[1]:.1f})"
        )
        found += judge(c, answer, limits.stress.value)
    return found


def failed(model: str) -> list[Finding]:
    """作る前に止める理由（NG と未定）。"""
    return [f for f in findings(model) or [] if f.level is not Level.NEAR]


def main(argv: list[str] | None = None) -> int:
    """NG か未定があれば 1。"""
    args = sys.argv[1:] if argv is None else argv
    stop = False
    for name in args or list(models()):
        print(f"# {name}")
        found = findings(name)
        if found is None:
            continue
        print(*report(found), sep="\n")
        stop = stop or any(f.level is not Level.NEAR for f in found)
    return int(stop)


if __name__ == "__main__":
    raise SystemExit(main())
