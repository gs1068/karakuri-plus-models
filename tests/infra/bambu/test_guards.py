from dataclasses import replace
from pathlib import Path

import pytest
import trimesh

from karakuri.domain.decision import Open, UndecidedError
from karakuri.domain.make.fdm import Fdm, Material, Placed, Plate, Printer, Sheet
from karakuri.infra.bambu.mesh import OffBedError
from karakuri.infra.bambu.slicer import make

FDM = Fdm(
    printer=Printer.DUAL_NOZZLE,
    nozzle=0.4,
    material=Material.ABS,
    sheet=Sheet.TEXTURED_PEI,
    plates=(Plate("p", (Placed("cube", (100, 100)),)),),
)


@pytest.fixture
def models(tmp_path: Path) -> Path:
    (tmp_path / "cube.stl").write_bytes(
        trimesh.creation.box((20, 20, 10)).export(file_type="stl")
    )
    return tmp_path


def test_部品の無いプレートは止める(models: Path) -> None:
    with pytest.raises(ValueError, match="プレート"):
        make(replace(FDM, plates=(Plate("p", ()),)), "t", models, models / "out")


def test_STL_が無ければ止める(models: Path) -> None:
    fdm = replace(FDM, plates=(Plate("p", (Placed("none", (100, 100)),)),))
    with pytest.raises(FileNotFoundError):
        make(fdm, "t", models, models / "out")


def test_ベッドからはみ出したら止める(models: Path) -> None:
    fdm = replace(FDM, plates=(Plate("p", (Placed("cube", (5, 100)),)),))
    with pytest.raises(OffBedError):
        make(fdm, "t", models, models / "out")


def test_凍結した標準に無いノズルは止める(models: Path) -> None:
    with pytest.raises(LookupError, match="ノズル"):
        make(replace(FDM, nozzle=0.6), "t", models, models / "out")


def test_未決の値では作らない(models: Path) -> None:
    with pytest.raises(UndecidedError):
        make(replace(FDM, material=Open("素材")), "t", models, models / "out")
