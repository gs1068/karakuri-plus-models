from pathlib import Path

import pytest
import trimesh

from karakuri.infra.bambu import mesh, presets
from karakuri.infra.bambu.mesh import Area, OffBedError

AREA = Area(20.5, 0, 256, 256, 261)


def _box(path: Path, size: tuple[float, float, float] = (20, 10, 5)) -> Path:
    path.write_bytes(trimesh.creation.box(size).export(file_type="stl"))
    return path


def test_テキストの_STL_を止める(tmp_path: Path) -> None:
    path = tmp_path / "a.stl"
    path.write_text(trimesh.creation.box((1, 1, 1)).export(file_type="stl_ascii"), "utf-8")
    with pytest.raises(ValueError, match="テキスト"):
        mesh.read(path)


def test_無い_STL_を止める(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        mesh.read(tmp_path / "none.stl")


def test_外接箱の中心を置き場所に_底を_0_に置く(tmp_path: Path) -> None:
    placed = mesh.place(mesh.read(_box(tmp_path / "a.stl")), (100, 50), (0, 0, 0))
    assert placed.bounds.flatten().tolist() == pytest.approx([90, 45, 0, 110, 55, 5])


def test_向きは_x_から順に回す(tmp_path: Path) -> None:
    placed = mesh.place(mesh.read(_box(tmp_path / "a.stl")), (100, 100), (90, 0, 90))
    size = placed.bounds[1] - placed.bounds[0]
    assert size.tolist() == pytest.approx([5, 20, 10])


@pytest.mark.parametrize(
    ("at", "size"),
    [((25, 100), (20, 10, 5)), ((250, 100), (20, 10, 5)), ((100, 100), (20, 10, 300))],
)
def test_刷れる範囲からはみ出したら止める(
    tmp_path: Path, at: tuple[float, float], size: tuple[float, float, float]
) -> None:
    placed = mesh.place(mesh.read(_box(tmp_path / "a.stl", size)), at, (0, 0, 0))
    with pytest.raises(OffBedError):
        mesh.check_on_bed("a", placed, AREA)


def test_刷れる範囲はどのノズルも届く所() -> None:
    names = next(iter(presets.SYSTEM.values()))
    assert presets.area(names) == AREA
