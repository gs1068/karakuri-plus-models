import numpy as np

from karakuri.domain.checks.rays import first_hits

TRIANGLE = np.array([[[0.0, 0.0, 2.0], [4.0, 0.0, 2.0], [0.0, 4.0, 2.0]]])


def test_届く距離の中で最初に当たる距離() -> None:
    origins = np.array([[1.0, 1.0, 0.0], [1.0, 1.0, 0.0], [5.0, 5.0, 0.0], [1.0, 1.0, 0.0]])
    up = np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0], [0.0, 0.0, 1.0], [0.0, 0.0, -1.0]])
    got = first_hits(origins, up, TRIANGLE, reach=3.0)
    assert got[0] == 2.0
    assert np.isinf(got[2:]).all()
    assert np.isinf(first_hits(origins[:1], up[:1], TRIANGLE, reach=1.0)).all()
