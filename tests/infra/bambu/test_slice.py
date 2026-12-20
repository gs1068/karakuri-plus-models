import json
import zipfile
from pathlib import Path

import pytest
import trimesh

from karakuri.domain.decision import Choice, Status
from karakuri.domain.make.fdm import (
    Brim,
    Fdm,
    Material,
    Placed,
    Plate,
    Printer,
    Rules,
    Sheet,
    Support,
    SupportShape,
)
from karakuri.infra.bambu import cli
from karakuri.infra.bambu.project import CHANGED, MODEL_SETTINGS, PROJECT_SETTINGS
from karakuri.infra.bambu.slicer import make

pytestmark = pytest.mark.skipif(not cli.EXE.exists(), reason="Bambu Studio が無い")

FDM = Fdm(
    printer=Printer.DUAL_NOZZLE,
    nozzle=0.4,
    material=Choice(Material.ABS, Status.CONFIRMED, "確かめ"),
    sheet=Sheet.TEXTURED_PEI,
    plates=(
        Plate(
            "一枚目",
            (
                Placed("cube", (100, 100)),
                Placed("pin", (150, 100), (90, 0, 0), Rules(walls=4)),
            ),
        ),
        Plate("二枚目", (Placed("cube", (128, 128), (0, 0, 45)),)),
    ),
    rules=Rules(layer=0.16, support=Support(SupportShape.NONE), brim=Brim.NONE),
)


def test_STL_から条件入りの_3MF_と刷るファイルが出る(tmp_path: Path) -> None:
    models = tmp_path / "m"
    models.mkdir()
    (models / "cube.stl").write_bytes(
        trimesh.creation.box((20, 20, 10)).export(file_type="stl")
    )
    (models / "pin.stl").write_bytes(trimesh.creation.cylinder(5, 30).export(file_type="stl"))
    done = make(FDM, "t", models, tmp_path)
    assert done.sliced.is_file()
    assert done.grams > 0
    with zipfile.ZipFile(done.project) as z:
        objects = z.read(MODEL_SETTINGS).decode()
        project = json.loads(z.read(PROJECT_SETTINGS))
    assert '<metadata key="wall_loops" value="4" />' in objects
    assert "assemble_" not in objects
    assert project["layer_height"] == "0.16"
    assert "layer_height" in project[CHANGED][0].split(";")
