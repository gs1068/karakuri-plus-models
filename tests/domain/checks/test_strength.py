import pytest

from karakuri.domain.checks.beam import Path, Support
from karakuri.domain.checks.finding import Level
from karakuri.domain.checks.strength import Hold, Limits, inspect, solve
from karakuri.domain.decision import Choice, Open, Status


def _c(v: float) -> Choice[float]:
    return Choice(v, Status.CONFIRMED, why="試験用")


def _case(thickness: float, load_x: float = -30.0) -> Hold:
    hook, bear, load_at = (0.0, 0.0), (0.0, -100.0), (load_x, -100.0)
    sup = (Support(hook, (1.0, 0.0)), Support(hook, (0.0, 1.0)), Support(bear, (-1.0, 0.0)))
    return Hold(Path((hook, bear, load_at)), sup, load_at, 100.0, thickness)


LIMITS = Limits(
    mass=_c(1.63), factor=_c(2.0), stress=_c(8.0), creep_modulus=_c(1000.0), swing=_c(2.0)
)


def test_厚ければ通る() -> None:
    assert inspect(_case(5.0), LIMITS) == []


def test_薄ければ応力で止まる() -> None:
    found = inspect(_case(2.0), LIMITS)
    assert [f.level for f in found] == [Level.NG, Level.NG]
    assert "応力" in found[0].detail


def test_根元の応力は手計算と合う() -> None:
    w = 1.63 * 9.81 * 2.0
    # 押し当ての頂点：腕 30 mm の曲げと、板に沿う重さの引っ張り
    want = w * 30 / (100 * 5.0**2 / 6) + w / (100 * 5.0)
    assert solve(_case(5.0), LIMITS).stress == pytest.approx(want, rel=1e-6)


def test_未決の値があれば未定で通さない() -> None:
    limits = Limits(
        mass=_c(1.63),
        factor=_c(2.0),
        stress=Open("資料値待ち"),
        creep_modulus=_c(1.0),
        swing=_c(1.0),
    )
    assert [f.level for f in inspect(_case(5.0), limits)] == [Level.UNDECIDED]
    assert [f.level for f in inspect(Open("実測待ち"), LIMITS)] == [Level.UNDECIDED]


def test_掛かっていられない形は止める() -> None:
    assert [f.level for f in inspect(_case(5.0, load_x=30.0), LIMITS)] == [Level.NG]


def test_たわみは手計算と合う() -> None:
    w = 1.63 * 9.81 * 2.0
    ei = 1000.0 * 100.0 * 5.0**3 / 12
    # 腕 30 の片持ちのたわみ＋板（長さ 100・両端で受ける）の端のモーメントによる回転 × 腕
    want = w * 30**3 / (3 * ei) + w * 30 * 100 / (3 * ei) * 30
    assert solve(_case(5.0), LIMITS).swing == pytest.approx(want, rel=1e-9)
