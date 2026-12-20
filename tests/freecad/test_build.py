import json
import zipfile
from pathlib import Path

import pytest

from freecad.probe import (
    BROKEN,
    CLASH,
    DRAWN,
    PROBE,
    SCENE,
    TOP,
    TURNED,
    drawn_volume,
    expected_volume,
    turned_volume,
)
from karakuri.app.cad import problems
from karakuri.app.registry import Parts
from karakuri.infra.freecad.jobs import FREECADCMD, run, write, write_list

pytestmark = [
    pytest.mark.freecad,
    pytest.mark.skipif(not FREECADCMD.exists(), reason="FreeCAD が無い"),
]

RUNS = {
    "a": Parts((PROBE, TOP, TURNED, DRAWN), SCENE),
    "b": Parts((PROBE, TOP, TURNED, DRAWN), SCENE),
    "clash": Parts((PROBE,), CLASH),
    **{f"broken_{k}": Parts((r,), None) for k, r in BROKEN.items()},
}


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """全部を freecadcmd 1 回で組む。"""
    root = tmp_path_factory.mktemp("cad")
    for name, p in RUNS.items():
        write(root / name, p.recipes, p.scene)
    write_list(root / "cad.jobs", [root / n for n in RUNS])
    run(root / "cad.jobs")
    return root


def _log(built: Path, name: str) -> str:
    return (built / name / "build.log").read_text(encoding="utf-8")


def _prints(built: Path, name: str) -> dict[str, dict[str, object]]:
    found: dict[str, dict[str, object]] = json.loads(
        (built / name / "fingerprint.json").read_text(encoding="utf-8")
    )
    return found


def test_確かめの手順は組む前の検査を通る() -> None:
    assert [x for p in RUNS.values() for x in problems(p)] == []


def test_組んで_FCStd_STL_STEP_を書く(built: Path) -> None:
    log = _log(built, "a")
    assert "止まった" not in log
    assert "干渉" not in log
    assert log.rstrip().endswith("終わり")
    for name in ("probe", "probe_top"):
        for suffix in (".FCStd", ".stl", ".step"):
            assert (built / "a" / f"{name}{suffix}").stat().st_size > 0
    assert (built / "a" / "probe_scene.FCStd").exists()


def test_体積は式で出した値と合う(built: Path) -> None:
    volume = _prints(built, "a")["probe"]["volume"]
    assert isinstance(volume, float)
    assert volume == pytest.approx(expected_volume(), abs=0.05)


def test_回す_データム面から削る_溝を回す(built: Path) -> None:
    turned = _prints(built, "a")["probe_turned"]
    assert turned["volume"] == pytest.approx(turned_volume(), abs=0.05)
    assert turned["box"] == [-5.0, -5.0, 0.0, 5.0, 5.0, 8.0]


def test_線と弧を拘束して両側へ押し出し_横の軸で回す(built: Path) -> None:
    drawn = _prints(built, "a")["probe_drawn"]
    assert drawn["volume"] == pytest.approx(drawn_volume(), abs=0.05)
    assert drawn["box"] == [-3.0, 0.0, -2.0, 3.0, 14.0, 10.0]


def test_上の縁だけを丸める(built: Path) -> None:
    top, probe = _prints(built, "a")["probe_top"], _prints(built, "a")["probe"]
    assert top["box"] == [0.0, 0.0, 0.0, 40.0, 30.0, 10.0]
    assert isinstance(top["volume"], float)
    assert 40 * 30 * 10 - 40 < top["volume"] < 40 * 30 * 10 - 20
    assert probe["box"] == top["box"]


def test_同じ手順なら同じ指紋(built: Path) -> None:
    assert _prints(built, "a") == _prints(built, "b")


def test_画面で開いたとき隠れない(built: Path) -> None:
    with zipfile.ZipFile(built / "a" / "probe.FCStd") as z:
        assert "GuiDocument.xml" in z.namelist()


def test_干渉を知らせ_許した重なりは分ける(built: Path) -> None:
    log = _log(built, "clash")
    assert "干渉: 部品 × 外の物" in log
    assert "想定内: 部品 × 許す物" in log


@pytest.mark.parametrize(
    ("name", "why"),
    [
        ("count", "3 本のはずが 4 本"),
        ("none", "1 本のはずが 0 本"),
        ("too_big", "丸め・面取りが落ちない"),
        ("miss", "形が変わらない"),
    ],
)
def test_壊れた手順で止まる(built: Path, name: str, why: str) -> None:
    log = _log(built, f"broken_{name}")
    assert "止まった" in log
    assert why in log
    assert "probe" not in _prints(built, f"broken_{name}")
