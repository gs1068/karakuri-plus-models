import json
from pathlib import Path

import pytest

from karakuri.infra.bambu.project import Piece, configure_objects, mark_changed

XML = b"""<?xml version='1.0' encoding='utf-8'?>
<config>
  <object id="2">
    <metadata key="name" value="assemble_1" />
    <part id="1"><metadata key="name" value="1_1_a_1" /></part>
  </object>
</config>"""


def test_物体に名前と設定を入れる(tmp_path: Path) -> None:
    piece = Piece("a", tmp_path / "a.stl", {"wall_loops": "4"})
    out = configure_objects(XML, [piece]).decode()
    assert '<metadata key="name" value="a" />' in out
    assert '<metadata key="wall_loops" value="4" />' in out
    assert "assemble_1" not in out
    assert "1_1_a_1" not in out


def test_物体が見つからなければ止まる(tmp_path: Path) -> None:
    pieces = [Piece(n, tmp_path / f"{n}.stl", {}) for n in ("a", "b")]
    with pytest.raises(LookupError, match="assemble_2"):
        configure_objects(XML, pieces)


def test_標準との差の名前を書く() -> None:
    before = b'{"different_settings_to_system": ["", "", ""]}'
    out = json.loads(mark_changed(before, ["a;b", "", "c"]))
    assert out["different_settings_to_system"] == ["a;b", "", "c"]
