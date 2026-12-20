import math

import pytest

from karakuri.domain.solid.outline import bend, ring, thicken


def test_まっすぐな線は長方形に近い() -> None:
    p = thicken([[(0.0, 0.0), (100.0, 0.0)]], 4.0, 1.0)
    assert p.area == pytest.approx(400.0, rel=0.01)


def test_へこんだ角は内の半径で丸まる() -> None:
    sharp = thicken([[(0.0, 0.0), (50.0, 0.0), (50.0, 50.0)]], 4.0, 0.01)
    round_in = thicken([[(0.0, 0.0), (50.0, 0.0), (50.0, 50.0)]], 4.0, 3.0)
    # 内の角に足される面積は r² (1 − π/4)
    assert round_in.area - sharp.area == pytest.approx(9 * (1 - math.pi / 4), rel=0.05)


def test_枝分かれは一つの輪郭になる() -> None:
    p = thicken([[(0.0, 0.0), (0.0, 100.0)], [(0.0, 50.0), (-30.0, 50.0)]], 4.0, 2.0)
    assert len(ring(p)) > 8


def test_半径が正でなければ止める() -> None:
    with pytest.raises(ValueError, match="正"):
        thicken([[(0.0, 0.0), (1.0, 0.0)]], 1.0, 0.0)


def test_直角の曲げは同心の四分円() -> None:
    line = bend([(0.0, 0.0), (20.0, 0.0), (20.0, 20.0)], 5.0)
    corner = [
        p for p in line if 15.0 - 1e-9 <= p[0] <= 20.0 + 1e-9 and -1e-9 <= p[1] <= 5.0 + 1e-9
    ]
    assert all(math.dist(p, (15.0, 5.0)) == pytest.approx(5.0) for p in corner)
    body = thicken([line], 4.0, 0.1)
    # 曲げの外側は半径 7、内側は半径 3 の四分円になる
    assert body.area == pytest.approx(4.0 * (15 + 15) + math.pi * (49 - 9) / 4, rel=0.01)


def test_辺が短すぎる曲げは止める() -> None:
    with pytest.raises(ValueError, match="辺が短く"):
        bend([(0.0, 0.0), (2.0, 0.0), (2.0, 2.0)], 5.0)
