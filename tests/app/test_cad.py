import json
from pathlib import Path

import pytest

from karakuri.app.cad import main
from karakuri.app.cad_open import target
from karakuri.app.registry import Parts
from karakuri.domain.solid.recipe import Pad, Recipe
from karakuri.domain.solid.scene import Placed, Scene
from karakuri.domain.solid.sketch import Rect, Sketch
from karakuri.domain.solid.space import XY
from karakuri.infra.freecad.jobs import write, write_list

PLATE = Recipe("plate", (), (Pad("板", Sketch(XY, (Rect((0.0, 0.0), (10.0, 10.0)),)), 2.0),))


def test_無いモデルは止める() -> None:
    assert main(["no_such_model"]) == 1


def test_手順だけを書き_前の記録を消す(tmp_path: Path) -> None:
    out = tmp_path / "m"
    (out / "job").mkdir(parents=True)
    (out / "job" / "old.json").write_text("{}", encoding="utf-8")
    (out / "build.log").write_text("終わり\n", encoding="utf-8")
    write(out, [PLATE], SCENE)
    assert sorted(p.name for p in (out / "job").iterdir()) == ["desk.json", "plate.json"]
    assert not (out / "build.log").exists()
    assert (
        json.loads((out / "job" / "plate.json").read_text(encoding="utf-8"))["kind"] == "Recipe"
    )


SCENE = Scene("desk", (Placed("板", "plate"),))


def _pass(out: Path) -> None:
    """FreeCAD が組んで通ったときの記録を置く。"""
    (out / "build.log").write_text("plate: 体積 200.00 mm³\n終わり\n", encoding="utf-8")
    (out / "fingerprint.json").write_text("{}", encoding="utf-8")


def test_入力が前に通ったときと同じなら組み直さない(tmp_path: Path) -> None:
    out = tmp_path / "m"
    assert write(out, [PLATE], SCENE)
    _pass(out)
    assert not write(out, [PLATE], SCENE)
    assert (out / "build.log").exists()


def test_入力が変われば組み直す(tmp_path: Path) -> None:
    out = tmp_path / "m"
    write(out, [PLATE], SCENE)
    _pass(out)
    thicker = Recipe(
        "plate", (), (Pad("板", Sketch(XY, (Rect((0.0, 0.0), (10.0, 10.0)),)), 3.0),)
    )
    assert write(out, [thicker], SCENE)
    assert not (out / "build.log").exists()


def test_前に止まったなら同じ入力でも組み直す(tmp_path: Path) -> None:
    out = tmp_path / "m"
    write(out, [PLATE], SCENE)
    _pass(out)
    (out / "build.log").write_text("plate: 止まった\n終わり\n", encoding="utf-8")
    assert write(out, [PLATE], SCENE)


def test_並びを書くと前の全体の記録を消す(tmp_path: Path) -> None:
    (tmp_path / "cad.log").write_text("終わり\n", encoding="utf-8")
    write_list(tmp_path / "cad.jobs", [tmp_path / "a"])
    assert not (tmp_path / "cad.log").exists()
    assert (tmp_path / "cad.jobs").read_text(
        encoding="utf-8"
    ) == f"{(tmp_path / 'a').resolve()}\n"


def test_部品の無いモデルは開けない(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("karakuri.app.cad_open.parts", lambda _: Parts((), None))
    with pytest.raises(LookupError, match="無い"):
        target("empty", None, build=tmp_path)
