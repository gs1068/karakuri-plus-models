from pathlib import Path

import numpy as np
import pytest
import trimesh

from models.macbook_shelf.parts import HALF, OUTER, SEAM
from models.macbook_shelf.spec import CLASP_REACH, LAP

BUILD = Path(__file__).resolve().parents[2] / "build" / "macbook_shelf"

pytestmark = [
    pytest.mark.freecad,
    pytest.mark.skipif(
        not (BUILD / "shelf_right.stl").exists(), reason="task cad -- macbook_shelf で組む"
    ),
]

INWARD = {
    -LAP.value / 2 + SEAM,
    SEAM / 2,
    LAP.value / 2,
    HALF - CLASP_REACH.value,
    HALF,
}
"""右の部品で真ん中（−x）を向く面の x。

重ねの舌の先・真ん中の端・重ねの削りの端・回り込みの先・柱の縁に当たる面。
"""


def _faces(name: str, side: int) -> set[float]:
    m = trimesh.load_mesh(BUILD / f"{name}.stl")
    return {
        round(float(v), 2)
        for f, n in zip(m.faces, m.face_normals, strict=True)
        if np.isclose(n[0] * side, 1.0, atol=1e-6)
        for v in m.vertices[f][:, 0]
    }


def test_右の部品の横を向く面は役目のある所だけ() -> None:
    assert _faces("shelf_right", 1) == {round(OUTER, 2)}
    assert _faces("shelf_right", -1) == {round(x, 2) for x in INWARD}


def test_左の部品は右の鏡写し() -> None:
    assert _faces("shelf_left", -1) == {round(-OUTER, 2)}
    assert _faces("shelf_left", 1) == {round(-x, 2) for x in INWARD}
