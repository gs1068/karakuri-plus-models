import math

import pytest

from karakuri.domain.checks.beam import (
    Force,
    Path,
    Section,
    Support,
    axials,
    deflection,
    moments,
    react,
    stresses,
)

SEC = Section(width=10.0, thickness=2.0)


def _cantilever(length: float, n: int = 400) -> Path:
    return Path(tuple((length * i / n, 0.0) for i in range(n + 1)))


def test_断面の値() -> None:
    assert SEC.area == 20.0
    assert SEC.modulus == pytest.approx(10 * 4 / 6)
    assert SEC.inertia == pytest.approx(10 * 8 / 12)


def test_片持ちの根元のモーメントは力と腕の積() -> None:
    p = _cantilever(100.0)
    tip = Force(p.points[-1], (0.0, -10.0))
    assert moments(p, [tip])[0] == pytest.approx(-1000.0)
    assert stresses(p, [tip], SEC)[0] == pytest.approx(1000.0 / SEC.modulus)


def test_片持ちの先のたわみは教科書の式() -> None:
    p = _cantilever(100.0)
    tip = Force(p.points[-1], (0.0, -10.0))
    e = 2000.0
    want = 10.0 * 100.0**3 / (3 * e * SEC.inertia)
    # 根元を固定とみなし、先の動きを測る（道は根元から先へ）。荷重の側から見たモーメントで積む
    assert math.hypot(*deflection(p, [tip], SEC, e, len(p.points) - 1)) == pytest.approx(
        want, rel=1e-3
    )


def test_引っ張りは軸力に出る() -> None:
    p = Path(((0.0, 0.0), (0.0, -50.0)))
    assert axials(p, [Force((0.0, -50.0), (0.0, -10.0))]) == [pytest.approx(10.0)]


def _hook_and_bear(length: float, load_x: float) -> tuple[Path, tuple[Support, ...], Force]:
    hook, bear, load_at = (0.0, 0.0), (0.0, -length), (load_x, -length)
    sup = (Support(hook, (1.0, 0.0)), Support(hook, (0.0, 1.0)), Support(bear, (-1.0, 0.0)))
    return Path((hook, bear, load_at)), sup, Force(load_at, (0.0, -16.0))


def test_フックと押し当てで釣り合う() -> None:
    p, sup, w = _hook_and_bear(100.0, -30.0)
    fx, fy, fb = react(p, sup, w)
    assert fb.f == pytest.approx((-16.0 * 30 / 100, 0.0))
    assert (fx.f[0] + fy.f[0], fx.f[1] + fy.f[1]) == pytest.approx((16.0 * 30 / 100, 16.0))
    total = [w, fx, fy, fb]
    assert sum(f.f[0] for f in total) == pytest.approx(0.0)
    assert sum(f.f[1] for f in total) == pytest.approx(0.0)
    assert moments(p, total)[0] == pytest.approx(0.0)


def test_押し当ての腕が長いほど押す力は小さい() -> None:
    def push(length: float) -> float:
        p, sup, w = _hook_and_bear(length, -30.0)
        return math.hypot(*react(p, sup, w)[2].f)

    assert push(200.0) == pytest.approx(push(100.0) / 2)


def test_向きがそろうと止める() -> None:
    p = Path(((0.0, 0.0), (0.0, -100.0)))
    sup = tuple(Support(q, (1.0, 0.0)) for q in ((0.0, 0.0), (0.0, -100.0), (0.0, 0.0)))
    with pytest.raises(ValueError, match="釣り合わない"):
        react(p, sup, Force((0.0, -100.0), (0.0, -1.0)))


def test_頂点でない点は止める() -> None:
    with pytest.raises(ValueError, match="頂点でない"):
        Path(((0.0, 0.0), (1.0, 0.0))).index((0.5, 0.0))


def test_押し当てが離れる形は止める() -> None:
    p, sup, w = _hook_and_bear(100.0, 30.0)
    with pytest.raises(ValueError, match="離れる"):
        react(p, sup, w)
