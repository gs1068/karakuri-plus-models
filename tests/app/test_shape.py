from pathlib import Path

import trimesh

from karakuri.app.shape import findings, limits_of, passed
from karakuri.domain.checks.finding import Level


def test_STL_が無ければ未定で通さない(tmp_path: Path) -> None:
    found = findings("macbook_shelf", tmp_path)
    assert [f.level for fs in found.values() for f in fs] == [Level.UNDECIDED]
    assert not passed(found)


def test_閾値の無いモデルは未定で通さない(tmp_path: Path) -> None:
    (tmp_path / "macbook_shelf").mkdir()
    trimesh.creation.box((20, 20, 10)).export(tmp_path / "macbook_shelf" / "a.stl")
    found = findings("macbook_shelf", tmp_path)
    assert list(found) == ["a.stl"]
    assert {f.level for f in found["a.stl"]} == {Level.UNDECIDED}
    assert not passed(found)


def test_spec_に閾値が無ければ全部未決() -> None:
    assert "SHAPE_LIMITS" in limits_of("macbook_shelf").wall.why  # type: ignore[union-attr]
