from dataclasses import replace
from pathlib import Path

import pytest

from karakuri.domain.checks.fem import Hold, Load, Plane
from karakuri.infra.fem.calculix import available, solve

pytestmark = pytest.mark.skipif(not available(), reason="gmsh と CalculiX が無い")

L, T, B, P = 100.0, 4.0, 10.0, 10.0


def _bend(mesh: float) -> Plane:
    holds = (
        Hold((0.0, 0.0), (0.0, 1.0), 0.01),
        Hold((0.0, 0.0), (1.0, 0.0), 0.01),
        Hold((L, 0.0), (0.0, 1.0), 0.01),
    )
    loads = (Load((L / 2, T), (0.0, -P), 3.0),)
    return Plane(
        "三点曲げ",
        ((0.0, 0.0), (L, 0.0), (L, T), (0.0, T)),
        B,
        holds,
        loads,
        2200.0,
        0.35,
        mesh,
        2 * T,
    )


def test_三点曲げは梁の式と合う(tmp_path: Path) -> None:
    a = solve(_bend(0.25), tmp_path)
    x = a.at[0]
    moment = P / 2 * min(x, L - x)
    assert a.mises == pytest.approx(6 * moment / (B * T * T), rel=0.04)


def test_幅を変えても幅あたりの応力は同じ(tmp_path: Path) -> None:
    wide = _bend(0.5)
    per_mm = replace(
        wide,
        width=1.0,
        loads=tuple(replace(ld, force=(ld.force[0] / B, ld.force[1] / B)) for ld in wide.loads),
    )
    assert solve(wide, tmp_path / "a").mises == pytest.approx(
        solve(per_mm, tmp_path / "b").mises, rel=1e-6
    )
