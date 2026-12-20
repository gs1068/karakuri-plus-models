from dataclasses import replace

import numpy as np
import pytest
import trimesh

from domain.checks.shapes import (
    FIN,
    FIN_CENTER,
    LIMITS,
    T_CENTER,
    T_SHAPE,
    box,
    leaning,
    standing,
)
from karakuri.domain.checks.finding import Finding, Level, verdict
from karakuri.domain.checks.limits import Limits
from karakuri.domain.checks.shape import bed, closed, contact, inspect, overhang
from karakuri.domain.checks.wall import wall
from karakuri.domain.decision import Choice, Open, Status


def _levels(found: list[Finding]) -> set[Level]:
    return {f.level for f in found}


def test_良い形はどの検査でも止まらない() -> None:
    found = inspect(box(20, 20, 10), LIMITS)
    assert found == []
    assert verdict(found).startswith("[OK]")


def test_造形範囲からはみ出す軸と量を出す() -> None:
    [f] = bed(box(300, 20, 10), LIMITS)
    assert f.level is Level.NG
    assert f.value == pytest.approx(44.0)
    assert "X" in f.detail
    assert "Y" not in f.detail


def test_造形範囲ちょうどは収まる() -> None:
    assert bed(box(256, 256, 10), LIMITS) == []


def test_薄い板は最小肉厚で止まり厚さと位置を出す() -> None:
    [f] = wall(box(20, 20, 0.3), LIMITS)
    assert f.level is Level.NG
    assert f.value == pytest.approx(0.3, abs=1e-6)
    assert f.at is not None
    assert abs(f.at[2]) == pytest.approx(0.15, abs=1e-6)


def test_閾値の間の厚さは要確認() -> None:
    [f] = wall(box(20, 20, 1.0), LIMITS)
    assert f.level is Level.NEAR
    assert f.value == pytest.approx(1.0, abs=1e-6)


def test_薄い所が一部だけでも見つける() -> None:
    mesh = standing(FIN, FIN_CENTER)
    assert mesh.is_volume
    [f] = wall(mesh, LIMITS)
    assert f.level is Level.NG
    assert f.value == pytest.approx(0.4, abs=1e-6)


def test_横棒の下面は張り出しで止まる() -> None:
    mesh = standing(T_SHAPE, T_CENTER)
    assert mesh.is_volume
    [f] = overhang(mesh, LIMITS)
    assert f.level is Level.NG
    assert f.value == pytest.approx(160.0)


@pytest.mark.parametrize(("degrees", "stops"), [(30.0, True), (60.0, False)])
def test_傾いた面は閾値の角度で分かれる(degrees: float, stops: bool) -> None:
    assert bool(overhang(leaning(degrees), LIMITS)) is stops


def test_造形面に載る底は張り出しに数えない() -> None:
    assert overhang(box(20, 20, 10), LIMITS) == []


def test_穴の開いたメッシュは閉じていない() -> None:
    mesh = box(10, 10, 10)
    mesh.update_faces(np.arange(1, len(mesh.faces)))
    [f] = closed(mesh)
    assert f.level is Level.NG
    assert f.value == 3.0


def test_裏返しの立体は体積が正でない() -> None:
    mesh = box(10, 10, 10)
    mesh.invert()
    [f] = closed(mesh)
    assert f.level is Level.NG
    assert "体積" in f.detail


def test_点でしか接しない形は接地で止まる() -> None:
    [f] = contact(trimesh.creation.icosphere(subdivisions=2, radius=5), LIMITS)
    assert f.level is Level.NG


def test_広く接する板は反りを要確認() -> None:
    [f] = contact(box(100, 100, 3), LIMITS)
    assert f.level is Level.NEAR
    assert f.value == pytest.approx(10000.0)


def test_未決の閾値は未定で問題なしにしない() -> None:
    found = inspect(box(20, 20, 10), Limits.unknown("素材が未決"))
    assert _levels(found) == {Level.UNDECIDED}
    assert len(found) == 4
    assert verdict(found).startswith("[未定]")


def test_一部だけ未決でも判定は未定を数える() -> None:
    limits = replace(LIMITS, wall=Open("ノズル径が未決"))
    found = inspect(box(100, 100, 3), limits)
    assert _levels(found) == {Level.UNDECIDED, Level.NEAR}
    assert "未定 1 件" in verdict(found)


def test_NG_は要確認と未定より重い() -> None:
    limits = replace(LIMITS, warp_area=Choice(1.0, Status.CONFIRMED, why="試験"))
    found = inspect(box(20, 20, 0.3), replace(limits, overhang=Open("未決")))
    assert verdict(found).startswith("[NG]")
